#!/usr/bin/env python3
"""
reporter.py — Test pipeline status reporter.

Called by runner scripts to POST service-level test results back to the
orchestrator API.

Usage:
    python /tools/reporter.py \\
        --run-id  <uuid>          \\
        --service <service-name>  \\
        --status  <passed|failed|errored|running> \\
        [--log    <output-log-text>] \\
        [--duration-ms <int>]

Environment variables:
    ORCHESTRATOR_BASE_URL   Base URL of the orchestrator (default: http://localhost:8000)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone


def _now_iso() -> str:
    return datetime.now(tz=timezone.utc).isoformat()


def _post(url: str, payload: dict) -> dict:
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        body = exc.read().decode(errors="replace")
        print(f"[reporter] HTTP {exc.code} from orchestrator: {body}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as exc:
        print(f"[reporter] Could not reach orchestrator: {exc.reason}", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Report test pipeline service result to orchestrator"
    )
    parser.add_argument("--run-id", required=True, help="Pipeline run UUID")
    parser.add_argument("--service", required=True, help="Service name")
    parser.add_argument(
        "--status",
        required=True,
        choices=["pending", "running", "passed", "failed", "errored"],
        help="Result status",
    )
    parser.add_argument("--log", default=None, help="Test output log text")
    parser.add_argument(
        "--duration-ms", type=int, default=None, help="Execution duration in ms"
    )
    args = parser.parse_args()

    base_url = os.environ.get("ORCHESTRATOR_BASE_URL", "http://localhost:8000").rstrip("/")
    url = f"{base_url}/pipeline/runs/{args.run_id}/service-results"

    payload: dict = {
        "service": args.service,
        "status": args.status,
    }
    if args.log is not None:
        payload["output_log"] = args.log
    if args.duration_ms is not None:
        payload["duration_ms"] = args.duration_ms

    # Attach timestamps based on status
    if args.status == "running":
        payload["started_at"] = _now_iso()
    elif args.status in ("passed", "failed", "errored"):
        payload["completed_at"] = _now_iso()

    print(f"[reporter] POST {url} status={args.status} service={args.service}")
    result = _post(url, payload)
    print(f"[reporter] Run overall_status={result.get('overall_status', '?')}")


if __name__ == "__main__":
    main()
