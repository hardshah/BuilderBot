from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from runner.errors import TokenBudgetExceeded
from runner.orchestrator import Orchestrator
from runner.types import BlueprintRequest, RunState, ValidationResult


@dataclass
class _Settings:
    github_token: str = "token"
    max_input_tokens: int = 100_000
    anthropic_model: str = "claude-sonnet-4-6"
    anthropic_api_key: str = "x"


class FakeSandbox:
    def __init__(self):
        self._repo_root = ""
        self._allowed_write_paths = set()
        self._in_retry = False
        self.written_paths: set[str] = set()
        self.torn_down = False
        self._validate_calls = 0

    def setup(self, repo_url):
        self._repo_root = "/fake/repo"
        self._allowed_write_paths = {"src/App.csproj"}
        self._in_retry = False

    def run_command(self, cmd, timeout_sec=300):
        return ("Build succeeded.", "", 0)

    def read_file(self, path):
        return "<Project />"

    def write_file(self, path, content):
        self.written_paths.add(path)

    def list_files(self, directory):
        return ["src/App.csproj", "App.sln"]

    def teardown(self):
        self.torn_down = True


class FakeAgent:
    def __init__(self, sandbox, settings, system_prompt):
        self.sandbox = sandbox
        self.settings = settings
        self.system_prompt = system_prompt

    def run_step(self, instruction, run_context):
        return type(
            "FakeStepResult",
            (),
            {
                "completed": True,
                "input_tokens_used": 100,
                "output_tokens_used": 50,
                "files_written": ("src/App.csproj",),
                "commands_run": ("dotnet list package",),
                "summary": "Upgraded Newtonsoft.Json 12.0.0 -> 13.0.3",
            },
        )()

    def append_validation_feedback(self, feedback):
        return None


class FakeGitHubService:
    def __init__(self, token: str):
        self.token = token

    @staticmethod
    def parse_repo_url(url):
        return ("acme", "myrepo")

    @staticmethod
    def get_default_branch(owner, repo):
        return "main"

    def create_pull_request(self, owner, repo, branch, title, body):
        return "https://github.com/acme/myrepo/pull/1"


def _fake_commit_and_push(sandbox, branch, run_log):
    return "abc1234"


class _Blueprint:
    name = "nuget-upgrade"
    system_prompt = "system"

    @staticmethod
    def pre_check(sandbox, run_log, solution=None):
        out, err, code = sandbox.run_command("dotnet build")
        return ValidationResult(
            name="precheck_build",
            passed=code == 0,
            stdout=out,
            stderr=err,
            exit_code=code,
        )

    def validation_steps(self):
        return []

    @staticmethod
    def pr_template(run_log):
        return ("title", "body")


def test_happy_path_reaches_done(monkeypatch):
    fake_sandbox = FakeSandbox()

    monkeypatch.setattr("runner.orchestrator.load_settings", lambda: _Settings())
    monkeypatch.setattr("runner.orchestrator.ModalSandbox", lambda **kwargs: fake_sandbox)
    monkeypatch.setattr("runner.orchestrator.ClaudeAgent", FakeAgent)
    monkeypatch.setattr("runner.orchestrator.GitHubService", FakeGitHubService)
    monkeypatch.setattr("runner.orchestrator.commit_and_push", _fake_commit_and_push)

    bp = _Blueprint()
    bp.validation_steps = [
        lambda sandbox, run_log: ValidationResult("build", True, "ok", "", 0),
        lambda sandbox, run_log: ValidationResult("test", True, "ok", "", 0),
    ]
    monkeypatch.setattr("runner.orchestrator.get_blueprint", lambda name: bp)

    orchestrator = Orchestrator()
    request = BlueprintRequest(
        repo_url="https://github.com/acme/myrepo",
        blueprint_name="nuget-upgrade",
    )
    run_log = orchestrator.run(request)

    assert run_log.final_state == RunState.DONE
    assert run_log.pr_url == "https://github.com/acme/myrepo/pull/1"
    assert fake_sandbox.torn_down is True
    assert RunState.INIT in run_log.state_history
    assert RunState.DONE in run_log.state_history
    assert run_log.retry_count == 0


