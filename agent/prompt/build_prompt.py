import json

from agent.models.action import ACTION_SPECS
from agent.models.state import AgentState


class Prompt:
    """Build prompts for different agent sessions."""

    tools = ACTION_SPECS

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
        {self._format_action_specs()}

        Mandatory editing workflow:
        - You MUST use open_file or read on the exact target file before using edit_file or write.
        - NEVER edit or overwrite an existing file based only on list_files, search results, repository metadata, an error message, or assumptions about its contents.
        - The file content MUST be present in the current task context before any edit. If it has not been read, your next action MUST be open_file or read, not edit_file or write.
        - After an edit fails because the expected text is missing, you MUST reopen the file before retrying. NEVER treat a tool error message as source code.

        Suggested workflow:
        - If you do not know which file to inspect, use list_files or search first.
        - Prefer edit_file for small changes. Use write only when replacing or creating a whole file is necessary.
        - Use shell mainly for tests or diagnostics.
        - Finish only when you have enough evidence.

        If the same error occurs 2 times in a row:
        - Do NOT repeat the same action
        - Summarize what is known
        - Ask the user for clarification
        """

        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt.strip()},
        ]

    def _format_action_specs(self) -> str:
        lines: list[str] = []
        for name, spec in self.tools.items():
            lines.append(f"- {name}")
            lines.append(f"  Use: {spec['description']}")
            lines.append(
                "  Params: "
                + json.dumps(spec["params"], ensure_ascii=False, default=str)
            )
        return "\n".join(lines)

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
