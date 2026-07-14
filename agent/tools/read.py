from typing import Any

from agent.models.state import AgentState
from agent.tools.base import Tool


class ReadTool(Tool):
    """Reads one repository file."""

    def run(self, params: dict[str, Any], state: AgentState) -> dict[str, Any]:
        raw_path = params.get("path")
        if not raw_path:
            return {"ok": False, "error": "Missing file path."}

        path = (state.repo_path / raw_path).resolve()
        if not path.is_relative_to(state.repo_path.resolve()):
            return {"ok": False, "error": "Path escapes repo."}
        if not path.exists():
            return {"ok": False, "error": f"File does not exist: {raw_path}"}

        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return {"ok": False, "error": f"File is not utf-8 text: {raw_path}"}

        return {"ok": True, "path": raw_path, "content": content}

