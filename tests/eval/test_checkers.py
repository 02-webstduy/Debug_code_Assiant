from eval.check.metrics import overall_score
from eval.check.trajectory import (
    check_expected_tools,
    check_final_answer_mentions,
    check_finished,
    check_forbidden_tools,
    check_step_bounds,
)
from eval.trace_reader import Trace


def make_trace(events):
    return Trace(path="trace.jsonl", events=events, warnings=[])


def test_finished_check_passes_when_completed():
    trace = make_trace([
        {"event": "finish", "state": {"status": "completed", "current_step": 2}}
    ])

    result = check_finished(trace, {"should_finish": True})

    assert result.passed is True
    assert result.score == 1.0


def test_step_bounds_fails_when_too_many_steps():
    trace = make_trace([
        {"event": "finish", "state": {"status": "failed", "current_step": 9}, "step": 9}
    ])

    result = check_step_bounds(trace, {"min_steps": 1, "max_steps": 8})

    assert result.passed is False
    assert result.score == 0.0


def test_expected_tools_scores_partial_coverage():
    trace = make_trace([
        {"event": "tool_result", "tool": "search", "step": 1, "state": {"current_step": 1}}
    ])

    result = check_expected_tools(trace, {"expected_tools": ["search", "read"]})

    assert result.passed is False
    assert result.score == 0.5
    assert result.details["missing_tools"] == ["read"]


def test_forbidden_tools_fails_on_violation():
    trace = make_trace([
        {"event": "tool_result", "tool": "write", "step": 1, "state": {"current_step": 1}}
    ])

    result = check_forbidden_tools(trace, {"forbidden_tools": ["write"]})

    assert result.passed is False
    assert result.details["violations"] == ["write"]


def test_final_answer_mentions_keywords():
    trace = make_trace([
        {
            "event": "finish",
            "step": 2,
            "state": {
                "status": "completed",
                "current_step": 2,
                "final_answer": "AgentState stores runtime state.",
            },
        }
    ])

    result = check_final_answer_mentions(trace, {"must_mention": ["AgentState", "state"]})

    assert result.passed is True
    assert result.score == 1.0


def test_overall_score_uses_weights():
    trace = make_trace([
        {
            "event": "finish",
            "step": 2,
            "state": {
                "status": "completed",
                "current_step": 2,
                "final_answer": "AgentState stores runtime state.",
            },
        }
    ])
    checks = [
        check_finished(trace, {"should_finish": True}),
        check_step_bounds(trace, {"min_steps": 1, "max_steps": 8}),
    ]

    assert overall_score(checks) == 1.0
