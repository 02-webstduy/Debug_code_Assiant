from __future__ import annotations

from typing import Any

from eval.check.base import CheckResult
from eval.trace_reader import Trace


def check_finished(trace: Trace, expectations: dict[str, Any]) -> CheckResult:
    expected = bool(expectations.get("should_finish", True))
    actual = trace.finished()
    passed = actual is expected
    return CheckResult(
        name="finished",
        passed=passed,
        score=1.0 if passed else 0.0,
        message=(
            "Trace finish status matched expectation."
            if passed
            else f"Expected finished={expected}, got finished={actual}."
        ),
        details={"expected": expected, "actual": actual},
    )


def check_step_bounds(trace: Trace, expectations: dict[str, Any]) -> CheckResult:
    step_count = trace.step_count()
    min_steps = expectations.get("min_steps")
    max_steps = expectations.get("max_steps")

    lower_ok = min_steps is None or step_count >= int(min_steps)
    upper_ok = max_steps is None or step_count <= int(max_steps)
    passed = lower_ok and upper_ok

    return CheckResult(
        name="step_bounds",
        passed=passed,
        score=1.0 if passed else 0.0,
        message=(
            "Step count is within expected bounds."
            if passed
            else f"Step count {step_count} is outside bounds [{min_steps}, {max_steps}]."
        ),
        details={"step_count": step_count, "min_steps": min_steps, "max_steps": max_steps},
    )


def check_expected_tools(trace: Trace, expectations: dict[str, Any]) -> CheckResult:
    expected_tools = list(expectations.get("expected_tools") or [])
    tools_used = trace.tool_names()
    if not expected_tools:
        return CheckResult(
            name="expected_tools",
            passed=True,
            score=1.0,
            message="No expected tools were required.",
            details={"expected_tools": [], "tools_used": tools_used, "missing_tools": []},
        )

    missing = [tool for tool in expected_tools if tool not in tools_used]
    score = (len(expected_tools) - len(missing)) / len(expected_tools)
    passed = not missing
    return CheckResult(
        name="expected_tools",
        passed=passed,
        score=score,
        message=(
            "All expected tools appeared in the trajectory."
            if passed
            else "Some expected tools did not appear in the trajectory."
        ),
        details={
            "expected_tools": expected_tools,
            "tools_used": tools_used,
            "missing_tools": missing,
        },
    )


def check_forbidden_tools(trace: Trace, expectations: dict[str, Any]) -> CheckResult:
    forbidden_tools = list(expectations.get("forbidden_tools") or [])
    tools_used = trace.tool_names()
    violations = [tool for tool in forbidden_tools if tool in tools_used]
    passed = not violations
    return CheckResult(
        name="forbidden_tools",
        passed=passed,
        score=1.0 if passed else 0.0,
        message=(
            "No forbidden tools appeared in the trajectory."
            if passed
            else "Forbidden tools appeared in the trajectory."
        ),
        details={
            "forbidden_tools": forbidden_tools,
            "tools_used": tools_used,
            "violations": violations,
        },
    )


def check_final_answer_mentions(trace: Trace, expectations: dict[str, Any]) -> CheckResult:
    required_keywords = list(expectations.get("must_mention") or [])
    answer = trace.final_answer() or ""
    if not required_keywords:
        return CheckResult(
            name="must_mention",
            passed=True,
            score=1.0,
            message="No final-answer keywords were required.",
            details={"required_keywords": [], "missing_keywords": []},
        )

    lowered_answer = answer.lower()
    missing = [keyword for keyword in required_keywords if keyword.lower() not in lowered_answer]
    score = (len(required_keywords) - len(missing)) / len(required_keywords)
    passed = not missing
    return CheckResult(
        name="must_mention",
        passed=passed,
        score=score,
        message=(
            "Final answer included all required keywords."
            if passed
            else "Final answer missed some required keywords."
        ),
        details={
            "required_keywords": required_keywords,
            "missing_keywords": missing,
            "final_answer": answer,
        },
    )


def run_trajectory_checks(trace: Trace, expectations: dict[str, Any]) -> list[CheckResult]:
    return [
        check_finished(trace, expectations),
        check_step_bounds(trace, expectations),
        check_expected_tools(trace, expectations),
        check_forbidden_tools(trace, expectations),
        check_final_answer_mentions(trace, expectations),
    ]
