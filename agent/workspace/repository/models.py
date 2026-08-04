from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class FileInfo:
    """Basic metadata for one repository file."""

    path: Path
    relative_path: str
    filename: str
    extension: str
    language: str
    size: int

    def to_dict(self) -> dict[str, object]:
        return {
            "path": str(self.path),
            "relative_path": self.relative_path,
            "filename": self.filename,
            "extension": self.extension,
            "language": self.language,
            "size": self.size,
        }


@dataclass(slots=True)
class RepositoryInfo:
    """Minimal repository snapshot produced during workspace initialization."""

    root_path: Path
    total_files: int
    total_size: int
    files: list[FileInfo] = field(default_factory=list)
    is_git_repo: bool = False

    def to_dict(self) -> dict[str, object]:
        return {
            "root_path": str(self.root_path),
            "total_files": self.total_files,
            "total_size": self.total_size,
            "is_git_repo": self.is_git_repo,
            "files": [file.to_dict() for file in self.files],
        }
