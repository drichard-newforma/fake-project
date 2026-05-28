# Runner

The `runner/` service executes test suites for individual services and reports
results back to the orchestrator via `tools/reporter.py`.

## Usage

```bash
# Run tests for the runner service itself
PIPELINE_RUN_ID=<uuid> bash runner/run_tests.sh
```

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `PIPELINE_RUN_ID` | *(none)* | UUID of the current pipeline run |
| `ORCHESTRATOR_BASE_URL` | `http://localhost:8000` | Orchestrator base URL |
| `SERVICE_NAME` | `runner` | Service name reported to orchestrator |
| `REPORTER_PATH` | `/tools/reporter.py` | Path to reporter.py |
