from __future__ import annotations

from pathlib import Path

from agent.workspace.models import Workspace
from agent.workspace.repository.scanner import RepositoryScanner


class WorkspaceManager:
    """Agent-level entry point for workspace environment capabilities."""

    def __init__(
        self,
        repo_path: str | Path,
        scanner: RepositoryScanner | None = None,
    ) -> None:
        self.repo_path = Path(repo_path).resolve()
        self.scanner = scanner or RepositoryScanner()
        self._workspace: Workspace | None = None

    @property
    def workspace(self) -> Workspace:
        if self._workspace is None:
            raise RuntimeError("Workspace has not been initialized.")
        return self._workspace

    def initialize(self) -> Workspace:
        repository = self.scanner.scan(self.repo_path)
        self._workspace = Workspace(
            root_path=self.repo_path,
            repository=repository,
            initialized=True,
        )
        return self._workspace
