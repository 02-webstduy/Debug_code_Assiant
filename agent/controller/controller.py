from typing import Any

from agent.decision.engine import DecisionEngine
from agent.dispatcher.dispatcher import ToolDispatcher
from agent.models.state import AgentState


class TaskController:
    """Controls the agent loop without doing reasoning itself."""

    def __init__(
        self,
        decision_engine: DecisionEngine,
        dispatcher: ToolDispatcher,
        max_steps: int = 8,
    ) -> None:
        self.decision_engine = decision_engine
        self.dispatcher = dispatcher
        self.max_steps = max_steps

    def run(self, state: AgentState) -> AgentState:
        # Controller owns lifecycle management.
        state.logger(event="run_start")

        while state.status == "running" and state.current_step < self.max_steps:
            # Step changes happen here only.
            state.advance_step()
            state.logger(event="step_start")

            action = self.decision_engine.decide(state)
            state.shared["last_action"] = {
                "type": action.type,
                "params": action.params,
                "reason": action.reason,
            }
            state.logger(event="decision")

            result = self.dispatcher.dispatch(action, state)
            state.shared["last_tool_result"] = self._compact_tool_result(result)
            state.logger(event="tool_result")

            if action.type == "finish":
                state.complete(result.get("message", state.final_answer))

        if state.status == "running":
            state.fail("Stopped because the controller reached max_steps.")

        state.logger(event="finish")
        return state

    def _compact_tool_result(self, result: dict[str, Any]) -> dict[str, Any]:
        compact = dict(result)
        for key in ("stdout", "stderr", "content"):
            value = compact.get(key)
            if isinstance(value, str) and len(value) > 1200:
                compact[key] = value[:1200] + "\n...[truncated]"
        return compact
