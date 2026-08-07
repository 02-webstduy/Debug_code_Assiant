import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from agent.models.request import AgentRequest
from agent.workspace.context import ContextBuilder
from agent.workspace.repository.models import RepositoryInfo


AgentStatus = Literal["running", "completed", "failed"]


@dataclass(slots=True)
class WorkspaceState:
    """Current workspace facts needed for the next decision."""

    repository: RepositoryInfo | None = None
    current_file: str | None = None
    modified: bool = False
    read_files: dict[str, str] = field(default_factory=dict)
    edited_files: list[str] = field(default_factory=list)
    test_result: dict[str, Any] | None = None
    search_results: list[dict[str, Any]] = field(default_factory=list)
    git_status: dict[str, Any] | None = None

    def to_prompt_context(self) -> dict[str, Any]:
        return {
            "repository": ContextBuilder.build_repository_context(self.repository),
            "current_file": self.current_file,
            "modified": self.modified,
            "read_files": list(self.read_files.keys()),
            "edited_files": self.edited_files,
            "test_result": self._compact_result(self.test_result),
            "search_results": self.search_results[:10],
            "git_status": self._compact_result(self.git_status),
        }

    def to_trace_dict(self) -> dict[str, Any]:
        return {
            "repository": ContextBuilder.build_repository_context(self.repository),
            "current_file": self.current_file,
            "modified": self.modified,
            "read_files": list(self.read_files.keys()),
            "edited_files": self.edited_files,
            "test_result": self._compact_result(self.test_result),
            "search_results": self.search_results[:10],
            "git_status": self._compact_result(self.git_status),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "repository": self.repository.to_dict() if self.repository else None,
            "current_file": self.current_file,
            "modified": self.modified,
            "read_files": self.read_files,
            "edited_files": self.edited_files,
            "test_result": self.test_result,
            "search_results": self.search_results,
            "git_status": self.git_status,
        }

    def _compact_result(self, result: dict[str, Any] | None) -> dict[str, Any] | None:
        if result is None:
            return None

        compact = dict(result)
        for key in ("stdout", "stderr", "content"):
            value = compact.get(key)
            if isinstance(value, str) and len(value) > 1200:
                compact[key] = value[:1200] + "\n...[truncated]"
        return compact


