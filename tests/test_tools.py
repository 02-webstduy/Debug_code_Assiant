from agent.dispatcher.dispatcher import ToolDispatcher
from agent.models.action import Action
from agent.models.request import AgentRequest
from agent.models.state import AgentState
from agent.prompt.build_prompt import Prompt
from agent.tools.edit_file import EditFileTool
from agent.tools.error_parser import ErrorParserTool
from agent.tools.list_files import ListFilesTool
from agent.tools.open_file import OpenFileTool
from agent.workspace.manager import WorkspaceManager


def build_state(repo_path):
    workspace = WorkspaceManager(repo_path).initialize()
    state = AgentState.from_request(AgentRequest(task="debug", repo_path=repo_path))
    state.workspace.repository = workspace.repository
    return state


def test_list_files_filters_by_pattern(tmp_path):
    (tmp_path / "main.py").write_text("print('hello')\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("# demo\n", encoding="utf-8")
    state = build_state(tmp_path)

    result = ListFilesTool().run({"pattern": "*.py"}, state)

    assert result["ok"] is True
    assert result["files"] == [
        {"path": "main.py", "language": "Python", "size": 15}
    ]
    assert result["truncated"] is False


def test_list_files_truncates_results(tmp_path):
    for index in range(3):
        (tmp_path / f"file_{index}.py").write_text("print('hello')\n", encoding="utf-8")
    state = build_state(tmp_path)

    result = ListFilesTool().run({"pattern": "*.py", "max_results": 2}, state)

    assert result["ok"] is True
    assert len(result["files"]) == 2
    assert result["truncated"] is True


def test_open_file_returns_numbered_line_range(tmp_path):
    source = tmp_path / "main.py"
    source.write_text("a = 1\nb = 2\nc = 3\n", encoding="utf-8")
    state = build_state(tmp_path)

    result = OpenFileTool().run(
        {"path": "main.py", "start_line": 2, "end_line": 3}, state
    )

    assert result == {
        "ok": True,
        "path": "main.py",
        "start_line": 2,
        "end_line": 3,
        "total_lines": 3,
        "content": "2  b = 2\n3  c = 3",
    }


def test_open_file_clamps_line_range(tmp_path):
    source = tmp_path / "main.py"
    source.write_text("a = 1\nb = 2\n", encoding="utf-8")
    state = build_state(tmp_path)

    result = OpenFileTool().run(
        {"path": "main.py", "start_line": -10, "end_line": 99}, state
    )

    assert result["ok"] is True
    assert result["start_line"] == 1
    assert result["end_line"] == 2
    assert result["content"] == "1  a = 1\n2  b = 2"


def test_open_file_rejects_path_escape(tmp_path):
    outside = tmp_path.parent / "secret.txt"
    outside.write_text("secret\n", encoding="utf-8")
    state = build_state(tmp_path)

    result = OpenFileTool().run({"path": "../secret.txt"}, state)

    assert result["ok"] is False
    assert result["error"] == "Path escapes repo."


def test_edit_file_replaces_exact_text_once(tmp_path):
    source = tmp_path / "main.py"
    source.write_text("name = 'old'\n", encoding="utf-8")
    state = build_state(tmp_path)
    state.workspace.read_files["main.py"] = "1  name = 'old'"

    result = EditFileTool().run(
        {"path": "main.py", "old_text": "old", "new_text": "new"}, state
    )

    assert result["ok"] is True
    assert result["replacements"] == 1
    assert source.read_text(encoding="utf-8") == "name = 'new'\n"


def test_edit_file_fails_when_old_text_missing(tmp_path):
    source = tmp_path / "main.py"
    source.write_text("name = 'old'\n", encoding="utf-8")
    state = build_state(tmp_path)
    state.workspace.read_files["main.py"] = "1  name = 'old'"

    result = EditFileTool().run(
        {"path": "main.py", "old_text": "missing", "new_text": "new"}, state
    )

    assert result == {"ok": False, "error": "old_text was not found."}
    assert source.read_text(encoding="utf-8") == "name = 'old'\n"


def test_edit_file_fails_when_old_text_appears_multiple_times(tmp_path):
    source = tmp_path / "main.py"
    source.write_text("value = 1\nvalue = 1\n", encoding="utf-8")
    state = build_state(tmp_path)
    state.workspace.read_files["main.py"] = "1  value = 1\n2  value = 1"

    result = EditFileTool().run(
        {"path": "main.py", "old_text": "value", "new_text": "item"}, state
    )

    assert result == {"ok": False, "error": "old_text appears multiple times."}
    assert source.read_text(encoding="utf-8") == "value = 1\nvalue = 1\n"


def test_edit_file_rejects_path_escape(tmp_path):
    outside = tmp_path.parent / "secret.txt"
    outside.write_text("secret\n", encoding="utf-8")
    state = build_state(tmp_path)

    result = EditFileTool().run(
        {"path": "../secret.txt", "old_text": "secret", "new_text": "public"}, state
    )

    assert result["ok"] is False
    assert result["error"] == "Path escapes repo."
    assert outside.read_text(encoding="utf-8") == "secret\n"


def test_edit_file_rejects_unopened_file(tmp_path):
    source = tmp_path / "main.py"
    source.write_text("name = 'old'\n", encoding="utf-8")
    state = build_state(tmp_path)

    result = EditFileTool().run(
        {"path": "main.py", "old_text": "old", "new_text": "new"}, state
    )

    assert result["ok"] is False
    assert result["error"] == (
        "main.py has not been opened in this task yet. "
        "Use open_file or read before edit_file."
    )
    assert source.read_text(encoding="utf-8") == "name = 'old'\n"


def test_dispatcher_updates_state_for_open_file_and_edit_file(tmp_path):
    source = tmp_path / "main.py"
    source.write_text("name = 'old'\n", encoding="utf-8")
    state = build_state(tmp_path)
    dispatcher = ToolDispatcher()

    dispatcher.dispatch(
        Action(
            type="open_file",
            params={"path": "main.py", "start_line": 1, "end_line": 1},
        ),
        state,
    )
    assert state.workspace.current_file == "main.py"
    assert state.workspace.read_files["main.py"] == "1  name = 'old'"

    dispatcher.dispatch(
        Action(
            type="edit_file",
            params={"path": "main.py", "old_text": "old", "new_text": "new"},
        ),
        state,
    )
    assert state.workspace.modified is True
    assert state.workspace.edited_files == ["main.py"]


def test_dispatcher_updates_state_for_list_files(tmp_path):
    (tmp_path / "main.py").write_text("print('hello')\n", encoding="utf-8")
    state = build_state(tmp_path)

    ToolDispatcher().dispatch(Action(type="list_files", params={"pattern": "*.py"}), state)

    assert state.workspace.search_results == [
        {"path": "main.py", "language": "Python", "size": 15}
    ]


def test_error_parser_accepts_documented_text_param(tmp_path):
    state = build_state(tmp_path)

    result = ErrorParserTool().run(
        {"text": 'Traceback\n  File "er.py", line 2, in add\nAssertionError'},
        state,
    )

    assert result["ok"] is True
    assert result["summary"] == "AssertionError"
    assert result["frames"] == [{"file": "er.py", "line": 2, "function": "add"}]


def test_error_parser_keeps_error_param_compatibility(tmp_path):
    state = build_state(tmp_path)

    result = ErrorParserTool().run({"error": "ValueError: invalid value"}, state)

    assert result["ok"] is True
    assert result["summary"] == "ValueError: invalid value"


def test_prompt_describes_new_tool_params(tmp_path):
    (tmp_path / "main.py").write_text("print('hello')\n", encoding="utf-8")
    state = build_state(tmp_path)

    messages = Prompt(state).build_messages("decision")
    prompt = messages[1]["content"]

    assert "list_files" in prompt
    assert "open_file" in prompt
    assert "edit_file" in prompt
    assert "pattern" in prompt
    assert "start_line" in prompt
    assert "end_line" in prompt
    assert "old_text" in prompt
    assert "new_text" in prompt
    assert "You MUST use open_file or read on the exact target file" in prompt
    assert "NEVER treat a tool error message as source code" in prompt
    assert '"text": "optional traceback or failing test output"' in prompt
