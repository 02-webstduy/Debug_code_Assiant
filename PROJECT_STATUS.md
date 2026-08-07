# PROJECT_STATUS

用于保存最近一次开发上下文，方便后续接着做。旧记录只保留压缩摘要，避免文档越来越长。

## 2026-08-07 开发总结：显式请求输入、紧凑 Trace 与单任务交互 CLI

### 1. 今日完成内容

本次从 8 月 7 日真实 debug trace 中定位并修复了输入和可观察性问题，同时完善了终端入口：

- 将 `AgentRequest` 从通用 `content` 字典改为显式字段：`task`、`repo_path`、`initial_error`、`test_command`。
- `AgentState.from_request()` 按明确契约初始化 `current_error`、`current_goal` 和 prompt input。
- 增加 `to_trace_dict()`，Trace 只保存评测和排查需要的紧凑状态，避免重复写入完整源码和大段输出。
- Eval trace normalization 支持从 `shared.last_action` 和 `shared.last_tool_result` 恢复工具事件。
- 统一 `parse_error` 的公开参数为 `text`，并暂时兼容旧 `error` 参数。
- 新增标准库 `TerminalIO`：在 TTY 中缺少 `--task` 时询问一次任务；flags 模式继续用于脚本自动化。
- 支持空输入重试、EOF 正常退出、Ctrl-C 返回 130、非 TTY 缺少 task 快速失败。
- 删除 `DecisionEngine` 中越过 Interface 的 `Action` 调试打印。
- 更新 README Quick Start，新增 `CLAUDE.md` 长期协作规范和 `interface.md` 核心源码学习文档。

当前 Interface 是：

```text
一个启动过程 -> 一个 AgentRequest -> 一个 AgentState -> 一个最终结果 -> 退出
```

它是单任务交互入口，还不是带上下文历史的多轮会话。

### 2. 关键设计变化

- **外部输入显式化**：CLI 负责把文件路径和默认值规范化为 `AgentRequest`，Agent 核心不依赖 `argparse.Namespace` 或任意字典 key。
- **生命周期分离**：Workspace 仍属于 Agent / 仓库生命周期，`AgentState` 只属于一次任务。
- **输出职责回归 Interface**：核心决策层返回结构化 Action，不直接向用户终端输出。
- **不同状态视图分离**：完整 State、Prompt context、Trace snapshot 分别服务运行、决策和评测。
- **保持轻量**：首版使用标准库 IO，不提前引入 `prompt-toolkit`、TUI 框架或 Session 抽象。

### 3. 关键文件

```text
README.md
CLAUDE.md
interface.md
agent/interface/cli.py
agent/interface/terminal.py
agent/models/request.py
agent/models/state.py
agent/models/action.py
agent/tools/error_parser.py
agent/decision/engine.py
tests/test_cli.py
tests/test_decision_engine.py
tests/test_tools.py
tests/test_workspace_state.py
tests/eval/test_trace_reader.py
```

### 4. 验证结果

提交前重新运行：

```bash
/home/a_02/coding_assiant/.venv/bin/python -m pytest \
  tests/test_cli.py \
  tests/test_decision_engine.py \
  tests/test_workspace_state.py \
  tests/test_tools.py

/home/a_02/coding_assiant/.venv/bin/python -m pytest tests/eval

/home/a_02/coding_assiant/.venv/bin/python -m pytest \
  tests/test_repository_scanner.py \
  tests/test_workspace_manager.py \
  tests/test_workspace_context.py \
  tests/test_workspace_state.py
```

结果：

```text
31 passed in 0.83s
13 passed in 0.05s
10 passed in 0.08s
```

已知问题：直接运行完整 `pytest` 会同时收集 `error/coding_agent_dataset/*/test_er.py`，多个同名模块会产生 import mismatch。这是数据集目录布局问题，不是本次功能回归。

### 5. 下一步建议

1. 用隔离的 `001_add_bug` 仓库运行真实 debug smoke test，验证 `shell -> open_file -> edit_file -> shell -> finish`。
2. 修正 shell 非零返回的 State 处理，确保 pytest 失败输出作为有效 Observation 进入下一轮，而不是退化为 `Tool failed.`。
3. 隔离 coding agent dataset 的 pytest collection，支持稳定运行完整测试。
4. 根据真实轨迹决定是否增加专用 `run_tests`，不要只因为架构上“看起来需要”就提前新增。
5. 真正需要连续对话时，再设计独立 Session / Conversation 生命周期；不要把多轮历史塞进 `TerminalIO` 或单次任务 State。

---

## 2026-08-06 开发总结：最小 Coding Agent 工具模块第一版

### 1. 本次完成了什么

本次重点补齐最小 Coding Agent 跑通所需的基础工具能力，让 LLM 不再只能依赖粗粒度 `read/write/shell`，而是可以按更自然的 debug / coding 流程工作：

```text
list_files -> open_file/search -> edit_file -> shell -> finish
```

新增核心工具：

- `list_files`：列出仓库文件，支持 glob pattern 和 max_results，帮助 LLM 先发现可读文件。
- `open_file`：按行号打开文件片段，返回带行号的代码上下文，适合展示给 LLM。
- `edit_file`：基于 `old_text -> new_text` 做一次精确替换，适合小范围代码修改。

