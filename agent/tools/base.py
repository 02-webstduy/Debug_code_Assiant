from abc import ABC, abstractmethod
from typing import Any

from agent.models.state import AgentState


class Tool(ABC):
    """Base class for all tools."""

    @abstractmethod
    def run(self, params: dict[str, Any], state: AgentState) -> dict[str, Any]:
        raise NotImplementedError

