

#状态值
class AgentState:
    task: str
    history: list
    files: list
    error: str | None
    tool_results: list
