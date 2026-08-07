# Interface 模块：从终端输入到 Agent Loop

本文用于帮助你结合源码理解项目的 Interface 层。重点不是解释 `argparse`、`input()` 等基础语法，而是讲清楚：用户输入如何进入 Agent、各对象的职责和生命周期如何划分，以及 Interface 为什么不能承担推理和工具执行。

## 1. 学习目标

读完本文后，你应该能回答：

1. 为什么 `main.py` 不直接实现 Agent 逻辑？
2. 交互模式和自动化模式如何选择？
3. `TerminalIO`、`cli.py`、`AgentRequest` 分别负责什么？
4. `AgentRequest` 和 `AgentState` 有什么区别？
5. Workspace 为什么属于 Agent 生命周期，而 State 属于单次任务？
6. Interface 如何接入 `DecisionEngine -> Dispatcher -> Tool -> State` 闭环？
7. 为什么测试可以不启动真实终端、不调用真实 LLM？
8. 当前 Interface 距离 Claude Code 式多轮会话还缺什么？

## 2. 完整调用路径

当前一次任务的主要调用链如下：

```text
main.py
  ↓
agent/interface/cli.py
  ├── build_parser()       解析命令行参数
  ├── TerminalIO           必要时询问用户任务
  └── build_request()      规范化外部输入
  ↓
AgentRequest
  ↓
Agent
  ├── WorkspaceManager.initialize()
  ├── DecisionEngine
  ├── ToolDispatcher
  └── TaskController
  ↓
AgentState.from_request()
  ↓
TaskController Agent Loop
  ├── DecisionEngine.decide()
  │     ├── Prompt.build_messages()
  │     └── LLMClient.chat()
  ├── ToolDispatcher.dispatch()
  ├── Tool.run()
  ├── AgentState.apply_tool_result()
  └── AgentState.logger()
  ↓
final AgentState
  ↓
TerminalIO.show_result()
  ↓
进程退出
```

可以把这条链路分成四层：

| 层 | 负责什么 | 不负责什么 |
|---|---|---|
| Interface | 收集输入、选择运行模式、展示结果 | 不做 LLM 决策，不执行工具 |
| Agent 组装层 | 初始化 Workspace 和核心组件 | 不实现具体推理策略 |
| Agent Loop | 推进步骤、决策、工具执行、状态更新 | 不处理终端展示 |
| Trace / Eval | 记录和离线评测运行轨迹 | 不反向控制 Agent 主流程 |

## 3. `main.py`：最薄的进程入口

文件：`main.py`

```python
from agent.interface.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
```

它只做两件事：

1. 调用 Interface 层的 `main()`；
2. 将返回的整数转换成进程退出码。

这样设计的价值是：

- 命令行逻辑集中在 `agent/interface/`；
- 测试可以直接调用 `cli.main(argv, terminal)`，不必启动子进程；
- 以后增加 Web API、IDE 插件或桌面入口时，不需要改 Agent 核心模块。

## 4. `cli.py`：运行模式选择与组件编排

文件：`agent/interface/cli.py`

`cli.py` 是 Interface 层的编排入口，核心职责有三个：

1. 定义可用的命令行参数；
2. 判断交互模式还是自动化模式；
3. 构造 `AgentRequest` 并运行一个 Agent 任务。

### 4.1 参数定义

当前参数包括：

| 参数 | 默认值 | 含义 |
|---|---|---|
| `--task` | `None` | 用户任务；缺失时可能进入交互模式 |
| `--repo` | `.` | Agent 可访问的仓库根目录 |
| `--error-file` | `None` | 可选的 traceback 或失败测试输出文件 |
| `--test-command` | `pytest` | 提供给 Agent 的测试命令 |

这里最关键的变化是：`--task` 在 `argparse` 层不再强制必填，因为“没有传 task”本身就是进入交互模式的信号。

### 4.2 模式选择

核心判断是：

```python
interactive = args.task is None
```

运行规则如下：

