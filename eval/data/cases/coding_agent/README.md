# Tiny Coding Agent Cases

This directory contains 10 small Eval cases for the local `error/coding_agent_dataset/` tasks.

Each JSON file describes:

- the task given to the Agent;
- the dataset repo path;
- simple trajectory expectations;
- final-answer keywords;
- a human-readable answer template.

This is intentionally not SWE-bench. It is a tiny dataset for demonstrating the current Coding Agent loop: read the error, inspect code, identify the bug, explain the fix, and later verify with tests.
