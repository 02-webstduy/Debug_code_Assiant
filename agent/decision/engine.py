from __future__ import annotations

import json

from agent.llm.client import LLMClient
from agent.models.action import Action
from agent.models.state import AgentState
from agent.prompt.build_prompt import Prompt


VALID_ACTION_TYPES = {
    "search",
    "read",
    "write",
    "shell",
    "parse_error",
    "git_status",
    "finish",
}


class DecisionEngine:
    """Choose the next action from the current agent state."""

    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self.llm_client = llm_client or LLMClient()

    def decide(self, state: AgentState) -> Action:
        messages = Prompt(state).build_messages("decision")
        response = self.llm_client.chat(messages, temperature=0.5)
        if not response.ok:
            return Action(
                type="finish",
                params={"message": self._build_final_message(state)},
                reason=response.error or "LLM call failed.",
            )

        parsed = self._parse_action(response.content, state)
        print(parsed)
        return parsed

    def _parse_action(self, content: str, state: AgentState) -> Action:
        text = self._strip_code_fences(content)
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return Action(
                type="finish",
                params={"message": self._build_final_message(state)},
                reason="LLM output was not valid JSON.",
            )

        if not isinstance(data, dict):
            return Action(
                type="finish",
                params={"message": self._build_final_message(state)},
                reason="LLM output must be a JSON object.",
            )
        #json.loads后就直接是字典类型了，使用get方法来查找值
        action_type = str(data.get("type", "finish"))
        if action_type not in VALID_ACTION_TYPES:
            return Action(
                type="finish",
                params={"message": self._build_final_message(state)},
                reason=f"Unknown action type: {action_type}",
            )

        params = data.get("params", {})
        if not isinstance(params, dict):
            params = {}

        reason = data.get("reason", "")
        if not isinstance(reason, str):
            reason = str(reason)

        return Action(type=action_type, params=params, reason=reason)

    def _strip_code_fences(self, content: str) -> str:
        text = content.strip()
        if text.startswith("```") and text.endswith("```"):
            lines = text.splitlines()
            if len(lines) >= 3:
                return "\n".join(lines[1:-1]).strip()
        return text

    def _build_final_message(self, state: AgentState) -> str:
        context = state.get_prompt_context()
        workspace = context["workspace"]
        lines = [
            "Agent run finished.",
            f"Task: {context['task']}",
            f"Status: {context['status']}",
            f"Steps: {context['current_step']}",
        ]
        if context["current_goal"]:
            lines.append(f"Current goal: {context['current_goal']}")
        if context["current_error"]:
            lines.append(f"Current error: {context['current_error']}")
        if workspace["read_files"]:
            lines.append("Read files: " + ", ".join(workspace["read_files"]))
        if workspace["edited_files"]:
            lines.append("Edited files: " + ", ".join(workspace["edited_files"]))
        test_result = workspace["test_result"]
        if test_result:
            lines.append(f"Test command returned {test_result.get('returncode')}.")
        return "\n".join(lines)
