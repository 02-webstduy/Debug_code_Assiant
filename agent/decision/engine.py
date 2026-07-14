from agent.models.action import Action
from agent.models.state import AgentState


class DecisionEngine:
    """Chooses the next action.

    MVP note:
    This class is intentionally rule-based for now so the agent loop can run.
    Later, replace the rules inside decide() with one LLM call that returns an
    Action. Keep all LLM access inside this module.
    """

    def decide(self, state: AgentState) -> Action:
        #这里not .has_action(state, "parse_error") 是为了防止重复解析错误,历史中没调用过这个action。
        if state.current_error and not self._has_action(state, "parse_error"):
            return Action(
                type="parse_error",
                params={"text": state.current_error},
                reason="Parse the provided error before searching the repo.",
            )

        if not self._has_action(state, "search"):
            return Action(
                type="search",
                params={"query": self._guess_search_query(state.task)},
                reason="Find files related to the user's task.",
            )

        if not self._has_action(state, "read"):
            path = self._first_search_match(state)
            if path:
                return Action(
                    type="read",
                    params={"path": path},
                    reason="Inspect the most relevant search result.",
                )

        if state.edited_files and not self._has_action(state, "shell"):
            test_command = state.request.config.get("test_command", "pytest")
            return Action(
                type="shell",
                params={"command": test_command},
                reason="Run tests after code edits.",
            )

        return Action(
            type="finish",
            params={"message": self._build_final_message(state)},
            reason="No more rule-based actions are available.",
        )

    def _has_action(self, state: AgentState, action_type: str) -> bool:
        return any(item["action"] == action_type for item in state.history)

    def _guess_search_query(self, task: str) -> str:
        words = [
            word.strip(".,:;!?()[]{}\"'")
            for word in task.split()
            if len(word.strip(".,:;!?()[]{}\"'")) >= 3
        ]
        return words[0] if words else task

    def _first_search_match(self, state: AgentState) -> str | None:
        for item in reversed(state.history):
            if item["action"] != "search":
                continue
            matches = item["result"].get("matches", [])
            if matches:
                return matches[0]["path"]
        return None

    def _build_final_message(self, state: AgentState) -> str:
        lines = [
            "Agent run finished.",
            f"Task: {state.task}",
            f"Steps: {state.current_step}",
        ]
        if state.current_error:
            lines.append(f"Current error: {state.current_error}")
        if state.read_files:
            lines.append("Read files: " + ", ".join(state.read_files.keys()))
        if state.edited_files:
            lines.append("Edited files: " + ", ".join(state.edited_files))
        if state.test_result:
            lines.append(
                f"Test command returned {state.test_result.get('returncode')}."
            )
        return "\n".join(lines)
