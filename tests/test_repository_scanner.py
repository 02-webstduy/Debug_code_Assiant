import shutil
import subprocess

import pytest

from agent.workspace.repository.scanner import RepositoryScanner


def test_scan_collects_basic_file_metadata(tmp_path):
    source = tmp_path / "src" / "main.py"
    source.parent.mkdir()
    source.write_text("print('hello')\n", encoding="utf-8")
    config = tmp_path / "config.json"
    config.write_text("{}\n", encoding="utf-8")

    info = RepositoryScanner().scan(tmp_path)

    assert info.root_path == tmp_path.resolve()
    assert info.total_files == 2
    assert info.total_size == source.stat().st_size + config.stat().st_size

    files = {file.relative_path: file for file in info.files}
    assert files["src/main.py"].filename == "main.py"
    assert files["src/main.py"].extension == ".py"
    assert files["src/main.py"].language == "Python"
    assert files["config.json"].language == "JSON"


def test_scan_ignores_common_generated_directories(tmp_path):
    keep = tmp_path / "app.py"
    keep.write_text("print('keep')\n", encoding="utf-8")
    ignored = tmp_path / "node_modules" / "package" / "index.js"
    ignored.parent.mkdir(parents=True)
    ignored.write_text("console.log('ignore')\n", encoding="utf-8")
    cache = tmp_path / "__pycache__" / "app.cpython-312.pyc"
    cache.parent.mkdir()
    cache.write_bytes(b"compiled")

    info = RepositoryScanner().scan(tmp_path)

    assert [file.relative_path for file in info.files] == ["app.py"]


def test_git_repository_scan_uses_tracked_files(tmp_path):
    if shutil.which("git") is None:
        pytest.skip("git is not installed")

    tracked = tmp_path / "tracked.py"
    tracked.write_text("print('tracked')\n", encoding="utf-8")
    untracked = tmp_path / "untracked.py"
    untracked.write_text("print('untracked')\n", encoding="utf-8")

    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True, text=True)
    subprocess.run(["git", "add", "tracked.py"], cwd=tmp_path, check=True, capture_output=True, text=True)

    info = RepositoryScanner().scan(tmp_path)

    assert info.is_git_repo is True
    assert [file.relative_path for file in info.files] == ["tracked.py"]
