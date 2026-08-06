from typing import Any

from agent.models.state import AgentState
from agent.tools.base import Tool


class OpenFileTool(Tool):
    """Opens a line range from a repository file."""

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
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return {"ok": False, "error": f"File is not utf-8 text: {raw_path}"}

        lines = text.splitlines()
        total_lines = len(lines)
        start_line = self._to_int(params.get("start_line"), 1)
        end_line = self._to_int(params.get("end_line"), start_line + 79)

        if total_lines:
            start_line = min(max(1, start_line), total_lines)
            end_line = min(max(start_line, end_line), total_lines)
        else:
            start_line = 1
            end_line = 0

        selected = lines[start_line - 1 : end_line]
        content = "\n".join(
            f"{line_no}  {line}"
            for line_no, line in enumerate(selected, start=start_line)
        )

        return {
            "ok": True,
            "path": raw_path,
            "start_line": start_line,
            "end_line": end_line,
            "total_lines": total_lines,
            "content": content,
        }

    def _to_int(self, value: object, default: int) -> int:
        try:
            return int(value) if value is not None else default
        except (TypeError, ValueError):
            return default
