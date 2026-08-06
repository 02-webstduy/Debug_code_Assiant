import json

from eval.runner import evaluate_case


def test_evaluate_case_returns_report(tmp_path):
    case_path = tmp_path / "case.json"
    trace_path = tmp_path / "trace.jsonl"

    case_path.write_text(
        json.dumps(
            {
                "id": "case-1",
                "name": "Case 1",
                "expectations": {
                    "should_finish": True,
                    "min_steps": 1,
                    "max_steps": 8,
                    "expected_tools": ["read"],
                    "forbidden_tools": ["write"],
                    "must_mention": ["AgentState"],
                },
            }
        ),
        encoding="utf-8",
    )
    trace_path.write_text(
        json.dumps(
            {
                "event": "tool_result",
                "state": {
                    "status": "running",
                    "current_step": 1,
                    "current_observation": {
                        "action": "read",
                        "result": {"ok": True, "path": "agent/models/state.py"},
                    },
                },
            }
        )
        + "\n"
        + json.dumps(
            {
                "event": "finish",
                "state": {
                    "status": "completed",
                    "current_step": 2,
                    "final_answer": "AgentState stores runtime state.",
                },
            }
        ),
        encoding="utf-8",
    )

    report = evaluate_case(case_path, trace_path)

    assert report["case_id"] == "case-1"
    assert report["passed"] is True
    assert report["overall_score"] == 1.0
    assert report["summary"]["tools_used"] == ["read"]


def test_evaluate_case_missing_trace_raises_clear_error(tmp_path):
    case_path = tmp_path / "case.json"
    case_path.write_text(json.dumps({"id": "case-1", "expectations": {}}), encoding="utf-8")

    try:
        evaluate_case(case_path, tmp_path / "missing.jsonl")
    except FileNotFoundError as exc:
        assert "missing.jsonl" in str(exc)
    else:
        raise AssertionError("Expected FileNotFoundError")
