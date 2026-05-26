from __future__ import annotations

from app.notifications import NotificationService, get_default_service
from app.store import CommentStore

_store = CommentStore()
_notification_service = get_default_service()


def get_store() -> CommentStore:
    return _store


def get_notification_service() -> NotificationService:
    return _notification_service


def reset_state() -> None:
    global _store, _notification_service
    _store = CommentStore()
    _notification_service = get_default_service()
