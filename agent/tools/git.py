import subprocess
from typing import Any

from agent.models.state import AgentState
from agent.tools.base import Tool


class GitStatusTool(Tool):
    """Returns git status when the repository is a git worktree."""

    def run(self, params: dict[str, Any], state: AgentState) -> dict[str, Any]:
        completed = subprocess.run(
            ["git", "status", "--short"],
            cwd=state.repo_path,
            capture_output=True,
            text=True,
        )
        return {
            "ok": completed.returncode == 0,
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
        }

