from agent.controller.controller import TaskController
from agent.dispatcher.dispatcher import ToolDispatcher
from agent.decision.engine import DecisionEngine
from agent.models.request import AgentRequest
from agent.models.state import AgentState


class Agent:
    """Main entry point for running one debugging task."""

    def __init__(self) -> None:
        self.decision_engine = DecisionEngine()
        self.dispatcher = ToolDispatcher()
        self.controller = TaskController(
            decision_engine=self.decision_engine,
            dispatcher=self.dispatcher,
        )

    def run(self, request: AgentRequest) -> AgentState:
        state = AgentState.from_request(request)
        return self.controller.run(state)

