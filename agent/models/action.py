from dataclasses import dataclass, field
from typing import Any, Literal


ActionType = Literal[
    "list_files",
    "open_file",
    "search",
    "read",
    "edit_file",
    "write",
    "shell",
    "parse_error",
    "git_status",
    "finish",
]


ACTION_SPECS: dict[str, dict[str, Any]] = {
    "list_files": {
        "description": "List repository files matching an optional glob pattern.",
        "params": {
            "pattern": "optional glob pattern, e.g. '*.py' or 'agent/tools/*.py'",
            "max_results": "optional int, default 50",
        },
    },
    "open_file": {
        "description": "Open a repository file range with line numbers for code inspection.",
        "params": {
            "path": "relative path inside the repository",
            "start_line": "optional 1-based line number, default 1",
            "end_line": "optional 1-based line number, default start_line + 79",
        },
    },
    "search": {
        "description": "Search repository text when you know a symbol, error, or snippet.",
        "params": {"query": "text to search for"},
    },
    "read": {
        "description": "Read a full UTF-8 text file. Prefer open_file for large code files.",
        "params": {"path": "relative path inside the repository"},
    },
    "edit_file": {
        "description": "Replace one exact text block in a file after inspecting enough context.",
        "params": {
            "path": "relative path inside the repository",
            "old_text": "exact text to replace, must appear once",
            "new_text": "replacement text",
        },
    },
    "write": {
        "description": "Create or overwrite a full file. Use only when whole-file writing is needed.",
        "params": {
            "path": "relative path inside the repository",
            "content": "full file content",
        },
    },
    "shell": {
        "description": "Run tests or simple diagnostics from the repository root.",
        "params": {
            "command": "shell command",
            "timeout": "optional timeout seconds",
        },
    },
    "parse_error": {
        "description": "Parse a Python traceback from the current error or provided text.",
        "params": {"text": "optional traceback or failing test output"},
    },
    "git_status": {
        "description": "Inspect git working tree status.",
        "params": {},
    },
    "finish": {
        "description": "Finish when the task is complete or blocked.",
        "params": {"message": "final answer for the user"},
    },
}


@dataclass(slots=True)
class Action:
    """One decision made by the DecisionEngine."""
    #这里params是每一个action执行所需要的的参数，例如read需要指定filename
    type: str
    params: dict[str, Any] = field(default_factory=dict)
    reason: str = ""


