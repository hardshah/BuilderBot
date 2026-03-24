from __future__ import annotations

import os
import re
from pydantic import BaseModel, Field


class Settings(BaseModel):
    anthropic_api_key: str = Field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    github_token: str = Field(default_factory=lambda: os.getenv("GITHUB_TOKEN", ""))
    anthropic_model: str = Field(default_factory=lambda: os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6"))
    max_input_tokens: int = Field(default_factory=lambda: int(os.getenv("MAX_INPUT_TOKENS", "100000")))
    max_csproj_full_content: int = Field(default_factory=lambda: int(os.getenv("MAX_CSPROJ_FULL_CONTENT", "20")))


def load_settings() -> Settings:
    return Settings()


def redact_secrets(text: str) -> str:
    if not text:
        return text
    redacted = text
    for env_name in ("ANTHROPIC_API_KEY", "GITHUB_TOKEN"):
        value = os.getenv(env_name, "")
        if value:
            redacted = redacted.replace(value, "[REDACTED]")
    redacted = re.sub(r"ghp_[A-Za-z0-9]+", "[REDACTED]", redacted)
    return redacted
