from agent.controller.controller import TaskController
from agent.dispatcher.dispatcher import ToolDispatcher
from agent.decision.engine import DecisionEngine
from agent.models.request import AgentRequest
from agent.models.state import AgentState
from agent.workspace.manager import WorkspaceManager


class Agent:
    """Main entry point for running one debugging task."""

    def __init__(self, repo_path=None) -> None:
        self.workspace_manager = None
        if repo_path is not None:
            self.workspace_manager = WorkspaceManager(repo_path)
            self.workspace_manager.initialize()
        self.decision_engine = DecisionEngine()
        self.dispatcher = ToolDispatcher()
        self.controller = TaskController(
            decision_engine=self.decision_engine,
            dispatcher=self.dispatcher,
        )
    #这一层就是最开始初始化Agent，然后根据请求运行任务
    def run(self, request: AgentRequest) -> AgentState:
        """Run the agent on a request."""

        state = AgentState.from_request(request)
        if self.workspace_manager is None:
            self.workspace_manager = WorkspaceManager(request.repo_path)
            self.workspace_manager.initialize()
        state.workspace.repository = self.workspace_manager.workspace.repository
        return self.controller.run(state)