| 是否传 `--task` | stdin 是否 TTY | 结果 |
|---|---:|---|
| 是 | 任意 | 自动化模式，直接运行 |
| 否 | 是 | 交互模式，询问 task |
| 否 | 否 | 参数错误，立即退出 |

为什么还要判断 TTY？

TTY 可以粗略理解为“当前 stdin 是否连接真实交互终端”。CI、管道和重定向通常不是 TTY。如果非交互环境缺少 task，程序必须快速失败，不能无限等待用户输入：

```bash
printf '' | python main.py
```

当前会返回退出码 `2`，并提示非交互模式必须提供 `--task`。

### 4.3 自动化模式

示例：

```bash
python main.py \
  --task "Fix the failing tests" \
  --repo /path/to/project \
  --test-command "pytest -q"
```

此时 Interface：

- 不读取 stdin；
- 不打印交互 banner；
- 不显示 `Task >`；
- stdout 只展示最终 Agent 结果。

这个输出约定便于脚本组合。如果底层模块随意 `print(Action(...))`，就会污染自动化输出，所以今天删除了 `DecisionEngine` 中的无条件调试打印。

### 4.4 交互模式

用户进入目标项目目录后运行：

```bash
cd /path/to/project
/home/a_02/coding_assiant/.venv/bin/python /home/a_02/coding_assiant/main.py
```

界面显示：

```text
Coding Assistant
Repository: /path/to/project
Test command: pytest

Task > 修复当前失败的测试
```

第一版只询问真正缺失的 `task`：

- repo 默认当前目录，不重复询问；
- test command 默认 `pytest`，只展示不确认；
- initial error 默认没有，由 Agent 自己调查；
- error file 是可选高级输入，不主动询问。

这体现了“默认值优先、减少用户配置”的原则。

## 5. `TerminalIO`：终端输入输出边界

文件：`agent/interface/terminal.py`

`TerminalIO` 负责：

- 判断 stdin 是否可交互；
- 展示 banner 和当前配置；
- 读取 task；
- 展示运行提示、结果和取消信息。

它不负责：

- 构造 `AgentState`；
- 调用 LLM；
- 执行工具；
- 保存对话历史；
- 决定 Agent 下一步动作。

### 5.1 为什么不直接到处使用 `input()` 和 `print()`？

构造函数允许注入三个流：

```python
TerminalIO(stdin=..., stdout=..., stderr=...)
```

生产环境默认使用 `sys.stdin/stdout/stderr`，测试则传入 `io.StringIO`。这样测试可以模拟终端输入并读取输出，不需要真实键盘和终端。

这是一种很实用的依赖注入：只抽象存在真实替换需求的 IO，不建立复杂接口继承体系。

### 5.2 输入行为

`prompt_task()` 的行为：

- 输入非空：返回去除首尾空白的 task；
- 输入空白：提示重新输入；
- `readline()` 返回空字符串：代表 EOF，返回 `None`；
- Ctrl-C：由 `cli.main()` 捕获并返回 `130`。

`_write()` 每次写完都会 `flush()`。因为 `Task > ` 没有换行，如果不刷新缓冲区，用户可能看不到提示符。

### 5.3 输出所有权

| 内容 | 输出方 | 输出流 |
|---|---|---|
| banner、repo、test command | `TerminalIO` | stdout |
| task prompt、空输入提示 | `TerminalIO` | stdout |
| Running task | `TerminalIO` | stdout |
| 最终回答 | `TerminalIO` | stdout |
| Cancelled | `TerminalIO` | stderr |
| 参数帮助和参数错误 | `argparse` | 进程 stderr |
| Trace | `AgentState.logger()` | JSONL 文件 |

理想边界是：核心业务返回结构化数据，Interface 决定用户看到什么，而不是业务层直接输出。

## 6. `build_request()`：从 CLI 参数到领域输入

`argparse.Namespace` 是 CLI 专属结构，不应该直接进入 Agent 核心。因此 `build_request()` 将它转换为明确的领域对象：

```python
AgentRequest(
    task=args.task,
    repo_path=repo_path,
    initial_error=initial_error,
    test_command=args.test_command,
)
```

### 6.1 Repository 路径规则

