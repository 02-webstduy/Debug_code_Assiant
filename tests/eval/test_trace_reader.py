import json

from eval.trace_reader import load_trace, normalize_event, read_jsonl


def test_read_jsonl_skips_invalid_lines(tmp_path):
    trace_path = tmp_path / "trace.jsonl"
    trace_path.write_text(
        '{"event": "run_start", "state": {}}\n'
        'not json\n'
        '[1, 2, 3]\n',
        encoding="utf-8",
    )

    records, warnings = read_jsonl(trace_path)

    assert len(records) == 1
    assert records[0]["event"] == "run_start"
    assert len(warnings) == 2


def test_normalize_current_state_snapshot_extracts_tool():
    raw = {
        "timestamp": "2026-08-05T00:00:00+00:00",
        "event": "tool_result",
        "state": {
            "current_step": 2,
            "current_observation": {
                "action": "read",
                "result": {"ok": True, "path": "agent/models/state.py"},
            },
        },
    }

    event = normalize_event(raw)

    assert event["event"] == "tool_result"
    assert event["step"] == 2
    assert event["tool"] == "read"
    assert event["tool_result"] == {"ok": True, "path": "agent/models/state.py"}


def test_normalize_falls_back_to_shared_last_tool_result():
    raw = {
        "timestamp": "2026-08-05T00:00:00+00:00",
        "event": "tool_result",
        "state": {
            "current_step": 1,
            "current_observation": None,
            "shared": {
                "last_action": {"type": "search", "params": {}, "reason": "locate code"},
                "last_tool_result": {"ok": True, "matches": []},
            },
        },
    }

    event = normalize_event(raw)

    assert event["event"] == "tool_result"
    assert event["step"] == 1
    assert event["tool"] == "search"
    assert event["tool_result"] == {"ok": True, "matches": []}


def test_load_trace_supports_old_history_shape(tmp_path):
    trace_path = tmp_path / "old_trace.jsonl"
    record = {
        "timestamp": "2026-07-24T00:00:00+00:00",
        "event": "finish",
        "state": {
            "current_step": 1,
            "finished": True,
            "final_answer": "AgentState summary",
            "history": [
                {
                    "step": 0,
                    "action": "finish",
                    "result": {"ok": True, "message": "AgentState summary"},
                }
            ],
        },
    }
    trace_path.write_text(json.dumps(record) + "\n", encoding="utf-8")

    trace = load_trace(trace_path)

    assert trace.finished() is True
    assert trace.step_count() == 1
    assert trace.tool_names() == ["finish"]
    assert trace.final_answer() == "AgentState summary"


def test_finished_requires_completed_status_for_new_state(tmp_path):
    trace_path = tmp_path / "trace.jsonl"
    records = [
        {
            "event": "finish",
            "state": {
                "status": "failed",
                "current_step": 8,
                "final_answer": "Stopped because max steps reached.",
            },
        }
    ]
    trace_path.write_text("\n".join(json.dumps(record) for record in records), encoding="utf-8")

    trace = load_trace(trace_path)

    assert trace.finished() is False
    assert trace.step_count() == 8
