<!--
  LangGraph 官方文档 · 中文翻译版
  标题：流式输出 (Streaming)
  原文：https://docs.langchain.com/oss/python/langgraph/streaming
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

# 流式输出 (Streaming)

LangGraph 实现了一套流式输出系统来呈现实时更新。流式输出对于增强基于大语言模型构建的应用的响应能力至关重要。通过逐步显示输出，即使在完整响应还未准备好的情况下，流式输出也能显著改善用户体验，特别是在处理大语言模型延迟的场景中。

使用 LangGraph 流式输出的功能：

* <Icon icon="share" size={16} /> [**流式输出图状态**](#stream-graph-state) — 使用 `updates` 和 `values` 模式获取状态更新 / 值。
* <Icon icon="chart-bar" size={16} /> [**流式输出子图输出**](#stream-subgraph-outputs) — 包含来自父图和任何嵌套子图的输出。
* <Icon icon="binary" size={16} /> [**流式输出大语言模型令牌**](#messages) — 从任何地方捕获令牌流：在节点内、子图内或工具内。
* <Icon icon="table" size={16} /> [**流式输出自定义数据**](#stream-custom-data) — 直接从工具函数发送自定义更新或进度信号。
* <Icon icon="stack-push" size={16} /> [**使用多个流式输出模式**](#stream-multiple-modes) — 选择 `values`（完整状态）、`updates`（状态增量）、`messages`（大语言模型令牌 + 元数据）、`custom`（任意用户数据）或 `debug`（详细跟踪）。

## 支持的流式输出模式

将以下一个或多个流式输出模式作为列表传递给 [`stream`](https://reference.langchain.com/python/langgraph/graphs/#langgraph.graph.state.CompiledStateGraph.stream) 或 [`astream`](https://reference.langchain.com/python/langgraph/graphs/#langgraph.graph.state.CompiledStateGraph.astream) 方法：

| 模式 | 描述 |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `values` | 流式输出图执行每一步后的完整状态值。 |
| `updates` | 流式输出图执行每一步后对状态的更新。如果在同一步中进行了多个更新（例如，多个节点运行），这些更新将分别流式输出。 |
| `custom` | 流式输出来自图节点内部的自定义数据。 |
| `messages` | 流式输出来自任何图节点调用大语言模型的 2 元组（大语言模型令牌、元数据）。 |
| `debug` | 在图执行过程中流式输出尽可能多的信息。 |

## 基本使用示例

LangGraph 图公开了 [`stream`](https://reference.langchain.com/python/langgraph/pregel/#langgraph.pregel.Pregel.stream)（同步）和 [`astream`](https://reference.langchain.com/python/langgraph/pregel/#langgraph.pregel.Pregel.astream)（异步）方法来将流式输出作为迭代器返回。

```python  theme={null}
for chunk in graph.stream(inputs, stream_mode="updates"):
    print(chunk)
```

<Accordion title="扩展示例：流式输出更新">
  ```python  theme={null}
  from typing import TypedDict
  from langgraph.graph import StateGraph, START, END

  class State(TypedDict):
      topic: str
      joke: str

  def refine_topic(state: State):
      return {"topic": state["topic"] + " and cats"}

  def generate_joke(state: State):
      return {"joke": f"This is a joke about {state['topic']}"}

  graph = (
      StateGraph(State)
      .add_node(refine_topic)
      .add_node(generate_joke)
      .add_edge(START, "refine_topic")
      .add_edge("refine_topic", "generate_joke")
      .add_edge("generate_joke", END)
      .compile()
  )

  # stream() 方法返回一个迭代器，它产生流式输出
  for chunk in graph.stream(  # [!code highlight]
      {"topic": "ice cream"},
      # 设置 stream_mode="updates" 以便仅流式输出图状态每个节点后的更新
      # 其他流式输出模式也可用。详见支持的流式输出模式
      stream_mode="updates",  # [!code highlight]
  ):
      print(chunk)
  ```

  ```python  theme={null}
  {'refineTopic': {'topic': 'ice cream and cats'}}
  {'generateJoke': {'joke': 'This is a joke about ice cream and cats'}}
  ```
</Accordion>

## 使用多个流式输出模式

你可以将一个列表作为 `stream_mode` 参数传递，以同时流式输出多个模式。

流式输出的结果将是 `(mode, chunk)` 的元组，其中 `mode` 是流式输出模式的名称，`chunk` 是该模式流式输出的数据。

```python  theme={null}
for mode, chunk in graph.stream(inputs, stream_mode=["updates", "custom"]):
    print(chunk)
```

## 流式输出图状态

使用流式输出模式 `updates` 和 `values` 来流式输出图执行时的状态。

* `updates` 流式输出图每一步后对状态的**更新**。
* `values` 流式输出图每一步后状态的**完整值**。

```python  theme={null}
from typing import TypedDict
from langgraph.graph import StateGraph, START, END


class State(TypedDict):
  topic: str
  joke: str


def refine_topic(state: State):
    return {"topic": state["topic"] + " and cats"}


def generate_joke(state: State):
    return {"joke": f"This is a joke about {state['topic']}"}

graph = (
  StateGraph(State)
  .add_node(refine_topic)
  .add_node(generate_joke)
  .add_edge(START, "refine_topic")
  .add_edge("refine_topic", "generate_joke")
  .add_edge("generate_joke", END)
  .compile()
)
```

<Tabs>
  <Tab title="updates">
    使用此模式可仅流式输出每一步后节点返回的**状态更新**。流式输出的结果包含节点的名称以及更新内容。

    ```python  theme={null}
    for chunk in graph.stream(
        {"topic": "ice cream"},
        stream_mode="updates",  # [!code highlight]
    ):
        print(chunk)
    ```
  </Tab>

  <Tab title="values">
    使用此模式可流式输出每一步后图的**完整状态**。

    ```python  theme={null}
    for chunk in graph.stream(
        {"topic": "ice cream"},
        stream_mode="values",  # [!code highlight]
    ):
        print(chunk)
    ```
  </Tab>
</Tabs>

## 流式输出子图输出

要在流式输出中包含来自[子图](/oss/python/langgraph/use-subgraphs)的输出，你可以在父图的 `.stream()` 方法中设置 `subgraphs=True`。这将流式输出来自父图和任何子图的输出。

输出将作为元组 `(namespace, data)` 流式输出，其中 `namespace` 是一个元组，包含调用子图的节点的路径，例如 `("parent_node:<task_id>", "child_node:<task_id>")`。

```python  theme={null}
for chunk in graph.stream(
    {"foo": "foo"},
    # 设置 subgraphs=True 以流式输出来自子图的输出
    subgraphs=True,  # [!code highlight]
    stream_mode="updates",
):
    print(chunk)
```

<Accordion title="扩展示例：从子图流式输出">
  ```python  theme={null}
  from langgraph.graph import START, StateGraph
  from typing import TypedDict

  # 定义子图
  class SubgraphState(TypedDict):
      foo: str  # 注意此键与父图状态共享
      bar: str

  def subgraph_node_1(state: SubgraphState):
      return {"bar": "bar"}

  def subgraph_node_2(state: SubgraphState):
      return {"foo": state["foo"] + state["bar"]}

  subgraph_builder = StateGraph(SubgraphState)
  subgraph_builder.add_node(subgraph_node_1)
  subgraph_builder.add_node(subgraph_node_2)
  subgraph_builder.add_edge(START, "subgraph_node_1")
  subgraph_builder.add_edge("subgraph_node_1", "subgraph_node_2")
  subgraph = subgraph_builder.compile()

  # 定义父图
  class ParentState(TypedDict):
      foo: str

  def node_1(state: ParentState):
      return {"foo": "hi! " + state["foo"]}

  builder = StateGraph(ParentState)
  builder.add_node("node_1", node_1)
  builder.add_node("node_2", subgraph)
  builder.add_edge(START, "node_1")
  builder.add_edge("node_1", "node_2")
  graph = builder.compile()

  for chunk in graph.stream(
      {"foo": "foo"},
      stream_mode="updates",
      # 设置 subgraphs=True 以流式输出来自子图的输出
      subgraphs=True,  # [!code highlight]
  ):
      print(chunk)
  ```

  ```
  ((), {'node_1': {'foo': 'hi! foo'}})
  (('node_2:dfddc4ba-c3c5-6887-5012-a243b5b377c2',), {'subgraph_node_1': {'bar': 'bar'}})
  (('node_2:dfddc4ba-c3c5-6887-5012-a243b5b377c2',), {'subgraph_node_2': {'foo': 'hi! foobar'}})
  ((), {'node_2': {'foo': 'hi! foobar'}})
  ```

  **注意**我们不仅收到节点更新，还收到了命名空间，它告诉我们从哪个图（或子图）进行流式输出。
</Accordion>

<a id="debug" />

### 调试

使用 `debug` 流式输出模式在图执行过程中流式输出尽可能多的信息。流式输出的结果包含节点的名称以及完整状态。

```python  theme={null}
for chunk in graph.stream(
    {"topic": "ice cream"},
    stream_mode="debug",  # [!code highlight]
):
    print(chunk)
```

<a id="messages" />

## 大语言模型令牌

使用 `messages` 流式输出模式从图的任何部分**逐个令牌地**流式输出大语言模型 (LLM) 输出，包括节点、工具、子图或任务。

来自[`messages` 模式](#supported-stream-modes)的流式输出是一个元组 `(message_chunk, metadata)`，其中：

* `message_chunk`：来自大语言模型的令牌或消息片段。
* `metadata`：一个包含有关图节点和大语言模型调用详情的字典。

> 如果你的大语言模型在 LangChain 集成中不可用，你可以改用 `custom` 模式流式输出其输出。详见[与任何大语言模型一起使用](#use-with-any-llm)。

<Warning>
  **Python < 3.11 中的异步需要手动配置**
  当使用 Python < 3.11 并进行异步代码操作时，必须显式将 [`RunnableConfig`](https://reference.langchain.com/python/langchain-core/runnables/config/RunnableConfig) 传递给 `ainvoke()`，以启用正确的流式输出。详见 [Python < 3.11 中的异步](#async)或升级到 Python 3.11+。
</Warning>

```python  theme={null}
from dataclasses import dataclass

from langchain.chat_models import init_chat_model
from langgraph.graph import StateGraph, START


@dataclass
class MyState:
    topic: str
    joke: str = ""


model = init_chat_model(model="gpt-4.1-mini")

def call_model(state: MyState):
    """调用大语言模型生成关于某个主题的笑话"""
    # 注意即使使用 .invoke 而非 .stream 运行大语言模型，消息事件也会被发出
    model_response = model.invoke(  # [!code highlight]
        [
            {"role": "user", "content": f"Generate a joke about {state.topic}"}
        ]
    )
    return {"joke": model_response.content}

graph = (
    StateGraph(MyState)
    .add_node(call_model)
    .add_edge(START, "call_model")
    .compile()
)

# "messages" 流式输出模式返回一个元组迭代器 (message_chunk, metadata)
# 其中 message_chunk 是大语言模型流式输出的令牌，metadata 是一个包含关于图节点信息的字典
# 其中大语言模型被调用，以及其他信息
for message_chunk, metadata in graph.stream(
    {"topic": "ice cream"},
    stream_mode="messages",  # [!code highlight]
):
    if message_chunk.content:
        print(message_chunk.content, end="|", flush=True)
```

#### 按大语言模型调用过滤

你可以将 `tags` 与大语言模型调用相关联，以按大语言模型调用过滤流式输出的令牌。

```python  theme={null}
from langchain.chat_models import init_chat_model

# model_1 标记为 "joke"
model_1 = init_chat_model(model="gpt-4.1-mini", tags=['joke'])
# model_2 标记为 "poem"
model_2 = init_chat_model(model="gpt-4.1-mini", tags=['poem'])

graph = ... # 定义一个使用这些大语言模型的图

# 流式输出模式设置为 "messages" 以流式输出大语言模型令牌
# 元数据包含关于大语言模型调用的信息，包括标签
async for msg, metadata in graph.astream(
    {"topic": "cats"},
    stream_mode="messages",  # [!code highlight]
):
    # 按照元数据中的 tags 字段过滤流式输出的令牌，仅包含
    # 来自带有 "joke" 标签的大语言模型调用的令牌
    if metadata["tags"] == ["joke"]:
        print(msg.content, end="|", flush=True)
```

<Accordion title="扩展示例：按标签过滤">
  ```python  theme={null}
  from typing import TypedDict

  from langchain.chat_models import init_chat_model
  from langgraph.graph import START, StateGraph

  # joke_model 标记为 "joke"
  joke_model = init_chat_model(model="gpt-4.1-mini", tags=["joke"])
  # poem_model 标记为 "poem"
  poem_model = init_chat_model(model="gpt-4.1-mini", tags=["poem"])


  class State(TypedDict):
        topic: str
        joke: str
        poem: str


  async def call_model(state, config):
        topic = state["topic"]
        print("Writing joke...")
        # 注意：对于 python < 3.11，需要显式传递 config
        # 因为上下文变量支持在此之前未添加：https://docs.python.org/3/library/asyncio-task.html#creating-tasks
        # 显式传递 config 以确保上下文变量正确传播
        # 对于 Python < 3.11 使用异步代码时需要此操作。详见异步部分获取更多详情
        joke_response = await joke_model.ainvoke(
              [{"role": "user", "content": f"Write a joke about {topic}"}],
              config,
        )
        print("\n\nWriting poem...")
        poem_response = await poem_model.ainvoke(
              [{"role": "user", "content": f"Write a short poem about {topic}"}],
              config,
        )
        return {"joke": joke_response.content, "poem": poem_response.content}


  graph = (
        StateGraph(State)
        .add_node(call_model)
        .add_edge(START, "call_model")
        .compile()
  )

  # 流式输出模式设置为 "messages" 以流式输出大语言模型令牌
  # 元数据包含关于大语言模型调用的信息，包括标签
  async for msg, metadata in graph.astream(
        {"topic": "cats"},
        stream_mode="messages",
  ):
      if metadata["tags"] == ["joke"]:
          print(msg.content, end="|", flush=True)
  ```
</Accordion>

#### 按节点过滤

要仅流式输出来自特定节点的令牌，使用 `stream_mode="messages"` 并通过流式输出元数据中的 `langgraph_node` 字段过滤输出：

```python  theme={null}
# "messages" 流式输出模式返回一个元组 (message_chunk, metadata)
# 其中 message_chunk 是大语言模型流式输出的令牌，metadata 是一个包含关于图节点信息的字典
# 其中大语言模型被调用，以及其他信息
for msg, metadata in graph.stream(
    inputs,
    stream_mode="messages",  # [!code highlight]
):
    # 按照元数据中的 langgraph_node 字段过滤流式输出的令牌
    # 以仅包含来自指定节点的令牌
    if msg.content and metadata["langgraph_node"] == "some_node_name":
        ...
```

<Accordion title="扩展示例：从特定节点流式输出大语言模型令牌">
  ```python  theme={null}
  from typing import TypedDict
  from langgraph.graph import START, StateGraph
  from langchain_openai import ChatOpenAI

  model = ChatOpenAI(model="gpt-4.1-mini")


  class State(TypedDict):
        topic: str
        joke: str
        poem: str


  def write_joke(state: State):
        topic = state["topic"]
        joke_response = model.invoke(
              [{"role": "user", "content": f"Write a joke about {topic}"}]
        )
        return {"joke": joke_response.content}


  def write_poem(state: State):
        topic = state["topic"]
        poem_response = model.invoke(
              [{"role": "user", "content": f"Write a short poem about {topic}"}]
        )
        return {"poem": poem_response.content}


  graph = (
        StateGraph(State)
        .add_node(write_joke)
        .add_node(write_poem)
        # 并发写笑话和诗歌
        .add_edge(START, "write_joke")
        .add_edge(START, "write_poem")
        .compile()
  )

  # "messages" 流式输出模式返回一个元组 (message_chunk, metadata)
  # 其中 message_chunk 是大语言模型流式输出的令牌，metadata 是一个包含关于图节点信息的字典
  # 其中大语言模型被调用，以及其他信息
  for msg, metadata in graph.stream(
      {"topic": "cats"},
      stream_mode="messages",  # [!code highlight]
  ):
      # 按照元数据中的 langgraph_node 字段过滤流式输出的令牌
      # 以仅包含来自 write_poem 节点的令牌
      if msg.content and metadata["langgraph_node"] == "write_poem":
          print(msg.content, end="|", flush=True)
  ```
</Accordion>

---

## 流自定义数据

要从 LangGraph 节点或工具内部发送**自定义用户定义的数据**，请按照以下步骤操作：

1. 使用 [`get_stream_writer`](https://reference.langchain.com/python/langgraph/config/get_stream_writer) 来访问流写入器并发送自定义数据。
2. 在调用 `.stream()` 或 `.astream()` 时设置 `stream_mode="custom"` 以在流中获取自定义数据。你可以组合多种模式（例如 `["updates", "custom"]`），但至少有一种必须是 `"custom"`。

<Warning>
  **Python < 3.11 的异步代码中没有 [`get_stream_writer`](https://reference.langchain.com/python/langgraph/config/get_stream_writer)**
  在 Python < 3.11 上运行的异步代码中，[`get_stream_writer`](https://reference.langchain.com/python/langgraph/config/get_stream_writer) 将不可用。
  相反，在节点或工具中添加 `writer` 参数并手动传递它。
  参见 [Python < 3.11 的异步](#async) 以了解使用示例。
</Warning>

<Tabs>
  <Tab title="节点 (Node)">
    ```python  theme={null}
    from typing import TypedDict
    from langgraph.config import get_stream_writer
    from langgraph.graph import StateGraph, START

    class State(TypedDict):
        query: str
        answer: str

    def node(state: State):
        # 获取流写入器以发送自定义数据
        writer = get_stream_writer()
        # 发送一个自定义键值对（例如进度更新）
        writer({"custom_key": "Generating custom data inside node"})
        return {"answer": "some data"}

    graph = (
        StateGraph(State)
        .add_node(node)
        .add_edge(START, "node")
        .compile()
    )

    inputs = {"query": "example"}

    # 设置 stream_mode="custom" 以在流中接收自定义数据
    for chunk in graph.stream(inputs, stream_mode="custom"):
        print(chunk)
    ```
  </Tab>

  <Tab title="工具 (Tool)">
    ```python  theme={null}
    from langchain.tools import tool
    from langgraph.config import get_stream_writer

    @tool
    def query_database(query: str) -> str:
        """Query the database."""
        # 访问流写入器以发送自定义数据
        writer = get_stream_writer()  # [!code highlight]
        # 发送一个自定义键值对（例如进度更新）
        writer({"data": "Retrieved 0/100 records", "type": "progress"})  # [!code highlight]
        # 执行查询
        # 发送另一个自定义键值对
        writer({"data": "Retrieved 100/100 records", "type": "progress"})
        return "some-answer"


    graph = ... # 定义使用该工具的图

    # 设置 stream_mode="custom" 以在流中接收自定义数据
    for chunk in graph.stream(inputs, stream_mode="custom"):
        print(chunk)
    ```
  </Tab>
</Tabs>

## 与任何 LLM 结合使用

你可以使用 `stream_mode="custom"` 从**任何 LLM API** 流式传输数据 — 即使该 API **不**实现 LangChain 聊天模型接口。

这使你可以集成原始 LLM 客户端或提供自己流式传输接口的外部服务，使 LangGraph 对于自定义设置高度灵活。

```python  theme={null}
from langgraph.config import get_stream_writer

def call_arbitrary_model(state):
    """示例节点，调用任意模型并流式传输输出"""
    # 获取流写入器以发送自定义数据
    writer = get_stream_writer()  # [!code highlight]
    # 假设你有一个流式传输客户端来产出块
    # 使用自定义流式传输客户端生成 LLM 令牌
    for chunk in your_custom_streaming_client(state["topic"]):
        # 使用写入器将自定义数据发送到流
        writer({"custom_llm_chunk": chunk})  # [!code highlight]
    return {"result": "completed"}

graph = (
    StateGraph(State)
    .add_node(call_arbitrary_model)
    # 根据需要添加其他节点和边
    .compile()
)
# 设置 stream_mode="custom" 以在流中接收自定义数据
for chunk in graph.stream(
    {"topic": "cats"},
    stream_mode="custom",  # [!code highlight]

):
    # 该块将包含从 llm 流式传输的自定义数据
    print(chunk)
```

<Accordion title="扩展示例：流式传输任意聊天模型">
  ```python  theme={null}
  import operator
  import json

  from typing import TypedDict
  from typing_extensions import Annotated
  from langgraph.graph import StateGraph, START

  from openai import AsyncOpenAI

  openai_client = AsyncOpenAI()
  model_name = "gpt-4.1-mini"


  async def stream_tokens(model_name: str, messages: list[dict]):
      response = await openai_client.chat.completions.create(
          messages=messages, model=model_name, stream=True
      )
      role = None
      async for chunk in response:
          delta = chunk.choices[0].delta

          if delta.role is not None:
              role = delta.role

          if delta.content:
              yield {"role": role, "content": delta.content}


  # 这是我们的工具
  async def get_items(place: str) -> str:
      """使用此工具列出你被询问的地方可能找到的物品。"""
      writer = get_stream_writer()
      response = ""
      async for msg_chunk in stream_tokens(
          model_name,
          [
              {
                  "role": "user",
                  "content": (
                      "Can you tell me what kind of items "
                      f"i might find in the following place: '{place}'. "
                      "List at least 3 such items separating them by a comma. "
                      "And include a brief description of each item."
                  ),
              }
          ],
      ):
          response += msg_chunk["content"]
          writer(msg_chunk)

      return response


  class State(TypedDict):
      messages: Annotated[list[dict], operator.add]


  # 这是工具调用图节点
  async def call_tool(state: State):
      ai_message = state["messages"][-1]
      tool_call = ai_message["tool_calls"][-1]

      function_name = tool_call["function"]["name"]
      if function_name != "get_items":
          raise ValueError(f"Tool {function_name} not supported")

      function_arguments = tool_call["function"]["arguments"]
      arguments = json.loads(function_arguments)

      function_response = await get_items(**arguments)
      tool_message = {
          "tool_call_id": tool_call["id"],
          "role": "tool",
          "name": function_name,
          "content": function_response,
      }
      return {"messages": [tool_message]}


  graph = (
      StateGraph(State)
      .add_node(call_tool)
      .add_edge(START, "call_tool")
      .compile()
  )
  ```

  让我们使用包含工具调用的 [`AIMessage`](https://reference.langchain.com/python/langchain-core/messages/ai/AIMessage) 来调用图：

  ```python  theme={null}
  inputs = {
      "messages": [
          {
              "content": None,
              "role": "assistant",
              "tool_calls": [
                  {
                      "id": "1",
                      "function": {
                          "arguments": '{"place":"bedroom"}',
                          "name": "get_items",
                      },
                      "type": "function",
                  }
              ],
          }
      ]
  }

  async for chunk in graph.astream(
      inputs,
      stream_mode="custom",
  ):
      print(chunk["content"], end="|", flush=True)
  ```
</Accordion>

## 为特定聊天模型禁用流式传输

如果你的应用程序混合了支持流式传输的模型和不支持流式传输的模型，你可能需要为不支持流式传输的模型显式禁用流式传输。

在初始化模型时设置 `streaming=False`。

<Tabs>
  <Tab title="init_chat_model">
    ```python  theme={null}
    from langchain.chat_models import init_chat_model

    model = init_chat_model(
        "claude-sonnet-4-5-20250929",
        # 设置 streaming=False 为聊天模型禁用流式传输
        streaming=False  # [!code highlight]
    )
    ```
  </Tab>

  <Tab title="聊天模型接口 (Chat model interface)">
    ```python  theme={null}
    from langchain_openai import ChatOpenAI

    # 设置 streaming=False 为聊天模型禁用流式传输
    model = ChatOpenAI(model="o1-preview", streaming=False)
    ```
  </Tab>
</Tabs>

<Note>
  并非所有聊天模型集成都支持 `streaming` 参数。如果你的模型不支持它，请改用 `disable_streaming=True`。此参数通过基类在所有聊天模型上可用。
</Note>

<a id="async" />

### Python < 3.11 的异步

在 Python < 3.11 版本中，[asyncio 任务](https://docs.python.org/3/library/asyncio-task.html#asyncio.create_task) 不支持 `context` 参数。
这限制了 LangGraph 自动传播上下文的能力，并以两种关键方式影响 LangGraph 的流式传输机制：

1. 你**必须**将 [`RunnableConfig`](https://python.langchain.com/docs/concepts/runnables/#runnableconfig) 显式传递给异步 LLM 调用（例如 `ainvoke()`），因为回调不会自动传播。
2. 你**不能**在异步节点或工具中使用 [`get_stream_writer`](https://reference.langchain.com/python/langgraph/config/get_stream_writer) — 你必须直接传递 `writer` 参数。

<Accordion title="扩展示例：异步 LLM 调用与手动配置">
  ```python  theme={null}
  from typing import TypedDict
  from langgraph.graph import START, StateGraph
  from langchain.chat_models import init_chat_model

  model = init_chat_model(model="gpt-4.1-mini")

  class State(TypedDict):
      topic: str
      joke: str

  # 在异步节点函数中接受 config 作为参数
  async def call_model(state, config):
      topic = state["topic"]
      print("Generating joke...")
      # 将 config 传递给 model.ainvoke() 以确保正确的上下文传播
      joke_response = await model.ainvoke(  # [!code highlight]
          [{"role": "user", "content": f"Write a joke about {topic}"}],
          config,
      )
      return {"joke": joke_response.content}

  graph = (
      StateGraph(State)
      .add_node(call_model)
      .add_edge(START, "call_model")
      .compile()
  )

  # 设置 stream_mode="messages" 以流式传输 LLM 令牌
  async for chunk, metadata in graph.astream(
      {"topic": "ice cream"},
      stream_mode="messages",  # [!code highlight]
  ):
      if chunk.content:
          print(chunk.content, end="|", flush=True)
  ```
</Accordion>

<Accordion title="扩展示例：异步自定义流式传输与流写入器">
  ```python  theme={null}
  from typing import TypedDict
  from langgraph.types import StreamWriter

  class State(TypedDict):
        topic: str
        joke: str

  # 在异步节点或工具的函数签名中添加 writer 作为参数
  # LangGraph 将自动将流写入器传递给函数
  async def generate_joke(state: State, writer: StreamWriter):  # [!code highlight]
        writer({"custom_key": "Streaming custom data while generating a joke"})
        return {"joke": f"This is a joke about {state['topic']}"}

  graph = (
        StateGraph(State)
        .add_node(generate_joke)
        .add_edge(START, "generate_joke")
        .compile()
  )

  # 设置 stream_mode="custom" 以在流中接收自定义数据  # [!code highlight]
  async for chunk in graph.astream(
        {"topic": "ice cream"},
        stream_mode="custom",
  ):
        print(chunk)
  ```
</Accordion>

***

<Callout icon="edit">
  [在 GitHub 上编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/streaming.mdx) 或 [提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 将这些文档连接到 Claude、VSCode 等，以获得实时答案](/use-these-docs)。
</Callout>