```python
repo_path = Path(args.repo).resolve()
```

- 默认 `.` 表示启动程序时的当前目录；
- 相对 `--repo` 根据当前工作目录解析；
- Agent 最终收到绝对路径。

正常交互方式因此是“先进入目标仓库，再启动 Agent”，与 Claude Code 的使用习惯一致。

### 6.2 Error file 路径规则

如果 `--error-file` 是相对路径，它相对于目标 repo 解析：

```text
--repo /project --error-file error.log
=> /project/error.log
```

Interface 读取文件文本后，将内容写入 `initial_error`。Agent 核心不需要知道错误最初来自文件、HTTP 请求还是其他入口。

这也是“输入规范化”的价值：外部表现可以不同，进入 Agent 后使用统一字段。

## 7. `AgentRequest` 与 `AgentState` 的区别

文件：

- `agent/models/request.py`
- `agent/models/state.py`

### 7.1 `AgentRequest`：外部任务输入

```python
@dataclass(slots=True)
class AgentRequest:
    task: str
    repo_path: Path
    initial_error: str | None = None
    test_command: str = "pytest"
```

它表达调用者在任务开始前已知的信息，运行中不应随意变化。

今天将原来的通用 `content: dict[str, Any]` 改成显式字段，原因是：

- 字段含义可以直接从类型和名称看出；
- 避免 `content["error"]` 究竟是源码、路径还是错误文本的歧义；
- State 初始化不再依赖脆弱的字符串 key；
- 单元测试更容易覆盖输入契约。

### 7.2 `AgentState`：单次任务运行时状态

State 会在运行过程中变化，例如：

- 当前步骤；
- 当前目标；
- 最新 observation；
- 当前错误；
- 已读和已编辑文件；
- 测试结果；
- 最终回答。

初始化时：

```text
有 initial_error
  -> current_error = initial_error
  -> goal = 解析错误并定位代码

没有 initial_error
  -> current_error = None
  -> goal = 收集足够上下文
```

`test_command` 和 `initial_error` 还会进入 `shared["input"]`，再由 Prompt context 暴露给 DecisionEngine。

### 7.3 为什么不把 Request 直接塞给 Prompt？

Prompt 只应该获得下一次决策真正需要的 compact context。Request 是外部输入模型，State 是运行时模型，Prompt context 是面向 LLM 的投影，三者职责不同：

```text
AgentRequest      外部调用输入
AgentState        完整运行时事实
Prompt Context    下一轮决策所需信息
Trace Snapshot    持久化和评测所需信息
```

## 8. Agent 与 Workspace 生命周期

文件：

- `agent/agent.py`
- `agent/workspace/manager.py`
- `agent/workspace/repository/scanner.py`
- `agent/workspace/context.py`

| 对象 | 生命周期 | 主要职责 |
|---|---|---|
| `Agent` | 一个 Agent 实例 | 组装环境、决策、工具和控制器 |
| `WorkspaceManager` | Agent / 仓库级 | 初始化仓库环境 |
| `Workspace` | Agent / 仓库级 | 保存 RepositoryInfo |
| `AgentRequest` | 一次调用输入 | 描述任务和显式参数 |
| `AgentState` | 单次任务 | 保存当前运行事实 |
| `TaskController` | 单次任务执行 | 推进步骤与结束状态 |

当前 CLI 每次只构造一个 Agent、运行一个任务，因此 Workspace 和 State 的寿命看起来一致。但架构上必须区分：未来一个 Agent 处理多个任务时，Workspace 可以复用，而每个任务仍应创建新的 State。

`RepositoryScanner` 是底层扫描能力，不能直接暴露给 Prompt 或 DecisionEngine。正确路径是：

```text
RepositoryScanner
  -> RepositoryInfo
  -> WorkspaceManager / Workspace
  -> ContextBuilder
  -> WorkspaceState.to_prompt_context()
  -> Prompt
```

## 9. Interface 如何接入 Agent Loop

文件：`agent/controller/controller.py`

`Agent.run(request)` 会：

