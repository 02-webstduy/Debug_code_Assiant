from __future__ import annotations

import sys
from pathlib import Path
from typing import TextIO


class TerminalIO:
    """Handles terminal input and output for one interactive task."""

    def __init__(
        self,
        stdin: TextIO | None = None,
        stdout: TextIO | None = None,
        stderr: TextIO | None = None,
    ) -> None:
        self.stdin = stdin or sys.stdin
        self.stdout = stdout or sys.stdout
        self.stderr = stderr or sys.stderr

    def is_interactive(self) -> bool:
        return self.stdin.isatty()

    def prompt_task(self, repo_path: Path, test_command: str) -> str | None:
        self._write(self.stdout, "Coding Assistant\n")
        self._write(self.stdout, f"Repository: {repo_path}\n")
        self._write(self.stdout, f"Test command: {test_command}\n\n")

        while True:
            self._write(self.stdout, "Task > ")
            line = self.stdin.readline()
            if line == "":
                return None

            task = line.strip()
            if task:
                return task

            self._write(self.stdout, "Please enter a task.\n")

    def show_running(self) -> None:
        self._write(self.stdout, "\nRunning task...\n")

    def show_result(self, result: str) -> None:
        self._write(self.stdout, result + "\n")

    def show_cancelled(self) -> None:
        self._write(self.stderr, "Cancelled.\n")

    def _write(self, stream: TextIO, text: str) -> None:
        stream.write(text)
        stream.flush()
