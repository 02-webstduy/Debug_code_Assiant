from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from eval.check.report import build_report
from eval.check.trajectory import run_trajectory_checks
from eval.trace_reader import load_trace


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Evaluate an Agent trace against a case.")
    parser.add_argument("--case", required=True, help="Path to eval case JSON file.")
    parser.add_argument("--trace", required=True, help="Path to Agent trace JSONL file.")
    return parser


def load_case(path: str | Path) -> dict[str, Any]:
    case_path = Path(path)
    with case_path.open("r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise ValueError("Eval case must be a JSON object.")
    return data


def evaluate_case(case_path: str | Path, trace_path: str | Path) -> dict[str, Any]:
    case = load_case(case_path)
    trace = load_trace(trace_path)
    expectations = case.get("expectations", {})
    if not isinstance(expectations, dict):
        expectations = {}
    checks = run_trajectory_checks(trace, expectations)
    return build_report(case, trace, checks)


def main() -> int:
    args = build_parser().parse_args()
    try:
        report = evaluate_case(args.case, args.trace)
    except Exception as exc:
        error_report = {
            "passed": False,
            "overall_score": 0.0,
            "error": f"{type(exc).__name__}: {exc}",
        }
        print(json.dumps(error_report, ensure_ascii=False, indent=2))
        return 1

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
