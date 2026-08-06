from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class Trace:
    """Normalized view over one Agent trace JSONL file."""

    path: Path
    events: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def step_count(self) -> int:
        steps = [event.get("step") for event in self.events]
        numeric_steps = [step for step in steps if isinstance(step, int)]
        if numeric_steps:
            return max(numeric_steps)
        return len(self.events)

    def finished(self) -> bool:
        for event in reversed(self.events):
            state = event.get("state") or {}
            if event.get("event") == "finish":
                return state.get("status") == "completed" or state.get("finished") is True
        return False

    def tool_names(self) -> list[str]:
        tools: list[str] = []
        for event in self.events:
            tool = event.get("tool")
            if isinstance(tool, str) and tool and tool not in tools:
                tools.append(tool)
        return tools

    def final_answer(self) -> str | None:
        for event in reversed(self.events):
            state = event.get("state") or {}
            answer = state.get("final_answer")
            if isinstance(answer, str) and answer:
                return answer

            tool_result = state.get("tool_result")
            if isinstance(tool_result, dict):
                message = tool_result.get("message")
                if isinstance(message, str) and message:
                    return message
        return None


def read_jsonl(path: str | Path) -> tuple[list[dict[str, Any]], list[str]]:
    trace_path = Path(path)
    records: list[dict[str, Any]] = []
    warnings: list[str] = []

    with trace_path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            text = line.strip()
            if not text:
                continue
            try:
                record = json.loads(text)
            except json.JSONDecodeError as exc:
                warnings.append(f"Line {line_number}: invalid JSON ({exc.msg}).")
                continue
            if not isinstance(record, dict):
                warnings.append(f"Line {line_number}: expected JSON object.")
                continue
            records.append(record)

    return records, warnings


def load_trace(path: str | Path) -> Trace:
    trace_path = Path(path)
    records, warnings = read_jsonl(trace_path)
    events = [normalize_event(record) for record in records]
    return Trace(path=trace_path, events=events, warnings=warnings)


def normalize_event(raw: dict[str, Any]) -> dict[str, Any]:
    state = raw.get("state")
    if not isinstance(state, dict):
        state = {}

    observation = _extract_observation(state)
    tool = _extract_tool(raw, state, observation)
    result = _extract_result(raw, state, observation)

    return {
        "timestamp": raw.get("timestamp"),
        "event": str(raw.get("event", "state_snapshot")),
        "step": _extract_step(state),
        "tool": tool,
        "tool_result": result,
        "state": state,
        "raw": raw,
    }


def _extract_observation(state: dict[str, Any]) -> dict[str, Any]:
    observation = state.get("current_observation")
    if isinstance(observation, dict):
        return observation

    history = state.get("history")
    if isinstance(history, list) and history:
        latest = history[-1]
        if isinstance(latest, dict):
            return {
                "action": latest.get("action"),
                "result": latest.get("result"),
            }

    tool_result = state.get("tool_result")
    if isinstance(tool_result, dict):
        return {"action": None, "result": tool_result}

    return {}


def _extract_tool(
    raw: dict[str, Any],
    state: dict[str, Any],
    observation: dict[str, Any],
) -> str | None:
    action = observation.get("action")
    if isinstance(action, str) and action:
        return action

    shared = state.get("shared")
    if isinstance(shared, dict):
        last_action = shared.get("last_action")
        if isinstance(last_action, dict):
            action_type = last_action.get("type")
            if isinstance(action_type, str) and action_type:
                return action_type

    tool = raw.get("tool")
    if isinstance(tool, str) and tool:
        return tool
    return None


def _extract_result(
    raw: dict[str, Any],
    state: dict[str, Any],
    observation: dict[str, Any],
) -> dict[str, Any] | None:
    result = observation.get("result")
    if isinstance(result, dict):
        return result

    shared = state.get("shared")
    if isinstance(shared, dict):
        last_result = shared.get("last_tool_result")
        if isinstance(last_result, dict):
            return last_result

    result = raw.get("tool_result")
    if isinstance(result, dict):
        return result
    return None


def _extract_step(state: dict[str, Any]) -> int | None:
    step = state.get("current_step")
    if isinstance(step, int):
        return step
    return None
