from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class RunState(str, Enum):
    INIT = "INIT"
    PRE_CHECK = "PRE_CHECK"
    AGENT_STEP = "AGENT_STEP"
    VALIDATE = "VALIDATE"
    RETRY_AGENT = "RETRY_AGENT"
    OPEN_PR = "OPEN_PR"
    DONE = "DONE"
    FAILED = "FAILED"


@dataclass
class BlueprintRequest:
    repo_url: str
    blueprint_name: str
    package_names: list[str] | None = None
    solution: str | None = None


@dataclass
class ValidationResult:
    name: str
    passed: bool
    stdout: str
    stderr: str
    exit_code: int


@dataclass
class AgentStepResult:
    summary: str
    input_tokens: int
    output_tokens: int
    files_written: list[str] = field(default_factory=list)
    commands_run: list[str] = field(default_factory=list)


@dataclass
class RunContext:
    request: BlueprintRequest
    retry_count: int = 0


@dataclass
class AgentMessageEvent:
    role: str
    content: str
    timestamp_utc: datetime


@dataclass
class ToolCallEvent:
    tool_name: str
    input_payload: dict
    stdout: str
    stderr: str
    exit_code: int | None
    timestamp_utc: datetime


@dataclass
class ValidationEvent:
    name: str
    passed: bool
    stdout: str
    stderr: str
    exit_code: int
    timestamp_utc: datetime


@dataclass
class RunLog:
    run_id: str
    blueprint_name: str
    repo_url: str
    repo_owner: str
    repo_name: str
    start_time_utc: datetime
    end_time_utc: datetime | None = None
    state_history: list[RunState] = field(default_factory=list)
    agent_messages: list[AgentMessageEvent] = field(default_factory=list)
    tool_calls: list[ToolCallEvent] = field(default_factory=list)
    validation_results: list[ValidationEvent] = field(default_factory=list)
    retry_count: int = 0
    token_usage_input: int = 0
    token_usage_output: int = 0
    token_budget_max: int = 100_000
    final_state: RunState | None = None
    pr_url: str | None = None
    failure_reason: str | None = None
    upgraded_packages: list[dict] = field(default_factory=list)
    applied_fixes: list[dict] = field(default_factory=list)
