from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass
class Blueprint:
    name: str
    system_prompt: str
    pre_check: Callable
    validation_steps: list[Callable]
    pr_template: Callable
