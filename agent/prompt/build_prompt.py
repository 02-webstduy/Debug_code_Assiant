from agent.dispatcher.dispatcher import ToolDispatcher
from agent.models.state import AgentState
from agent.models.action import ActionType

class Prompt:
    """Build prompts for different agent sessions."""

    def __init__(self, state: AgentState):
        self.state = state

    def build_messages(self, session: str) -> list[dict[str, str]]:
        if session == "decision":
            return self._build_decision_messages()
        return self._build_default_messages()

    tools = ActionType

    def _build_decision_messages(self) -> list[dict[str, str]]:
        state = self.state
        system_prompt = (
            "你是一个调试代理的决策层。"
            "你的任务是根据当前状态，选择下一步动作。"
            "你只能输出json格式，你的理由和解释和分析或者下一步，都必须符合json格式，你可以添加其他内容，但也需要有一个json格式在前面，然后将内容放到json格式中。"
        )

        user_prompt = f"""
        Task:
        {state.task}
        
        Repo:
        {state.repo_path}
        
        Current error:
        {state.current_error or "None"}
        
        Known files:
        {", ".join(state.read_files.keys()) or "None"}
        
        Edited files:
        {", ".join(state.edited_files) or "None"}
        
        Available actions:
        {self.tools}
        
        Return exactly one JSON object with keys:
        type, params, reason
        
        If the same error occurs 2 times in a row:
        - Do NOT repeat the same action
        - Summarize what is known
        - Ask the user for clarification
        """

        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt.strip()},
        ]

    def _build_default_messages(self) -> list[dict[str, str]]:
        return [
            {
                "role": "system",
                "content": "You are a helpful assistant.",
            },
            {
                "role": "user",
                "content": self.state.task,
            },
        ]