同时完成了这些接入：

- 在 `ActionType` 中加入 `list_files`、`open_file`、`edit_file`。
- 新增 `ACTION_SPECS`，集中维护工具说明和参数格式。
- `DecisionEngine` 改为从 `ActionType` 派生合法 action，避免新增工具时重复维护。
- `Prompt` 不再只列 action 名称，而是展示每个工具的用途和参数格式。
- `ToolDispatcher` 注册新工具。
- `AgentState.update_workspace()` 支持新工具结果写回 workspace context。
- 新增 `tests/test_tools.py`，覆盖工具核心逻辑、Dispatcher/State 集成和 Prompt 暴露。

### 2. 本次修改的关键文件

```text
agent/models/action.py
agent/decision/engine.py
agent/prompt/build_prompt.py
agent/dispatcher/dispatcher.py
agent/models/state.py
agent/tools/list_files.py
agent/tools/open_file.py
agent/tools/edit_file.py
tests/test_tools.py
TOOL.md
PROJECT_STATUS.md
```

### 3. 当前工具模块流程

```text
LLM 输出 JSON Action
  ↓
DecisionEngine 校验 action type
  ↓
ToolDispatcher 根据 action.type 找到 Tool
  ↓
Tool.run(params, state) 执行具体动作
  ↓
返回 dict result
  ↓
AgentState.apply_tool_result()
  ↓
更新 current_observation / current_error / workspace context
  ↓
下一轮 Prompt 把最新 observation 展示给 LLM
```

工具层仍然保持轻量：

- 没有引入独立 `Observation` / `ToolResult` 类型。
- Tool 返回普通 `dict[str, Any]`。
- Tool 不直接修改 State，状态更新仍由 `AgentState.apply_tool_result()` 统一处理。
- `RepositoryScanner` 仍然属于 Workspace 初始化能力，不暴露给 Prompt / DecisionEngine。

### 4. 验证结果

已运行：

```bash
/home/a_02/coding_assiant/.venv/bin/python -m pytest \
  tests/test_repository_scanner.py \
  tests/test_workspace_manager.py \
  tests/test_workspace_context.py \
  tests/test_workspace_state.py \
  tests/test_tools.py
```

结果：

```text
18 passed in 0.20s
```

### 5. 下一步建议

1. 跑通真实 debug smoke test
   - 用 fake DecisionEngine 或真实 LLM 走一遍：`list_files -> open_file -> edit_file -> shell -> finish`。
   - 重点确认 Prompt 中工具说明是否能让 LLM 稳定输出正确 JSON Action。

2. 再考虑新增 `run_tests`
   - 当前 `shell` 仍然可以跑测试。
   - 后续可以把测试命令抽成专用 `run_tests`，减少通用 shell 的使用范围。

3. 整理 README 的 Agent Loop 与 Tool 章节
   - 当前 `TOOL.md` 已经总结工具模块核心逻辑。
   - 后续可以把其中一部分沉淀到 README，作为开源展示内容。

### 6. 下次开始时应该注意什么

- 工具能力现在已经初步具备，但还没有跑真实端到端 Agent debug case。
- `edit_file` 是精确替换工具，要求 `old_text` 只出现一次；LLM 修改前最好先 `open_file`。
- `open_file` 返回的是带行号内容，适合进入 prompt，但如果后续要做真实编辑，不能把行号混入 `old_text`。
- Prompt 的工具说明现在来自 `ACTION_SPECS`，后续新增工具时优先更新这里。

---

## 历史摘要

### 2026-08-06：Eval 独立评测系统 MVP

- 新增 `eval/` 独立评测层，可离线读取 Agent JSONL trace 并做 deterministic trajectory checks。
- 核心模块包括 `eval/runner.py`、`eval/trace_reader.py`、`eval/check/trajectory.py`、`eval/check/metrics.py`、`eval/check/report.py`。
- 支持检查：`finished`、`step_bounds`、`expected_tools`、`forbidden_tools`、`must_mention`。
- 新增 `tests/eval/`，覆盖 trace 读取、归一化、trajectory checker 和 report 输出。
- 在 `TaskController` 中补充 trace 记录点：`run_start`、`step_start`、`decision`、`tool_result`、`finish`。
- 架构原则：Eval 是独立评测层，不反向污染 Agent 主流程。
- 验证命令：`/home/a_02/coding_assiant/.venv/bin/python -m pytest tests/eval`。

### 2026-08-04：Repository Scanner 与 Workspace 核心闭环

- 实现第一版 `RepositoryScanner`，可扫描仓库文件、识别语言、统计基础文件信息。
- 接入 Workspace 生命周期：`Agent -> WorkspaceManager -> Workspace -> RepositoryInfo`。
- `AgentState` 仍然是单次任务状态，`WorkspaceManager` 是 Agent 环境能力入口。
- 新增 `ContextBuilder`，把 `RepositoryInfo` 转成 prompt 友好的 compact context。
- 关键边界：不要把 `RepositoryScanner` 直接暴露给 Prompt / DecisionEngine。
- 验证命令：

```bash
/home/a_02/coding_assiant/.venv/bin/python -m pytest \
  tests/test_repository_scanner.py \
  tests/test_workspace_manager.py \
  tests/test_workspace_context.py \
  tests/test_workspace_state.py
```
