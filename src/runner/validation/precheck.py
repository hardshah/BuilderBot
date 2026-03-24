from __future__ import annotations

from pathlib import Path

from runner.errors import PreCheckError
from runner.types import ValidationResult


def run_precheck(sandbox, run_log, solution: str | None = None) -> ValidationResult:
    root = Path(sandbox._repo_root)
    slns = sorted(root.rglob("*.sln"))
    csprojs = sorted(root.rglob("*.csproj"))
    if not slns:
        raise PreCheckError("No .sln file found")
    if len(slns) > 1 and not solution:
        raise PreCheckError("Multiple .sln files found; pass --solution")
    if not csprojs:
        raise PreCheckError("No .csproj file found")
    stdout, stderr, code = sandbox.run_command("dotnet build")
    return ValidationResult(name="precheck_build", passed=code == 0, stdout=stdout, stderr=stderr, exit_code=code)
