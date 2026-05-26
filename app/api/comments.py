from __future__ import annotations

from fastapi import APIRouter, Depends

from app.dependencies import get_store
from app.models import Comment, CommentCreate
from app.store import CommentStore

router = APIRouter()


@router.post("/comments", response_model=Comment, status_code=201)
def create_comment(
    payload: CommentCreate,
    store: CommentStore = Depends(get_store),
) -> Comment:
    return store.add(payload.username, payload.body)


@router.get("/comments", response_model=list[Comment])
def list_comments(store: CommentStore = Depends(get_store)) -> list[Comment]:
    return store.all()
