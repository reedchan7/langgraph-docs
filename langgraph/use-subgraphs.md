<!--
  LangGraph 官方文档 · 中文翻译版
  标题：使用子图 (Subgraphs)
  原文：https://docs.langchain.com/oss/python/langgraph/use-subgraphs
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

# 子图 (Subgraphs)

本指南解释了使用子图 (Subgraph) 的机制。子图是指作为另一个图中的[节点 (Node)](/oss/python/langgraph/graph-api#nodes)使用的[图 (Graph)](/oss/python/langgraph/graph-api#graphs)。

子图的应用场景包括：

* 构建[多智能体系统 (Multi-agent systems)](/oss/python/langchain/multi-agent)
* 在多个图中复用一组节点 (Nodes)
* 分布式开发：当你希望不同团队独立开发图的不同部分时，可以将各部分定义为子图，只要子图接口（输入和输出模式）得到遵守，父图就可以在无需了解子图任何细节的情况下构建

## 设置

<CodeGroup>
  ```bash pip theme={null}
  pip install -U langgraph
  ```

  ```bash uv theme={null}
  uv add langgraph
  ```
</CodeGroup>

<Tip>
  **为 LangGraph 开发设置 LangSmith**
  注册 [LangSmith](https://smith.langchain.com) 以快速发现问题并改进 LangGraph 项目的性能。LangSmith 让你能够利用追踪数据来调试、测试和监控使用 LangGraph 构建的 LLM 应用程序 — 阅读[此处](https://docs.smith.langchain.com)了解如何开始
</Tip>

## 定义子图通信

添加子图时，你需要定义父图和子图如何通信：

| 模式                                                        | 何时使用                                                                                           | 状态 (State) 模式                                                                                       |
| ----------------------------------------------------------- | -------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| [在节点内调用子图](#在节点内调用子图)                      | 父图和子图具有**不同的状态模式**（无共享键），或需要在两者间转换状态                               | 你编写一个包装函数，将父状态映射到子图输入，并将子图输出映射回父状态 |
| [将子图添加为节点](#将子图添加为节点)                      | 父图和子图**共享状态键** — 子图读取和写入与父图相同的通道 (Channels)                               | 你直接将编译的子图传递给 `add_node` — 无需包装函数                       |

<a id="在节点内调用子图" />

### 在节点内调用子图

当父图和子图具有**不同的状态模式**（无共享键）时，在节点函数内调用子图。这在你希望为[多智能体 (Multi-agent)](/oss/python/langchain/multi-agent)系统中的每个智能体保持私有消息历史记录时很常见。

节点函数在调用子图前将父状态转换为子图状态，并在返回前将结果转换回父状态。

```python  theme={null}
from typing_extensions import TypedDict
from langgraph.graph.state import StateGraph, START

class SubgraphState(TypedDict):
    bar: str

# 子图

def subgraph_node_1(state: SubgraphState):
    return {"bar": "hi! " + state["bar"]}

subgraph_builder = StateGraph(SubgraphState)
subgraph_builder.add_node(subgraph_node_1)
subgraph_builder.add_edge(START, "subgraph_node_1")
subgraph = subgraph_builder.compile()

# 父图

class State(TypedDict):
    foo: str

def call_subgraph(state: State):
    # 将状态转换为子图状态
    subgraph_output = subgraph.invoke({"bar": state["foo"]})  # [!code highlight]
    # 将响应转换回父状态
    return {"foo": subgraph_output["bar"]}

builder = StateGraph(State)
builder.add_node("node_1", call_subgraph)
builder.add_edge(START, "node_1")
graph = builder.compile()
```

<Accordion title="完整示例：不同的状态模式 (State Schemas)">
  ```python  theme={null}
  from typing_extensions import TypedDict
  from langgraph.graph.state import StateGraph, START

  # 定义子图
  class SubgraphState(TypedDict):
      # 注意这些键都不与父图状态共享
      bar: str
      baz: str

  def subgraph_node_1(state: SubgraphState):
      return {"baz": "baz"}

  def subgraph_node_2(state: SubgraphState):
      return {"bar": state["bar"] + state["baz"]}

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

  def node_2(state: ParentState):
      # 将状态转换为子图状态
      response = subgraph.invoke({"bar": state["foo"]})
      # 将响应转换回父状态
      return {"foo": response["bar"]}


  builder = StateGraph(ParentState)
  builder.add_node("node_1", node_1)
  builder.add_node("node_2", node_2)
  builder.add_edge(START, "node_1")
  builder.add_edge("node_1", "node_2")
  graph = builder.compile()

  for chunk in graph.stream({"foo": "foo"}, subgraphs=True):
      print(chunk)
  ```

  ```
  ((), {'node_1': {'foo': 'hi! foo'}})
  (('node_2:577b710b-64ae-31fb-9455-6a4d4cc2b0b9',), {'subgraph_node_1': {'baz': 'baz'}})
  (('node_2:577b710b-64ae-31fb-9455-6a4d4cc2b0b9',), {'subgraph_node_2': {'bar': 'hi! foobaz'}})
  ((), {'node_2': {'foo': 'hi! foobaz'}})
  ```
</Accordion>

<Accordion title="完整示例：不同的状态模式（两层子图）">
  这是包含两层子图的示例：父图 -> 子图 -> 孙图。

  ```python  theme={null}
  # 孙图
  from typing_extensions import TypedDict
  from langgraph.graph.state import StateGraph, START, END

  class GrandChildState(TypedDict):
      my_grandchild_key: str

  def grandchild_1(state: GrandChildState) -> GrandChildState:
      # 注意：此处无法访问子图或父图的键
      return {"my_grandchild_key": state["my_grandchild_key"] + ", how are you"}


  grandchild = StateGraph(GrandChildState)
  grandchild.add_node("grandchild_1", grandchild_1)

  grandchild.add_edge(START, "grandchild_1")
  grandchild.add_edge("grandchild_1", END)

  grandchild_graph = grandchild.compile()

  # 子图
  class ChildState(TypedDict):
      my_child_key: str

  def call_grandchild_graph(state: ChildState) -> ChildState:
      # 注意：此处无法访问父图或孙图的键
      grandchild_graph_input = {"my_grandchild_key": state["my_child_key"]}
      grandchild_graph_output = grandchild_graph.invoke(grandchild_graph_input)
      return {"my_child_key": grandchild_graph_output["my_grandchild_key"] + " today?"}

  child = StateGraph(ChildState)
  # 这里我们传递函数而不是编译的图 (`grandchild_graph`)
  child.add_node("child_1", call_grandchild_graph)
  child.add_edge(START, "child_1")
  child.add_edge("child_1", END)
  child_graph = child.compile()

  # 父图
  class ParentState(TypedDict):
      my_key: str

  def parent_1(state: ParentState) -> ParentState:
      # 注意：此处无法访问子图或孙图的键
      return {"my_key": "hi " + state["my_key"]}

  def parent_2(state: ParentState) -> ParentState:
      return {"my_key": state["my_key"] + " bye!"}

  def call_child_graph(state: ParentState) -> ParentState:
      child_graph_input = {"my_child_key": state["my_key"]}
      child_graph_output = child_graph.invoke(child_graph_input)
      return {"my_key": child_graph_output["my_child_key"]}

  parent = StateGraph(ParentState)
  parent.add_node("parent_1", parent_1)
  # 这里我们传递函数而不是编译的图 (`child_graph`)
  parent.add_node("child", call_child_graph)
  parent.add_node("parent_2", parent_2)

  parent.add_edge(START, "parent_1")
  parent.add_edge("parent_1", "child")
  parent.add_edge("child", "parent_2")
  parent.add_edge("parent_2", END)

  parent_graph = parent.compile()

  for chunk in parent_graph.stream({"my_key": "Bob"}, subgraphs=True):
      print(chunk)
  ```

  ```
  ((), {'parent_1': {'my_key': 'hi Bob'}})
  (('child:2e26e9ce-602f-862c-aa66-1ea5a4655e3b', 'child_1:781bb3b1-3971-84ce-810b-acf819a03f9c'), {'grandchild_1': {'my_grandchild_key': 'hi Bob, how are you'}})
  (('child:2e26e9ce-602f-862c-aa66-1ea5a4655e3b',), {'child_1': {'my_child_key': 'hi Bob, how are you today?'}})
  ((), {'child': {'my_key': 'hi Bob, how are you today?'}})
  ((), {'parent_2': {'my_key': 'hi Bob, how are you today? bye!'}})
  ```
</Accordion>

<a id="将子图添加为节点" />

### 将子图添加为节点

当父图和子图**共享状态键**时，你可以直接将编译的子图传递给 `add_node`。无需包装函数 — 子图会自动读取和写入父图的状态通道 (Channels)。例如，在[多智能体 (Multi-agent)](/oss/python/langchain/multi-agent)系统中，智能体通常通过共享的[消息 (Messages)](/oss/python/langgraph/graph-api#why-use-messages)键进行通信。

<img src="https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/subgraph.png?fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=c280df5c968cd4237b0b5d03823d8946" alt="SQL agent graph" style={{ height: "450px" }} data-og-width="1177" width="1177" data-og-height="818" height="818" data-path="oss/images/subgraph.png" data-optimize="true" data-opv="3" srcset="https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/subgraph.png?w=280&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=e3d08dae8fb81e15b4d8069a48999eac 280w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/subgraph.png?w=560&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=8d8942031ba051119e0cb772ef697e0b 560w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/subgraph.png?w=840&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=0d5285bd104c542fe660bc09fed53e5e 840w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/subgraph.png?w=1100&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=32bc8ffa0eda13a0f3bb163631774a60 1100w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/subgraph.png?w=1650&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=6a511f3b9dc44383614803d32390875a 1650w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/subgraph.png?w=2500&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=169d55e154e5ea0146a57373235f768e 2500w" />

如果你的子图与父图共享状态键，你可以按照以下步骤将其添加到你的图中：

1. 定义子图工作流 (`subgraph_builder` 在下例中) 并编译它
2. 在定义父图工作流时将编译的子图传递给 [`add_node`](https://reference.langchain.com/python/langgraph/graph/state/StateGraph/add_node) 方法

```python  theme={null}
from typing_extensions import TypedDict
from langgraph.graph.state import StateGraph, START

class State(TypedDict):
    foo: str

# 子图

def subgraph_node_1(state: State):
    return {"foo": "hi! " + state["foo"]}

subgraph_builder = StateGraph(State)
subgraph_builder.add_node(subgraph_node_1)
subgraph_builder.add_edge(START, "subgraph_node_1")
subgraph = subgraph_builder.compile()

# 父图

builder = StateGraph(State)
builder.add_node("node_1", subgraph)  # [!code highlight]
builder.add_edge(START, "node_1")
graph = builder.compile()
```

<Accordion title="完整示例：共享状态模式 (State Schemas)">
  ```python  theme={null}
  from typing_extensions import TypedDict
  from langgraph.graph.state import StateGraph, START

  # 定义子图
  class SubgraphState(TypedDict):
      foo: str  # 与父图状态共享
      bar: str  # 私有于 SubgraphState

  def subgraph_node_1(state: SubgraphState):
      return {"bar": "bar"}

  def subgraph_node_2(state: SubgraphState):
      # 注意此节点使用仅在子图中可用的状态键 ('bar')
      # 并在共享的状态键 ('foo') 上发送更新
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

  for chunk in graph.stream({"foo": "foo"}):
      print(chunk)
  ```

  ```
  {'node_1': {'foo': 'hi! foo'}}
  {'node_2': {'foo': 'hi! foobar'}}
  ```
</Accordion>

---

## 子图持久化

当您使用子图时，需要决定其内部数据在两次调用之间发生什么。考虑一个客户支持机器人，它委派给专业的子智能体：应该"账单专家"子智能体记住客户的早期问题，还是每次被调用时都从头开始？

默认情况下，子图是**无状态的**（无内存）：每次调用都以空白状态开始。这对大多数应用程序（包括[多智能体](/oss/python/langchain/multi-agent)系统，其中子智能体处理独立的请求）来说是正确的选择。如果子智能体需要多轮对话内存（例如，在几次交互中构建上下文的研究助手），您可以使其**有状态**（持久内存），以便其对话历史和数据在同一线程 (Thread) 上的调用之间累积。

<Note>
  父图必须使用检查点 (Checkpointer) 编译，以便子图持久化特性（中断 (Interrupt)、状态检查、有状态内存）有效。见[持久化 (Persistence)](/oss/python/langgraph/persistence)。
</Note>

### 无状态

当对子图的每次调用都是独立的，且子智能体不需要从之前的调用中记住任何东西时，使用无状态子图。这是最常见的模式，特别是对于[多智能体](/oss/python/langchain/multi-agent)系统，其中子智能体处理一次性请求，如"查找此客户的订单"或"总结此文档"。

有两种无状态选项，取决于您是否需要[中断](/oss/python/langgraph/interrupts)（人工介入 (Human-in-the-loop) 暂停）和[持久执行](/oss/python/langgraph/durable-execution)在子图中。

#### 带中断

<Tip>
  这是大多数应用程序的推荐模式，包括[多智能体](/oss/python/langchain/multi-agent)系统，其中子智能体被调用为工具。它支持中断、[持久执行](/oss/python/langgraph/durable-execution)和并行调用，同时保持每个调用隔离。
</Tip>

当您希望子智能体在调用之间没有内存，但仍然需要持久执行和在运行中暂停以获取用户输入的能力时（例如，在采取行动前要求批准），请使用此选项。这是默认行为：省略 `checkpointer` 或将其设为 `None`。每次调用都从头开始，但在单次调用中，子图可以使用 `interrupt()` 来暂停和恢复。

以下示例使用两个子智能体（水果专家、蔬菜专家），包装为外部智能体的工具：

```python  theme={null}
from langchain.agents import create_agent
from langchain.tools import tool
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command, interrupt

@tool
def fruit_info(fruit_name: str) -> str:
    """Look up fruit info."""
    return f"Info about {fruit_name}"

@tool
def veggie_info(veggie_name: str) -> str:
    """Look up veggie info."""
    return f"Info about {veggie_name}"

# Subagents — no checkpointer setting (inherits parent)
fruit_agent = create_agent(
    model="gpt-4.1-mini",
    tools=[fruit_info],
    prompt="You are a fruit expert. Use the fruit_info tool. Respond in one sentence.",
)

veggie_agent = create_agent(
    model="gpt-4.1-mini",
    tools=[veggie_info],
    prompt="You are a veggie expert. Use the veggie_info tool. Respond in one sentence.",
)

# Wrap subagents as tools for the outer agent
@tool
def ask_fruit_expert(question: str) -> str:
    """Ask the fruit expert. Use for ALL fruit questions."""
    response = fruit_agent.invoke(
        {"messages": [{"role": "user", "content": question}]},
    )
    return response["messages"][-1].content

@tool
def ask_veggie_expert(question: str) -> str:
    """Ask the veggie expert. Use for ALL veggie questions."""
    response = veggie_agent.invoke(
        {"messages": [{"role": "user", "content": question}]},
    )
    return response["messages"][-1].content

# Outer agent with checkpointer
agent = create_agent(
    model="gpt-4.1-mini",
    tools=[ask_fruit_expert, ask_veggie_expert],
    prompt=(
        "You have two experts: ask_fruit_expert and ask_veggie_expert. "
        "ALWAYS delegate questions to the appropriate expert."
    ),
    checkpointer=MemorySaver(),
)
```

<Tabs>
  <Tab title="中断">
    每个调用可以使用 `interrupt()` 来暂停和恢复。将 `interrupt()` 添加到工具函数以要求用户批准后再继续：

    ```python  theme={null}
    @tool
    def fruit_info(fruit_name: str) -> str:
        """Look up fruit info."""
        interrupt("continue?")  # [!code highlight]
        return f"Info about {fruit_name}"
    ```

    ```python  theme={null}
    config = {"configurable": {"thread_id": "1"}}

    # Invoke — the subagent's tool calls interrupt()
    response = agent.invoke(
        {"messages": [{"role": "user", "content": "Tell me about apples"}]},
        config=config,
    )
    # response contains __interrupt__

    # Resume — approve the interrupt
    response = agent.invoke(Command(resume=True), config=config)  # [!code highlight]
    # Subagent message count: 4
    ```
  </Tab>

  <Tab title="多轮对话">
    每个调用都以新鲜的子智能体状态开始。子智能体不记得之前的调用：

    ```python  theme={null}
    config = {"configurable": {"thread_id": "1"}}

    # First call
    response = agent.invoke(
        {"messages": [{"role": "user", "content": "Tell me about apples"}]},
        config=config,
    )
    # Subagent message count: 4

    # Second call — subagent starts fresh, no memory of apples
    response = agent.invoke(
        {"messages": [{"role": "user", "content": "Now tell me about bananas"}]},
        config=config,
    )
    # Subagent message count: 4 (still fresh!)
    ```
  </Tab>

  <Tab title="多个子图调用">
    对同一子图的多个调用可以无冲突地工作，因为每个调用都有自己的检查点 (Checkpoint) 命名空间：

    ```python  theme={null}
    config = {"configurable": {"thread_id": "1"}}

    # LLM calls ask_fruit_expert for both apples and bananas
    response = agent.invoke(
        {"messages": [{"role": "user", "content": "Tell me about apples and bananas"}]},
        config=config,
    )
    # Subagent message count: 4 (apples — fresh)
    # Subagent message count: 4 (bananas — fresh)
    ```
  </Tab>
</Tabs>

#### 不带中断

当您想像普通函数调用一样运行子智能体，且没有检查点开销时，请使用此选项。子图不能暂停/恢复，也不能从[持久执行](/oss/python/langgraph/persistence)中受益。使用 `checkpointer=False` 编译。

<Warning>
  没有检查点，子图没有持久执行。如果过程在运行中崩溃，子图无法恢复，必须从头重新运行。
</Warning>

```python  theme={null}
subgraph_builder = StateGraph(...)
subgraph = subgraph_builder.compile(checkpointer=False)  # [!code highlight]
```

### 有状态

当子智能体需要记住之前的交互时，使用有状态子图。例如，在几次交互中构建上下文的研究助手，或跟踪已经编辑过哪些文件的编码助手。通过有状态持久化，子智能体的对话历史和数据在同一线程 (Thread) 上的调用之间累积。每次调用都从上一次结束的地方继续。

使用 `checkpointer=True` 编译以启用此行为。

<Warning>
  **有状态子图不支持对同一子智能体的并行调用。** 因为子智能体每次都写入相同的检查点 (Checkpoint) 命名空间，两个同时的调用会破坏彼此的状态。您必须确保一次只运行一个调用。请参阅下面的[防止对有状态子图的并行调用](#prevent-parallel-calls)，了解如何使用中间件强制执行此操作，或者如果您需要并行调用，请使用[无状态带中断](#with-interrupts)。
</Warning>

以下示例使用用 `checkpointer=True` 编译的单个水果专家子智能体：

```python  theme={null}
from langchain.agents import create_agent
from langchain.tools import tool
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command, interrupt

@tool
def fruit_info(fruit_name: str) -> str:
    """Look up fruit info."""
    return f"Info about {fruit_name}"

# Subagent with checkpointer=True for persistent state
fruit_agent = create_agent(
    model="gpt-4.1-mini",
    tools=[fruit_info],
    prompt="You are a fruit expert. Use the fruit_info tool. Respond in one sentence.",
    checkpointer=True,  # [!code highlight]
)

# Wrap subagent as a tool for the outer agent
@tool
def ask_fruit_expert(question: str) -> str:
    """Ask the fruit expert. Use for ALL fruit questions."""
    response = fruit_agent.invoke(
        {"messages": [{"role": "user", "content": question}]},
    )
    return response["messages"][-1].content

# Outer agent with checkpointer
agent = create_agent(
    model="gpt-4.1-mini",
    tools=[ask_fruit_expert],
    prompt="You have a fruit expert. ALWAYS delegate fruit questions to ask_fruit_expert.",
    checkpointer=MemorySaver(),
)
```

<Tabs>
  <Tab title="中断">
    有状态子智能体支持 `interrupt()`，就像每次调用一样。将 `interrupt()` 添加到工具函数以要求用户批准：

    ```python  theme={null}
    @tool
    def fruit_info(fruit_name: str) -> str:
        """Look up fruit info."""
        interrupt("continue?")  # [!code highlight]
        return f"Info about {fruit_name}"
    ```

    ```python  theme={null}
    config = {"configurable": {"thread_id": "1"}}

    # Invoke — the subagent's tool calls interrupt()
    response = agent.invoke(
        {"messages": [{"role": "user", "content": "Tell me about apples"}]},
        config=config,
    )
    # response contains __interrupt__

    # Resume — approve the interrupt
    response = agent.invoke(Command(resume=True), config=config)  # [!code highlight]
    # Subagent message count: 4
    ```
  </Tab>

  <Tab title="多轮对话">
    状态在调用之间累积 — 子智能体记住之前的对话：

    ```python  theme={null}
    config = {"configurable": {"thread_id": "1"}}

    # First call
    response = agent.invoke(
        {"messages": [{"role": "user", "content": "Tell me about apples"}]},
        config=config,
    )
    # Subagent message count: 4

    # Second call — subagent REMEMBERS apples conversation
    response = agent.invoke(
        {"messages": [{"role": "user", "content": "Now tell me about bananas"}]},
        config=config,
    )
    # Subagent message count: 8 (accumulated!)
    ```
  </Tab>

  <Tab title="多个子图调用">
    从单个节点 (Node) 对多个不同的有状态子图的调用需要[命名空间隔离](#parallel-subgraphs) — 将每个智能体包装在 `StateGraph` 中，具有唯一的节点名称：

    ```python  theme={null}
    from langgraph.graph import MessagesState, StateGraph

    def create_sub_agent(model, *, name, **kwargs):  # [!code highlight]
        """Wrap an agent with a unique node name for namespace isolation."""  # [!code highlight]
        agent = create_agent(model=model, name=name, **kwargs)  # [!code highlight]
        return (  # [!code highlight]
            StateGraph(MessagesState)  # [!code highlight]
            .add_node(name, agent)  # [!code highlight]
            .add_edge("__start__", name)  # [!code highlight]
            .compile()  # [!code highlight]
        )  # [!code highlight]

    fruit_agent = create_sub_agent(
        "gpt-4.1-mini", name="fruit_agent",
        tools=[fruit_info], prompt="...", checkpointer=True,
    )
    veggie_agent = create_sub_agent(
        "gpt-4.1-mini", name="veggie_agent",
        tools=[veggie_info], prompt="...", checkpointer=True,
    )
    ```

    每个智能体独立累积状态：

    ```python  theme={null}
    config = {"configurable": {"thread_id": "1"}}

    # First call — LLM calls both fruit and veggie experts
    response = agent.invoke(
        {"messages": [{"role": "user", "content": "Tell me about cherries and broccoli"}]},
        config=config,
    )
    # Fruit subagent message count: 4
    # Veggie subagent message count: 4

    # Second call — both agents accumulate independently
    response = agent.invoke(
        {"messages": [{"role": "user", "content": "Now tell me about oranges and carrots"}]},
        config=config,
    )
    # Fruit subagent message count: 8 (remembers cherries!)
    # Veggie subagent message count: 8 (remembers broccoli!)
    ```
  </Tab>
</Tabs>

<a id="prevent-parallel-calls" />

<Accordion title="防止对有状态子图的并行调用">
  当大语言模型有权访问有状态子智能体作为工具时，它可能会尝试并行调用该工具多次（例如，同时询问水果专家关于苹果和香蕉的信息）。这会导致检查点冲突，因为两个调用都写入相同的命名空间。

  使用 `ToolCallLimitMiddleware` 来限制在每个智能体运行中可以调用工具的次数。如果大语言模型尝试调用该工具超过限制，额外的调用将返回错误消息而不是执行：

  ```python  theme={null}
  from langchain.agents import create_agent
  from langchain.agents.middleware import ToolCallLimitMiddleware
  from langgraph.checkpoint.memory import MemorySaver

  agent = create_agent(
      "gpt-4.1-mini",
      tools=[ask_fruit_expert, ask_veggie_expert],
      prompt="Delegate fruit questions to ask_fruit_expert and veggie questions to ask_veggie_expert.",
      middleware=[
          ToolCallLimitMiddleware(tool_name="ask_fruit_expert", run_limit=1),  # [!code highlight]
          ToolCallLimitMiddleware(tool_name="ask_veggie_expert", run_limit=1),  # [!code highlight]
      ],
      checkpointer=MemorySaver(),
  )
  ```

  如果大语言模型在一次运行中尝试调用 `ask_fruit_expert` 两次（例如，一次用于苹果，一次用于香蕉），只有第一个调用执行。第二个返回 `"Tool call limit exceeded. Do not call 'ask_fruit_expert' again."` 且大语言模型可以在后续轮中重试。
</Accordion>

<a id="parallel-subgraphs" />

<Accordion title="并行运行多个不同的有状态子智能体">
  当您有多个**不同的**有状态子智能体（例如，水果专家和蔬菜专家）时，每个都需要自己的存储空间，以便它们的检查点不会相互覆盖。这称为命名空间隔离。

  如果您[在节点 (Node) 内调用子图](#call-a-subgraph-inside-a-node)，LangGraph 会根据调用顺序分配命名空间（第一个调用、第二个调用等）。这意味着重新排列您的调用可能会混合哪个子智能体加载哪个数据。为避免这种情况，将每个子智能体包装在其自己的 `StateGraph` 中，具有唯一的节点名称。这给每个子智能体一个稳定的、基于名称的命名空间：

  ```python  theme={null}
  from langchain.agents import create_agent
  from langgraph.graph import START, StateGraph, MessagesState

  def create_sub_agent(model, *, name, **kwargs):
      """Wrap an agent with a unique node name for namespace isolation."""
      agent = create_agent(model=model, name=name, **kwargs)
      return (
          StateGraph(MessagesState)
          .add_node(name, agent)  # unique name → stable namespace  # [!code highlight]
          .add_edge("__start__", name)
          .compile()
      )

  fruit_agent = create_sub_agent("gpt-4.1-mini", name="fruit_agent", tools=[...], checkpointer=True)
  veggie_agent = create_sub_agent("gpt-4.1-mini", name="veggie_agent", tools=[...], checkpointer=True)
  ```

  [作为节点添加的](#add-a-subgraph-as-a-node)子图已自动获得基于名称的命名空间，因此不需要此包装器。
</Accordion>

### 检查点参考

用 `.compile()` 上的 `checkpointer` 参数控制子图持久化：

```python  theme={null}
subgraph = builder.compile(checkpointer=False)  # or True / None
```

| 特性                              | 不带中断 | 带中断（默认）                                                                                                                                                                                                                                | 有状态                                                                                                                                    |
| ------------------------------------ | ------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `checkpointer=`                      | `False`            | `None`                                                                                                                                                                                                                                   | `True`                                                                                                                                      |
| 中断 (HITL)                    | ❌                  | ✅                                                                                                                                                                                                                                        | ✅                                                                                                                                           |
| 多轮内存                    | ❌                  | ❌                                                                                                                                                                                                                                        | ✅                                                                                                                                           |
| 多个调用（不同的子图） | ✅                  | ✅                                                                                                                                                                                                                                        | <Tooltip tip="对同一节点中多个有状态子图的调用可能导致命名空间冲突。有解决方法可用。">⚠️</Tooltip> |
| 多个调用（同一子图）       | ✅                  | ✅                                                                                                                                                                                                                                        | ❌                                                                                                                                           |
| 状态检查                     | ❌                  | <Tooltip tip="使用每次调用持久化的状态检查仅适用于当前调用（被中断时）。每个调用都从头开始，因此调用完成后没有累积状态可供检查。">⚠️</Tooltip> | ✅                                                                                                                                           |

* **中断 (HITL)**: 子图可以使用 [interrupt()](/oss/python/langgraph/interrupts) 暂停执行并等待用户输入，然后从中断处恢复。
* **多轮内存**: 子图在同一[线程 (Thread)](/oss/python/langgraph/persistence#threads) 内的多个调用之间保留其状态。每次调用都从上一次结束的地方继续，而不是从头开始。
* **多个调用（不同的子图）**: 多个不同的子图实例可以在单个节点 (Node) 内调用，而不会出现检查点命名空间冲突。
* **多个调用（同一子图）**: 可以在单个节点 (Node) 内多次调用相同的子图实例。使用有状态持久化，这些调用写入相同的检查点命名空间并冲突 — 改为使用每次调用持久化。
* **状态检查**: 可通过 `get_state(config, subgraphs=True)` 访问子图的状态，用于调试和监控。

---

## 查看子图状态 (View subgraph state)

启用[持久化 (Persistence)](/oss/python/langgraph/persistence)后，你可以使用子图 (Subgraphs) 选项来检查子图状态。使用 `checkpointer=False`，不会保存子图检查点 (Checkpoint)，因此子图状态将不可用。

<Note>
  查看子图状态要求 LangGraph 能够**静态发现**该子图——即它[作为节点 (Node) 添加](#add-a-subgraph-as-a-node)或[在节点内调用](#call-a-subgraph-inside-a-node)。当子图在[工具 (Tool)](/oss/python/langchain/tools)函数或其他间接调用内被调用时，它不起作用（例如，[子智能体 (Subagents)](/oss/python/langchain/multi-agent/subagents)模式）。中断 (Interrupt) 仍会传播到顶级图，无论嵌套深度如何。
</Note>

<Tabs>
  <Tab title="无状态 (Stateless)">
    返回**当前调用** 的子图状态。每次调用都从零开始。

    ```python  theme={null}
    from langgraph.graph import START, StateGraph
    from langgraph.checkpoint.memory import MemorySaver
    from langgraph.types import interrupt, Command
    from typing_extensions import TypedDict

    class State(TypedDict):
        foo: str

    # 子图 (Subgraph)
    def subgraph_node_1(state: State):
        value = interrupt("Provide value:")
        return {"foo": state["foo"] + value}

    subgraph_builder = StateGraph(State)
    subgraph_builder.add_node(subgraph_node_1)
    subgraph_builder.add_edge(START, "subgraph_node_1")
    subgraph = subgraph_builder.compile()  # 继承父检查点 (Checkpointer)

    # 父图 (Parent graph)
    builder = StateGraph(State)
    builder.add_node("node_1", subgraph)
    builder.add_edge(START, "node_1")

    checkpointer = MemorySaver()
    graph = builder.compile(checkpointer=checkpointer)

    config = {"configurable": {"thread_id": "1"}}

    graph.invoke({"foo": ""}, config)

    # 查看当前调用的子图状态
    subgraph_state = graph.get_state(config, subgraphs=True).tasks[0].state  # [!code highlight]

    # 恢复子图
    graph.invoke(Command(resume="bar"), config)
    ```
  </Tab>

  <Tab title="有状态 (Stateful)">
    返回**累积的**子图状态，涵盖此线程 (Thread) 上的所有调用。

    ```python  theme={null}
    from langgraph.graph import START, StateGraph, MessagesState
    from langgraph.checkpoint.memory import MemorySaver

    # 拥有自身持久化 (Persistence) 状态的子图 (Subgraph)
    subgraph_builder = StateGraph(MessagesState)
    # ... 添加节点 (Node) 和边 (Edge)
    subgraph = subgraph_builder.compile(checkpointer=True)  # [!code highlight]

    # 父图 (Parent graph)
    builder = StateGraph(MessagesState)
    builder.add_node("agent", subgraph)
    builder.add_edge(START, "agent")

    checkpointer = MemorySaver()
    graph = builder.compile(checkpointer=checkpointer)

    config = {"configurable": {"thread_id": "1"}}

    graph.invoke({"messages": [{"role": "user", "content": "hi"}]}, config)
    graph.invoke({"messages": [{"role": "user", "content": "what did I say?"}]}, config)

    # 查看累积的子图状态（包括两次调用中的所有消息）
    subgraph_state = graph.get_state(config, subgraphs=True).tasks[0].state  # [!code highlight]
    ```
  </Tab>
</Tabs>

## 流式传输子图输出 (Stream subgraph outputs)

要在流式输出中包含来自子图的输出，可以在父图的流方法中设置子图 (Subgraphs) 选项。这将流式传输来自父图和任何子图的输出。

```python  theme={null}
for chunk in graph.stream(
    {"foo": "foo"},
    subgraphs=True, # [!code highlight]
    stream_mode="updates",
):
    print(chunk)
```

<Accordion title="从子图流式传输 (Stream from subgraphs)">
  ```python  theme={null}
  from typing_extensions import TypedDict
  from langgraph.graph.state import StateGraph, START

  # 定义子图 (Subgraph)
  class SubgraphState(TypedDict):
      foo: str
      bar: str

  def subgraph_node_1(state: SubgraphState):
      return {"bar": "bar"}

  def subgraph_node_2(state: SubgraphState):
      # 注意该节点 (Node) 使用仅在子图中可用的状态键 ('bar')
      # 并在共享状态键 ('foo') 上发送更新
      return {"foo": state["foo"] + state["bar"]}

  subgraph_builder = StateGraph(SubgraphState)
  subgraph_builder.add_node(subgraph_node_1)
  subgraph_builder.add_node(subgraph_node_2)
  subgraph_builder.add_edge(START, "subgraph_node_1")
  subgraph_builder.add_edge("subgraph_node_1", "subgraph_node_2")
  subgraph = subgraph_builder.compile()

  # 定义父图 (Parent graph)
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
      subgraphs=True, # [!code highlight]
  ):
      print(chunk)
  ```

  ```
  ((), {'node_1': {'foo': 'hi! foo'}})
  (('node_2:e58e5673-a661-ebb0-70d4-e298a7fc28b7',), {'subgraph_node_1': {'bar': 'bar'}})
  (('node_2:e58e5673-a661-ebb0-70d4-e298a7fc28b7',), {'subgraph_node_2': {'foo': 'hi! foobar'}})
  ((), {'node_2': {'foo': 'hi! foobar'}})
  ```
</Accordion>

***

<Callout icon="edit">
  在 GitHub 上[编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/use-subgraphs.mdx)或[提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  通过 MCP [使用这些文档](/use-these-docs)连接 Claude、VSCode 等获得实时答案。
</Callout>