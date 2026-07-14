import subprocess
from typing import Any

from agent.models.state import AgentState
from agent.tools.base import Tool


class ShellTool(Tool):
    """Runs a command in the target repository."""

    def run(self, params: dict[str, Any], state: AgentState) -> dict[str, Any]:
        command = params.get("command")
        timeout = int(params.get("timeout", 30))
        if not command:
            return {"ok": False, "error": "Missing shell command."}

        completed = subprocess.run(
            command,
            cwd=state.repo_path,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
        )

        return {
            "ok": completed.returncode == 0,
            "command": command,
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
        }

