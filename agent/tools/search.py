from pathlib import Path
from typing import Any

from agent.models.state import AgentState
from agent.tools.base import Tool


class SearchTool(Tool):
    """Simple text search implemented in Python for portability."""

    def run(self, params: dict[str, Any], state: AgentState) -> dict[str, Any]:
        query = params.get("query", "")
        if not query:
            return {"ok": False, "error": "Missing search query."}

        matches: list[dict[str, Any]] = []
        for path in self._iter_files(state.repo_path):
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            except OSError:
                continue

            for line_no, line in enumerate(text.splitlines(), start=1):
                if query.lower() in line.lower():
                    matches.append(
                        {
                            "path": str(path.relative_to(state.repo_path)),
                            "line": line_no,
                            "text": line.strip(),
                        }
                    )
                    break

        return {"ok": True, "query": query, "matches": matches[:50]}

    def _iter_files(self, root: Path):
        ignored = {".git", ".venv", "__pycache__", ".idea"}
        for path in root.rglob("*"):
            if any(part in ignored for part in path.parts):
                continue
            if path.is_file():
                yield path