1. 通过 `AgentState.from_request()` 创建单次任务状态；
2. 将 Workspace 中扫描得到的 repository 信息挂到 State；
3. 将 State 交给 `TaskController.run()`。

Controller 每轮执行：

```text
advance_step
  -> DecisionEngine.decide(state)
  -> ToolDispatcher.dispatch(action, state)
  -> Tool.run(params, state)
  -> state.apply_tool_result(action, result)
  -> 下一轮
```

Controller 只控制流程，不推理；DecisionEngine 只决策，不执行工具；Dispatcher 只路由；Tool 只执行动作；State 统一吸收结果。

这套边界使错误更容易定位：

- 重复 action：看 Prompt / DecisionEngine / Controller policy；
- 工具执行错误：看具体 Tool；
- 工具结果没有进入下一轮：看 Dispatcher 和 State；
- 终端输出混乱：看 Interface 是否被底层 `print()` 越界。

## 10. DecisionEngine、Prompt 与 Action 契约

文件：

- `agent/decision/engine.py`
- `agent/prompt/build_prompt.py`
- `agent/models/action.py`
- `agent/llm/client.py`

模型不是直接执行 Python 函数，而是返回一个 JSON Action：

```json
{
  "type": "open_file",
  "params": {"path": "agent/interface/cli.py"},
  "reason": "Inspect the current interface flow."
}
```

其中：

- `ActionType` 定义合法 action 名称；
- `ACTION_SPECS` 定义工具用途和参数，进入 Prompt；
- `DecisionEngine` 负责解析、校验并转换成 `Action`；
- 无效 JSON、未知 action 或 LLM 请求失败会安全地转为 `finish`。

`LLMClient` 只负责消息规范化、API 调用、重试和响应包装，不应该解析 Agent 领域中的 action。

今天还统一了 `parse_error` 的公开参数：

```text
正式参数：text
兼容参数：error
```

Prompt 只展示 `text`；Tool 暂时接受旧 `error`，便于已有调用平滑迁移。

## 11. Tool 执行与 State 回写

文件：

- `agent/dispatcher/dispatcher.py`
- `agent/tools/`
- `agent/models/state.py`

Tool 当前返回普通字典：

```python
{"ok": True, "path": "main.py", "content": "..."}
```

Dispatcher 执行后统一调用：

```python
state.apply_tool_result(action.type, result)
```

State 会更新两类信息：

1. `current_observation`：保存最新动作和结果；
2. `WorkspaceState`：保存下一轮仍需要的事实，如 read files、edited files、search results 和 test result。

失败结果会进入 `current_error` 并增加 retry count，成功结果通常会清空旧错误。

目前没有引入独立 `Observation` 或复杂 ToolResult 类型，是为了保持 MVP 简单。等实际需求证明普通字典难以维护时，再增加类型层更合理。

## 12. Trace 和 Eval 为什么独立

文件：

- `agent/models/state.py`
- `eval/trace_reader.py`
- `eval/check/`

State 现在有三种不同输出视图：

| 视图 | 用途 | 特点 |
|---|---|---|
| `to_dict()` | 完整状态表达 | 保留较完整运行数据 |
| `get_prompt_context()` | 下一轮 LLM 决策 | 只含决策需要的信息 |
| `to_trace_dict()` | JSONL 持久化与评测 | 紧凑、可观察、避免日志膨胀 |

今天增加 compact trace 的原因是，旧 trace 会重复保存完整文件内容和大段工具输出，8 个步骤就可能生成数百 KB 日志。

当前压缩策略包括：

- read files 只保存路径列表，不保存全部源码；
- stdout、stderr、content 超过阈值时截断；
- 不保存 `last_llm_response`；
- 保存 `last_action` 和紧凑 `last_tool_result`，支持 Eval 恢复事件。

`eval/trace_reader.py` 会兼容不同 trace 形态：

- 优先读取 `current_observation`；
- 兼容旧 history；
- 从 `shared.last_action` 识别 tool；
- 从 `shared.last_tool_result` 恢复结果；
- 最后再尝试顶层旧字段。

