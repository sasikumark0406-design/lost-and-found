"""Part 3 tests verifying 6-agent collaboration, confidential verification, admin review & recovery."""

from io import BytesIO
import json

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
import pytest

from app.main import app
from app.services import get_item_service


@pytest.fixture(autouse=True)
def reset_storage():
    service = get_item_service()
    service.clear()
    yield
    service.clear()


def _make_bag_image(bg: tuple, fill: tuple) -> bytes:
    img = Image.new("RGB", (128, 128), color=bg)
    draw = ImageDraw.Draw(img)
    draw.rectangle([28, 22, 100, 106], fill=fill, outline=(255, 255, 255), width=2)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_multi_agent_verification_and_recovery_workflow():
    client = TestClient(app)

    lost_img = _make_bag_image((230, 235, 242), (18, 22, 32))
    found_img = _make_bag_image((220, 226, 236), (22, 26, 38))

    # 1. Submit Lost Item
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
            "reporter_name": "Maya Patel",
            "reporter_email": "maya@example.com",
        },
        files={"image": ("lost.png", lost_img, "image/png")},
    )
    assert lost_res.status_code == 201
    lost_id = lost_res.json()["id"]

    # 2. Submit Found Item with private confidential clues
    confidential = {
        "color": "Matte Black",
        "brand": "North Face",
        "distinctive_mark": "Small silver NASA rocket sticker on front pocket",
        "contents": "Blue spiral notebook and USB-C laptop charger",
    }
    found_res = client.post(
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
            "confidential_details": json.dumps(confidential),
            "reporter_name": "Sam Kim",
            "reporter_email": "sam@example.com",
        },
        files={"image": ("found.png", found_img, "image/png")},
    )
    assert found_res.status_code == 201
    found_data = found_res.json()
    # Security check: confidential details must never leak in public response
    assert "confidential_details" not in found_data
    assert "NASA" not in json.dumps(found_data)
    found_id = found_data["id"]

    # 3. Run Part 2 matching to produce the candidate match
    match_res = client.post(f"/api/matching/find/{lost_id}")
    assert match_res.status_code == 200
    assert match_res.json()["total"] == 1
    match_id = match_res.json()["matches"][0]["id"]

    # 4. Coordinator Agent starts multi-agent workflow
    start_res = client.post(f"/api/workflow/start/{match_id}")
    assert start_res.status_code == 200
    session = start_res.json()
    session_id = session["id"]

    assert session["workflow_stage"] == "questions_generated"
    assert len(session["agent_evidence"]) == 4  # Coordinator + Image + Description + Location/Time
    assert len(session["questions"]) >= 3
    # Security check: confidential answers must never appear in questions payload
    assert "NASA" not in json.dumps(session["questions"])

    # 5. Test inconsistent answers first -> should NOT verify automatically
    bad_answers = [
        {"question_id": q["question_id"], "answer": "Bright neon yellow plastic toy with nothing inside"}
        for q in session["questions"]
    ]
    bad_verify = client.post(
        f"/api/workflow/sessions/{session_id}/verify",
        json={"answers": bad_answers},
    )
    assert bad_verify.status_code == 200
    bad_session = bad_verify.json()
    assert bad_session["recommendation"] != "recommended_verified"
    assert bad_session["evaluation_report"]["requires_manual_review"] is True

    # 6. Test accurate answers -> should recommend verification
    answer_lookup = {
        "color": "Matte black nylon",
        "distinctive_mark": "Small silver NASA rocket sticker on the front pocket",
        "contents": "Blue spiral notebook and a USB-C charger",
        "brand": "North Face",
    }
    good_answers = [
        {
            "question_id": q["question_id"],
            "answer": answer_lookup.get(q["attribute_key"], "Matte black North Face bag"),
        }
        for q in session["questions"]
    ]
    good_verify = client.post(
        f"/api/workflow/sessions/{session_id}/verify",
        json={"answers": good_answers},
    )
    assert good_verify.status_code == 200
    good_session = good_verify.json()
    assert good_session["workflow_stage"] == "verified_recommended"
    assert good_session["recommendation"] == "recommended_verified"
    assert good_session["evaluation_report"]["consistent_answers_count"] >= 2

    # 7. Admin review & Recovery coordination -> marks both items recovered
    review_res = client.post(
        f"/api/workflow/sessions/{session_id}/review",
        json={"decision": "approve_for_recovery", "notes": "Confirmed matches physical bag."},
    )
    assert review_res.status_code == 200

    recover_res = client.post(
        f"/api/workflow/sessions/{session_id}/recover",
        json={
            "pickup_location": "Campus Security Front Desk",
            "pickup_time": "2026-12-10 15:00",
            "instructions": "Bring photo ID at pickup.",
            "mark_recovered": True,
        },
    )
    assert recover_res.status_code == 200
    recovered_session = recover_res.json()
    assert recovered_session["workflow_stage"] == "recovered"

    # Dashboard stats should now reflect 1 recovered item
    items_res = client.get("/api/items")
    assert items_res.status_code == 200
    assert items_res.json()["stats"]["recovered_count"] == 2

    # Notifications should record workflow alerts without exposing confidential clues
    notif_res = client.get("/api/notifications")
    assert notif_res.status_code == 200
    assert notif_res.json()["total"] >= 3
    assert "NASA" not in json.dumps(notif_res.json())

