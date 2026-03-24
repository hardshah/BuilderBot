from runner.blueprints.base import Blueprint
from runner.validation.dotnet_validators import validate_build, validate_test
from runner.validation.precheck import run_precheck


SYSTEM_PROMPT = """You are an autonomous .NET maintenance agent executing the nuget-upgrade blueprint."""


def _pr_template(run_log):
    title = "chore: nuget-upgrade dependencies"
    body = "## Summary\nAutomated NuGet upgrade run.\n\n## Validation\n- build/test results"
    return title, body


def build_nuget_upgrade_blueprint() -> Blueprint:
    return Blueprint(
        name="nuget-upgrade",
        system_prompt=SYSTEM_PROMPT,
        pre_check=run_precheck,
        validation_steps=[validate_build, validate_test],
        pr_template=_pr_template,
    )
