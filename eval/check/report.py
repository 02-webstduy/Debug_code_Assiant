from __future__ import annotations

from typing import Any

from eval.check.base import CheckResult
from eval.check.metrics import overall_score, passed
from eval.trace_reader import Trace


def build_report(
    case: dict[str, Any],
    trace: Trace,
    checks: list[CheckResult],
) -> dict[str, Any]:
    return {
        "case_id": case.get("id", "unknown"),
        "case_name": case.get("name", "unknown"),
        "trace_path": str(trace.path),
        "overall_score": overall_score(checks),
        "passed": passed(checks),
        "checks": [check.to_dict() for check in checks],
        "summary": {
            "steps": trace.step_count(),
            "tools_used": trace.tool_names(),
            "finished": trace.finished(),
            "warnings": trace.warnings,
        },
    }
