from __future__ import annotations

from agent.workspace.models import Workspace
from agent.workspace.repository.models import RepositoryInfo


class ContextBuilder:
    """Build compact workspace context for prompts."""

    DEFAULT_MAX_FILES = 100

    @classmethod
    def build_workspace_context(
        cls,
        workspace: Workspace | None,
        *,
        max_files: int = DEFAULT_MAX_FILES,
    ) -> dict[str, object] | None:
        if workspace is None:
            return None

        return {
            "root_path": str(workspace.root_path),
            "initialized": workspace.initialized,
            "repository": cls.build_repository_context(
                workspace.repository,
                max_files=max_files,
            ),
        }

    @classmethod
    def build_repository_context(
        cls,
        repository: RepositoryInfo | None,
        *,
        max_files: int = DEFAULT_MAX_FILES,
    ) -> dict[str, object] | None:
        if repository is None:
            return None

        files = repository.files[:max_files]
        return {
            "root_path": str(repository.root_path),
            "is_git_repo": repository.is_git_repo,
            "total_files": repository.total_files,
            "total_size": repository.total_size,
            "files": [
                {
                    "relative_path": file.relative_path,
                    "language": file.language,
                    "size": file.size,
                }
                for file in files
            ],
        }
