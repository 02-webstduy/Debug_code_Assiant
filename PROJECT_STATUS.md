# PROJECT_STATUS

保存每一次任务结束的上下文，以便于每一次 Claude 可以读取记忆。

## 2026-08-06 开发总结：Eval 独立评测系统 MVP

### 1. 昨天完成了什么

- 新增了项目级独立评测系统 `eval/`，用于在不依赖主 Agent Loop 的情况下，对一次 Agent 运行轨迹进行离线评分。
- 建立了评测系统的最小闭环：
  - `eval/runner.py`：命令行入口与 `evaluate_case()` 调用入口。
  - `eval/trace_reader.py`：读取 JSONL trace，并归一化不同版本的 trace/state 结构。
  - `eval/check/trajectory.py`：执行确定性 trajectory checks。
  - `eval/check/metrics.py`：按权重计算整体分数。
  - `eval/check/report.py`：输出结构化评测报告。
- 定义了 eval case 的最小 schema，并放在 `eval/data/schema.md` 中，方便后续扩展新的 debug benchmark case。
- 新增了基础示例 case：
  - `simple_trace_case.json`：检查基础 finish 状态和 final answer 关键词。
  - `tool_use_case.json`：检查是否使用了预期工具、是否避免了 forbidden tools。
- 新增了 10 个 tiny coding agent debug cases，放在 `eval/data/cases/coding_agent/`，对应 `error/coding_agent_dataset/` 中的小型 bug 项目。
- 新增了 `tests/eval/` 单元测试，覆盖：
  - JSONL trace 读取与坏行 warning。
  - trace event 归一化。
  - 新旧 state/history 结构兼容。
  - finish / step bounds / expected tools / forbidden tools / must mention 等检查器。
  - `evaluate_case()` 端到端 report 输出。
- 在 `TaskController` 中补充了关键生命周期 trace 记录点：
  - `run_start`
  - `step_start`
  - `decision`
  - `tool_result`
  - `finish`
- 同时把最后一次 action 和 tool result 存入 `state.shared`，让 trace reader 可以从运行轨迹中提取工具调用信息。

### 2. 这次模块的架构意义

这个 eval 模块不是 Agent 主流程的一部分，而是独立的“评测层”：

```text
Agent run
  ↓
Trace JSONL
  ↓
eval.trace_reader.load_trace()
  ↓
Normalized Trace
  ↓
eval.check.trajectory
  ↓
CheckResult list
  ↓
eval.check.metrics / report
  ↓
Evaluation Report
```

这样设计的好处是：

- 主 Agent 仍然保持清晰：Controller 只负责 loop 和生命周期，不把评测逻辑塞进去。
- Eval 系统可以独立迭代：以后可以新增更多 case、更多 checker、甚至 LLM judge，但不影响 Agent 核心模块。
- 更适合项目展示：可以讲清楚“我不仅写了 Agent，还设计了一个可重复验证 Agent 行为的评测闭环”。
- 当前阶段优先采用 deterministic checks，避免过早引入 SWE-bench、LLM-as-judge、Embedding/RAG 等复杂方案。

### 3. 当前支持的评测维度

目前 eval MVP 支持 5 类确定性检查：

```text
finished        是否按预期完成
step_bounds     步数是否在 min/max 范围内
expected_tools  是否使用了期望工具
forbidden_tools 是否使用了禁止工具
must_mention    最终回答是否包含关键内容
```

默认权重在 `eval/check/metrics.py` 中：

```text
finished:        0.30
step_bounds:     0.20
expected_tools:  0.25
forbidden_tools: 0.15
must_mention:    0.10
```

这个权重设计体现了当前项目的重点：先确认 Agent 能否完成任务、trajectory 是否合理，再检查最终回答内容。

### 4. 修改了哪些文件

#### 新增文件

```text
eval/__init__.py
eval/runner.py
eval/trace_reader.py
eval/check/__init__.py
eval/check/base.py
eval/check/metrics.py
eval/check/report.py
eval/check/trajectory.py
eval/data/schema.md
eval/data/cases/simple_trace_case.json
eval/data/cases/tool_use_case.json
eval/data/cases/coding_agent/README.md
eval/data/cases/coding_agent/001_add_bug.json
eval/data/cases/coding_agent/002_subtract_bug.json
eval/data/cases/coding_agent/003_missing_return.json
eval/data/cases/coding_agent/004_average_empty.json
eval/data/cases/coding_agent/005_off_by_one.json
eval/data/cases/coding_agent/006_string_normalize.json
eval/data/cases/coding_agent/007_dict_default.json
eval/data/cases/coding_agent/008_wrong_import.json
eval/data/cases/coding_agent/009_file_parser.json
eval/data/cases/coding_agent/010_class_state.json
tests/eval/test_checkers.py
tests/eval/test_runner.py
tests/eval/test_trace_reader.py
```

