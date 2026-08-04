from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Iterable

from agent.workspace.repository.models import FileInfo, RepositoryInfo


class RepositoryScanner:
    """Collect minimal repository metadata for workspace initialization."""

    IGNORED_DIRS = {
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".idea",
        "node_modules",
        "dist",
        "build",
    }

    LANGUAGE_BY_EXTENSION = {
        ".py": "Python",
        ".js": "JavaScript",
        ".jsx": "JavaScript",
        ".ts": "TypeScript",
        ".tsx": "TypeScript",
        ".java": "Java",
        ".go": "Go",
        ".rb": "Ruby",
        ".rs": "Rust",
        ".php": "PHP",
        ".cs": "C#",
        ".cpp": "C++",
        ".cc": "C++",
        ".cxx": "C++",
        ".c": "C",
        ".h": "C/C++ Header",
        ".hpp": "C++ Header",
        ".html": "HTML",
        ".css": "CSS",
        ".json": "JSON",
        ".yaml": "YAML",
        ".yml": "YAML",
        ".toml": "TOML",
        ".md": "Markdown",
        ".sh": "Shell",
        ".bash": "Shell",
        ".sql": "SQL",
    }

    def scan(self, repo_path: str | Path) -> RepositoryInfo:
        root_path = Path(repo_path).resolve()
        if not root_path.exists():
            raise FileNotFoundError(f"Repository path does not exist: {root_path}")
        if not root_path.is_dir():
            raise NotADirectoryError(f"Repository path is not a directory: {root_path}")

        is_git_repo = self._is_git_repo(root_path)
        files = [
            self._build_file_info(path, root_path)
            for path in self._iter_repository_files(root_path, is_git_repo)
            if self._should_include(path, root_path)
        ]
        files.sort(key=lambda file: file.relative_path)

        return RepositoryInfo(
            root_path=root_path,
            total_files=len(files),
            total_size=sum(file.size for file in files),
            files=files,
            is_git_repo=is_git_repo,
        )

    def _iter_repository_files(self, root_path: Path, is_git_repo: bool) -> Iterable[Path]:
        if is_git_repo:
            completed = subprocess.run(
                ["git", "ls-files"],
                cwd=root_path,
                capture_output=True,
                text=True,
                check=False,
            )
            if completed.returncode == 0:
                for line in completed.stdout.splitlines():
                    if line.strip():
                        yield root_path / line.strip()
                return

        for path in root_path.rglob("*"):
            if path.is_file():
                yield path

    def _is_git_repo(self, root_path: Path) -> bool:
        if not (root_path / ".git").exists():
            return False

        completed = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=root_path,
            capture_output=True,
            text=True,
            check=False,
        )
        return completed.returncode == 0 and completed.stdout.strip() == "true"

    def _should_include(self, path: Path, root_path: Path) -> bool:
        try:
            relative = path.resolve().relative_to(root_path)
        except ValueError:
            return False

        if any(part in self.IGNORED_DIRS for part in relative.parts):
            return False
        if path.suffix == ".pyc":
            return False
        return path.is_file()

    def _build_file_info(self, path: Path, root_path: Path) -> FileInfo:
        resolved_path = path.resolve()
        relative_path = resolved_path.relative_to(root_path).as_posix()
        extension = resolved_path.suffix.lower()
        return FileInfo(
            path=resolved_path,
            relative_path=relative_path,
            filename=resolved_path.name,
            extension=extension,
            language=self._detect_language(extension),
            size=resolved_path.stat().st_size,
        )

    def _detect_language(self, extension: str) -> str:
        if not extension:
            return "Unknown"
        return self.LANGUAGE_BY_EXTENSION.get(extension.lower(), "Unknown")
