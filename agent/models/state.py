import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent.models.request import AgentRequest


@dataclass(slots=True)
class AgentState:
    """Mutable memory for one agent run."""

    #request: AgentRequest
    task: str
    repo_path: Path
    history: list[dict[str, Any]] = field(default_factory=list)
    current_step: int = 0
    read_files: dict[str, str] = field(default_factory=dict)
    edited_files: list[str] = field(default_factory=list)
    current_error: str | None = None
    #test_result: dict[str, Any] | None = None
    #hypothesis: str | None = None
    tool_result: dict[str, Any] | None = None
    retry_count: int = 0
    finished: bool = False
    final_answer: str | None = None
    llm_response: str | None = None

    @classmethod
    def from_request(cls, request: AgentRequest) -> "AgentState":
        return cls(
            #request=request,
            task=request.task,
            repo_path=request.repo_path,
            current_error=request.config.get("error"),
        )



    def record(self,action: str, result: dict[str, Any]) -> None:
        """Record the action and result in the state history."""
        self.current_step += 1
        self.history.append(
            {
                "step": self.current_step,
                "action": action,
                "result": result,
            }
        )

    def logger(
        self,
        log_file: str | Path | None = None,
        *,
        event: str = "state_snapshot",
    ) -> Path:
        """Append the current state snapshot to a JSONL trace log."""
        path = Path(log_file) if log_file is not None else self._default_log_file()
        path.parent.mkdir(parents=True, exist_ok=True)

        snapshot = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "state": self.to_dict(),
        }
        with path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(snapshot, ensure_ascii=False, default=str))
            file.write("\n")

        return path

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable view of the complete state."""
        return {
            "task": self.task,
            "repo_path": str(self.repo_path),
            "history": self.history,
            "current_step": self.current_step,
            "read_files": self.read_files,
            "edited_files": self.edited_files,
            "current_error": self.current_error,
            #"test_result": self.test_result,
            #"hypothesis": self.hypothesis,
            "tool_result": self.tool_result,
            "retry_count": self.retry_count,
            "finished": self.finished,
            "final_answer": self.final_answer,
            "llm_response": self.llm_response,
        }

    def _default_log_file(self) -> Path:
        """生成带日期的日志文件名"""
        date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")  # 获取日期字符串
        return Path(f"E:/study/model_learning/coding_assiant/log/state_trace_{date_str}.jsonl")