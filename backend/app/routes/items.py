"""Item reporting and retrieval routes."""

from typing import Optional

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    Header,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from pydantic import ValidationError

from app.models import (
    ItemCategory,
    ItemCreate,
    ItemResponse,
    ItemsListResponse,
    ItemStatus,
    ItemType,
)
from app.services import (
    ItemService,
    MatchingEngineService,
    get_item_service,
    get_matching_engine_service,
)
from app.services.item_service import parse_additional_details

router = APIRouter(prefix="/items", tags=["Items"])


def _build_item_payload(
    item_name: str,
    category: str,
    description: str,
    event_date: str,
    event_time: str,
    location: str,
    latitude: Optional[float],
    longitude: Optional[float],
    additional_details: Optional[str],
    confidential_details: Optional[str],
    user_id: Optional[str],
    reporter_name: Optional[str],
    reporter_email: Optional[str],
) -> ItemCreate:
    """Validate multipart form fields using the Pydantic ItemCreate model."""
    try:
        return ItemCreate(
            item_name=item_name,
            category=category,
            description=description,
            event_date=event_date,
            event_time=event_time,
            location=location,
            latitude=latitude,
            longitude=longitude,
            additional_details=parse_additional_details(additional_details),
            confidential_details=parse_additional_details(confidential_details),
            user_id=user_id,
            reporter_name=reporter_name,
            reporter_email=reporter_email,
        )
    except ValidationError as exc:
        formatted_errors = [
            {
                "field": ".".join(str(part) for part in err.get("loc", [])),
                "message": err.get("msg", "Invalid value"),
                "type": err.get("type", "validation_error"),
            }
            for err in exc.errors(include_url=False, include_context=False)
        ]
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=formatted_errors,
        ) from exc


@router.post("/lost", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
async def report_lost_item(
    background_tasks: BackgroundTasks,
    item_name: str = Form(..., description="Name of the lost item"),
    category: str = Form(..., description="Category of the lost item"),
    description: str = Form(..., description="Detailed description of the item"),
    lost_date: str = Form(..., description="Date lost (YYYY-MM-DD)"),
    lost_time: str = Form(..., description="Time lost (HH:MM)"),
    location: str = Form(..., description="Last seen location"),
    latitude: Optional[float] = Form(default=None),
    longitude: Optional[float] = Form(default=None),
    additional_details: Optional[str] = Form(default=None),
    confidential_details: Optional[str] = Form(default=None),
    user_id: Optional[str] = Form(default=None),
    reporter_name: Optional[str] = Form(default=None),
    reporter_email: Optional[str] = Form(default=None),
    image: Optional[UploadFile] = File(default=None),
    item_service: ItemService = Depends(get_item_service),
    matching_engine: MatchingEngineService = Depends(get_matching_engine_service),
) -> ItemResponse:
    """Create a lost item report, index AI embeddings, and trigger background match scan."""
    payload = _build_item_payload(
        item_name=item_name,
        category=category,
        description=description,
        event_date=lost_date,
        event_time=lost_time,
        location=location,
        latitude=latitude,
        longitude=longitude,
        additional_details=additional_details,
        confidential_details=confidential_details,
        user_id=user_id,
        reporter_name=reporter_name,
        reporter_email=reporter_email,
    )
    created = await item_service.create_item(
        item_type=ItemType.LOST,
        payload=payload,
        image=image,
    )
    background_tasks.add_task(matching_engine.scan_matches_for_new_item, created.id)
    return created


@router.post("/found", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
async def report_found_item(
    background_tasks: BackgroundTasks,
    item_name: str = Form(..., description="Name of the found item"),
    category: str = Form(..., description="Category of the found item"),
    description: str = Form(..., description="Detailed description of the item"),
    found_date: str = Form(..., description="Date found (YYYY-MM-DD)"),
    found_time: str = Form(..., description="Time found (HH:MM)"),
    location: str = Form(..., description="Location where the item was found"),
    latitude: Optional[float] = Form(default=None),
    longitude: Optional[float] = Form(default=None),
    additional_details: Optional[str] = Form(default=None),
    confidential_details: Optional[str] = Form(default=None),
    user_id: Optional[str] = Form(default=None),
    reporter_name: Optional[str] = Form(default=None),
    reporter_email: Optional[str] = Form(default=None),
    image: Optional[UploadFile] = File(default=None),
    item_service: ItemService = Depends(get_item_service),
    matching_engine: MatchingEngineService = Depends(get_matching_engine_service),
) -> ItemResponse:
    """Create a found item report, index AI embeddings, and trigger background match scan."""
    payload = _build_item_payload(
        item_name=item_name,
        category=category,
        description=description,
        event_date=found_date,
        event_time=found_time,
        location=location,
        latitude=latitude,
        longitude=longitude,
        additional_details=additional_details,
        confidential_details=confidential_details,
        user_id=user_id,
        reporter_name=reporter_name,
        reporter_email=reporter_email,
    )
    created = await item_service.create_item(
        item_type=ItemType.FOUND,
        payload=payload,
        image=image,
    )
    background_tasks.add_task(matching_engine.scan_matches_for_new_item, created.id)
    return created


@router.get("", response_model=ItemsListResponse)
async def list_items(
    item_type: Optional[ItemType] = Query(default=None),
    category: Optional[ItemCategory] = Query(default=None),
    item_status: Optional[ItemStatus] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    x_user_id: Optional[str] = Header(default=None),
    x_user_email: Optional[str] = Header(default=None),
    item_service: ItemService = Depends(get_item_service),
) -> ItemsListResponse:
    """List reported lost and found items with private field protection."""
    return item_service.list_items(
        item_type=item_type,
        category=category,
        item_status=item_status,
        search=search,
        viewer_user_id=x_user_id,
        viewer_email=x_user_email,
    )


@router.get("/{item_id}", response_model=ItemResponse)
async def get_item(
    item_id: str,
    x_user_id: Optional[str] = Header(default=None),
    x_user_email: Optional[str] = Header(default=None),
    item_service: ItemService = Depends(get_item_service),
) -> ItemResponse:
    """Retrieve a single reported item by its identifier."""
    item = item_service.get_item_by_id(
        item_id,
        viewer_user_id=x_user_id,
        viewer_email=x_user_email,
    )
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item '{item_id}' not found.",
        )
    return item
