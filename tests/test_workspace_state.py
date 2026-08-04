from agent.models.request import AgentRequest
from agent.models.state import AgentState
from agent.workspace.manager import WorkspaceManager


def test_agent_state_prompt_context_includes_repository(tmp_path):
    source = tmp_path / "main.py"
    source.write_text("print('hello')\n", encoding="utf-8")

    workspace = WorkspaceManager(tmp_path).initialize()
    state = AgentState.from_request(AgentRequest(task="debug", repo_path=tmp_path))
    state.workspace.repository = workspace.repository

    context = state.get_prompt_context()

    repository = context["workspace"]["repository"]
    assert repository["total_files"] == 1
    assert repository["files"][0]["relative_path"] == "main.py"
