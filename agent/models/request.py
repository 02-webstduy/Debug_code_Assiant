from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class AgentRequest:
    """External task input. This object should not change during a run."""

    task: str
    repo_path: Path
    initial_error: str | None = None
    test_command: str = "pytest"

