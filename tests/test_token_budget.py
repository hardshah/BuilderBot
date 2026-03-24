from datetime import datetime, timezone

import pytest

from runner.agent.claude_agent import ClaudeAgent
from runner.config import Settings
from runner.errors import TokenBudgetExceeded
from runner.sandbox.modal_sandbox import ModalSandbox
from runner.types import BlueprintRequest, RunContext, RunLog


class _FakeUsage:
    input_tokens = 2
    output_tokens = 1


class _FakeTextBlock:
    type = "text"
    text = "done"


class _FakeResponse:
    stop_reason = "end_turn"
    usage = _FakeUsage()
    content = [_FakeTextBlock()]


class _FakeMessagesAPI:
    @staticmethod
    def create(**kwargs):
        return _FakeResponse()


class _FakeClient:
    messages = _FakeMessagesAPI()


def test_token_budget_enforced(tmp_path):
    sb = ModalSandbox(repo_root=str(tmp_path))
    settings = Settings(max_input_tokens=1, anthropic_api_key="test-key")
    agent = ClaudeAgent(sb, settings, "system")
    agent._client = _FakeClient()
    run_log = RunLog(
        run_id="1",
        blueprint_name="nuget-upgrade",
        repo_url="u",
        repo_owner="o",
        repo_name="r",
        start_time_utc=datetime.now(timezone.utc),
    )
    ctx = RunContext(request=BlueprintRequest(repo_url="u", blueprint_name="nuget-upgrade"))
    ctx.run_log = run_log
    with pytest.raises(TokenBudgetExceeded):
        agent.run_step("x" * 20, ctx)
