import json
from typing import get_args

from agent.models.action import ActionType
from agent.models.state import AgentState


class Prompt:
    """Build prompts for different agent sessions."""

    tools = get_args(ActionType)

    def __init__(self, state: AgentState):
        self.state = state

    def build_messages(self, session: str) -> list[dict[str, str]]:
        if session == "decision":
            return self._build_decision_messages()
        return self._build_default_messages()

    def _build_decision_messages(self) -> list[dict[str, str]]:
        context = self.state.get_prompt_context()
        system_prompt = (
            "You are the decision layer of a coding/debugging agent. "
            "Choose exactly one next action from the current runtime context. "
            "Return exactly one JSON object with keys: type, params, reason."
        )

        # Prompt only receives decision context.
        user_prompt = f"""
        Task:
        {context["task"]}

        Goal:
        {context["current_goal"] or "None"}

        Current Plan:
        {context["plan"] or "None"}

        Current Step:
        {context["current_step"]} / {context["max_steps"]}

        Workspace:
        {self._format_section(context["workspace"])}

        Latest Observation:
        {self._format_section(context["current_observation"])}

        Current Error:
        {context["current_error"] or "None"}

        Input:
        {self._format_section(context["input"])}

        Available actions:
        {", ".join(self.tools)}

        If the same error occurs 2 times in a row:
        - Do NOT repeat the same action
        - Summarize what is known
        - Ask the user for clarification
        """

        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt.strip()},
        ]

    def _format_section(self, value: object) -> str:
        if not value:
            return "None"
        return json.dumps(value, ensure_ascii=False, indent=2, default=str)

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
