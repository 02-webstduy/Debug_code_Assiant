from agent.workspace.manager import WorkspaceManager


def test_workspace_manager_initializes_workspace(tmp_path):
    source = tmp_path / "main.py"
    source.write_text("print('hello')\n", encoding="utf-8")

    manager = WorkspaceManager(tmp_path)
    workspace = manager.initialize()

    assert workspace.initialized is True
    assert workspace.root_path == tmp_path.resolve()
    assert manager.workspace is workspace
    assert workspace.repository.total_files == 1
    assert workspace.repository.files[0].relative_path == "main.py"
