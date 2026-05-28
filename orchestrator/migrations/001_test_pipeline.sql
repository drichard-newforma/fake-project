-- Migration 001: Test Pipeline
-- Creates tables for pipeline runs and per-service results.

CREATE TABLE IF NOT EXISTS pipeline_runs (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trigger_source  VARCHAR(64)  NOT NULL DEFAULT 'api',
    triggered_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    overall_status  VARCHAR(16)  NOT NULL DEFAULT 'pending'
                    CHECK (overall_status IN ('pending','running','passed','failed','errored')),
    completed_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS pipeline_service_results (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id      UUID         NOT NULL REFERENCES pipeline_runs(id) ON DELETE CASCADE,
    service     VARCHAR(64)  NOT NULL,
    status      VARCHAR(16)  NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending','running','passed','failed','errored')),
    output_log  TEXT,
    duration_ms INTEGER,
    started_at  TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_pipeline_service_results_run_id
    ON pipeline_service_results(run_id);

-- Trigger to keep updated_at current on pipeline_runs
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'trg_pipeline_runs_updated_at'
    ) THEN
        CREATE TRIGGER trg_pipeline_runs_updated_at
        BEFORE UPDATE ON pipeline_runs
        FOR EACH ROW EXECUTE FUNCTION set_updated_at();
    END IF;
END;
$$;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'trg_pipeline_service_results_updated_at'
    ) THEN
        CREATE TRIGGER trg_pipeline_service_results_updated_at
        BEFORE UPDATE ON pipeline_service_results
        FOR EACH ROW EXECUTE FUNCTION set_updated_at();
    END IF;
END;
$$;
