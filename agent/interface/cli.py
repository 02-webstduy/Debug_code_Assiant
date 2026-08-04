import argparse
from pathlib import Path

from agent.agent import Agent
from agent.models.request import AgentRequest
from agent.models.state import AgentState

#命令行参数解析器，定义了可以接收的命令行参数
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
    args = build_parser().parse_args([
        "--task","Debug this Python code:",
        "--repo","./error/",
        "--error-file","./error/error.log",
        "--test-command","pytest",
           ])
    repo_path = Path(args.repo).resolve()

    content = {"test_command": args.test_command}
    if args.error_file:
        #字典类型新增参数
        content["error"] = Path(args.error_file).read_text(encoding="utf-8")

    request = AgentRequest(
        task=args.task,
        repo_path=repo_path,
        content=content,
    )
    state = Agent(repo_path=repo_path).run(request)

    #print(state.final_answer or "Agent finished without a final answer.")
    return 0



