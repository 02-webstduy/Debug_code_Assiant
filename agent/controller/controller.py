from agent.dispatcher.dispatcher import ToolDispatcher
from agent.decision.engine import DecisionEngine
from agent.models.state import AgentState


class TaskController:
    """Controls the agent loop without doing reasoning itself."""

    def __init__(
        self,
        decision_engine: DecisionEngine,
        dispatcher: ToolDispatcher,
        max_steps: int = 12,
    ) -> None:
        self.decision_engine = decision_engine
        self.dispatcher = dispatcher
        self.max_steps = max_steps

    def run(self, state: AgentState) -> AgentState:
        #state 不结束并且不大于最大步数，则继续
        while not state.finished and state.current_step < self.max_steps:
            action = self.decision_engine.decide(state)
            result = self.dispatcher.dispatch(action, state)
            state.record(action.type, result)

        if not state.finished:
            state.finished = True
            state.final_answer = "Stopped because the controller reached max_steps."

        return state

