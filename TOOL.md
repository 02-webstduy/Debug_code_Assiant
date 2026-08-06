# TOOL.md

这份文档总结当前项目 Tool 模块的核心逻辑，方便后续整理到 Obsidian 技术笔记或 README 中。

## 1. Tool 在 Agent 架构中的位置

当前项目的主循环可以简化为：

```text
AgentState
  ↓
DecisionEngine
  ↓
LLM 输出 Action
  ↓
ToolDispatcher
  ↓
Tool.run(params, state)
  ↓
Tool Result
  ↓
AgentState.apply_tool_result()
  ↓
下一轮决策
```

Tool 的职责非常单一：**执行一个具体动作**。

它不负责：

- 推理下一步该做什么；
- 判断任务是否完成；
- 组织 Prompt；
- 扫描整个仓库；
- 直接修改 AgentState。

这些职责分别属于：

- `DecisionEngine`：让 LLM 基于 state 选择下一步 action；
- `ToolDispatcher`：根据 action type 调用对应工具；
- `AgentState`：统一保存 observation、error、workspace context；
- `WorkspaceManager / RepositoryScanner`：负责 Agent 生命周期内的仓库环境信息。

## 2. Action -> Tool -> Observation 流程

LLM 不直接操作文件或执行命令，而是输出结构化 JSON Action：

```json
{
  "type": "open_file",
  "params": {
    "path": "agent/tools/read.py",
    "start_line": 1,
    "end_line": 80
  },
  "reason": "Need to inspect how file reading is implemented."
}
```

随后执行流程是：

```text
DecisionEngine 校验 Action.type
  ↓
ToolDispatcher 找到对应 Tool
  ↓
Tool.run(params, state)
  ↓
返回 dict result
  ↓
AgentState.apply_tool_result(action, result)
  ↓
更新 current_observation / current_error / workspace
```

当前工具结果仍然使用普通字典，例如：

```python
{
    "ok": True,
    "path": "agent/tools/read.py",
    "content": "..."
}
```

失败时：

```python
{
    "ok": False,
    "error": "Path escapes repo."
}
```

第一版暂时没有引入独立 `Observation` / `ToolResult` dataclass，这样可以保持 MVP 简单。

## 3. Tool 基类

所有工具都继承同一个抽象基类：

```python
class Tool(ABC):
    @abstractmethod
    def run(self, params: dict[str, Any], state: AgentState) -> dict[str, Any]:
        raise NotImplementedError
```

位置：

```text
agent/tools/base.py
```

这个接口的好处是：

- Dispatcher 可以用统一方式调用所有工具；
- 新增工具只需要实现 `run()`；
- 工具可以读取 `state.repo_path`、`state.workspace` 等必要上下文；
- 状态写回统一交给 `AgentState.apply_tool_result()`。

## 4. 当前核心工具

### 4.1 `list_files`

位置：

```text
agent/tools/list_files.py
```

作用：列出仓库文件，帮助 LLM 先发现项目结构，而不是盲猜文件路径。

输入示例：

```json
{
  "type": "list_files",
  "params": {
    "pattern": "*.py",
    "max_results": 50
  }
}
```

核心逻辑：

- 优先读取 `state.workspace.repository.files`。
- 支持 glob pattern 过滤。
- 支持 `max_results` 截断。
- 如果 repository 信息不存在，会退化为从 `state.repo_path.rglob("*")` 读取文件。
- 不直接调用 `RepositoryScanner`，避免破坏 Workspace 生命周期边界。

返回示例：

```python
{
    "ok": True,
    "pattern": "*.py",
    "files": [
        {"path": "main.py", "language": "Python", "size": 15}
    ],
    "truncated": False,
}
```

### 4.2 `open_file`

位置：

```text
agent/tools/open_file.py
```

作用：打开文件的指定行范围，把带行号的代码片段展示给 LLM。

输入示例：

```json
{
  "type": "open_file",
  "params": {
    "path": "agent/controller/controller.py",
    "start_line": 1,
    "end_line": 80
  }
}
```

核心逻辑：

- 检查 `path` 是否存在。
- 将路径限制在 `state.repo_path` 内，防止读取仓库外文件。
- 读取 UTF-8 文本。
- 裁剪 `start_line` / `end_line` 到合法范围。
- 返回带行号的内容。

返回示例：

```python
{
    "ok": True,
    "path": "agent/controller/controller.py",
    "start_line": 1,
    "end_line": 80,
    "total_lines": 120,
    "content": "1  from ...\n2  ...",
}
```

注意：`open_file` 返回的内容带行号，适合给 LLM 看；但如果后续要用 `edit_file` 的 `old_text`，不要把行号也复制进去。

### 4.3 `edit_file`

位置：

```text
agent/tools/edit_file.py
```

作用：做一次精确文本替换，适合小范围代码修改。

输入示例：

```json
{
  "type": "edit_file",
  "params": {
    "path": "agent/models/action.py",
    "old_text": "\"finish\",",
    "new_text": "\"finish\",\n    \"list_files\","
  }
}
```

