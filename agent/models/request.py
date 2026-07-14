from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class AgentRequest:
    """External task input. This object should not change during a run."""

    task: str
    repo_path: Path
    attachments: list[str] = field(default_factory=list)
    config: dict[str, Any] = field(default_factory=dict)

