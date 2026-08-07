import argparse
import io
from types import SimpleNamespace

import pytest

from agent.interface import cli
from agent.interface.cli import build_request
from agent.interface.terminal import TerminalIO


class TTYInput(io.StringIO):
    def isatty(self):
        return True


class InterruptingInput(TTYInput):
    def readline(self, *args, **kwargs):
        raise KeyboardInterrupt


class FakeAgent:
    requests = []

    def __init__(self, repo_path):
        self.repo_path = repo_path

    def run(self, request):
        self.requests.append(request)
        return SimpleNamespace(final_answer="done")


@pytest.fixture(autouse=True)
def reset_fake_agent():
    FakeAgent.requests = []


def build_args(repo_path, error_file=None):
    return argparse.Namespace(
        task="debug",
        repo=str(repo_path),
        error_file=error_file,
        test_command="pytest test_er.py",
    )


def build_terminal(stdin):
    return TerminalIO(stdin=stdin, stdout=io.StringIO(), stderr=io.StringIO())


def test_build_request_reads_error_file_relative_to_repo(tmp_path):
    error_file = tmp_path / "error.log"
    error_file.write_text("AssertionError: expected 5\n", encoding="utf-8")

    request = build_request(build_args(tmp_path, "error.log"))

    assert request.repo_path == tmp_path.resolve()
    assert request.initial_error == "AssertionError: expected 5\n"
    assert request.test_command == "pytest test_er.py"


def test_build_request_without_error_file(tmp_path):
    request = build_request(build_args(tmp_path))

    assert request.initial_error is None


def test_build_request_rejects_missing_error_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        build_request(build_args(tmp_path, "missing.log"))


def test_explicit_task_uses_automation_mode(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "Agent", FakeAgent)
    terminal = build_terminal(TTYInput("input must not be read\n"))

    exit_code = cli.main(
        ["--task", "  inspect repository  ", "--repo", str(tmp_path)],
        terminal=terminal,
    )

    assert exit_code == 0
    assert FakeAgent.requests[0].task == "inspect repository"
    assert terminal.stdin.tell() == 0
    assert terminal.stdout.getvalue() == "done\n"


def test_interactive_mode_prompts_only_for_task(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli, "Agent", FakeAgent)
    terminal = build_terminal(TTYInput("fix failing tests\n"))

    exit_code = cli.main([], terminal=terminal)

    request = FakeAgent.requests[0]
    assert exit_code == 0
    assert request.task == "fix failing tests"
    assert request.repo_path == tmp_path.resolve()
    assert request.test_command == "pytest"
    assert request.initial_error is None
    assert terminal.stdout.getvalue() == (
        f"Coding Assistant\nRepository: {tmp_path.resolve()}\n"
        "Test command: pytest\n\nTask > \nRunning task...\ndone\n"
    )


def test_interactive_mode_keeps_explicit_defaults(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "Agent", FakeAgent)
    terminal = build_terminal(TTYInput("debug parser\n"))

    cli.main(
        ["--repo", str(tmp_path), "--test-command", "pytest -q tests/parser"],
        terminal=terminal,
    )

    request = FakeAgent.requests[0]
    assert request.repo_path == tmp_path.resolve()
    assert request.test_command == "pytest -q tests/parser"
    assert terminal.stdout.getvalue().count("Task > ") == 1


def test_interactive_mode_reprompts_after_empty_task(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "Agent", FakeAgent)
    terminal = build_terminal(TTYInput("  \nfix bug\n"))

    cli.main(["--repo", str(tmp_path)], terminal=terminal)

    assert FakeAgent.requests[0].task == "fix bug"
    assert "Please enter a task.\nTask > " in terminal.stdout.getvalue()


def test_interactive_eof_exits_without_running_agent(monkeypatch):
    monkeypatch.setattr(cli, "Agent", FakeAgent)
    terminal = build_terminal(TTYInput(""))

    exit_code = cli.main([], terminal=terminal)

    assert exit_code == 0
    assert FakeAgent.requests == []


def test_interactive_keyboard_interrupt_returns_130(monkeypatch):
    monkeypatch.setattr(cli, "Agent", FakeAgent)
    terminal = build_terminal(InterruptingInput())

    exit_code = cli.main([], terminal=terminal)

    assert exit_code == 130
    assert FakeAgent.requests == []
    assert terminal.stderr.getvalue() == "Cancelled.\n"


def test_missing_task_in_non_interactive_mode_fails_fast():
    terminal = build_terminal(io.StringIO(""))

    with pytest.raises(SystemExit) as exc_info:
        cli.main([], terminal=terminal)

    assert exc_info.value.code == 2


def test_explicit_empty_task_is_rejected():
    terminal = build_terminal(io.StringIO(""))

    with pytest.raises(SystemExit) as exc_info:
        cli.main(["--task", "  "], terminal=terminal)

    assert exc_info.value.code == 2
