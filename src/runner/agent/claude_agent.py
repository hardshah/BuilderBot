from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from runner.errors import TokenBudgetExceeded
from runner.types import AgentStepResult, ToolCallEvent
from runner.agent.tool_schemas import CLAUDE_TOOL_SCHEMAS

try:
    import anthropic
except Exception:  # pragma: no cover - handled at runtime
    anthropic = None


class ClaudeAgent:
    def __init__(self, sandbox, settings, system_prompt: str) -> None:
        if anthropic is None:
            raise RuntimeError("anthropic SDK is required to use ClaudeAgent")
        self.sandbox = sandbox
        self.settings = settings
        self.system_prompt = system_prompt
        self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self._messages: list[dict[str, Any]] = []

    def append_validation_feedback(self, feedback: str) -> None:
        self._messages.append(
            {
                "role": "user",
                "content": [{"type": "text", "text": f"Validation feedback:\n{feedback}"}],
            }
        )

    def run_step(self, instruction: str, run_context) -> AgentStepResult:
        self._messages.append(
            {"role": "user", "content": [{"type": "text", "text": instruction}]}
        )

        step_input_tokens = 0
        step_output_tokens = 0
        files_written: list[str] = []
        commands_run: list[str] = []
        final_summary = ""

        while True:
            response = self._client.messages.create(
                model=self.settings.anthropic_model,
                system=self.system_prompt,
                max_tokens=2048,
                tools=CLAUDE_TOOL_SCHEMAS,
                messages=self._messages,
            )
            usage_in = int(getattr(response.usage, "input_tokens", 0))
            usage_out = int(getattr(response.usage, "output_tokens", 0))
            step_input_tokens += usage_in
            step_output_tokens += usage_out
            run_context.run_log.token_usage_input += usage_in
            run_context.run_log.token_usage_output += usage_out
            if run_context.run_log.token_usage_input >= self.settings.max_input_tokens:
                raise TokenBudgetExceeded("Input token budget exceeded")

            self._messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "end_turn":
                texts = [
                    block.text
                    for block in response.content
                    if getattr(block, "type", "") == "text"
                ]
                final_summary = "\n".join(texts).strip() or "Agent step completed"
                break

            if response.stop_reason != "tool_use":
                final_summary = f"Agent stopped with reason: {response.stop_reason}"
                break

            tool_results: list[dict[str, Any]] = []
            for block in response.content:
                if getattr(block, "type", "") != "tool_use":
                    continue
                tool_name = block.name
                tool_input = dict(block.input)
                result_text, exit_code = self._dispatch_tool(
                    tool_name,
                    tool_input,
                    files_written,
                    commands_run,
                )
                run_context.run_log.tool_calls.append(
                    ToolCallEvent(
                        tool_name=tool_name,
                        input_payload=tool_input,
                        stdout=result_text if exit_code in (None, 0) else "",
                        stderr=result_text if exit_code not in (None, 0) else "",
                        exit_code=exit_code,
                        timestamp_utc=datetime.now(timezone.utc),
                    )
                )
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_text,
                    }
                )
            self._messages.append({"role": "user", "content": tool_results})

        return AgentStepResult(
            summary=final_summary,
            input_tokens=step_input_tokens,
            output_tokens=step_output_tokens,
            files_written=files_written,
            commands_run=commands_run,
        )

    def _dispatch_tool(
        self,
        tool_name: str,
        tool_input: dict[str, Any],
        files_written: list[str],
        commands_run: list[str],
    ) -> tuple[str, int | None]:
        if tool_name == "read_file":
            content = self.sandbox.read_file(tool_input["path"])
            return content, None
        if tool_name == "write_file":
            self.sandbox.write_file(tool_input["path"], tool_input["content"])
            files_written.append(tool_input["path"])
            return f"Wrote {tool_input['path']}", None
        if tool_name == "run_command":
            stdout, stderr, code = self.sandbox.run_command(tool_input["cmd"])
            commands_run.append(tool_input["cmd"])
            output = stdout if code == 0 else stderr or stdout
            return output, code
        if tool_name == "list_files":
            entries = self.sandbox.list_files(tool_input["directory"])
            return "\n".join(entries), None
        return f"Unknown tool: {tool_name}", 1
