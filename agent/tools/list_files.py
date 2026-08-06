from fnmatch import fnmatch
from typing import Any

from agent.models.state import AgentState
from agent.tools.base import Tool


class ListFilesTool(Tool):
    """Lists repository files for lightweight discovery."""

    ignored = {".git", ".venv", "__pycache__", ".idea"}

    def run(self, params: dict[str, Any], state: AgentState) -> dict[str, Any]:
        pattern = params.get("pattern") or "*"
        max_results = self._get_max_results(params.get("max_results"))

        files = [
            file
            for file in self._repository_files(state)
            if self._matches(file["path"], pattern)
        ]
        truncated = len(files) > max_results

        return {
            "ok": True,
            "pattern": pattern,
            "files": files[:max_results],
            "truncated": truncated,
        }

    def _get_max_results(self, value: object) -> int:
        try:
            max_results = int(value) if value is not None else 50
        except (TypeError, ValueError):
            return 50
        return max(1, max_results)

    def _matches(self, path: str, pattern: str) -> bool:
        return fnmatch(path, pattern) or fnmatch(path.rsplit("/", 1)[-1], pattern)

    def _repository_files(self, state: AgentState) -> list[dict[str, Any]]:
        repository = state.workspace.repository
        if repository is not None:
            return [
                {
                    "path": file.relative_path,
                    "language": file.language,
                    "size": file.size,
                }
                for file in repository.files
            ]

        files: list[dict[str, Any]] = []
        for path in state.repo_path.rglob("*"):
            if any(part in self.ignored for part in path.parts):
                continue
            if path.is_file():
                files.append(
                    {
                        "path": str(path.relative_to(state.repo_path)),
                        "language": "Unknown",
                        "size": path.stat().st_size,
                    }
                )
        return files
