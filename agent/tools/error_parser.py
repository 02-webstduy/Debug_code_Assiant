import re
from typing import Any

from agent.models.state import AgentState
from agent.tools.base import Tool


class ErrorParserTool(Tool):
    """Extracts useful hints from Python traceback text."""

    def run(self, params: dict[str, Any], state: AgentState) -> dict[str, Any]:
        text = params.get("text") or params.get("error") or state.current_error or ""
        if not text:
            return {"ok": False, "error": "No error text to parse."}

        frames = re.findall(r'File "([^"]+)", line (\d+), in ([^\n]+)', text)
        last_line = text.strip().splitlines()[-1] if text.strip() else ""
        summary = last_line or "Could not identify error summary."

        return {
            "ok": True,
            "summary": summary,
            "frames": [
                {"file": file, "line": int(line), "function": func.strip()}
                for file, line, func in frames
            ],
        }
