from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class Comment(BaseModel):
    id: int
    username: str
    body: str
    created_at: datetime


class CommentCreate(BaseModel):
    username: str
    body: str
