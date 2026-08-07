import json

from agent.models.request import AgentRequest
from agent.models.state import AgentState
from agent.workspace.manager import WorkspaceManager


def test_agent_state_uses_explicit_request_input(tmp_path):
    request = AgentRequest(
        task="debug",
        repo_path=tmp_path,
        initial_error="AssertionError: expected 5",
        test_command="pytest test_er.py",
    )

    state = AgentState.from_request(request)
    context = state.get_prompt_context()

    assert state.current_error == "AssertionError: expected 5"
    assert state.current_goal == "Parse the initial error and locate the failing code."
    assert context["input"] == {
        "initial_error": "AssertionError: expected 5",
        "test_command": "pytest test_er.py",
    }


def test_agent_state_without_initial_error_collects_context(tmp_path):
    state = AgentState.from_request(AgentRequest(task="debug", repo_path=tmp_path))

    assert state.current_error is None
    assert state.current_goal == "Collect enough context to choose the first action."
    assert state.get_prompt_context()["input"] == {
        "initial_error": None,
        "test_command": "pytest",
    }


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


def test_agent_state_trace_context_keeps_workspace_compact(tmp_path):
    state = AgentState.from_request(AgentRequest(task="debug", repo_path=tmp_path))
    state.workspace.read_files["main.py"] = "print('hello')\n"
    state.workspace.test_result = {"ok": True, "stdout": "x" * 1300}
    state.current_observation = {
        "action": "shell",
        "result": {"ok": True, "stdout": "y" * 1300},
    }
    state.shared["last_action"] = {"type": "shell", "params": {}, "reason": "run tests"}
    state.shared["last_tool_result"] = {"ok": True, "stdout": "z" * 1300}
    state.shared["last_llm_response"] = "large raw model output"

    trace = state.to_trace_dict()

    assert trace["workspace"]["read_files"] == ["main.py"]
    assert "print('hello')" not in json.dumps(trace, ensure_ascii=False)
    assert trace["workspace"]["test_result"]["stdout"].endswith("\n...[truncated]")
    assert trace["current_observation"]["result"]["stdout"].endswith("\n...[truncated]")
    assert trace["shared"]["last_action"]["type"] == "shell"
    assert trace["shared"]["last_tool_result"]["stdout"].endswith("\n...[truncated]")
    assert "last_llm_response" not in trace["shared"]


def test_agent_state_logger_writes_trace_snapshot(tmp_path):
    log_file = tmp_path / "trace.jsonl"
    state = AgentState.from_request(AgentRequest(task="debug", repo_path=tmp_path))
    state.workspace.read_files["main.py"] = "print('hello')\n"

    state.logger(log_file, event="tool_result")

    record = json.loads(log_file.read_text(encoding="utf-8"))
    assert record["event"] == "tool_result"
    assert record["state"]["workspace"]["read_files"] == ["main.py"]
