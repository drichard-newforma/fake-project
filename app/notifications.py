from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Optional

from app.store import CommentStore


@dataclass
class Notification:
    to: str
    subject: str
    body: str


_sent_log: list[Notification] = []


def log_sender(notification: Notification) -> None:
    _sent_log.append(notification)


class NotificationService:
    def __init__(self, sender: Callable[[Notification], None]) -> None:
        self.sender = sender

    def send_for_recent_comments(
        self,
        store: CommentStore,
        *,
        within_hours: int = 24,
        now: Optional[datetime] = None,
    ) -> list[Notification]:
        comments = store.recent(within_hours=within_hours, now=now)
        sent: list[Notification] = []
        for comment in comments:
            notification = Notification(
                to=comment.username,
                subject="New Comment Created",
                body=f"User: {comment.username} - Date: {comment.created_at.isoformat()}",
            )
            self.sender(notification)
            sent.append(notification)
        return sent


def get_default_service() -> NotificationService:
    return NotificationService(log_sender)
