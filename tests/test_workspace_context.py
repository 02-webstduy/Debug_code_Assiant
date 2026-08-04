from agent.workspace.context import ContextBuilder
from agent.workspace.manager import WorkspaceManager


def test_context_builder_outputs_compact_repository_context(tmp_path):
    for index in range(3):
        path = tmp_path / f"file_{index}.py"
        path.write_text("print('hello')\n", encoding="utf-8")

    workspace = WorkspaceManager(tmp_path).initialize()
    context = ContextBuilder.build_workspace_context(workspace, max_files=2)

    assert context["initialized"] is True
    repository = context["repository"]
    assert repository["total_files"] == 3
    assert len(repository["files"]) == 2
    assert repository["files"][0] == {
        "relative_path": "file_0.py",
        "language": "Python",
        "size": 15,
    }
