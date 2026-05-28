"""Pydantic models for the test pipeline API."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums (plain strings to keep asyncpg mapping simple)
# ---------------------------------------------------------------------------

RunStatus = str   # 'pending' | 'running' | 'passed' | 'failed' | 'errored'
ServiceStatus = str  # same set


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class TriggerRunRequest(BaseModel):
    trigger_source: str = Field(
        default="api",
        description="Who/what triggered this run (e.g. 'api', 'ci', 'cron')",
    )
    services: Optional[List[str]] = Field(
        default=None,
        description=(
            "Subset of services to test. "
            "Defaults to all configured services when omitted."
        ),
    )


class ServiceResultUpdate(BaseModel):
    service: str
    status: ServiceStatus
    output_log: Optional[str] = None
    duration_ms: Optional[int] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------

class ServiceResultOut(BaseModel):
    id: uuid.UUID
    run_id: uuid.UUID
    service: str
    status: ServiceStatus
    output_log: Optional[str]
    duration_ms: Optional[int]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


class PipelineRunOut(BaseModel):
    id: uuid.UUID
    trigger_source: str
    triggered_at: datetime
    overall_status: RunStatus
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    service_results: List[ServiceResultOut] = Field(default_factory=list)


class PipelineRunSummary(BaseModel):
    """Lightweight run record for list responses."""
    id: uuid.UUID
    trigger_source: str
    triggered_at: datetime
    overall_status: RunStatus
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
