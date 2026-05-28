"""
Business logic for the test pipeline.

Responsibilities:
- Create pipeline run records in Postgres
- Dispatch async execution tasks
- Update run / service-result status
- Derive overall run status from per-service outcomes
"""

from __future__ import annotations

import asyncio
import logging
import subprocess
import time
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from .config import settings
from .database import execute_with_retry, fetch_with_retry, fetchrow_with_retry
from .models import (
    PipelineRunOut,
    PipelineRunSummary,
    ServiceResultOut,
    ServiceResultUpdate,
    TriggerRunRequest,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_TERMINAL_STATUSES = {"passed", "failed", "errored"}


def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


def _row_to_service_result(row) -> ServiceResultOut:
    return ServiceResultOut(
        id=row["id"],
        run_id=row["run_id"],
        service=row["service"],
        status=row["status"],
        output_log=row["output_log"],
        duration_ms=row["duration_ms"],
        started_at=row["started_at"],
        completed_at=row["completed_at"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _row_to_run_summary(row) -> PipelineRunSummary:
    return PipelineRunSummary(
        id=row["id"],
        trigger_source=row["trigger_source"],
        triggered_at=row["triggered_at"],
        overall_status=row["overall_status"],
        completed_at=row["completed_at"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


# ---------------------------------------------------------------------------
# CRUD helpers
# ---------------------------------------------------------------------------

async def _create_run(run_id: uuid.UUID, trigger_source: str) -> None:
    await execute_with_retry(
        """
        INSERT INTO pipeline_runs (id, trigger_source, triggered_at, overall_status)
        VALUES ($1, $2, $3, 'pending')
        """,
        run_id,
        trigger_source,
        _now(),
    )


async def _create_service_result(run_id: uuid.UUID, service: str) -> uuid.UUID:
    sr_id = uuid.uuid4()
    await execute_with_retry(
        """
        INSERT INTO pipeline_service_results
            (id, run_id, service, status)
        VALUES ($1, $2, $3, 'pending')
        """,
        sr_id,
        run_id,
        service,
    )
    return sr_id


async def _update_run_status(run_id: uuid.UUID, status: str) -> None:
    completed_at = _now() if status in _TERMINAL_STATUSES else None
    await execute_with_retry(
        """
        UPDATE pipeline_runs
        SET overall_status = $2,
            completed_at   = $3
        WHERE id = $1
        """,
        run_id,
        status,
        completed_at,
    )


async def _update_service_result(
    run_id: uuid.UUID,
    service: str,
    update: ServiceResultUpdate,
) -> None:
    completed_at = update.completed_at or (
        _now() if update.status in _TERMINAL_STATUSES else None
    )
    started_at = update.started_at or (
        _now() if update.status == "running" else None
    )
    await execute_with_retry(
        """
        UPDATE pipeline_service_results
        SET status       = $3,
            output_log   = COALESCE($4, output_log),
            duration_ms  = COALESCE($5, duration_ms),
            started_at   = COALESCE($6, started_at),
            completed_at = COALESCE($7, completed_at)
        WHERE run_id = $1 AND service = $2
        """,
        run_id,
        service,
        update.status,
        update.output_log,
        update.duration_ms,
        started_at,
        completed_at,
    )


async def _derive_overall_status(run_id: uuid.UUID) -> str:
    """Compute overall run status from per-service results."""
    rows = await fetch_with_retry(
        "SELECT status FROM pipeline_service_results WHERE run_id = $1",
        run_id,
    )
    statuses = {r["status"] for r in rows}
    if not statuses:
        return "errored"
    if "errored" in statuses:
        return "errored"
    if "failed" in statuses:
        return "failed"
    if statuses == {"passed"}:
        return "passed"
    if "running" in statuses or "pending" in statuses:
        return "running"
    return "errored"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def trigger_run(request: TriggerRunRequest) -> PipelineRunOut:
    """Create a new pipeline run and kick off async execution."""
    services = request.services or settings.service_list
    run_id = uuid.uuid4()

    await _create_run(run_id, request.trigger_source)
    for svc in services:
        await _create_service_result(run_id, svc)

    # Fire-and-forget execution
    asyncio.create_task(_execute_run(run_id, services))

    return await get_run(run_id)


async def get_run(run_id: uuid.UUID) -> Optional[PipelineRunOut]:
    """Fetch a single run with all service results."""
    row = await fetchrow_with_retry(
        "SELECT * FROM pipeline_runs WHERE id = $1",
        run_id,
    )
    if row is None:
        return None

    sr_rows = await fetch_with_retry(
        "SELECT * FROM pipeline_service_results WHERE run_id = $1 ORDER BY service",
        run_id,
    )
    return PipelineRunOut(
        id=row["id"],
        trigger_source=row["trigger_source"],
        triggered_at=row["triggered_at"],
        overall_status=row["overall_status"],
        completed_at=row["completed_at"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        service_results=[_row_to_service_result(r) for r in sr_rows],
    )


async def list_runs(limit: int = 50, offset: int = 0) -> List[PipelineRunSummary]:
    """Return a paginated list of pipeline run summaries."""
    rows = await fetch_with_retry(
        """
        SELECT * FROM pipeline_runs
        ORDER BY triggered_at DESC
        LIMIT $1 OFFSET $2
        """,
        limit,
        offset,
    )
    return [_row_to_run_summary(r) for r in rows]


async def apply_service_result_update(
    run_id: uuid.UUID,
    update: ServiceResultUpdate,
) -> Optional[PipelineRunOut]:
    """
    Apply a status update for a single service result (called by reporter.py).
    Recomputes and persists overall run status after each update.
    """
    # Verify run exists
    row = await fetchrow_with_retry(
        "SELECT id FROM pipeline_runs WHERE id = $1", run_id
    )
    if row is None:
        return None

    await _update_service_result(run_id, update.service, update)

    # Recompute overall status
    overall = await _derive_overall_status(run_id)
    await _update_run_status(run_id, overall)

    return await get_run(run_id)


# ---------------------------------------------------------------------------
# Execution engine
# ---------------------------------------------------------------------------

# Map service name → shell command to run its tests.
# These are intentionally simple defaults; operators can override via env.
_SERVICE_TEST_COMMANDS: dict[str, list[str]] = {
    "orchestrator": ["python", "-m", "pytest", "orchestrator/", "-q", "--tb=short"],
    "dashboard": ["npm", "--prefix", "dashboard", "test", "--", "--watchAll=false"],
    "runner": ["bash", "runner/run_tests.sh"],
    "spec-runner": ["python", "-m", "pytest", "spec-runner/", "-q", "--tb=short"],
}

_DEFAULT_COMMAND_TEMPLATE = ["python", "-m", "pytest", "{service}/", "-q", "--tb=short"]


def _get_test_command(service: str) -> list[str]:
    if service in _SERVICE_TEST_COMMANDS:
        return _SERVICE_TEST_COMMANDS[service]
    return [p.replace("{service}", service) for p in _DEFAULT_COMMAND_TEMPLATE]


async def _run_service_tests(run_id: uuid.UUID, service: str) -> None:
    """Execute tests for a single service and persist results."""
    logger.info("run=%s service=%s status=running", run_id, service)

    # Mark as running
    await _update_service_result(
        run_id,
        service,
        ServiceResultUpdate(service=service, status="running", started_at=_now()),
    )

    cmd = _get_test_command(service)
    start_ms = time.monotonic()
    output_log: str = ""
    status: str = "errored"

    try:
        proc = await asyncio.wait_for(
            asyncio.create_subprocess_exec(
                *cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            ),
            timeout=settings.service_timeout_seconds,
        )
        stdout, _ = await asyncio.wait_for(
            proc.communicate(),
            timeout=settings.service_timeout_seconds,
        )
        output_log = stdout.decode(errors="replace") if stdout else ""
        duration_ms = int((time.monotonic() - start_ms) * 1000)

        if proc.returncode == 0:
            status = "passed"
        else:
            status = "failed"

        logger.info(
            "run=%s service=%s status=%s returncode=%s duration_ms=%d",
            run_id,
            service,
            status,
            proc.returncode,
            duration_ms,
        )

    except asyncio.TimeoutError:
        duration_ms = int((time.monotonic() - start_ms) * 1000)
        output_log = f"[pipeline] Execution timed out after {settings.service_timeout_seconds}s"
        status = "errored"
        logger.error("run=%s service=%s status=errored reason=timeout", run_id, service)

    except Exception as exc:  # noqa: BLE001
        duration_ms = int((time.monotonic() - start_ms) * 1000)
        output_log = f"[pipeline] Runner error: {exc}"
        status = "errored"
        logger.exception("run=%s service=%s status=errored reason=exception", run_id, service)

    await _update_service_result(
        run_id,
        service,
        ServiceResultUpdate(
            service=service,
            status=status,
            output_log=output_log,
            duration_ms=duration_ms,
            completed_at=_now(),
        ),
    )


async def _execute_run(run_id: uuid.UUID, services: List[str]) -> None:
    """
    Execute all service test suites concurrently, then finalize overall status.
    This runs as a background asyncio task.
    """
    logger.info("run=%s starting execution for services=%s", run_id, services)
    await _update_run_status(run_id, "running")

    try:
        await asyncio.gather(
            *[_run_service_tests(run_id, svc) for svc in services],
            return_exceptions=False,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("run=%s unhandled error during execution: %s", run_id, exc)
        await _update_run_status(run_id, "errored")
        return

    overall = await _derive_overall_status(run_id)
    await _update_run_status(run_id, overall)
    logger.info("run=%s completed overall_status=%s", run_id, overall)
