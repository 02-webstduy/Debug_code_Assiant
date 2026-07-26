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
        while state.status == "running" and state.current_step < self.max_steps:
            # Step changes happen here only.
            state.advance_step()

            action = self.decision_engine.decide(state)
            result = self.dispatcher.dispatch(action, state)

            if action.type == "finish":
                state.complete(result.get("message", state.final_answer))

        if state.status == "running":
            state.fail("Stopped because the controller reached max_steps.")

        state.logger(event="finish")
        return state
