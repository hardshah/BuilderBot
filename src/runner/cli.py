from __future__ import annotations

import argparse

from runner.orchestrator import Orchestrator
from runner.types import BlueprintRequest


def parse_args(argv: list[str] | None = None) -> BlueprintRequest:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-url", required=True)
    parser.add_argument("--blueprint", required=True)
    parser.add_argument("--package", action="append", dest="package_names")
    parser.add_argument("--solution", default=None)
    args = parser.parse_args(argv)
    return BlueprintRequest(
        repo_url=args.repo_url,
        blueprint_name=args.blueprint,
        package_names=args.package_names,
        solution=args.solution,
    )


def main() -> int:
    req = parse_args()
    orchestrator = Orchestrator()
    run_log = orchestrator.run(req)
    return 0 if run_log.final_state and run_log.final_state.value == "DONE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