#### 相关修改

```text
agent/controller/controller.py
PROJECT_STATUS.md
```

#### 相关配套数据集

```text
error/coding_agent_dataset/
```

这批 tiny debug 项目为 `eval/data/cases/coding_agent/` 提供真实输入。提交时只纳入 README、源码、测试和 `error.log`，不提交 `.pytest_cache/` 与 `__pycache__/`。

### 5. 验证方式

Eval 模块优先运行：

```bash
/home/a_02/coding_assiant/.venv/bin/python -m pytest tests/eval
```

如果同时想确认 workspace/repository 旧能力没有被影响，可以继续运行：

```bash
/home/a_02/coding_assiant/.venv/bin/python -m pytest \
  tests/test_repository_scanner.py \
  tests/test_workspace_manager.py \
  tests/test_workspace_context.py \
  tests/test_workspace_state.py \
  tests/eval
```

### 6. 下一步计划

建议下一阶段继续做：

1. 把 trace 记录能力正式整理成稳定模块
   - 现在 `Controller` 已经有 trace 记录点。
   - 下一步要确认 `AgentState.logger` 的实现是否足够清晰。
   - 避免出现多个重复概念，例如 `TraceRecorder`、`trace_log.py`、`state.logger` 同时存在但职责不清。

2. 打通真实 debug case
   - 用 `error/coding_agent_dataset/` 中的小型 bug 项目作为评测输入。
   - 让 Agent 跑出真实 JSONL trace。
   - 再用 `eval/runner.py --case ... --trace ...` 做离线评分。

3. 扩展 case schema，但保持 MVP 边界
   - 可以增加 `expected_files`、`expected_commands`、`expected_final_status`。
   - 暂时不要急着做 LLM-as-judge。

4. 给 README 增加 Eval 章节
   - 说明为什么需要 eval。
   - 展示一个 case JSON 和一段 report 输出。
   - 这会成为开源项目和面试展示里的亮点。

### 7. 下次开始时应该注意什么

- Eval 是独立评测层，不应该反向污染 Agent 主流程。
- Controller 可以记录生命周期事件，但不要在 Controller 中写评分逻辑。
- `trace_reader` 的职责是兼容和归一化 trace，不负责判断好坏。
- `check/trajectory.py` 的职责是确定性规则检查，适合先保持简单。
- 如果后续引入 LLM judge，建议放到新的 checker 中，而不是改写当前 deterministic checker。

## 2026-08-04 开发总结：Repository Scanner 与 Workspace 核心闭环

### 1. 今天完成了什么

- 梳理了当前 Coding Agent 的整体架构与执行流程：`Agent -> Controller -> DecisionEngine -> Dispatcher -> Tool -> AgentState`。
- 明确了 Workspace 层的职责边界：
  - `WorkspaceManager` 是 Agent 环境能力的对外唯一入口。
  - `RepositoryScanner` 是底层仓库扫描能力。
  - `Workspace` 是 Agent 生命周期级别的环境数据结构。
  - `AgentState` 仍然是每次任务运行的状态数据结构。
- 实现了第一阶段最小版 Repository Scanner：
  - 扫描指定仓库或目录。
  - Git 仓库优先使用 `git ls-files` 获取 tracked files。
  - 非 Git 目录使用 `Path.rglob("*")` 遍历。
  - 忽略 `.git`、`.venv`、`__pycache__`、`.idea`、`node_modules`、`dist`、`build` 等目录。
  - 收集文件路径、相对路径、文件名、扩展名、语言、大小。
  - 使用简单 extension mapping 判断语言。
- 设计并接入了 Workspace 层：
  - `Agent` 持有 `WorkspaceManager`。
  - `WorkspaceManager` 初始化并持有 `Workspace`。
  - `Workspace` 内保存 `RepositoryInfo`。
  - `Agent.run(request)` 只创建任务级 `AgentState`，不重新扫描仓库。
  - `AgentState.workspace.repository` 接收 Agent 生命周期中的仓库信息。
- 新增 `ContextBuilder`，将 `RepositoryInfo` 转成 prompt 友好的 compact context。
- 新增并运行了相关测试，当前 workspace/repository 相关测试全部通过。

### 2. 修改了哪些文件

#### 新增文件

```text
agent/workspace/models.py
agent/workspace/context.py
agent/workspace/repository/__init__.py
agent/workspace/repository/models.py
agent/workspace/repository/scanner.py
tests/test_repository_scanner.py
tests/test_workspace_manager.py
tests/test_workspace_context.py
tests/test_workspace_state.py
```

#### 修改文件

```text
agent/agent.py
agent/interface/cli.py
agent/models/state.py
agent/workspace/__init__.py
agent/workspace/manager.py
PROJECT_STATUS.md
```

