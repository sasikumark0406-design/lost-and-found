"""Part 2 tests verifying real CLIP, SentenceTransformer, location, time, matching & notifications."""

from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
import pytest

from app.main import app
from app.services import (
    LocationMatchingService,
    TimeMatchingService,
    get_image_embedding_service,
    get_item_service,
    get_text_embedding_service,
)


@pytest.fixture(autouse=True)
def reset_storage():
    service = get_item_service()
    service.clear()
    yield
    service.clear()


def _make_test_image_bytes(bg_color: tuple, shape_color: tuple, shape: str = "rect") -> bytes:
    """Create a realistic 128x128 synthetic test image for CLIP inference."""
    img = Image.new("RGB", (128, 128), color=bg_color)
    draw = ImageDraw.Draw(img)
    if shape == "rect":
        draw.rectangle([28, 20, 100, 108], fill=shape_color, outline=(255, 255, 255), width=2)
        draw.rectangle([38, 32, 90, 56], fill=(40, 40, 50))
    else:
        draw.ellipse([24, 24, 104, 104], fill=shape_color, outline=(0, 0, 0), width=3)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_location_and_time_matching_math():
    loc = LocationMatchingService(max_distance_km=15.0)
    close_score, close_km = loc.compute_similarity(
        "Library", 37.7749, -122.4194, "Library Cafe", 37.7755, -122.4188
    )
    far_score, far_km = loc.compute_similarity(
        "Library", 37.7749, -122.4194, "Airport", 37.6213, -122.3790
    )
    missing_score, missing_km = loc.compute_similarity(
        "Engineering Building", None, None, "Engineering Building Room 2", None, None
    )

    assert close_km is not None and close_km < 0.5
    assert far_km is not None and far_km > 15.0
    assert close_score > 0.90
    assert far_score < 0.15
    assert missing_km is None and 0.2 <= missing_score <= 0.85

    time_svc = TimeMatchingService(max_hours=168.0)
    near_t, near_hrs = time_svc.compute_similarity("2026-12-09", "10:00", "2026-12-09", "11:00")
    old_t, old_hrs = time_svc.compute_similarity("2026-12-09", "10:00", "2026-12-01", "10:00")
    safe_t, safe_hrs = time_svc.compute_similarity(None, None, "2026-12-09", "10:00")

    assert near_hrs == 1.0 and near_t > 0.95
    assert old_hrs == 192.0 and old_t < 0.05
    assert safe_hrs is None and safe_t == 0.5


def test_real_clip_and_minilm_end_to_end_matching_workflow():
    client = TestClient(app)

    backpack_img_1 = _make_test_image_bytes((235, 240, 248), (20, 24, 34), shape="rect")
    backpack_img_2 = _make_test_image_bytes((220, 226, 235), (25, 30, 42), shape="rect")
    watch_img = _make_test_image_bytes((20, 20, 20), (240, 200, 40), shape="circle")

    # 1. Report Lost Item (Black backpack with three compartments)
    lost_res = client.post(
        "/api/items/lost",
        data={
            "item_name": "Black Backpack",
            "category": "bags",
            "description": "Black backpack with three compartments and padded laptop sleeve.",
            "lost_date": "2026-12-09",
            "lost_time": "10:00",
            "location": "Engineering Library",
            "latitude": "37.7749",
            "longitude": "-122.4194",
            "reporter_name": "Jordan Lee",
            "reporter_email": "jordan@example.com",
        },
        files={"image": ("lost_bag.png", backpack_img_1, "image/png")},
    )
    assert lost_res.status_code == 201
    lost_id = lost_res.json()["id"]

    # 2. Report Compatible Found Item (Dark school bag with multiple pockets)
    found_match_res = client.post(
        "/api/items/found",
        data={
            "item_name": "Dark School Bag",
            "category": "bags",
            "description": "Dark school bag with multiple pockets found near study desks.",
            "found_date": "2026-12-09",
            "found_time": "11:15",
            "location": "Engineering Hall Lobby",
            "latitude": "37.7752",
            "longitude": "-122.4190",
        },
        files={"image": ("found_bag.png", backpack_img_2, "image/png")},
    )
    assert found_match_res.status_code == 201
    found_match_id = found_match_res.json()["id"]

    # 3. Report Unrelated Found Item (Gold wristwatch far away)
    found_unrelated_res = client.post(
        "/api/items/found",
        data={
            "item_name": "Gold Wristwatch",
            "category": "jewelry",
            "description": "Analog gold wristwatch with brown leather strap.",
            "found_date": "2026-12-01",
            "found_time": "08:00",
            "location": "South Airport Terminal",
            "latitude": "37.6213",
            "longitude": "-122.3790",
        },
        files={"image": ("watch.png", watch_img, "image/png")},
    )
    assert found_unrelated_res.status_code == 201
    found_unrelated_id = found_unrelated_res.json()["id"]

    # Confirm real AI models are actually loaded in memory
    assert get_image_embedding_service().is_loaded is True
    assert get_text_embedding_service().is_loaded is True

    # 4. Trigger explicit matching & verify deduplication on re-run
    match_res = client.post(f"/api/matching/find/{lost_id}")
    assert match_res.status_code == 200
    payload = match_res.json()
    assert payload["total"] == 2
    top_match = payload["matches"][0]
    low_match = payload["matches"][1]

    assert top_match["found_item_id"] == found_match_id
    assert low_match["found_item_id"] == found_unrelated_id
    assert top_match["overall_score"] > low_match["overall_score"]
    assert top_match["component_scores"]["text_similarity"] > low_match["component_scores"]["text_similarity"]
    assert top_match["component_scores"]["image_similarity"] > low_match["component_scores"]["image_similarity"]
    assert top_match["explanation"]

    # Re-run should update existing match records without duplicating
    rerun = client.post(f"/api/matching/find/{lost_id}")
    assert rerun.status_code == 200
    assert rerun.json()["total"] == 2

    all_matches = client.get("/api/matching/all")
    assert all_matches.status_code == 200
    assert all_matches.json()["total"] == 2

    # 5. Verify notifications generated for high/possible match and mark-read endpoint
    notif_res = client.get("/api/notifications")
    assert notif_res.status_code == 200
    notif_data = notif_res.json()
    if top_match["match_category"] in ("High Potential Match", "Possible Match"):
        assert notif_data["total"] >= 1
        notif_id = notif_data["notifications"][0]["id"]
        read_res = client.post(f"/api/notifications/{notif_id}/read")
        assert read_res.status_code == 200
        assert read_res.json()["is_read"] is True