Eval 是旁路消费者，不应该为了评测而把大量逻辑塞回 Controller。

## 13. 测试如何绕开真实终端和 LLM

### 13.1 Interface 测试

文件：`tests/test_cli.py`

核心测试缝隙：

```python
main(argv=[...], terminal=fake_terminal)
```

测试通过 `TTYInput` 模拟 TTY，通过 `StringIO` 捕获输出，通过 monkeypatch 将真实 `Agent` 换成 `FakeAgent`。

因此 Interface 测试只验证：

- 模式选择；
- 输入规范化；
- Request 构造；
- EOF / Ctrl-C；
- stdout / stderr 约定。

它不会初始化真实 Workspace、调用模型或执行工具。

### 13.2 DecisionEngine 测试

文件：`tests/test_decision_engine.py`

向 `DecisionEngine` 注入 `FakeLLMClient`，返回固定 JSON。测试可以验证 Action 解析和“不得直接打印”规则，而不访问模型服务。

### 13.3 Tool 与 State 测试

- `tmp_path` 创建隔离仓库；
- 直接运行 Tool 测试文件行为；
- 通过 Dispatcher 测试 Tool -> State 集成；
- 直接构造 Request 测试 State 初始化。

这是分层架构的重要收益：每层都能单独验证。

## 14. 当前异常和退出码

| 场景 | 当前行为 |
|---|---|
| 正常完成 | 输出 final answer，退出 `0` |
| 交互时 EOF | 不运行 Agent，退出 `0` |
| 输入 task 时 Ctrl-C | stderr 输出 Cancelled，退出 `130` |
| 非 TTY 且没有 task | argparse 错误，退出 `2` |
| 显式空 task | argparse 错误，退出 `2` |
| error file 不存在 | `FileNotFoundError` 向上抛出 |
| repo 不存在或不是目录 | Workspace 初始化异常向上抛出 |
| AgentState 状态为 failed | 打印失败答案，但 CLI 目前仍退出 `0` |

这里仍有改进空间：未来需要为自动化场景定义 Agent failed、模型错误和内部异常的稳定退出码或 JSON 输出协议。

## 15. 当前 MVP 边界

当前 Interface 已经具备：

- 无参数 TTY 任务询问；
- flags 自动化模式；
- 可测试 IO；
- 单次任务运行；
- 基本取消和非交互保护。

暂时不具备：

- 多轮用户会话和上下文历史；
- prompt history、方向键、多行编辑、补全；
- slash commands；
- token streaming 和实时工具进度；
- `--json` 等机器可读输出；
- 完整异常到退出码映射；
- 专用 `run_tests` 工具；
- 真实仓库端到端 smoke test。

不要简单在 CLI 外加一个 `while True` 就称为多轮 Agent。真正多轮需要先回答：

- 是否复用 Agent 和 Workspace？
- 每一轮是否创建新 State？
- 用户对话历史保存在哪里？
- 后续消息如何引用前一轮结果？
- Workspace 何时刷新？

更合理的扩展是增加独立 `Session` / `Conversation` 层，而不是让 `TerminalIO` 或单次任务 `AgentState` 承担会话职责。

## 16. 推荐源码阅读顺序

下一次可以按以下顺序边读源码边对照本文：

1. `main.py`：进程入口；
2. `agent/interface/terminal.py`：输入输出边界；
3. `agent/interface/cli.py`：模式选择和请求构造；
4. `agent/models/request.py`：外部输入契约；
5. `agent/agent.py`：组件组装和 Workspace；
6. `agent/models/state.py`：单次任务状态；
7. `agent/controller/controller.py`：Agent Loop；
8. `agent/decision/engine.py` 与 `agent/prompt/build_prompt.py`：决策；
9. `agent/dispatcher/dispatcher.py` 与 `agent/tools/`：执行；
10. `eval/trace_reader.py` 与 `eval/check/`：离线评测。

建议每读一层都回答三个问题：

```text
这一层接收什么？
这一层输出什么？
这一层明确不负责什么？
```

如果能回答这三个问题，你就掌握了该模块的核心职责，而不只是看懂了代码语句。