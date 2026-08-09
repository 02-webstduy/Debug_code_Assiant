from typing import Any

from agent.models.state import AgentState
from agent.tools.base import Tool


class EditFileTool(Tool):
    """Performs one exact text replacement inside a repository file."""

    def run(self, params: dict[str, Any], state: AgentState) -> dict[str, Any]:
        raw_path = params.get("path")
        old_text = params.get("old_text")
        new_text = params.get("new_text")

        if not raw_path:
            return {"ok": False, "error": "Missing file path."}
        if old_text is None:
            return {"ok": False, "error": "Missing old_text."}
        if new_text is None:
            return {"ok": False, "error": "Missing new_text."}

        path = (state.repo_path / raw_path).resolve()
        if not path.is_relative_to(state.repo_path.resolve()):
            return {"ok": False, "error": "Path escapes repo."}
        if not path.exists():
            return {"ok": False, "error": f"File does not exist: {raw_path}"}
        if raw_path not in state.workspace.read_files:
            return {
                "ok": False,
                "error": (
                    f"{raw_path} has not been opened in this task yet. "
                    "Use open_file or read before edit_file."
                ),
            }

        try:
            before = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return {"ok": False, "error": f"File is not utf-8 text: {raw_path}"}

        matches = before.count(old_text)
        if matches == 0:
            return {"ok": False, "error": "old_text was not found."}
        if matches > 1:
            return {"ok": False, "error": "old_text appears multiple times."}

        after = before.replace(old_text, new_text, 1)
        path.write_text(after, encoding="utf-8")

        return {
            "ok": True,
            "path": raw_path,
            "old_length": len(before),
            "new_length": len(after),
            "replacements": 1,
        }