核心逻辑：

- 检查 `path`、`old_text`、`new_text` 是否存在。
- 限制路径必须在 repo 内。
- 读取 UTF-8 文本。
- 要求 `old_text` 在文件中只出现一次。
- 出现 0 次或多次时返回失败，不自动猜测修改位置。
- 成功后写回文件。

返回示例：

```python
{
    "ok": True,
    "path": "agent/models/action.py",
    "old_length": 320,
    "new_length": 380,
    "replacements": 1,
}
```

这个工具比整文件 `write` 更适合 Coding Agent MVP，因为它降低了误删上下文的风险。

### 4.4 已有工具

当前仍然保留：

```text
read         读取完整 UTF-8 文本文件
write        创建或覆盖完整文件
search       简单文本搜索
shell        执行测试或诊断命令
parse_error  解析 Python traceback
git_status   查看 git status --short
finish       结束任务
```

其中：

- `read` 适合小文件完整读取；
- `open_file` 更适合大文件或代码片段查看；
- `write` 适合新建文件或确实需要整文件覆盖；
- `edit_file` 适合普通代码修改；
- `shell` 当前仍是通用命令工具，后续可以抽出 `run_tests`。

## 5. Prompt 如何告诉 LLM 工具能力

工具不仅要实现，还要让 LLM 知道怎么用。

当前在：

```text
agent/models/action.py
```

维护了 `ACTION_SPECS`，集中记录每个 action 的：

- description：什么时候用；
- params：需要什么参数。

`Prompt` 会把这些工具说明展示给 LLM。

位置：

```text
agent/prompt/build_prompt.py
```

这样做的意义是：

- 新增工具时不只改 Dispatcher，也要告诉 LLM；
- LLM 能知道 `open_file` 需要 `path/start_line/end_line`；
- LLM 能知道小范围修改优先用 `edit_file`；
- Prompt 不直接依赖具体 Tool 类，仍然保持 Decision 层和 Tool 层分离。

## 6. State 如何接收工具结果

工具执行完成后，由：

```text
AgentState.apply_tool_result(action, result)
```

统一处理。

关键更新逻辑在：

```text
agent/models/state.py
```

当前规则：

```text
read / open_file
  -> workspace.current_file
  -> workspace.read_files[path]

write / edit_file
  -> workspace.current_file
  -> workspace.modified = True
  -> workspace.edited_files

list_files
  -> workspace.search_results

search
  -> workspace.search_results

shell
  -> workspace.test_result

git_status
  -> workspace.git_status
```

这样下一轮 Prompt 就能看到最新 observation 和 workspace context。

## 7. 当前最小工具闭环

一个典型 debug 流程可以是：

```text
1. list_files
   先看仓库中有哪些文件。

2. open_file 或 search
   打开可疑文件，或者搜索错误信息 / 函数名。

3. edit_file
   对已经看过上下文的位置做精确替换。

4. shell
   运行 pytest 或 python 脚本验证。

5. finish
   总结修改结果。
```

对应 Agent Loop：

```text
LLM: list_files
Tool: 返回文件列表
State: 记录 observation

LLM: open_file
Tool: 返回代码片段
State: 记录 current_file/read_files

LLM: edit_file
Tool: 修改文件
State: 记录 edited_files/modified

LLM: shell
Tool: 返回测试结果
State: 记录 test_result

LLM: finish
Controller: complete
```

## 8. 当前边界与后续扩展

当前第一版刻意保持简单：

- 不做 AST；
- 不做 Tree-sitter；
- 不做 Embedding / RAG；
- 不做复杂 rollback；
- 不做复杂 shell 权限策略；
- 不引入独立 Observation 类型。

后续可以按这个顺序扩展：

1. `run_tests`
   - 把测试命令从通用 `shell` 中抽出来。
   - 返回更结构化的 `passed/returncode/stdout/stderr`。

2. `grep` / regex search
   - 当前 `search` 是简单 substring search。
   - 后续可以支持 regex、context lines、多处命中。

3. `ToolResult` / `Observation` dataclass
   - 当前 dict 对 MVP 足够。
   - 当工具数量增加后，可以抽象统一结果结构。

4. edit stale check
   - 要求文件先被 `open_file/read`。
   - 或记录 hash，避免基于旧上下文修改。

5. 权限控制
   - 对 `shell/write/edit_file` 增加确认或 allowlist。

## 9. 面试 / 项目展示说法

可以这样讲：

> 我没有让 LLM 直接修改文件，而是让它输出结构化 Action。Dispatcher 根据 Action 调用具体 Tool，Tool 执行后返回 Observation，再由 AgentState 统一记录。这样 Controller、DecisionEngine、Dispatcher、Tool 的职责是分开的。第一版工具模块重点支持 list_files、open_file、edit_file，让 Agent 能完成最小的“发现文件、查看代码、局部修改、运行验证”闭环。

这个设计的重点不是工具数量多，而是闭环清楚、边界明确、后续容易扩展。
