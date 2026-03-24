from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from uuid import uuid4

from runner.types import RunLog, RunState


def start_run(blueprint_name: str, repo_url: str, owner: str, repo: str, token_budget_max: int) -> RunLog:
    return RunLog(
        run_id=uuid4().hex,
        blueprint_name=blueprint_name,
        repo_url=repo_url,
        repo_owner=owner,
        repo_name=repo,
        start_time_utc=datetime.now(timezone.utc),
        token_budget_max=token_budget_max,
    )


def finalize_run(run_log: RunLog, final_state: RunState, failure_reason: str | None = None) -> None:
    run_log.final_state = final_state
    run_log.failure_reason = failure_reason
    run_log.end_time_utc = datetime.now(timezone.utc)


def to_json(run_log: RunLog) -> str:
    return json.dumps(asdict(run_log), default=str, indent=2)
