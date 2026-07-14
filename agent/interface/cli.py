import argparse
from pathlib import Path

from agent.agent import Agent
from agent.models.request import AgentRequest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AI Debug Assistant MVP")
    parser.add_argument("--task", required=True, help="Debugging task description.")
    parser.add_argument(
        "--repo",
        default=".",
        help="Target repository path. Defaults to current directory.",
    )
    parser.add_argument(
        "--error-file",
        help="Optional file containing traceback or failing test output.",
    )
    parser.add_argument(
        "--test-command",
        default="pytest",
        help="Command used after edits. Defaults to pytest.",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    repo_path = Path(args.repo).resolve()

    config = {"test_command": args.test_command}
    if args.error_file:
        config["error"] = Path(args.error_file).read_text(encoding="utf-8")

    request = AgentRequest(
        task=args.task,
        repo_path=repo_path,
        config=config,
    )
    state = Agent().run(request)

    print(state.final_answer or "Agent finished without a final answer.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

