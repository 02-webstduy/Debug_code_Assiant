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
    #这里params是每一个action执行所需要的的参数，例如read需要指定filename
    type: ActionType
    params: dict[str, Any] = field(default_factory=dict)
    reason: str = ""


