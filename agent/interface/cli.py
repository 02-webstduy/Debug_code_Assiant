import argparse
from pathlib import Path

from agent.agent import Agent
from agent.interface.terminal import TerminalIO
from agent.models.request import AgentRequest


#命令行参数解析器，定义了可以接收的命令行参数
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AI Debug Assistant MVP")
    parser.add_argument("--task", help="Debugging task description.")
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


def build_request(args: argparse.Namespace) -> AgentRequest:
    repo_path = Path(args.repo).resolve()
    initial_error = None

    if args.error_file:
        error_path = Path(args.error_file)
        if not error_path.is_absolute():
            error_path = repo_path / error_path
        initial_error = error_path.read_text(encoding="utf-8")

    return AgentRequest(
        task=args.task,
        repo_path=repo_path,
        initial_error=initial_error,
        test_command=args.test_command,
    )


def main(argv: list[str] | None = None, terminal: TerminalIO | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    terminal = terminal or TerminalIO()
    interactive = args.task is None
    #这里通过TTY和stdin的定向检测，来判断进入什么模式，核心是interactive字段/task字段是否传入
    #如果TTY是交互式的，且没有提供--task参数，就进入交互式模式，
    if interactive:
        if not terminal.is_interactive():
            parser.error("--task is required when stdin is not interactive.")

        try:
            args.task = terminal.prompt_task(
                repo_path=Path(args.repo).resolve(),
                test_command=args.test_command,
            )
        except KeyboardInterrupt:
            terminal.show_cancelled()
            return 130

        if args.task is None:
            return 0
    else:
        args.task = args.task.strip()
        if not args.task:
            parser.error("--task cannot be empty.")

    request = build_request(args)
    if interactive:
        terminal.show_running()

    state = Agent(repo_path=request.repo_path).run(request)
    terminal.show_result(state.final_answer or "Agent finished without a final answer.")
    return 0