@dataclass(slots=True)
class AgentState:
    """Lightweight runtime context for one agent run.

    State is not the event log. It keeps only the current information needed by
    the controller, decision engine, prompt builder, and tools.
    """

    task: str
    repo_path: Path
    status: AgentStatus = "running"
    current_step: int = 0
    max_steps: int = 8
    plan: str | None = None
    current_goal: str | None = None
    current_observation: dict[str, Any] | None = None
    current_error: str | None = None
    workspace: WorkspaceState = field(default_factory=WorkspaceState)
    retry_count: int = 0
    final_answer: str | None = None
    shared: dict[str, Any] = field(default_factory=dict)

    # Deprecated compatibility fields. They are kept for old callers during the
    # State refactor and should move to Event Log / Memory later.
    _deprecated_history: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def from_request(cls, request: AgentRequest, max_steps: int = 8) -> "AgentState":
        initial_error = request.initial_error
        return cls(
            task=request.task,
            repo_path=request.repo_path,
            max_steps=max_steps,
            current_goal=(
                "Parse the initial error and locate the failing code."
                if initial_error
                else "Collect enough context to choose the first action."
            ),
            current_error=initial_error,
            shared={
                "input": {
                    "initial_error": initial_error,
                    "test_command": request.test_command,
                }
            },
        )

    def advance_step(self) -> None:
        self.current_step += 1

    def update_plan(self, plan: str | None) -> None:
        self.plan = plan

    def update_goal(self, goal: str | None) -> None:
        self.current_goal = goal

    def update_observation(self, observation: dict[str, Any] | None) -> None:
        self.current_observation = observation

    def update_workspace(self, action: str, result: dict[str, Any]) -> None:
        """Update current workspace facts from the latest tool result."""
        if not result.get("ok"):
            return

        if action in {"read", "open_file"}:
            path = result.get("path")
            content = result.get("content")
            if path and content is not None:
                self.workspace.current_file = path
                self.workspace.read_files[path] = content

        elif action in {"write", "edit_file"}:
            path = result.get("path")
            if path:
                self.workspace.current_file = path
                self.workspace.modified = True
                if path not in self.workspace.edited_files:
                    self.workspace.edited_files.append(path)

        elif action == "shell":
            self.workspace.test_result = result

        elif action == "search":
            self.workspace.search_results = result.get("matches", [])

        elif action == "list_files":
            self.workspace.search_results = result.get("files", [])

        elif action == "parse_error":
            self.workspace.search_results = result.get("frames", [])

        elif action == "git_status":
            self.workspace.git_status = result

    def record_error(self, error: str | None) -> None:
        self.current_error = error
        self.retry_count += 1

    def clear_error(self) -> None:
        self.current_error = None
        self.retry_count = 0

    def complete(self, answer: str | None = None) -> None:
        self.status = "completed"
        self.final_answer = answer

    def fail(self, error: str, answer: str | None = None) -> None:
        self.status = "failed"
        self.current_error = error
        self.final_answer = answer or error

    def apply_tool_result(self, action: str, result: dict[str, Any]) -> None:
        """Single entry point for updating State from a Tool Result."""
        self.update_observation({"action": action, "result": result})

        if not result.get("ok"):
            self.record_error(result.get("error") or "Tool failed.")
            return

        self.update_workspace(action, result)
        if action == "parse_error":
            self.current_error = result.get("summary")
        elif action == "shell" and result.get("returncode") != 0:
            self.record_error(
                result.get("stderr") or result.get("stdout") or "Command failed."
            )
        else:
            self.clear_error()

    def get_prompt_context(self) -> dict[str, Any]:
        """Return only the current context that the LLM needs."""
        return {
            "task": self.task,
            "status": self.status,
            "current_step": self.current_step,
            "max_steps": self.max_steps,
            "plan": self.plan,
            "current_goal": self.current_goal,
            "current_error": self.current_error,
            "current_observation": self._compact_observation(),
            "workspace": self.workspace.to_prompt_context(),
            "retry_count": self.retry_count,
            "input": self.shared.get("input", {}),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "task": self.task,
            "repo_path": str(self.repo_path),
            "status": self.status,
            "current_step": self.current_step,
            "max_steps": self.max_steps,
            "plan": self.plan,
            "current_goal": self.current_goal,
            "current_observation": self.current_observation,
            "current_error": self.current_error,
            "workspace": self.workspace.to_dict(),
            "retry_count": self.retry_count,
            "final_answer": self.final_answer,
            "shared": self.shared,
        }

    def to_trace_dict(self) -> dict[str, Any]:
        return {
            "task": self.task,
            "repo_path": str(self.repo_path),
            "status": self.status,
            "current_step": self.current_step,
            "max_steps": self.max_steps,
            "plan": self.plan,
            "current_goal": self.current_goal,
            "current_observation": self._compact_observation(),
            "current_error": self.current_error,
            "workspace": self.workspace.to_trace_dict(),
            "retry_count": self.retry_count,
            "final_answer": self.final_answer,
            "shared": self._compact_shared_for_trace(),
        }

    def logger(
        self,
        log_file: str | Path | None = None,
        *,
        event: str = "state_snapshot",
    ) -> Path:
        path = Path(log_file) if log_file is not None else self._default_log_file()
        path.parent.mkdir(parents=True, exist_ok=True)

        snapshot = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "state": self.to_trace_dict(),
        }
        with path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(snapshot, ensure_ascii=False, default=str))
            file.write("\n")

        return path

    def record(self, action: str, result: dict[str, Any]) -> None:
        """Deprecated: temporary compatibility shim until Event Log exists."""
        self._deprecated_history.append(
            {
                "step": self.current_step,
                "action": action,
                "result": result,
            }
        )
        self.advance_step()
        self.update_observation({"action": action, "result": result})

    def _compact_observation(self) -> dict[str, Any] | None:
        if self.current_observation is None:
            return None

        observation = dict(self.current_observation)
        result = observation.get("result")
        if isinstance(result, dict):
            observation["result"] = self.workspace._compact_result(result)
        return observation

    def _compact_shared_for_trace(self) -> dict[str, Any]:
        compact: dict[str, Any] = {}
        for key in ("input", "last_action"):
            if key in self.shared:
                compact[key] = self.shared[key]

        last_tool_result = self.shared.get("last_tool_result")
        if isinstance(last_tool_result, dict):
            compact["last_tool_result"] = self.workspace._compact_result(last_tool_result)
        return compact

    def _default_log_file(self) -> Path:
        date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        return Path("log") / f"state_trace_{date_str}.jsonl"

    @property
    def finished(self) -> bool:
        return self.status in {"completed", "failed"}

    @finished.setter
    def finished(self, value: bool) -> None:
        self.status = "completed" if value else "running"

    @property
    def content(self) -> dict[str, Any]:
        """Deprecated: use shared['input'] for original request content."""
        return self.shared.setdefault("input", {})

    @property
    def history(self) -> list[dict[str, Any]]:
        """Deprecated: future Event Log will own full action history."""
        return self._deprecated_history

    @property
    def read_files(self) -> dict[str, str]:
        """Deprecated: use workspace.read_files."""
        return self.workspace.read_files

    @property
    def edited_files(self) -> list[str]:
        """Deprecated: use workspace.edited_files."""
        return self.workspace.edited_files

    @property
    def test_result(self) -> dict[str, Any] | None:
        """Deprecated: use workspace.test_result."""
        return self.workspace.test_result

    @test_result.setter
    def test_result(self, value: dict[str, Any] | None) -> None:
        self.workspace.test_result = value

    @property
    def hypothesis(self) -> str | None:
        """Deprecated: use shared for temporary reasoning notes."""
        return self.shared.get("hypothesis")

    @hypothesis.setter
    def hypothesis(self, value: str | None) -> None:
        self.shared["hypothesis"] = value

    @property
    def tool_result(self) -> dict[str, Any] | None:
        """Deprecated: use current_observation."""
        if self.current_observation is None:
            return None
        result = self.current_observation.get("result")
        return result if isinstance(result, dict) else None

    @tool_result.setter
    def tool_result(self, value: dict[str, Any] | None) -> None:
        self.update_observation({"result": value} if value is not None else None)

    @property
    def llm_response(self) -> str | None:
        """Deprecated: full LLM history belongs in Event Log."""
        value = self.shared.get("last_llm_response")
        return value if isinstance(value, str) else None

    @llm_response.setter
    def llm_response(self, value: str | None) -> None:
        if value is None:
            self.shared.pop("last_llm_response", None)
        else:
            self.shared["last_llm_response"] = value