def test_validation_failure_triggers_retry_then_done(monkeypatch):
    class RetryThenPassSandbox(FakeSandbox):
        def run_command(self, cmd, timeout_sec=300):
            if cmd == "dotnet build":
                self._validate_calls += 1
                if self._validate_calls == 2:
                    return ("", "Build error: missing ref", 1)
                return ("Build succeeded.", "", 0)
            if cmd == "dotnet test":
                return ("Tests passed.", "", 0)
            return super().run_command(cmd, timeout_sec=timeout_sec)

    fake_sandbox = RetryThenPassSandbox()
    monkeypatch.setattr("runner.orchestrator.load_settings", lambda: _Settings())
    monkeypatch.setattr("runner.orchestrator.ModalSandbox", lambda **kwargs: fake_sandbox)
    monkeypatch.setattr("runner.orchestrator.ClaudeAgent", FakeAgent)
    monkeypatch.setattr("runner.orchestrator.GitHubService", FakeGitHubService)
    monkeypatch.setattr("runner.orchestrator.commit_and_push", _fake_commit_and_push)

    bp = _Blueprint()
    bp.validation_steps = [
        lambda sandbox, run_log: ValidationResult(
            "build",
            *(
                lambda out, err, code: (code == 0, out, err, code)
            )(*sandbox.run_command("dotnet build"))
        ),
        lambda sandbox, run_log: ValidationResult(
            "test",
            *(
                lambda out, err, code: (code == 0, out, err, code)
            )(*sandbox.run_command("dotnet test"))
        ),
    ]
    monkeypatch.setattr("runner.orchestrator.get_blueprint", lambda name: bp)

    run_log = Orchestrator().run(
        BlueprintRequest(
            repo_url="https://github.com/acme/myrepo",
            blueprint_name="nuget-upgrade",
        )
    )

    assert run_log.final_state == RunState.DONE
    assert run_log.retry_count == 1
    assert RunState.RETRY_AGENT in run_log.state_history


def test_max_retries_exhausted_reaches_failed(monkeypatch):
    class AlwaysFailSandbox(FakeSandbox):
        def run_command(self, cmd, timeout_sec=300):
            if cmd == "dotnet build":
                self._validate_calls += 1
                if self._validate_calls == 1:
                    return ("Build succeeded.", "", 0)  # pre-check
                return ("", "Build error", 1)
            if cmd == "dotnet test":
                return ("", "Build error", 1)
            return super().run_command(cmd, timeout_sec=timeout_sec)

    fake_sandbox = AlwaysFailSandbox()
    monkeypatch.setattr("runner.orchestrator.load_settings", lambda: _Settings())
    monkeypatch.setattr("runner.orchestrator.ModalSandbox", lambda **kwargs: fake_sandbox)
    monkeypatch.setattr("runner.orchestrator.ClaudeAgent", FakeAgent)
    monkeypatch.setattr("runner.orchestrator.GitHubService", FakeGitHubService)
    monkeypatch.setattr("runner.orchestrator.commit_and_push", _fake_commit_and_push)

    bp = _Blueprint()
    bp.validation_steps = [
        lambda sandbox, run_log: ValidationResult(
            "build",
            *(
                lambda out, err, code: (code == 0, out, err, code)
            )(*sandbox.run_command("dotnet build"))
        ),
        lambda sandbox, run_log: ValidationResult(
            "test",
            *(
                lambda out, err, code: (code == 0, out, err, code)
            )(*sandbox.run_command("dotnet test"))
        ),
    ]
    monkeypatch.setattr("runner.orchestrator.get_blueprint", lambda name: bp)

    run_log = Orchestrator().run(
        BlueprintRequest(
            repo_url="https://github.com/acme/myrepo",
            blueprint_name="nuget-upgrade",
        )
    )

    assert run_log.final_state == RunState.FAILED
    assert run_log.retry_count == 2
    assert "retry" in (run_log.failure_reason or "").lower()


def test_sandbox_always_torn_down_on_failure(monkeypatch):
    class RaisingAgent(FakeAgent):
        def run_step(self, instruction, run_context):
            raise TokenBudgetExceeded("budget exceeded")

    fake_sandbox = FakeSandbox()
    monkeypatch.setattr("runner.orchestrator.load_settings", lambda: _Settings())
    monkeypatch.setattr("runner.orchestrator.ModalSandbox", lambda **kwargs: fake_sandbox)
    monkeypatch.setattr("runner.orchestrator.ClaudeAgent", RaisingAgent)
    monkeypatch.setattr("runner.orchestrator.GitHubService", FakeGitHubService)
    monkeypatch.setattr("runner.orchestrator.commit_and_push", _fake_commit_and_push)

    bp = _Blueprint()
    bp.validation_steps = [
        lambda sandbox, run_log: ValidationResult("build", True, "ok", "", 0),
        lambda sandbox, run_log: ValidationResult("test", True, "ok", "", 0),
    ]
    monkeypatch.setattr("runner.orchestrator.get_blueprint", lambda name: bp)

    run_log = Orchestrator().run(
        BlueprintRequest(
            repo_url="https://github.com/acme/myrepo",
            blueprint_name="nuget-upgrade",
        )
    )

    assert run_log.final_state == RunState.FAILED
    assert fake_sandbox.torn_down is True
