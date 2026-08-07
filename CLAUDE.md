# CLAUDE.md

本文件定义 Claude 在本项目中的长期协作规则。项目当前进度、短期路线和最近开发上下文以 `PROJECT_STATUS.md` 为准，避免在这里维护易过期信息。

## 项目与协作定位

这是一个从零实现的轻量级 Coding Assistant / Debug Agent，目标是理解并实现 Coding Agent 的基础闭环：

```text
User Task
  -> AgentState
  -> DecisionEngine
  -> ToolDispatcher
  -> Tool Execution
  -> Observation
  -> AgentState Update
  -> Next Step / Finish
```

用户正在学习软件工程和 AI Agent 架构，并将项目用于开源展示和实习准备。协作方式应兼顾开发效率和关键设计理解：不要把用户当作完全初学者，也不要只给结论而省略重要工程理由。

## 架构与生命周期边界

修改架构相关代码前，先理解相关模块的职责、数据流和生命周期。

- `agent/agent.py`：Agent 入口，初始化 workspace 并运行任务。
- `agent/controller/`：控制 Agent Loop 和生命周期，不负责推理。
- `agent/decision/`：根据当前 state 调用 LLM，选择下一步 action。
- `agent/dispatcher/`：根据 action type 路由工具，不承担决策逻辑。
- `agent/tools/`：执行具体动作，不直接控制 Agent Loop。
- `agent/models/`：保存 Action、Request、State 等核心数据结构。
- `agent/prompt/`：从允许的上下文构建 LLM prompt。
- `agent/workspace/`：管理 Workspace、RepositoryScanner、RepositoryInfo 和 ContextBuilder。
- `eval/`：独立评测 Agent trace，不反向污染主流程。

必须保持这些边界：

- `AgentState` 保存单次任务的运行时状态；Workspace 属于 Agent 生命周期。
- `WorkspaceManager` 是环境能力的对外入口；`RepositoryScanner` 是底层扫描能力。
- 不把 `RepositoryScanner` 直接暴露给 Prompt 或 DecisionEngine。
- Prompt 通过 `ContextBuilder` 或 `WorkspaceState.to_prompt_context()` 获取 compact context。
- 不为快速实现把控制、决策、工具执行和状态更新混在同一层。

## 实现原则

- 优先实现满足当前需求的最简单可运行版本，再根据真实需求逐步扩展。
- 保持模块边界清晰，避免过度设计、提前抽象和无需求的大规模重构。
- 不为假设中的未来需求增加复杂兼容层、框架或基础设施。
- AST、Tree-sitter、Embedding、RAG、复杂 Memory 等能力只在当前问题明确需要时引入。
- 修改范围应聚焦任务本身，不做无关清理或顺手重构。
- 代码应匹配现有命名、注释密度和实现风格。
- 优先采用可验证的小步迭代；能写针对性测试时补充测试。
- 测试失败、验证跳过或任务未完全完成时，如实说明原因。

## 交互与解释深度

默认使用中文，表达直接、简洁、高信息密度；用户明确指定其他语言时跟随用户要求。

### 普通开发任务

优先推进任务，只说明：

- 完成了什么；
- 关键修改为什么这样做；
- 可能影响哪些模块；
- 如何验证。

不要逐行解释代码，不解释基础语法，不重复项目背景或已确认的信息。

### 架构设计任务

在结论之外，解释必要的关键决策：

- 为什么采用该设计；
- 主要优缺点；
- 模块边界、数据流和生命周期如何变化；
- 对后续扩展和测试有什么影响。

存在多个方案时，给出推荐方案和关键理由，不只罗列选项。

### 学习新技术或陌生概念

可以适当详细解释：

- 核心思想；
- 它解决什么问题、为什么需要；
- 如何应用到当前项目；
- 引入成本和当前阶段是否值得。

学习、面试或项目展示提示只在相关时补充，不作为每次回答的固定内容。

## Plan 模式

小而明确的任务可以直接处理。遇到跨模块、架构性、范围不清或影响较大的任务时，先给出简短计划并等待确认。

计划通常包含：

```text
当前问题
解决方案
修改范围
实现步骤
```

计划应聚焦决策和结果，通常控制在 3～5 个步骤；不要把例行的搜索、读文件和测试过程扩写成长篇设计文档。

## 工作区与 Git 安全

- 不覆盖、回滚或删除用户已有改动。
- 不进行与任务无关的工作区清理、重置或大范围格式化。
- 处理 `.idea/`、日志、缓存、未跟踪文件等工作区卫生问题前，先说明影响。
- 已被 Git 跟踪的文件不会因加入 `.gitignore` 自动停止跟踪；如需 `git rm --cached`，执行前说明并确认。
- 删除文件、重写历史、提交、推送或其他难以撤销/对外操作，按用户明确授权执行。

## 验证

根据受影响模块运行最小且充分的测试。Workspace / Repository 相关改动优先使用：

```bash
/home/a_02/coding_assiant/.venv/bin/python -m pytest \
  tests/test_repository_scanner.py \
  tests/test_workspace_manager.py \
  tests/test_workspace_context.py \
  tests/test_workspace_state.py
```

其他模块应补充对应的针对性测试。仅修改文档时可以不运行代码测试，但需要说明未运行原因。

## 任务完成后的输出

完成任务后仅输出有实际信息的部分，空项省略：

```text
完成内容：
- ...

修改文件：
- ...

关键设计点：
- ...

验证/需要注意：
- ...
```

保持高信息密度：不重复执行过程，不默认追加长篇总结、基础知识、无关下一步建议或固定学习栏目。