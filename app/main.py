from __future__ import annotations

from fastapi import FastAPI

from app.api.comments import router as comments_router
from app.api.notifications import router as notifications_router

app = FastAPI(title="User Notifications")

app.include_router(comments_router)
app.include_router(notifications_router)
