from agent.models.action import Action
from agent.models.state import AgentState


class LLMClient:
    """Placeholder for the only future LLM call site."""

    def decide(self, state: AgentState) -> Action:
        raise NotImplementedError("LLM decision is not wired yet.")

