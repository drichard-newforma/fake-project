from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from app.models import Comment


class CommentStore:
    def __init__(self) -> None:
        self._comments: list[Comment] = []
        self._next_id: int = 1

    def add(
        self,
        username: str,
        body: str,
        *,
        created_at: Optional[datetime] = None,
    ) -> Comment:
        if created_at is None:
            created_at = datetime.now(timezone.utc)
        comment = Comment(
            id=self._next_id,
            username=username,
            body=body,
            created_at=created_at,
        )
        self._comments.append(comment)
        self._next_id += 1
        return comment

    def recent(
        self,
        within_hours: int = 24,
        *,
        now: Optional[datetime] = None,
    ) -> list[Comment]:
        if now is None:
            now = datetime.now(timezone.utc)
        cutoff = now - timedelta(hours=within_hours)
        return [c for c in self._comments if c.created_at > cutoff]

    def all(self) -> list[Comment]:
        return list(self._comments)
