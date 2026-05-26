from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.store import CommentStore


def make_store() -> CommentStore:
    return CommentStore()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TestAdd:
    def test_returns_comment_with_assigned_id(self) -> None:
        store = make_store()
        c = store.add("alice", "hello")
        assert c.id == 1
        assert c.username == "alice"
        assert c.body == "hello"

    def test_ids_increment(self) -> None:
        store = make_store()
        c1 = store.add("alice", "first")
        c2 = store.add("bob", "second")
        assert c2.id == c1.id + 1

    def test_custom_created_at(self) -> None:
        store = make_store()
        ts = datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        c = store.add("alice", "hello", created_at=ts)
        assert c.created_at == ts

    def test_default_created_at_is_utc(self) -> None:
        store = make_store()
        before = utcnow()
        c = store.add("alice", "hello")
        after = utcnow()
        assert before <= c.created_at <= after
        assert c.created_at.tzinfo is not None


class TestAll:
    def test_empty_initially(self) -> None:
        store = make_store()
        assert store.all() == []

    def test_returns_all_added_comments(self) -> None:
        store = make_store()
        store.add("alice", "first")
        store.add("bob", "second")
        assert len(store.all()) == 2

    def test_returns_copy(self) -> None:
        store = make_store()
        store.add("alice", "hello")
        result = store.all()
        result.clear()
        assert len(store.all()) == 1


class TestRecent:
    def _now(self) -> datetime:
        return datetime(2024, 6, 1, 12, 0, 0, tzinfo=timezone.utc)

    def test_returns_comments_within_window(self) -> None:
        store = make_store()
        now = self._now()
        store.add("alice", "recent", created_at=now - timedelta(hours=1))
        result = store.recent(within_hours=24, now=now)
        assert len(result) == 1

    def test_excludes_comments_outside_window(self) -> None:
        store = make_store()
        now = self._now()
        store.add("alice", "old", created_at=now - timedelta(hours=25))
        result = store.recent(within_hours=24, now=now)
        assert result == []

    def test_boundary_exactly_at_cutoff_excluded(self) -> None:
        store = make_store()
        now = self._now()
        # exactly at the cutoff boundary is NOT within (strict >)
        store.add("alice", "boundary", created_at=now - timedelta(hours=24))
        result = store.recent(within_hours=24, now=now)
        assert result == []

    def test_just_inside_boundary_included(self) -> None:
        store = make_store()
        now = self._now()
        store.add("alice", "edge", created_at=now - timedelta(hours=24) + timedelta(seconds=1))
        result = store.recent(within_hours=24, now=now)
        assert len(result) == 1

    def test_mixed_returns_only_recent(self) -> None:
        store = make_store()
        now = self._now()
        store.add("alice", "recent", created_at=now - timedelta(hours=12))
        store.add("bob", "old", created_at=now - timedelta(hours=48))
        result = store.recent(within_hours=24, now=now)
        assert len(result) == 1
        assert result[0].username == "alice"
