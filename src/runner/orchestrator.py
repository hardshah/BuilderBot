from __future__ import annotations

from dataclasses import dataclass

from runner.agent.claude_agent import ClaudeAgent
from runner.agent.context_builder import build_initial_context
from runner.blueprints.registry import get_blueprint
from runner.config import load_settings, redact_secrets
from runner.github.client import GitHubService, commit_and_push
from runner.github.pr_builder import build_pr_from_run_log
from runner.logging.run_log import finalize_run, start_run
from runner.sandbox.modal_sandbox import ModalSandbox
from runner.types import BlueprintRequest, RunContext, RunState, ValidationEvent


@dataclass
class _RuntimeContext:
    run_log: object


class Orchestrator:
    def run(self, request: BlueprintRequest):
        settings = load_settings()
        owner, repo = GitHubService.parse_repo_url(request.repo_url)
        run_log = start_run(request.blueprint_name, request.repo_url, owner, repo, settings.max_input_tokens)
        run_log.state_history.append(RunState.INIT)

        sandbox = ModalSandbox(github_token=settings.github_token)
        blueprint = get_blueprint(request.blueprint_name)
        github = GitHubService(settings.github_token)

        try:
            sandbox.setup(request.repo_url)
            run_log.state_history.append(RunState.PRE_CHECK)
            pre = blueprint.pre_check(sandbox, run_log, solution=request.solution)
            run_log.validation_results.append(ValidationEvent(pre.name, pre.passed, redact_secrets(pre.stdout), redact_secrets(pre.stderr), pre.exit_code, run_log.start_time_utc))
            if not pre.passed:
                finalize_run(run_log, RunState.FAILED, "Pre-check failed")
                return run_log

            agent = ClaudeAgent(sandbox, settings, blueprint.system_prompt)
            runtime = _RuntimeContext(run_log=run_log)
            try:
                context = build_initial_context(sandbox)
            except Exception:  # noqa: BLE001
                context = ""
            branch = f"minion/nuget-upgrade/{run_log.run_id[:8]}"

            retries = 0
            while True:
                run_log.state_history.append(RunState.AGENT_STEP)
                if retries == 0:
                    sandbox._in_retry = False
                agent.run_step(f"Execute blueprint with context:\n{context}", runtime)

                run_log.state_history.append(RunState.VALIDATE)
                results = [v(sandbox, run_log) for v in blueprint.validation_steps]
                for vr in results:
                    run_log.validation_results.append(ValidationEvent(vr.name, vr.passed, redact_secrets(vr.stdout), redact_secrets(vr.stderr), vr.exit_code, run_log.start_time_utc))
                if all(v.passed for v in results):
                    commit_and_push(sandbox, branch, run_log)
                    run_log.state_history.append(RunState.OPEN_PR)
                    title, body = build_pr_from_run_log(run_log)
                    run_log.pr_url = github.create_pull_request(owner, repo, branch, title, body)
                    run_log.state_history.append(RunState.DONE)
                    finalize_run(run_log, RunState.DONE)
                    return run_log

                if retries >= 2:
                    run_log.state_history.append(RunState.FAILED)
                    finalize_run(run_log, RunState.FAILED, "Validation failed after retry limit")
                    return run_log

                run_log.state_history.append(RunState.RETRY_AGENT)
                sandbox._in_retry = True
                failures = [f"{r.name} failed\nSTDOUT:\n{r.stdout}\nSTDERR:\n{r.stderr}" for r in results if not r.passed]
                agent.append_validation_feedback("\n\n".join(failures))
                retries += 1
                run_log.retry_count = retries

        except Exception as exc:  # noqa: BLE001
            run_log.state_history.append(RunState.FAILED)
            finalize_run(run_log, RunState.FAILED, str(exc))
            return run_log
        finally:
            sandbox.teardown()
