#!/usr/bin/env bash
# run_tests.sh — Execute runner service tests and report results via reporter.py
#
# Environment variables:
#   PIPELINE_RUN_ID          UUID of the current pipeline run (required)
#   ORCHESTRATOR_BASE_URL    Base URL of the orchestrator (default: http://localhost:8000)
#   SERVICE_NAME             Service name to report as (default: runner)

set -euo pipefail

SERVICE="${SERVICE_NAME:-runner}"
RUN_ID="${PIPELINE_RUN_ID:-}"
REPORTER="${REPORTER_PATH:-/tools/reporter.py}"

if [[ -z "$RUN_ID" ]]; then
    echo "[runner] WARNING: PIPELINE_RUN_ID not set; skipping reporter callbacks" >&2
fi

report() {
    local status="$1"
    local log="$2"
    local duration_ms="${3:-}"
    if [[ -n "$RUN_ID" ]]; then
        local args=(--run-id "$RUN_ID" --service "$SERVICE" --status "$status")
        [[ -n "$log" ]]         && args+=(--log "$log")
        [[ -n "$duration_ms" ]] && args+=(--duration-ms "$duration_ms")
        python "$REPORTER" "${args[@]}" || true
    fi
}

# Signal start
report "running" ""

START_MS=$(date +%s%3N)

# Run tests — adjust this command to match the actual runner test suite
LOG_FILE=$(mktemp)
EXIT_CODE=0
python -m pytest runner/ -q --tb=short 2>&1 | tee "$LOG_FILE" || EXIT_CODE=$?

END_MS=$(date +%s%3N)
DURATION_MS=$(( END_MS - START_MS ))
LOG_CONTENT=$(cat "$LOG_FILE")
rm -f "$LOG_FILE"

if [[ $EXIT_CODE -eq 0 ]]; then
    report "passed" "$LOG_CONTENT" "$DURATION_MS"
    echo "[runner] Tests passed"
else
    report "failed" "$LOG_CONTENT" "$DURATION_MS"
    echo "[runner] Tests failed (exit $EXIT_CODE)"
    exit $EXIT_CODE
fi
