# Coding Assistant

一个从零实现的轻量级 Coding Agent，用于探索 LLM 驱动的代码调试、工具调用、仓库理解和 Agent Loop 架构。

项目目标不是直接复刻完整的 SWE-agent / OpenHands，而是用尽量清晰的代码拆解一个 Coding Agent 的核心闭环：

```text
User Task -> AgentState -> DecisionEngine -> ToolDispatcher -> Tool -> Observation -> AgentState
```

## Features

- **State-driven Agent Loop**：以 `AgentState` 作为任务运行时上下文，驱动每一步决策。
- **Structured Decision**：LLM 只负责选择下一步 action，返回结构化 JSON。
- **Tool Dispatcher**：统一调度 `read`、`write`、`search`、`shell`、`parse_error`、`git_status` 等工具。
- **Workspace Context**：Agent 生命周期内初始化 workspace，并将仓库结构压缩为 prompt context。
- **Repository Scanner**：支持 Git 仓库优先通过 `git ls-files` 扫描文件，并收集语言、路径、大小等元数据。
- **Execution Trace**：运行过程会记录 state snapshot，方便调试和后续分析。

## Architecture

当前核心架构：

```text
main.py
  ↓
agent/interface/cli.py
  ↓
Agent
  ↓
WorkspaceManager ── RepositoryScanner
  ↓
TaskController
  ↓
DecisionEngine ── Prompt ── LLMClient
  ↓
ToolDispatcher
  ↓
Tools
  ↓
AgentState
```

### Runtime Flow

```text
Agent(repo_path)
  ↓
WorkspaceManager.initialize()
  ↓
RepositoryScanner.scan(repo_path)
  ↓
Agent.run(request)
  ↓
AgentState.from_request(request)
  ↓
TaskController.run(state)
  ↓
DecisionEngine.decide(state)
  ↓
ToolDispatcher.dispatch(action, state)
  ↓
state.apply_tool_result(...)
```

## Project Structure

```text
.
├── main.py
├── agent/
│   ├── agent.py                 # Agent 入口
│   ├── controller/              # Agent loop 控制器
│   ├── decision/                # LLM 决策层
│   ├── dispatcher/              # Tool 调度层
│   ├── interface/               # CLI 入口
│   ├── llm/                     # LLM client
│   ├── models/                  # Action / Request / State
│   ├── prompt/                  # Prompt 构建
│   ├── tools/                   # read/write/search/shell 等工具
│   └── workspace/               # Workspace 与 RepositoryScanner
├── tests/                       # workspace/repository 相关测试
├── error/                       # 本地调试示例目录
├── log/                         # 运行日志与 state trace
└── PROJECT_STATUS.md            # 最近开发状态记录
```

## Quick Start

> 当前项目仍处于 MVP / 架构探索阶段，建议在虚拟环境中运行。

```bash
python -m venv .venv
source .venv/bin/activate
```

交互运行：先进入要调试的项目目录，再启动 Coding Assistant。程序会使用当前目录作为 repository，并询问本次任务。

```bash
cd /path/to/target-project
/home/a_02/coding_assiant/.venv/bin/python /home/a_02/coding_assiant/main.py
```

```text
Coding Assistant
Repository: /path/to/target-project
Test command: pytest

Task > 修复当前失败的测试
```

每次启动当前只执行一个独立任务，完成后退出；还不是带对话历史的多轮会话。

脚本或自动化场景可以继续使用显式参数，此模式不会显示交互提示：

```bash
python main.py \
  --task "Fix the failing tests" \
  --repo /path/to/target-project \
  --test-command "pytest -q"
```

`--repo` 默认是启动时的当前目录，`--test-command` 默认是 `pytest`。`--error-file` 仅用于已有 traceback 或失败测试输出的可选场景，不会在交互模式中主动询问。

运行 workspace / repository 相关测试：

```bash
.venv/bin/python -m pytest \
  tests/test_repository_scanner.py \
  tests/test_workspace_manager.py \
  tests/test_workspace_context.py \
  tests/test_workspace_state.py
```

## Current Status

已完成的核心能力：

- Agent Loop
- Agent State 管理
- Tool Dispatcher
- Error Parser Tool
- Read / Write / Search / Shell / Git Status tools
- WorkspaceManager
- RepositoryScanner
- Repository context 注入 prompt
- workspace/repository 单元测试

最近一次验证结果：

```text
6 passed in 0.04s
```

## Roadmap

短期重点：

- 改进 prompt 中的仓库上下文展示
- 构建更真实的 `error/` 调试示例项目
- 增强 RepositoryScanner 的统计能力，例如 language count / extension count
- 明确 `Agent(repo_path)` 与 workspace 初始化边界

后续方向：

- Repository Map
- Code Search / Symbol Index
- Context Compression
- Planning Module
- Memory Module
- Evaluation System
- SWE-bench Integration

## Design Notes

当前设计边界：

- `WorkspaceManager` 是 Agent 环境能力的对外入口。
- `RepositoryScanner` 是底层仓库扫描能力，不直接暴露给 Prompt / DecisionEngine。
- `Workspace` 属于 Agent 生命周期。
- `AgentState` 属于单次任务生命周期。
- Prompt 只通过 `ContextBuilder` 和 `WorkspaceState.to_prompt_context()` 获取 compact context。

## Reference

Inspired by:

- [SWE-agent](https://github.com/SWE-agent/SWE-agent)
- [OpenHands](https://github.com/All-Hands-AI/OpenHands)
- [aider](https://github.com/Aider-AI/aider)
- OpenAI Codex-style coding agents
