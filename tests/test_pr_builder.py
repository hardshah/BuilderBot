from datetime import datetime, timezone

from runner.github.pr_builder import build_pr_from_run_log
from runner.types import RunLog


def test_pr_builder_sections():
    log = RunLog(
        run_id="1",
        blueprint_name="nuget-upgrade",
        repo_url="u",
        repo_owner="o",
        repo_name="r",
        start_time_utc=datetime.now(timezone.utc),
    )
    title, body = build_pr_from_run_log(log)
    assert "nuget-upgrade" in title
    assert "## Validation" in body
