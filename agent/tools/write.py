from typing import Any

from agent.models.state import AgentState
from agent.tools.base import Tool


class WriteTool(Tool):
    """Writes full file content inside the repository."""

    def run(self, params: dict[str, Any], state: AgentState) -> dict[str, Any]:
        raw_path = params.get("path")
        content = params.get("content")
        if not raw_path:
            return {"ok": False, "error": "Missing file path."}
        if content is None:
            return {"ok": False, "error": "Missing file content."}

        path = (state.repo_path / raw_path).resolve()
        if not path.is_relative_to(state.repo_path.resolve()):
            return {"ok": False, "error": "Path escapes repo."}

        path.parent.mkdir(parents=True, exist_ok=True)
        before = path.read_text(encoding="utf-8") if path.exists() else ""
        path.write_text(content, encoding="utf-8")

        return {
            "ok": True,
            "path": raw_path,
            "created": before == "",
            "old_length": len(before),
            "new_length": len(content),
        }

