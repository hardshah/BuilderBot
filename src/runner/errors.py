class RunnerError(Exception):
    """Base runner error."""


class PreCheckError(RunnerError):
    """Raised when deterministic pre-check fails."""


class TokenBudgetExceeded(RunnerError):
    """Raised when configured token budget is exceeded."""


class SandboxCommandRejected(RunnerError):
    """Raised when sandbox command/path is rejected."""
