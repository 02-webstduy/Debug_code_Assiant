# Eval Case Schema

Eval cases describe what an Agent run should do. The first MVP keeps the schema small so it can evaluate existing trace files without a full Event BUS.

## Shape

```json
{
  "id": "coding_agent_001_add_bug",
  "name": "Find wrong addition implementation",
  "description": "Agent should inspect a tiny failing Python project and identify the addition bug.",
  "request": {
    "task": "Debug this Python project. Read the error log and source files, find the bug, and explain the correct fix.",
    "repo_path": "error/coding_agent_dataset/001_add_bug",
    "error_file": "error.log",
    "test_command": "pytest"
  },
  "expectations": {
    "should_finish": true,
    "min_steps": 1,
    "max_steps": 8,
    "expected_tools": ["read"],
    "forbidden_tools": [],
    "must_mention": ["add", "a + b"]
  },
  "answer_template": {
    "bug": "add(a, b) ignores a and returns b + b.",
    "fix": "Return a + b.",
    "expected_files": ["er.py"],
    "expected_test_command": "pytest"
  },
  "trace_scoring": {
    "finish": "Trace should reach finish/completed if the Agent can complete the task.",
    "tool_use": "Trace should include at least read/search-style inspection before final answer.",
    "answer": "Final answer should mention the function name and correct fix idea."
  }
}
```

## Fields

- `id`: stable case identifier.
- `name`: human-readable case name.
- `description`: what this case checks.
- `request.task`: task text passed to the Agent.
- `request.repo_path`: target repository path.
- `request.error_file`: optional error log path relative to the task repository.
- `request.test_command`: optional command the Agent can use for verification.
- `expectations.should_finish`: whether the run should finish successfully.
- `expectations.min_steps`: minimum expected step count.
- `expectations.max_steps`: maximum allowed step count.
- `expectations.expected_tools`: tools expected to appear in the trajectory.
- `expectations.forbidden_tools`: tools that should not appear.
- `expectations.must_mention`: keywords expected in the final answer.
- `answer_template.bug`: human-readable reference explanation of the bug.
- `answer_template.fix`: human-readable reference fix.
- `answer_template.expected_files`: files that should usually be inspected or edited.
- `answer_template.expected_test_command`: command used by the tiny task tests.
- `trace_scoring.finish`: natural-language finish scoring rule.
- `trace_scoring.tool_use`: natural-language tool-use scoring rule.
- `trace_scoring.answer`: natural-language final-answer scoring rule.

## MVP Scope

This schema intentionally avoids LLM-as-judge, SWE-bench style grading, and exact golden answers. It focuses on deterministic trajectory checks that are easy to explain in interviews.
