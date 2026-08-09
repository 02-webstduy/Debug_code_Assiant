from agent.models.state import AgentState


class Agenttrace:
    """Agent trace log."""
    def __init__(self, state: AgentState):
        self.state = state

    def model_log(self):
        """Log model actions."""

