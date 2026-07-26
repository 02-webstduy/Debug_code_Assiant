from agent.models.action import Action
from agent.models.state import AgentState
from agent.tools.error_parser import ErrorParserTool
from agent.tools.read import ReadTool
from agent.tools.search import SearchTool
from agent.tools.shell import ShellTool
from agent.tools.write import WriteTool
from agent.tools.git import GitStatusTool


class ToolDispatcher:
    """Maps actions to tools. It should not make reasoning decisions."""

    def __init__(self) -> None:
        self.tools = {
            "search": SearchTool(),
            "read": ReadTool(),
            "write": WriteTool(),
            "shell": ShellTool(),
            "parse_error": ErrorParserTool(),
            "git_status": GitStatusTool(),
        }

    def dispatch(self, action: Action, state: AgentState) -> dict:
        if action.type == "finish":
            return {"ok": True, "message": action.params.get("message", "")}

        tool = self.tools.get(action.type)
        if tool is None:
            result = {"ok": False, "error": f"Unknown action type: {action.type}"}
            # State mutation should happen through State API.
            state.apply_tool_result(action.type, result)
            return result

        result = tool.run(action.params, state)
        # State mutation should happen through State API.
        state.apply_tool_result(action.type, result)
        return result
