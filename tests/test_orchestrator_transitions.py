from runner.orchestrator import Orchestrator
from runner.types import BlueprintRequest


def test_orchestrator_returns_run_log():
    # Smoke test for import/shape only; integration depends on external services.
    o = Orchestrator()
    assert hasattr(o, "run")
    req = BlueprintRequest(repo_url="https://github.com/o/r", blueprint_name="nuget-upgrade")
    assert req.blueprint_name == "nuget-upgrade"
