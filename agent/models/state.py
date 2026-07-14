from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agent.models.request import AgentRequest


@dataclass(slots=True)
class AgentState:
    """Mutable memory for one agent run."""

    request: AgentRequest
    task: str
    repo_path: Path
    history: list[dict[str, Any]] = field(default_factory=list)
    current_step: int = 0
    read_files: dict[str, str] = field(default_factory=dict)
    edited_files: list[str] = field(default_factory=list)
    current_error: str | None = None
    test_result: dict[str, Any] | None = None
    hypothesis: str | None = None
    tool_result: dict[str, Any] | None = None
    retry_count: int = 0
    finished: bool = False
    final_answer: str | None = None

    @classmethod
    def from_request(cls, request: AgentRequest) -> "AgentState":
        return cls(
            request=request,
            task=request.task,
            repo_path=request.repo_path,
            current_error=request.config.get("error"),
        )

    def record(self, action: str, result: dict[str, Any]) -> None:
        self.history.append(
            {
                "step": self.current_step,
                "action": action,
                "result": result,
            }
        )
        self.tool_result = result
        self.current_step += 1
