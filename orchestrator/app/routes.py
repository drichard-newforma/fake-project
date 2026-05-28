"""FastAPI router for the test pipeline endpoints."""

from __future__ import annotations

import uuid
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query

from .models import (
    PipelineRunOut,
    PipelineRunSummary,
    ServiceResultUpdate,
    TriggerRunRequest,
)
from . import pipeline_service

router = APIRouter(prefix="/pipeline", tags=["pipeline"])


@router.post(
    "/runs",
    response_model=PipelineRunOut,
    status_code=202,
    summary="Trigger a new pipeline run",
)
async def trigger_run(body: TriggerRunRequest) -> PipelineRunOut:
    """
    Create a new test pipeline run.

    The run is created with `pending` status and execution begins
    asynchronously. Poll `GET /pipeline/runs/{run_id}` for status updates.
    """
    return await pipeline_service.trigger_run(body)


@router.get(
    "/runs",
    response_model=List[PipelineRunSummary],
    summary="List pipeline runs",
)
async def list_runs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> List[PipelineRunSummary]:
    """Return a paginated list of pipeline run summaries, newest first."""
    return await pipeline_service.list_runs(limit=limit, offset=offset)


@router.get(
    "/runs/{run_id}",
    response_model=PipelineRunOut,
    summary="Get a pipeline run with service results",
)
async def get_run(run_id: uuid.UUID) -> PipelineRunOut:
    """Return a single pipeline run including all per-service results."""
    run = await pipeline_service.get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
    return run


@router.post(
    "/runs/{run_id}/service-results",
    response_model=PipelineRunOut,
    summary="Update a service result (reporter callback)",
)
async def update_service_result(
    run_id: uuid.UUID,
    body: ServiceResultUpdate,
) -> PipelineRunOut:
    """
    Called by `python /tools/reporter.py` to report per-service test status.

    Accepts incremental updates (e.g. status=running, then status=passed).
    Overall run status is recomputed after each update.
    """
    run = await pipeline_service.apply_service_result_update(run_id, body)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
    return run
