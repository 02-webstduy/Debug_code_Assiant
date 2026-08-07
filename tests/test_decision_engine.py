from agent.decision.engine import DecisionEngine
from agent.llm.client import LLMResponse
from agent.models.request import AgentRequest
from agent.models.state import AgentState


class FakeLLMClient:
    def chat(self, messages, temperature):
        return LLMResponse(
            ok=True,
            content='{"type": "finish", "params": {"message": "done"}}',
        )


def test_decision_engine_does_not_print_action(tmp_path, capsys):
    state = AgentState.from_request(AgentRequest(task="debug", repo_path=tmp_path))

    action = DecisionEngine(llm_client=FakeLLMClient()).decide(state)

    assert action.type == "finish"
    assert action.params == {"message": "done"}
    assert capsys.readouterr().out == ""
