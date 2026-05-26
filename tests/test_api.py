"""Integration tests for /comments and /notifications endpoints."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_store, reset_state
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_state():
    """Reset shared in-memory state before (and after) every test."""
    reset_state()
    yield
    reset_state()


# ---------------------------------------------------------------------------
# POST /comments
# ---------------------------------------------------------------------------


def test_post_comment_returns_created_comment():
    response = client.post("/comments", json={"username": "alice", "body": "hello world"})
    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["username"] == "alice"
    assert data["body"] == "hello world"
    assert "created_at" in data
    # created_at must be parseable as a datetime
    datetime.fromisoformat(data["created_at"])


# ---------------------------------------------------------------------------
# GET /comments
# ---------------------------------------------------------------------------


def test_get_comments_returns_all_created():
    client.post("/comments", json={"username": "alice", "body": "first"})
    client.post("/comments", json={"username": "bob", "body": "second"})

    response = client.get("/comments")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    usernames = [c["username"] for c in data]
    assert "alice" in usernames
    assert "bob" in usernames


def test_get_comments_returns_empty_when_no_comments():
    response = client.get("/comments")
    assert response.status_code == 200
    assert response.json() == []


# ---------------------------------------------------------------------------
# POST /notifications/send-recent — empty store
# ---------------------------------------------------------------------------


def test_send_recent_with_no_comments_returns_zero():
    response = client.post("/notifications/send-recent")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 0
    assert data["sent"] == []


# ---------------------------------------------------------------------------
# POST /notifications/send-recent — two recent comments
# ---------------------------------------------------------------------------


def test_send_recent_returns_one_notification_per_comment():
    r1 = client.post("/comments", json={"username": "alice", "body": "msg1"})
    r2 = client.post("/comments", json={"username": "bob", "body": "msg2"})
    assert r1.status_code == 201
    assert r2.status_code == 201

    response = client.post("/notifications/send-recent")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 2
    assert len(data["sent"]) == 2

    for notif in data["sent"]:
        assert notif["subject"] == "New Comment Created"
        # body format: "User: {username} - Date: {created_at.isoformat()}"
        assert notif["body"].startswith("User: ")
        assert " - Date: " in notif["body"]


def test_send_recent_notification_body_matches_exact_format():
    """Verify the body string matches the documented format exactly."""
    r = client.post("/comments", json={"username": "carol", "body": "test"})
    assert r.status_code == 201
    comment = r.json()

    response = client.post("/notifications/send-recent")
    assert response.status_code == 200
    notifs = response.json()["sent"]
    assert len(notifs) == 1

    notif = notifs[0]
    assert notif["subject"] == "New Comment Created"
    assert notif["to"] == "carol"

    # Reconstruct expected body using the created_at from the comment response
    created_at = datetime.fromisoformat(comment["created_at"])
    expected_body = f"User: carol - Date: {created_at.isoformat()}"
    assert notif["body"] == expected_body


# ---------------------------------------------------------------------------
# POST /notifications/send-recent — old comments excluded (within_hours=24)
# ---------------------------------------------------------------------------


def test_send_recent_excludes_comments_older_than_24h():
    """A comment created 25 hours ago must NOT appear in send-recent (default 24h)."""
    old_time = datetime.now(timezone.utc) - timedelta(hours=25)
    store = get_store()
    store.add("olduser", "ancient comment", created_at=old_time)

    response = client.post("/notifications/send-recent")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 0
    assert data["sent"] == []


def test_send_recent_includes_recent_but_excludes_old():
    """One new comment + one 25h-old comment: only the new one is sent."""
    old_time = datetime.now(timezone.utc) - timedelta(hours=25)
    store = get_store()
    store.add("olduser", "old comment", created_at=old_time)

    client.post("/comments", json={"username": "newuser", "body": "fresh"})

    response = client.post("/notifications/send-recent")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 1
    assert data["sent"][0]["to"] == "newuser"


# ---------------------------------------------------------------------------
# POST /notifications/send-recent — within_hours query param honoured
# ---------------------------------------------------------------------------


def test_within_hours_48_includes_25h_old_comment():
    """With within_hours=48 the same 25h-old comment must be included."""
    old_time = datetime.now(timezone.utc) - timedelta(hours=25)
    store = get_store()
    store.add("olduser", "old comment", created_at=old_time)

    response = client.post("/notifications/send-recent?within_hours=48")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 1
    notif = data["sent"][0]
    assert notif["subject"] == "New Comment Created"
    assert "User: olduser" in notif["body"]
    assert " - Date: " in notif["body"]


def test_within_hours_1_excludes_2h_old_comment():
    """With within_hours=1 a comment from 2 hours ago must be excluded."""
    two_hours_ago = datetime.now(timezone.utc) - timedelta(hours=2)
    store = get_store()
    store.add("user2h", "2h old comment", created_at=two_hours_ago)

    response = client.post("/notifications/send-recent?within_hours=1")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 0
    assert data["sent"] == []
