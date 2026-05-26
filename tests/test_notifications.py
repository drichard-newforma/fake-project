from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest

from app.notifications import Notification, NotificationService
from app.store import CommentStore


def make_service() -> tuple[NotificationService, list[Notification]]:
    received: list[Notification] = []

    def capture(n: Notification) -> None:
        received.append(n)

    return NotificationService(capture), received


def fixed_now() -> datetime:
    return datetime(2024, 6, 1, 12, 0, 0, tzinfo=timezone.utc)


class TestSendForRecentComments:
    def test_sends_one_notification_per_recent_comment(self) -> None:
        store = CommentStore()
        now = fixed_now()
        store.add("alice", "hello", created_at=now - timedelta(hours=1))
        store.add("bob", "world", created_at=now - timedelta(hours=2))

        service, received = make_service()
        sent = service.send_for_recent_comments(store, within_hours=24, now=now)

        assert len(sent) == 2
        assert len(received) == 2

    def test_subject_matches_spec(self) -> None:
        store = CommentStore()
        now = fixed_now()
        store.add("alice", "hello", created_at=now - timedelta(hours=1))

        service, received = make_service()
        service.send_for_recent_comments(store, within_hours=24, now=now)

        assert received[0].subject == "New Comment Created"

    def test_body_matches_spec_format(self) -> None:
        store = CommentStore()
        now = fixed_now()
        ts = now - timedelta(hours=1)
        store.add("alice", "hello", created_at=ts)

        service, received = make_service()
        service.send_for_recent_comments(store, within_hours=24, now=now)

        expected_body = f"User: alice - Date: {ts.isoformat()}"
        assert received[0].body == expected_body

    def test_skips_comments_older_than_window(self) -> None:
        store = CommentStore()
        now = fixed_now()
        store.add("alice", "old", created_at=now - timedelta(hours=48))

        service, received = make_service()
        sent = service.send_for_recent_comments(store, within_hours=24, now=now)

        assert sent == []
        assert received == []

    def test_sender_called_once_per_notification(self) -> None:
        store = CommentStore()
        now = fixed_now()
        store.add("alice", "first", created_at=now - timedelta(hours=1))
        store.add("bob", "second", created_at=now - timedelta(hours=2))

        mock_sender = MagicMock()
        service = NotificationService(mock_sender)
        service.send_for_recent_comments(store, within_hours=24, now=now)

        assert mock_sender.call_count == 2

    def test_returns_empty_list_when_no_recent_comments(self) -> None:
        store = CommentStore()
        service, _ = make_service()
        result = service.send_for_recent_comments(store, within_hours=24, now=fixed_now())
        assert result == []

    def test_notification_to_field_is_username(self) -> None:
        store = CommentStore()
        now = fixed_now()
        store.add("charlie", "hi", created_at=now - timedelta(minutes=30))

        service, received = make_service()
        service.send_for_recent_comments(store, within_hours=24, now=now)

        assert received[0].to == "charlie"
