from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agent.workspace.repository.models import RepositoryInfo


@dataclass(slots=True)
class Workspace:
    """Agent-level environment context for a repository workspace."""

    root_path: Path
    repository: RepositoryInfo
    initialized: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        return {
            "root_path": str(self.root_path),
            "initialized": self.initialized,
            "metadata": self.metadata,
            "repository": self.repository.to_dict(),
        }
