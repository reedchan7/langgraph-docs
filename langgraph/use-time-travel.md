<!--
  LangGraph 官方文档 · 中文翻译版
  标题：时间旅行 (Time Travel)
  原文：https://docs.langchain.com/oss/python/langgraph/use-time-travel
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

# 使用时间旅行 (Time Travel)

当使用会进行基于模型决策的非确定性系统（例如由 LLM 驱动的智能体 (Agent)）时，详细检查其决策过程是很有用的：

1. <Icon icon="bulb" size={16} /> **理解推理**：分析导致成功结果的步骤。
2. <Icon icon="bug" size={16} /> **调试错误**：确定错误在哪里以及为什么发生。
3. <Icon icon="search" size={16} /> **探索替代方案**：测试不同的路径以发现更好的解决方案。

LangGraph 提供时间旅行功能来支持这些用例。具体来说，你可以从先前的检查点 (Checkpoint) 恢复执行 — 要么重新播放相同的状态 (State)，要么修改它以探索替代方案。在所有情况下，恢复过去的执行会在历史中产生新的分支。

要在 LangGraph 中使用时间旅行：

1. 使用 [`invoke`](https://reference.langchain.com/python/langgraph/graphs/#langgraph.graph.state.CompiledStateGraph.invoke) 或 [`stream`](https://reference.langchain.com/python/langgraph/graphs/#langgraph.graph.state.CompiledStateGraph.stream) 方法用初始输入[运行图](#1-run-the-graph)。
2. [识别现有线程 (Thread) 中的检查点](#2-identify-a-checkpoint)：使用 [`get_state_history`](https://reference.langchain.com/python/langgraph/graphs/#langgraph.graph.state.CompiledStateGraph.get_state_history) 方法检索特定 `thread_id` 的执行历史记录并定位所需的 `checkpoint_id`。
   或者，在你想要执行暂停的节点 (Node) 之前设置[中断 (Interrupt)](/oss/python/langgraph/interrupts)。然后你可以找到记录到该中断为止的最近检查点。
3. [更新图状态（可选）](#3-update-the-state-optional)：使用 [`update_state`](https://reference.langchain.com/python/langgraph/graphs/#langgraph.graph.state.CompiledStateGraph.update_state) 方法在检查点处修改图的状态，并从替代状态恢复执行。
4. [从检查点恢复执行](#4-resume-execution-from-the-checkpoint)：使用 `invoke` 或 `stream` 方法，输入为 `None`，配置包含适当的 `thread_id` 和 `checkpoint_id`。

## 在工作流中

此示例构建一个简单的 LangGraph 工作流，该工作流生成一个笑话话题并使用 LLM 编写笑话。它演示了如何运行图、检索过去的执行检查点、可选地修改状态，以及从选定的检查点恢复执行以探索替代结果。

### 设置

要在此示例中构建此工作流，你需要设置 Anthropic LLM 并安装所需的依赖项：

1. 安装依赖项：

```bash  theme={null}
pip install langchain_core langchain-anthropic langgraph
```

2. 初始化 LLM：

```python  theme={null}
import os
import getpass

from langchain_anthropic import ChatAnthropic

def _set_env(var: str):
    if not os.environ.get(var):
        os.environ[var] = getpass.getpass(f"{var}: ")


_set_env("ANTHROPIC_API_KEY")

llm = ChatAnthropic(model="claude-sonnet-4-5-20250929")
```

<Tip>
  注册 [LangSmith](https://smith.langchain.com) 以快速发现问题并改进 LangGraph 项目的性能。LangSmith 让你使用追踪数据来调试、测试和监控用 LangGraph 构建的 LLM 应用。你还可以[从 LangSmith 获取追踪](/langsmith/export-traces#fetch-a-single-run-by-id)以在本地重放和调试生产问题。
</Tip>

3. 实现工作流
   工作流的实现是一个简单的图，有两个节点 (Node)，一个用于生成笑话话题，另一个用于编写笑话本身，以及一个状态 (State) 来存储中间值。

```python  theme={null}
import uuid

from typing_extensions import TypedDict, NotRequired
from langgraph.graph import StateGraph, START, END
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver


class State(TypedDict):
    topic: NotRequired[str]
    joke: NotRequired[str]


model = init_chat_model(
    "claude-sonnet-4-5-20250929",
    temperature=0,
)


def generate_topic(state: State):
    """LLM call to generate a topic for the joke"""
    msg = model.invoke("Give me a funny topic for a joke")
    return {"topic": msg.content}


def write_joke(state: State):
    """LLM call to write a joke based on the topic"""
    msg = model.invoke(f"Write a short joke about {state['topic']}")
    return {"joke": msg.content}


# Build workflow
workflow = StateGraph(State)

# Add nodes
workflow.add_node("generate_topic", generate_topic)
workflow.add_node("write_joke", write_joke)

# Add edges to connect nodes
workflow.add_edge(START, "generate_topic")
workflow.add_edge("generate_topic", "write_joke")
workflow.add_edge("write_joke", END)

# Compile
checkpointer = InMemorySaver()
graph = workflow.compile(checkpointer=checkpointer)
graph
```

### 1. 运行图

要启动工作流，调用 [`invoke`](https://reference.langchain.com/python/langgraph/graphs/#langgraph.graph.state.CompiledStateGraph.invoke)，不需要任何输入。记下 `thread_id` 以追踪此执行并稍后检索其检查点。

```python  theme={null}
config = {
    "configurable": {
        "thread_id": uuid.uuid4(),
    }
}
state = graph.invoke({}, config)

print(state["topic"])
print()
print(state["joke"])
```

**输出：**

```
How about "The Secret Life of Socks in the Dryer"? You know, exploring the mysterious phenomenon of how socks go into the laundry as pairs but come out as singles. Where do they go? Are they starting new lives elsewhere? Is there a sock paradise we don't know about? There's a lot of comedic potential in the everyday mystery that unites us all!

# The Secret Life of Socks in the Dryer

I finally discovered where all my missing socks go after the dryer. Turns out they're not missing at all—they've just eloped with someone else's socks from the laundromat to start new lives together.

My blue argyle is now living in Bermuda with a red polka dot, posting vacation photos on Sockstagram and sending me lint as alimony.
```

### 2. 识别检查点

要从图运行中的先前点继续，使用 [`get_state_history`](https://reference.langchain.com/python/langgraph/graphs/#langgraph.graph.state.CompiledStateGraph.get_state_history) 检索所有状态并选择要恢复执行的状态。

```python  theme={null}
# The states are returned in reverse chronological order.
states = list(graph.get_state_history(config))

for state in states:
    print(state.next)
    print(state.config["configurable"]["checkpoint_id"])
    print()
```

**输出：**

```
()
1f02ac4a-ec9f-6524-8002-8f7b0bbeed0e

('write_joke',)
1f02ac4a-ce2a-6494-8001-cb2e2d651227

('generate_topic',)
1f02ac4a-a4e0-630d-8000-b73c254ba748

('__start__',)
1f02ac4a-a4dd-665e-bfff-e6c8c44315d9
```

```python  theme={null}
# This is the state before last (states are listed in chronological order)
selected_state = states[1]
print(selected_state.next)
print(selected_state.values)
```

**输出：**

```
('write_joke',)
{'topic': 'How about "The Secret Life of Socks in the Dryer"? You know, exploring the mysterious phenomenon of how socks go into the laundry as pairs but come out as singles. Where do they go? Are they starting new lives elsewhere? Is there a sock paradise we don\'t know about? There\'s a lot of comedic potential in the everyday mystery that unites us all!'}
```

<a id="optional" />

### 3. 更新状态（可选）

[`update_state`](https://reference.langchain.com/python/langgraph/graphs/#langgraph.graph.state.CompiledStateGraph.update_state) 将创建一个新检查点。新检查点将与同一线程关联，但会有新的检查点 ID。

```python  theme={null}
new_config = graph.update_state(selected_state.config, values={"topic": "chickens"})
print(new_config)
```

**输出：**

```
{'configurable': {'thread_id': 'c62e2e03-c27b-4cb6-8cea-ea9bfedae006', 'checkpoint_ns': '', 'checkpoint_id': '1f02ac4a-ecee-600b-8002-a1d21df32e4c'}}
```

### 4. 从检查点恢复执行

要从选定的检查点恢复执行，使用指向新检查点的配置调用 [`invoke`](https://reference.langchain.com/python/langgraph/graphs/#langgraph.graph.state.CompiledStateGraph.invoke)。

```python  theme={null}
graph.invoke(None, new_config)
```

**输出：**

```python  theme={null}
{'topic': 'chickens',
 'joke': 'Why did the chicken join a band?\n\nBecause it had excellent drumsticks!'}
```

***

<Callout icon="edit">
  [在 GitHub 上编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/use-time-travel.mdx)或[提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 将这些文档](/use-these-docs)连接到 Claude、VSCode 等以获得实时答案。
</Callout>