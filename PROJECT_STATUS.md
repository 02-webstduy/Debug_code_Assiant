# PROJECT_STATUS

保存每一次任务结束的上下文，以便于每一次 Claude 可以读取记忆。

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
