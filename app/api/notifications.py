from __future__ import annotations

from fastapi import APIRouter, Depends

from app.dependencies import get_notification_service, get_store
from app.notifications import Notification, NotificationService
from app.store import CommentStore

router = APIRouter()


@router.post("/notifications/send-recent")
def send_recent(
    within_hours: int = 24,
    store: CommentStore = Depends(get_store),
    service: NotificationService = Depends(get_notification_service),
) -> dict:
    sent = service.send_for_recent_comments(store, within_hours=within_hours)
    return {"sent": sent, "count": len(sent)}
