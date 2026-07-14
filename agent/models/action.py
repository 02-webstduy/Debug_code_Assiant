from dataclasses import dataclass, field
from typing import Any, Literal


ActionType = Literal[
    "search",
    "read",
    "write",
    "shell",
    "parse_error",
    "git_status",
    "finish",
]


@dataclass(slots=True)
class Action:
    """One decision made by the DecisionEngine."""

    type: ActionType
    params: dict[str, Any] = field(default_factory=dict)
    reason: str = ""

