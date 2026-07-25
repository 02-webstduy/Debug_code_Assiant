# Coding Assistant

一个基于 Large Language Model 的自主代码调试 Agent。

该项目尝试从零实现一个轻量级 Coding Agent，包括：

- Agent 状态管理
- 决策循环（Agent Loop）
- Tool Calling
- 代码仓库分析
- 错误定位
- 文件修改
- 执行测试
- Trajectory 记录与运行分析

目标是探索类似 SWE-agent / OpenHands / Codex 类 Coding Agent 的核心架构设计。

---

## ✨ Features

### Agent Loop

采用循环式 Agent 架构：

```
User Task

    ↓

Agent State

    ↓

Decision Engine

    ↓

Tool Dispatcher

    ↓

Tool Execution

    ↓

Observation

    ↓

State Update

    ↓

Next Step
```

Agent 会根据当前状态不断决策下一步行动，而不是一次性生成答案。


---

### State-driven Architecture

整个 Agent 运行过程由 State 驱动。

State 保存：

- 当前任务
- 当前执行步骤
- 错误信息
- 已读取文件
- 已修改文件
- Tool 执行结果
- Agent 历史轨迹


示例：

```json
{
    "task": "Debug this Python code",

    "current_step": 3,

    "current_error": "SyntaxError",

    "edited_files": [
        "src/main.py"
    ],

    "status": "running"
}
```

---

### Decision Engine

Decision Engine 负责根据当前 State 选择下一步 Action。

例如：

```json
{
    "tool": "read_file",
    "reason": "需要读取错误位置附近代码进行分析"
}
```

模型只负责：

```
Reasoning

+

Action Selection
```

具体执行由 Tool 层完成。


---

### Tool System

工具采用模块化设计：

```
Dispatcher

    |

    +-- parse_error

    +-- read_file

    +-- search_code

    +-- edit_file

    +-- run_test
```

Agent 可以通过调用不同 Tool 与代码环境交互。


---

### Trajectory Logging

为了方便 Debug 和 Agent 优化，系统会记录完整执行轨迹：

```
logs/

 └── session_xxx/

       state.json

       trajectory.json

       prompts/

       tool_calls/
```

记录：

- LLM 输入
- LLM 输出
- Tool 调用
- Tool 返回
- State变化


可以用于：

- Agent Debug
- Prompt 优化
- 行为分析
- Replay


---

## 🏗 Architecture

项目整体结构：

```
coding_assistant/

├── agent/
│
│   └── agent.py
│
├── controller/
│
│   └── controller.py
│
├── decision/
│
│   └── decision_engine.py
│
├── tools/
│
│   ├── parser.py
│   ├── file_tool.py
│   └── test_tool.py
│
├── state/
│
│   └── state.py
│
├── prompts/
│
│   └── decision_prompt.txt
│
├── config/
│
│   └── config.example.yaml
│
├── logs/
│
└── main.py
```

---

# 🚀 Quick Start

## 1. Clone

```bash
git clone https://github.com/your-name/coding-assistant.git

cd coding-assistant
```

---

## 2. Install dependencies

建议使用虚拟环境：

```bash
python -m venv .venv

source .venv/bin/activate
```

安装：

```bash
pip install -r requirements.txt
```

---

## 3. Configure Model

复制配置：

```bash
cp config/config.example.yaml config/config.yaml
```

修改：

```yaml
model:

  name:
    your-model

  base_url:
    http://localhost:8000/v1
```

支持：

- OpenAI Compatible API
- 本地部署模型
- vLLM


---

## 4. Run

示例：

```bash
python main.py \
--task "Debug this Python code" \
--repo_path ./example
```


---

# 🔄 Execution Example


输入：

```
Debug this Python code:

error.log
```

Agent:

```
Step 0

Decision:
parse_error


Step 1

Decision:
read_file


Step 2

Decision:
edit_file


Step 3

Decision:
run_test
```


最终输出：

```
Bug located.

File modified.

Tests passed.
```

---

# 🧩 Design Philosophy

本项目主要关注 Coding Agent 的核心问题：

## 1. How Agent thinks

通过：

- Decision Engine
- Prompt Design
- Structured Output


## 2. How Agent acts

通过：

- Tool Calling
- Dispatcher
- Environment Interaction


## 3. How Agent remembers

通过：

- State
- Trajectory
- Logs


## 4. How Agent improves

通过：

- Execution Replay
- Error Analysis
- Prompt Optimization


---

# 📌 Roadmap


## Completed

- [x] Agent Loop
- [x] State Management
- [x] Tool Dispatcher
- [x] Error Parsing
- [x] Local LLM Support
- [x] Execution Logging


## TODO

- [ ] Better Repository Understanding
- [ ] Code Search / Symbol Index
- [ ] Repository Map
- [ ] Context Compression
- [ ] Planning Module
- [ ] Memory Module
- [ ] Evaluation System
- [ ] SWE-bench Integration


---

# 📚 Reference

Inspired by:

- SWE-agent
- OpenHands
- OpenAI Codex
- aider


---

# License

MIT