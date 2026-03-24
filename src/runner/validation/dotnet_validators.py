from runner.types import ValidationResult


def validate_build(sandbox, run_log) -> ValidationResult:
    out, err, code = sandbox.run_command("dotnet build")
    return ValidationResult(name="build", passed=code == 0, stdout=out, stderr=err, exit_code=code)


def validate_test(sandbox, run_log) -> ValidationResult:
    out, err, code = sandbox.run_command("dotnet test")
    return ValidationResult(name="test", passed=code == 0, stdout=out, stderr=err, exit_code=code)


def validate_format(sandbox, run_log) -> ValidationResult:
    out, err, code = sandbox.run_command("dotnet format --verify-no-changes")
    return ValidationResult(name="format", passed=code == 0, stdout=out, stderr=err, exit_code=code)
