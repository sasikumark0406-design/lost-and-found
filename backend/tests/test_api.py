"""Automated API tests covering Part 1 endpoints and Part 2 extensions."""

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.services import get_item_service


@pytest.fixture(autouse=True)
def reset_storage():
    """Reset in-memory item storage before each test."""
    service = get_item_service()
    service.clear()
    yield
    service.clear()


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["phase"] == "part-3-multi-agent-workflow"
    assert "storage_mode" in payload
    assert payload["items_count"] == 0
    assert "ai_models" in payload


def test_report_lost_item_with_image_and_fetch():
    png_bytes = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc```\x00\x00"
        b"\x00\x04\x00\x01\xf6\x178U\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    response = client.post(
        "/api/items/lost",
        data={
            "item_name": "Midnight Blue AirPods Case",
            "category": "electronics",
            "description": "Wireless earbuds charging case with a small silver sticker.",
            "lost_date": "2026-12-09",
            "lost_time": "10:30",
            "location": "Engineering Library 2nd Floor",
            "latitude": "37.7749",
            "longitude": "-122.4194",
            "reporter_name": "Alex Chen",
            "reporter_email": "alex@example.com",
        },
        files={"image": ("airpods.png", png_bytes, "image/png")},
    )
    assert response.status_code == 201
    created = response.json()
    assert created["item_type"] == "lost"
    assert created["item_name"] == "Midnight Blue AirPods Case"
    assert created["image_url"].startswith("/uploads/")
    assert created["extension_metadata"]["text_embedding_ready"] is True
    assert created["extension_metadata"]["image_embedding_ready"] is True

    # Unauthorized viewer should not receive private reporter_email
    public_detail = client.get(f"/api/items/{created['id']}")
    assert public_detail.status_code == 200
    assert public_detail.json()["reporter_email"] is None

    # Owner viewer receives reporter_email
    owner_detail = client.get(
        f"/api/items/{created['id']}",
        headers={"X-User-Email": "alex@example.com"},
    )
    assert owner_detail.status_code == 200
    assert owner_detail.json()["reporter_email"] == "alex@example.com"


def test_report_found_item_and_list_stats():
    res_lost = client.post(
        "/api/items/lost",
        data={
            "item_name": "Leather Wallet",
            "category": "accessories",
            "description": "Black bifold wallet containing transit card.",
            "lost_date": "2026-12-08",
            "lost_time": "17:15",
            "location": "Central Metro Station",
        },
    )
    assert res_lost.status_code == 201

    res_found = client.post(
        "/api/items/found",
        data={
            "item_name": "Silver Keychain Set",
            "category": "keys",
            "description": "Three brass keys on a blue carabiner ring.",
            "found_date": "2026-12-09",
            "found_time": "09:00",
            "location": "Main Quad Bench",
        },
    )
    assert res_found.status_code == 201
    assert res_found.json()["item_type"] == "found"

    list_res = client.get("/api/items")
    assert list_res.status_code == 200
    data = list_res.json()
    assert data["stats"]["total"] == 2
    assert data["stats"]["lost_count"] == 1
    assert data["stats"]["found_count"] == 1
    assert len(data["items"]) == 2


def test_validation_corrupted_image_and_not_found():
    bad_res = client.post(
        "/api/items/lost",
        data={
            "item_name": "A",
            "category": "invalid_cat",
            "description": "bad",
            "lost_date": "09-12-2026",
            "lost_time": "25:99",
            "location": "X",
        },
    )
    assert bad_res.status_code == 422

    corrupted = client.post(
        "/api/items/lost",
        data={
            "item_name": "Broken Photo Item",
            "category": "other",
            "description": "Testing corrupted image rejection.",
            "lost_date": "2026-12-09",
            "lost_time": "10:00",
            "location": "Main Hall",
        },
        files={"image": ("corrupt.png", b"not-a-valid-png", "image/png")},
    )
    assert corrupted.status_code == 400

    not_found = client.get("/api/items/DOES-NOT-EXIST")
    assert not_found.status_code == 404