### 3. 当前架构变化

#### 之前

```text
Agent.run(request)
  ↓
AgentState.from_request(request)
  ↓
Controller.run(state)
  ↓
DecisionEngine 根据 state 决策
```

仓库理解能力没有正式接入 Agent 生命周期，RepositoryScanner 还只是独立能力。

#### 现在

```text
Agent 生命周期：

Agent(repo_path)
  ↓
WorkspaceManager(repo_path)
  ↓
WorkspaceManager.initialize()
  ↓
RepositoryScanner.scan(repo_path)
  ↓
RepositoryInfo
  ↓
Workspace(root_path, repository)
  ↓
Agent.workspace_manager.workspace
```

```text
Task 生命周期：

Agent.run(request)
  ↓
AgentState.from_request(request)
  ↓
state.workspace.repository = Agent.workspace_manager.workspace.repository
  ↓
Controller.run(state)
```

```text
Prompt context 数据流：

state.workspace.repository
  ↓
ContextBuilder.build_repository_context()
  ↓
WorkspaceState.to_prompt_context()
  ↓
AgentState.get_prompt_context()
  ↓
Prompt(state).build_messages("decision")
  ↓
LLM 输入
```

#### 关键设计结论

- Workspace 是 Agent 生命周期的一部分，不是每个 request 的临时副产物。
- `AgentState` 仍然是任务生命周期数据结构。
- `WorkspaceManager` 是管理层 / 对外入口。
- `Workspace` 是环境数据本体。
- `RepositoryScanner` 是底层能力，不直接暴露给 Agent / Prompt / DecisionEngine。
- PromptBuilder 不直接依赖 RepositoryScanner，只通过 State/ContextBuilder 获取 compact workspace context。

### 4. 遇到的问题

- 一开始环境里 `python` 命令不可用，需要使用：

```bash
/home/a_02/coding_assiant/.venv/bin/python
```

- 早期运行 pytest 时出现过：

```text
No module named pytest
```

后续环境中 pytest 已可用，最终测试成功运行。

- 当前 `error/` 示例目录还不是完整可调试项目：
  - `error/er.py` 只是一个简单示例文件。
  - `error/error.log` 为空。
  - 还没有完整 pytest 用例来形成 Agent debug 闭环。

- 当前工作区还有不少已有未提交变更，包括 IDE 文件、README、旧的 trace/error 占位目录等；本次主要关注 workspace/repository 相关文件。

### 5. 下一步计划

建议下一阶段继续做：

1. 完善 Workspace 初始化与 Agent 之间的边界
   - 检查是否需要让 `Agent(repo_path)` 成为强制参数。
   - 当前为了兼容旧调用，`Agent(repo_path=None)` 会在第一次 `run(request)` 时初始化一次 workspace。

2. 完善 Prompt 中仓库信息展示
   - 目前 repository context 已进入 `state.get_prompt_context()`。
   - 下一步可以优化 PromptBuilder 展示格式，让 LLM 更容易理解文件结构。

3. 构建更真实的 error 示例项目
   - 给 `error/` 增加失败测试，例如 `test_er.py`。
   - 让 Agent 可以完整走通：`parse_error -> read -> wr
   - ite -> shell pytest -> finish`。

4. 继续增强 RepositoryScanner，但保持阶段性边界
   - 可先加入 language count / extension count。
   - 暂时不要做 AST、Tree-sitter、embedding、RAG、依赖图。

5. 后续再考虑 Workspace refresh / switch workspace
   - 当前不实现，只保留架构上的扩展可能。

### 6. 下次开始时应该注意什么

- 先读取本文件，了解当前 Workspace / RepositoryScanner 已经接入到什么程度。
- 重点查看这些文件：

```text
agent/agent.py
agent/models/state.py
agent/workspace/manager.py
agent/workspace/models.py
agent/workspace/context.py
agent/workspace/repository/scanner.py
agent/workspace/repository/models.py
```

- 不要把 RepositoryScanner 直接接到 Agent / Prompt / DecisionEngine。
- 不要把 Workspace 初始化重新放回每次 `run(request)`。
- 当前设计是：Agent 持有 WorkspaceManager，WorkspaceManager 持有 Workspace，Task 只创建 AgentState。
- 如果要改 Prompt，优先通过 `ContextBuilder` 或 `WorkspaceState.to_prompt_context()` 调整，而不是在 PromptBuilder 中直接访问 scanner。
- 运行验证时优先使用：

```bash
/home/a_02/coding_assiant/.venv/bin/python -m pytest \
  tests/test_repository_scanner.py \
  tests/test_workspace_manager.py \
  tests/test_workspace_context.py \
  tests/test_workspace_state.py
```

当前最后一次验证结果：

```text
6 passed in 0.04s
```
