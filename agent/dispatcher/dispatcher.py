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
            state.finished = True
            state.final_answer = action.params.get("message", "")
            return {"ok": True, "message": state.final_answer}

        tool = self.tools.get(action.type)
        if tool is None:
            return {"ok": False, "error": f"Unknown action type: {action.type}"}

        result = tool.run(action.params, state)
        self._update_state_from_result(action, result, state)
        return result

    def _update_state_from_result(
        self,
        action: Action,
        result: dict,
        state: AgentState,
    ) -> None:
        if not result.get("ok"):
            state.current_error = result.get("error")
            state.retry_count += 1
            return

        if action.type == "read":
            path = result.get("path")
            content = result.get("content")
            if path and content is not None:
                state.read_files[path] = content

        if action.type == "write":
            path = result.get("path")
            if path:
                state.edited_files.append(path)

        if action.type == "shell":
            state.test_result = result

        if action.type == "parse_error":
            state.current_error = result.get("summary")
