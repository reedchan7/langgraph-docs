<!--
  LangGraph 官方文档 · 中文翻译版
  标题：Graph API 概览
  原文：https://docs.langchain.com/oss/python/langgraph/graph-api
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

# 图 API 概览

## 图 (Graph)

LangGraph 的核心是将智能体 (Agent) 工作流建模为图。你使用三个关键组件定义智能体的行为：

1. [`状态 (State)`](#状态-state)：一个代表应用程序当前快照的共享数据结构。它可以是任何数据类型，但通常使用共享状态架构定义。

2. [`节点 (Node)`](#节点-nodes)：编码智能体逻辑的函数。它们接收当前状态作为输入，执行某些计算或副作用，并返回更新后的状态。

3. [`边 (Edge)`](#边-edges)：根据当前状态确定下一个要执行的`节点 (Node)`的函数。它们可以是条件分支或固定转换。

通过组合`节点 (Node)`和`边 (Edge)`，你可以创建复杂的、循环的工作流，使状态随时间演变。但真正的力量来自 LangGraph 如何管理该状态。

需要强调的是：`节点 (Node)`和`边 (Edge)`只是函数——它们可以包含 LLM，也可以只是常规代码。

简而言之：*节点做工作，边告诉接下来做什么*。

LangGraph 的底层图算法使用[消息传递](https://en.wikipedia.org/wiki/Message_passing)来定义一般程序。当一个节点 (Node) 完成其操作时，它沿着一条或多条边向其他节点 (Node) 发送消息。然后这些接收节点执行它们的函数，将结果消息传递给下一组节点，该过程继续进行。受 Google 的 [Pregel](https://research.google/pubs/pregel-a-system-for-large-scale-graph-processing/) 系统启发，程序以离散的"超级步骤"进行。

超级步骤可以看作是对图节点的单次迭代。在同一超级步骤中运行的节点是并行的，而按顺序运行的节点属于不同的超级步骤。在图执行开始时，所有节点都处于`不活跃 (inactive)`状态。当节点在其任何传入边（或"通道"）上接收新消息（状态）时，它变成`活跃 (active)`。活跃节点然后运行其函数并用更新做出响应。在每个超级步骤结束时，没有传入消息的节点通过将自己标记为`不活跃 (inactive)`来投票`停止 (halt)`。当所有节点都是`不活跃 (inactive)`且没有消息在传输时，图执行终止。

### 状态图 (StateGraph)

[`StateGraph`](https://reference.langchain.com/python/langgraph/graph/state/StateGraph) 类是主要的图类。这由用户定义的`状态 (State)`对象参数化。

### 编译你的图 (Compiling your graph)

要构建你的图，你首先定义[状态](#状态-state)，然后添加[节点](#节点-nodes)和[边](#边-edges)，最后编译它。编译你的图到底做什么以及为什么需要它？

编译是一个相当简单的步骤。它对图的结构进行一些基本检查（没有孤立的节点等）。这也是你可以指定运行时参数（如[检查点 (Checkpoint)](/oss/python/langgraph/persistence)）和断点的地方。你通过调用`.compile`方法来编译你的图：

```python  theme={null}
graph = graph_builder.compile(...)
```

<Warning>
  你**必须**在使用之前编译你的图。
</Warning>

## 状态 (State)

定义图时做的第一件事是定义图的`状态 (State)`。`状态 (State)`由[图的架构](#架构-schema)以及指定如何将更新应用于状态的[`归约器 (Reducer)`函数](#归约器-reducers)组成。`状态 (State)`的架构将是图中所有`节点 (Node)`和`边 (Edge)`的输入架构，可以是`TypedDict`或`Pydantic`模型。所有`节点 (Node)`都会发出对`状态 (State)`的更新，然后使用指定的`归约器 (Reducer)`函数应用这些更新。

### 架构 (Schema)

指定图架构的主要文档方式是使用[`TypedDict`](https://docs.python.org/3/library/typing.html#typing.TypedDict)。如果你想在你的状态中提供默认值，请使用[`dataclass`](https://docs.python.org/3/library/dataclasses.html)。我们还支持使用 Pydantic [`BaseModel`](/oss/python/langgraph/use-graph-api#use-pydantic-models-for-graph-state)作为你的图状态，如果你想要递归数据验证的话（尽管请注意 Pydantic 的性能不如`TypedDict`或`dataclass`）。

默认情况下，图将具有相同的输入和输出架构。如果你想改变这一点，你也可以直接指定显式的输入和输出架构。当你有很多键，其中一些显式用于输入，其他用于输出时，这很有用。有关更多信息，请参见[指南](/oss/python/langgraph/use-graph-api#define-input-and-output-schemas)。

<Info>
  `langchain`中的更高级别[`create_agent`](/oss/python/langchain/agents)工厂不支持 Pydantic 状态架构。
</Info>

#### 多个架构 (Multiple schemas)

通常，所有图节点与单个架构通信。这意味着它们将读取并写入相同的状态通道。但是，在某些情况下我们需要更多控制：

* 内部节点可以传递图的输入/输出中不需要的信息。
* 我们也可能想为图使用不同的输入/输出架构。例如，输出可能只包含单个相关输出键。

可以让节点在图内写入私有状态通道以进行内部节点通信。我们可以简单地定义一个私有架构，`PrivateState`。

也可以为图定义显式输入和输出架构。在这些情况下，我们定义一个包含*所有*与图操作相关的键的"内部"架构。但是，我们还定义了`input`和`output`架构，它们是"内部"架构的子集，以限制图的输入和输出。有关更多详细信息，请参见[此指南](/oss/python/langgraph/graph-api#define-input-and-output-schemas)。

让我们看一个例子：

```python  theme={null}
class InputState(TypedDict):
    user_input: str

class OutputState(TypedDict):
    graph_output: str

class OverallState(TypedDict):
    foo: str
    user_input: str
    graph_output: str

class PrivateState(TypedDict):
    bar: str

def node_1(state: InputState) -> OverallState:
    # Write to OverallState
    return {"foo": state["user_input"] + " name"}

def node_2(state: OverallState) -> PrivateState:
    # Read from OverallState, write to PrivateState
    return {"bar": state["foo"] + " is"}

def node_3(state: PrivateState) -> OutputState:
    # Read from PrivateState, write to OutputState
    return {"graph_output": state["bar"] + " Lance"}

builder = StateGraph(OverallState,input_schema=InputState,output_schema=OutputState)
builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_node("node_3", node_3)
builder.add_edge(START, "node_1")
builder.add_edge("node_1", "node_2")
builder.add_edge("node_2", "node_3")
builder.add_edge("node_3", END)

graph = builder.compile()
graph.invoke({"user_input":"My"})
# {'graph_output': 'My name is Lance'}
```

这里有两个微妙而重要的要点：

1. 我们将`state: InputState`作为输入架构传递给`node_1`。但是，我们写出`foo`，这是`OverallState`中的通道。我们如何写入不包含在输入架构中的状态通道？这是因为节点*可以写入图状态中的任何状态通道*。图状态是在初始化时定义的状态通道的并集，包括`OverallState`和过滤器`InputState`和`OutputState`。

2. 我们用以下方式初始化图：

   ```python  theme={null}
   StateGraph(
       OverallState,
       input_schema=InputState,
       output_schema=OutputState
   )
   ```

   那么，我们如何在`node_2`中写入`PrivateState`？如果它没有被传入`StateGraph`初始化中，图如何访问这个架构？

   我们可以做到这一点，因为`节点 (Node)`也可以声明额外的状态`通道 (Channel)`，只要状态架构定义存在。在这种情况下，`PrivateState`架构已定义，所以我们可以在图中添加`bar`作为新状态通道并写入它。

### 归约器 (Reducers)

归约器 (Reducer) 是理解节点的更新如何应用于`状态 (State)`的关键。`状态 (State)`中的每个键都有自己独立的归约器 (Reducer) 函数。如果没有显式指定归约器 (Reducer) 函数，则假设对该键的所有更新都应该覆盖它。有几种不同类型的归约器 (Reducer)，从默认类型开始：

#### 默认归约器 (Default reducer)

这两个例子展示了如何使用默认归约器 (Reducer)：

```python Example A theme={null}
from typing_extensions import TypedDict

class State(TypedDict):
    foo: int
    bar: list[str]
```

在此示例中，没有为任何键指定归约器 (Reducer) 函数。让我们假设图的输入是：

`{"foo": 1, "bar": ["hi"]}`。让我们假设第一个`节点 (Node)`返回`{"foo": 2}`。这被视为对状态的更新。注意`节点 (Node)`不需要返回整个`状态 (State)`架构——只需要更新。应用此更新后，`状态 (State)`将为`{"foo": 2, "bar": ["hi"]}`。如果第二个节点返回`{"bar": ["bye"]}`，则`状态 (State)`将为`{"foo": 2, "bar": ["bye"]}`

```python Example B theme={null}
from typing import Annotated
from typing_extensions import TypedDict
from operator import add

class State(TypedDict):
    foo: int
    bar: Annotated[list[str], add]
```

在此示例中，我们使用了`Annotated`类型为第二个键（`bar`）指定归约器 (Reducer) 函数（`operator.add`）。注意第一个键保持不变。让我们假设图的输入是`{"foo": 1, "bar": ["hi"]}`。让我们假设第一个`节点 (Node)`返回`{"foo": 2}`。这被视为对状态的更新。注意`节点 (Node)`不需要返回整个`状态 (State)`架构——只需要更新。应用此更新后，`状态 (State)`将为`{"foo": 2, "bar": ["hi"]}`。如果第二个节点返回`{"bar": ["bye"]}`，则`状态 (State)`将为`{"foo": 2, "bar": ["hi", "bye"]}`。注意这里`bar`键是通过将两个列表加在一起来更新的。

#### 覆盖 (Overwrite)

<Tip>
  在某些情况下，你可能想绕过归约器 (Reducer) 并直接覆盖状态值。LangGraph 为此提供了[`Overwrite`](https://reference.langchain.com/python/langgraph/types/)类型。[了解如何使用`Overwrite`这里](/oss/python/langgraph/use-graph-api#bypass-reducers-with-overwrite)。
</Tip>

### 在图状态中使用消息 (Working with messages in graph state)

#### 为什么使用消息？(Why use messages?)

大多数现代 LLM 提供商都有一个聊天模型接口，接受消息列表作为输入。特别是 LangChain 的[聊天模型接口](/oss/python/langchain/models)接受消息对象列表作为输入。这些消息有各种形式，例如[`HumanMessage`](https://reference.langchain.com/python/langchain-core/messages/human/HumanMessage)（用户输入）或[`AIMessage`](https://reference.langchain.com/python/langchain-core/messages/ai/AIMessage)（LLM 响应）。

要详细了解消息对象是什么，请参考[消息概念指南](/oss/python/langchain/messages)。

#### 在你的图中使用消息 (Using messages in your graph)

在许多情况下，在你的图状态中将先前的对话历史存储为消息列表很有帮助。为此，我们可以向图状态添加一个键（通道），用于存储`消息 (Message)`对象列表，并使用归约器 (Reducer) 函数对其进行注释（参见下面示例中的`messages`键）。归约器 (Reducer) 函数对于告诉图如何使用每个状态更新（例如，当节点发送更新时）来更新状态中的`消息 (Message)`对象列表至关重要。如果你不指定归约器 (Reducer)，每个状态更新都将用最近提供的值覆盖消息列表。如果你想简单地将消息附加到现有列表中，你可以使用`operator.add`作为归约器 (Reducer)。

但是，你可能还想在你的图状态中手动更新消息（例如人工介入 (Human-in-the-loop)）。如果你使用`operator.add`，你发送给图的手动状态更新会被附加到现有消息列表，而不是更新现有消息。为了避免这种情况，你需要一个可以跟踪消息 ID 并覆盖现有消息（如果更新）的归约器 (Reducer)。为了实现这一点，你可以使用预构建的[`add_messages`](https://reference.langchain.com/python/langgraph/graph/message/add_messages)函数。对于全新消息，它将简单地附加到现有列表，但它也将正确处理现有消息的更新。

#### 序列化 (Serialization)

除了跟踪消息 ID，[`add_messages`](https://reference.langchain.com/python/langgraph/graph/message/add_messages)函数还会在`messages`通道上接收到状态更新时尝试将消息反序列化为 LangChain`消息 (Message)`对象。

看更多关于 LangChain 序列化/反序列化的信息[这里](https://python.langchain.com/docs/how_to/serialization/)。这允许以下格式发送图输入/状态更新：

```python  theme={null}
# this is supported
{"messages": [HumanMessage(content="message")]}

# and this is also supported
{"messages": [{"type": "human", "content": "message"}]}
```

由于在使用[`add_messages`](https://reference.langchain.com/python/langgraph/graph/message/add_messages)时状态更新总是反序列化为 LangChain`消息 (Message)`，你应该使用点符号来访问消息属性，如`state["messages"][-1].content`。

下面是使用[`add_messages`](https://reference.langchain.com/python/langgraph/graph/message/add_messages)作为其归约器 (Reducer) 函数的图的示例。

```python  theme={null}
from langchain.messages import AnyMessage
from langgraph.graph.message import add_messages
from typing import Annotated
from typing_extensions import TypedDict

class GraphState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
```

#### MessagesState

由于在你的状态中拥有消息列表很常见，存在一个预构建的状态叫做`MessagesState`，使使用消息变得容易。`MessagesState`被定义为一个`messages`键，它是`AnyMessage`对象的列表，并使用[`add_messages`](https://reference.langchain.com/python/langgraph/graph/message/add_messages)归约器 (Reducer)。通常，要跟踪的状态不仅仅是消息，所以我们看到人们为此状态添加子类并添加更多字段，如：

```python  theme={null}
from langgraph.graph import MessagesState

class State(MessagesState):
    documents: list[str]
```

## 节点 (Nodes)

在 LangGraph 中，节点 (Node) 是 Python 函数（同步或异步），它接受以下参数：

1. `state` – 图的[状态](#状态-state)
2. `config` – 一个[`RunnableConfig`](https://reference.langchain.com/python/langchain-core/runnables/config/RunnableConfig)对象，包含`thread_id`和追踪信息（如`tags`）之类的配置信息
3. `runtime` – 一个包含[运行时`上下文 (context)`](#运行时-context)和其他信息（如`store`和`stream_writer`）的`Runtime`对象

类似于`NetworkX`，你使用[`add_node`](https://reference.langchain.com/python/langgraph/graph/state/StateGraph/add_node)方法将这些节点添加到图中：

```python  theme={null}
from dataclasses import dataclass
from typing_extensions import TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import StateGraph
from langgraph.runtime import Runtime

class State(TypedDict):
    input: str
    results: str

@dataclass
class Context:
    user_id: str

builder = StateGraph(State)

def plain_node(state: State):
    return state

def node_with_runtime(state: State, runtime: Runtime[Context]):
    print("In node: ", runtime.context.user_id)
    return {"results": f"Hello, {state['input']}!"}

def node_with_config(state: State, config: RunnableConfig):
    print("In node with thread_id: ", config["configurable"]["thread_id"])
    return {"results": f"Hello, {state['input']}!"}


builder.add_node("plain_node", plain_node)
builder.add_node("node_with_runtime", node_with_runtime)
builder.add_node("node_with_config", node_with_config)
...
```

在幕后，函数被转换为[`RunnableLambda`](https://reference.langchain.com/python/langchain-core/runnables/base/RunnableLambda)，它为你的函数添加了批处理和异步支持，以及[原生追踪和调试](/langsmith/home)。

如果你向图中添加节点而不指定名称，它将被给定一个默认名称，等于函数名。

```python  theme={null}
builder.add_node(my_node)
# You can then create edges to/from this node by referencing it as `"my_node"`
```

### `START`节点 (START node)

[`START`](https://reference.langchain.com/python/langgraph/constants/START)节点 (Node) 是一个特殊节点，表示向图发送用户输入的节点。引用此节点的主要目的是确定应该首先调用哪些节点。

```python  theme={null}
from langgraph.graph import START

graph.add_edge(START, "node_a")
```

### `END`节点 (END node)

`END`节点 (Node) 是一个特殊节点，表示终端节点。当你想表示哪些边在完成后没有操作时，会引用此节点。

```python  theme={null}
from langgraph.graph import END

graph.add_edge("node_a", END)
```

### 节点缓存 (Node caching)

LangGraph 支持基于节点输入的任务/节点缓存。要使用缓存：

* 在编译图时指定缓存（或指定入口点）
* 为节点指定缓存策略。每个缓存策略支持：
  * `key_func`用于根据节点输入生成缓存键，默认为使用 pickle 的输入的`哈希 (hash)`。
  * `ttl`，缓存的生存时间（以秒为单位）。如果未指定，缓存将永不过期。

例如：

```python  theme={null}
import time
from typing_extensions import TypedDict
from langgraph.graph import StateGraph
from langgraph.cache.memory import InMemoryCache
from langgraph.types import CachePolicy


class State(TypedDict):
    x: int
    result: int


builder = StateGraph(State)


def expensive_node(state: State) -> dict[str, int]:
    # expensive computation
    time.sleep(2)
    return {"result": state["x"] * 2}


builder.add_node("expensive_node", expensive_node, cache_policy=CachePolicy(ttl=3))
builder.set_entry_point("expensive_node")
builder.set_finish_point("expensive_node")

graph = builder.compile(cache=InMemoryCache())

print(graph.invoke({"x": 5}, stream_mode='updates'))    # [!code highlight]
# [{'expensive_node': {'result': 10}}]
print(graph.invoke({"x": 5}, stream_mode='updates'))    # [!code highlight]
# [{'expensive_node': {'result': 10}, '__metadata__': {'cached': True}}]
```

1. 第一次运行耗时两秒（由于模拟的昂贵计算）。
2. 第二次运行利用缓存并快速返回。

---

## 边 (Edge)

边 (Edge) 定义了逻辑如何路由以及图如何决定停止。这是智能体 (Agent) 工作方式和不同节点 (Node) 相互通信的重要部分。有几种关键的边类型：

* 普通边 (Normal Edge)：直接从一个节点 (Node) 到下一个节点。
* 条件边 (Conditional Edge)：调用一个函数来确定接下来要去哪个节点 (Node)。
* 入口点 (Entry Point)：当用户输入到达时首先调用哪个节点。
* 条件入口点 (Conditional Entry Point)：当用户输入到达时调用一个函数来确定首先调用哪个节点 (Node)。

一个节点 (Node) 可以有多个传出边。如果一个节点有多个传出边，**所有**那些目标节点都将作为下一个超步的一部分并行执行。

### 普通边 (Normal Edge)

如果你**总是**想从节点 A 到节点 B，你可以直接使用 [`add_edge`](https://reference.langchain.com/python/langgraph/pregel/_draw/add_edge) 方法。

```python  theme={null}
graph.add_edge("node_a", "node_b")
```

### 条件边 (Conditional Edge)

如果你想**有选择地**路由到一个或多个边（或可选地终止），你可以使用 [`add_conditional_edges`](https://reference.langchain.com/python/langgraph/graph/state/StateGraph/add_conditional_edges) 方法。此方法接受一个节点的名称和一个在该节点执行后要调用的"路由函数"：

```python  theme={null}
graph.add_conditional_edges("node_a", routing_function)
```

与节点 (Node) 类似，`routing_function` 接受图的当前状态 (State) 并返回一个值。

默认情况下，`routing_function` 的返回值用作下一个要发送状态的节点（或节点列表）的名称。所有这些节点都将作为下一个超步的一部分并行运行。

你可以选择性地提供一个字典，将 `routing_function` 的输出映射到下一个节点的名称。

```python  theme={null}
graph.add_conditional_edges("node_a", routing_function, {True: "node_b", False: "node_c"})
```

<Tip>
  如果你想在单个函数中组合状态更新和路由，请使用 [`Command`](#command) 而不是条件边。
</Tip>

### 入口点 (Entry Point)

入口点是图开始时运行的第一个节点。你可以从虚拟 [`START`](https://reference.langchain.com/python/langgraph/constants/START) 节点使用 [`add_edge`](https://reference.langchain.com/python/langgraph/pregel/_draw/add_edge) 方法到第一个要执行的节点，以指定进入图的位置。

```python  theme={null}
from langgraph.graph import START

graph.add_edge(START, "node_a")
```

### 条件入口点 (Conditional Entry Point)

条件入口点让你根据自定义逻辑从不同的节点开始。你可以从虚拟 [`START`](https://reference.langchain.com/python/langgraph/constants/START) 节点使用 [`add_conditional_edges`](https://reference.langchain.com/python/langgraph/graph/state/StateGraph/add_conditional_edges) 来实现。

```python  theme={null}
from langgraph.graph import START

graph.add_conditional_edges(START, routing_function)
```

你可以选择性地提供一个字典，将 `routing_function` 的输出映射到下一个节点的名称。

```python  theme={null}
graph.add_conditional_edges(START, routing_function, {True: "node_b", False: "node_c"})
```

## `Send`

默认情况下，节点 (Node) 和边 (Edge) 是提前定义的，并在同一共享状态 (State) 上运行。但是，在某些情况下，确切的边可能不提前知道，和/或你可能想要同时存在状态 (State) 的不同版本。一个常见的例子是使用 [map-reduce](/oss/python/langgraph/graph-api#map-reduce-and-the-send-api) 设计模式。在这个设计模式中，第一个节点可能生成一个对象列表，你可能想要对所有这些对象应用某个其他节点。对象的数量可能事先未知（意味着边的数量可能不知道），下游节点 (Node) 的输入状态 (State) 应该不同（每个生成的对象一个）。

为了支持这个设计模式，LangGraph 支持从条件边返回 [`Send`](https://reference.langchain.com/python/langgraph/types/Send) 对象。`Send` 接受两个参数：第一个是节点的名称，第二个是传递给该节点的状态 (State)。

```python  theme={null}
def continue_to_jokes(state: OverallState):
    return [Send("generate_joke", {"subject": s}) for s in state['subjects']]

graph.add_conditional_edges("node_a", continue_to_jokes)
```

## `Command`

组合控制流（边）和状态更新（节点）是很有用的。例如，你可能想要**既**执行状态更新**又**在同一节点中决定要去哪个节点。LangGraph 通过从节点函数返回一个 [`Command`](https://reference.langchain.com/python/langgraph/types/Command) 对象来提供这样的方式：

```python  theme={null}
def my_node(state: State) -> Command[Literal["my_other_node"]]:
    return Command(
        # 状态更新
        update={"foo": "bar"},
        # 控制流
        goto="my_other_node"
    )
```

使用 [`Command`](https://reference.langchain.com/python/langgraph/types/Command)，你也可以实现动态控制流行为（与[条件边](#conditional-edges)相同）：

```python  theme={null}
def my_node(state: State) -> Command[Literal["my_other_node"]]:
    if state["foo"] == "bar":
        return Command(update={"foo": "baz"}, goto="my_other_node")
```

请注意，[`Command`](https://reference.langchain.com/python/langgraph/types/Command) 只添加动态边，而静态边仍然会执行。换句话说，[`Command`](https://reference.langchain.com/python/langgraph/types/Command) 不会覆盖静态边。

```python  theme={null}
def node_a(state: State) -> Command[Literal["my_other_node"]]:
   if state["foo"] == "bar":
       return Command(update={"foo": "baz"}, goto="my_other_node")

# 从"node_a"添加一条静态边到"node_b"
graph.add_edge("node_a", "node_b")

# Command 不会阻止"node_a"去到"node_b"
```

在上面的例子中，**"node\_a"** 将去到 **"node\_b"** 和 **"my\_other\_node"** 两者。

<Note>
  当在你的节点函数中返回 [`Command`](https://reference.langchain.com/python/langgraph/types/Command) 时，你必须添加带有节点名称列表的返回类型注解，节点会路由到这些节点，例如 `Command[Literal["my_other_node"]]`。这对于图渲染是必要的，并告诉 LangGraph `my_node` 可以导航到 `my_other_node`。
</Note>

查看这个[how-to 指南](/oss/python/langgraph/use-graph-api#combine-control-flow-and-state-updates-with-command)了解如何使用 [`Command`](https://reference.langchain.com/python/langgraph/types/Command) 的端到端示例。

### 何时应该使用 command 而不是条件边？

* 当你需要**既**更新图状态**又**路由到不同的节点时使用 [`Command`](https://reference.langchain.com/python/langgraph/types/Command)。例如，当实现[多智能体移交](/oss/python/langchain/multi-agent/handoffs)时，路由到不同的智能体 (Agent) 并向该智能体传递一些信息很重要。
* 使用[条件边](#conditional-edges)在节点之间有条件地路由而不更新状态。

### 导航到父图中的节点

如果你使用[子图 (Subgraph)](/oss/python/langgraph/use-subgraphs)，你可能想要从子图中的节点导航到不同的子图（即父图中的不同节点）。为此，你可以在 [`Command`](https://reference.langchain.com/python/langgraph/types/Command) 中指定 `graph=Command.PARENT`：

```python  theme={null}
def my_node(state: State) -> Command[Literal["other_subgraph"]]:
    return Command(
        update={"foo": "bar"},
        goto="other_subgraph",  # 其中 `other_subgraph` 是父图中的一个节点
        graph=Command.PARENT
    )
```

<Note>
  将 `graph` 设置为 `Command.PARENT` 将导航到最近的父图。

  当你从子图节点向父图节点发送更新以更新父图和子图都共享的键时，你**必须**为你要在父图状态中更新的键定义一个[归约器 (Reducer)](#reducers)。查看这个[示例](/oss/python/langgraph/use-graph-api#navigate-to-a-node-in-a-parent-graph)。
</Note>

这在实现[多智能体移交](/oss/python/langchain/multi-agent/handoffs)时特别有用。

查看[本指南](/oss/python/langgraph/use-graph-api#navigate-to-a-node-in-a-parent-graph)了解详情。

### 在工具内部使用

一个常见的用例是从工具内部更新图状态。例如，在客户支持应用中，你可能想要在对话开始时根据帐户号码或 ID 查找客户信息。

参考[本指南](/oss/python/langgraph/use-graph-api#use-inside-tools)了解详情。

### 人工介入 (Human-in-the-loop)

[`Command`](https://reference.langchain.com/python/langgraph/types/Command) 是人工介入 (Human-in-the-loop) 工作流的重要部分：当使用 `interrupt()` 收集用户输入时，[`Command`](https://reference.langchain.com/python/langgraph/types/Command) 然后用于提供输入并通过 `Command(resume="User input")` 恢复执行。查看[这个概念指南](/oss/python/langgraph/interrupts)了解更多信息。

## 图迁移 (Graph Migrations)

LangGraph 可以轻松处理图定义（节点、边和状态）的迁移，即使在使用检查点 (Checkpoint) 来跟踪状态时也是如此。

* 对于图末尾的线程 (Thread)（即未中断的），你可以改变整个图的拓扑（即所有节点和边、删除、添加、重命名等）
* 对于当前中断的线程，我们支持除了重命名/删除节点以外的所有拓扑更改（因为该线程现在可能要进入一个不再存在的节点）——如果这是一个阻止程序，请与我们联系，我们可以优先考虑一个解决方案。
* 对于修改状态，我们有完整的向后和向前兼容性以添加和删除键
* 重命名的状态键会在现有线程中丢失其保存的状态
* 其类型以不兼容方式改变的状态键目前可能在具有更改前状态的线程中造成问题——如果这是一个阻止程序，请与我们联系，我们可以优先考虑一个解决方案。

## 运行时上下文 (Runtime Context)

创建图时，你可以为传递给节点的运行时上下文指定 `context_schema`。这对于向节点传递不属于图状态的信息很有用。例如，你可能想要传递依赖项，如模型名称或数据库连接。

```python  theme={null}
@dataclass
class ContextSchema:
    llm_provider: str = "openai"

graph = StateGraph(State, context_schema=ContextSchema)
```

然后你可以使用 `invoke` 方法的 `context` 参数将此上下文传递到图中。

```python  theme={null}
graph.invoke(inputs, context={"llm_provider": "anthropic"})
```

然后你可以在节点或条件边内访问和使用此上下文：

```python  theme={null}
from langgraph.runtime import Runtime

def node_a(state: State, runtime: Runtime[ContextSchema]):
    llm = get_llm(runtime.context.llm_provider)
    # ...
```

查看[这个指南](/oss/python/langgraph/use-graph-api#add-runtime-configuration)了解配置的完整说明。

### 递归限制 (Recursion Limit)

递归限制设置图在单次执行期间可以执行的最大[超步](/oss/python/langgraph/graph-api#graphs)数。达到限制后，LangGraph 将引发 `GraphRecursionError`。从版本 1.0.6 开始，默认递归限制设置为 1000 步。递归限制可以在运行时在任何图上设置，并通过配置字典传递到 `invoke`/`stream`。重要的是，`recursion_limit` 是一个独立的 `config` 键，不应该在 `configurable` 键内传递，就像所有其他用户定义的配置一样。查看下面的示例：

```python  theme={null}
graph.invoke(inputs, config={"recursion_limit": 5}, context={"llm": "anthropic"})
```

阅读[这个 how-to](/oss/python/langgraph/graph-api#impose-a-recursion-limit)了解递归限制的工作原理。

### 访问和处理递归计数器

当前步计数器可在任何节点内的 `config["metadata"]["langgraph_step"]` 中访问，允许在达到递归限制之前进行主动递归处理。这使你能够在图逻辑中实现优雅降级策略。

#### 工作原理

步计数器存储在 `config["metadata"]["langgraph_step"]` 中。递归限制检查遵循逻辑：`step > stop`，其中 `stop = step + recursion_limit + 1`。当限制超过时，LangGraph 引发 `GraphRecursionError`。

#### 访问当前步计数器

你可以在任何节点内访问当前步计数器来监控执行进度。

```python  theme={null}
from langchain_core.runnables import RunnableConfig
from langgraph.graph import StateGraph

def my_node(state: dict, config: RunnableConfig) -> dict:
    current_step = config["metadata"]["langgraph_step"]
    print(f"Currently on step: {current_step}")
    return state
```

#### 主动递归处理

LangGraph 提供一个 `RemainingSteps` 管理值，该值跟踪在达到递归限制之前还有多少步。这允许在图中进行优雅降级。

```python  theme={null}
from typing import Annotated, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.managed import RemainingSteps

class State(TypedDict):
    messages: Annotated[list, lambda x, y: x + y]
    remaining_steps: RemainingSteps  # 管理值 - 跟踪步数直到限制

def reasoning_node(state: State) -> dict:
    # RemainingSteps 由 LangGraph 自动填充
    remaining = state["remaining_steps"]

    # 检查我们是否即将用完步数
    if remaining <= 2:
        return {"messages": ["Approaching limit, wrapping up..."]}

    # 正常处理
    return {"messages": ["thinking..."]}

def route_decision(state: State) -> Literal["reasoning_node", "fallback_node"]:
    """基于剩余步数进行路由"""
    if state["remaining_steps"] <= 2:
        return "fallback_node"
    return "reasoning_node"

def fallback_node(state: State) -> dict:
    """处理递归限制接近的情况"""
    return {"messages": ["Reached complexity limit, providing best effort answer"]}

# 构建图
builder = StateGraph(State)
builder.add_node("reasoning_node", reasoning_node)
builder.add_node("fallback_node", fallback_node)
builder.add_edge(START, "reasoning_node")
builder.add_conditional_edges("reasoning_node", route_decision)
builder.add_edge("fallback_node", END)

graph = builder.compile()

# RemainingSteps 适用于任何递归限制
result = graph.invoke({"messages": []}, {"recursion_limit": 10})
```

#### 主动与被动方法

有两种主要的方法来处理递归限制：主动（在图内监控）和被动（从外部捕获错误）。

```python  theme={null}
from typing import Annotated, Literal, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.managed import RemainingSteps
from langgraph.errors import GraphRecursionError

class State(TypedDict):
    messages: Annotated[list, lambda x, y: x + y]
    remaining_steps: RemainingSteps

# 主动方法（推荐）- 使用 RemainingSteps
def agent_with_monitoring(state: State) -> dict:
    """主动监控和在图内处理递归"""
    remaining = state["remaining_steps"]

    # 早期检测 - 路由到内部处理
    if remaining <= 2:
        return {
            "messages": ["Approaching limit, returning partial result"]
        }

    # 正常处理
    return {"messages": [f"Processing... ({remaining} steps remaining)"]}

def route_decision(state: State) -> Literal["agent", END]:
    if state["remaining_steps"] <= 2:
        return END
    return "agent"

# 构建图
builder = StateGraph(State)
builder.add_node("agent", agent_with_monitoring)
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", route_decision)
graph = builder.compile()

# 主动：图优雅地完成
result = graph.invoke({"messages": []}, {"recursion_limit": 10})

# 被动方法（后备方案）- 从外部捕获错误
try:
    result = graph.invoke({"messages": []}, {"recursion_limit": 10})
except GraphRecursionError as e:
    # 在图执行失败后从外部处理
    result = {"messages": ["Fallback: recursion limit exceeded"]}
```

这些方法之间的关键区别是：

| 方法                                      | 检测            | 处理                             | 控制流                       |
| ----------------------------------------- | -------------------- | ------------------------------------ | ---------------------------------- |
| 主动（使用 `RemainingSteps`）        | 达到限制前 | 通过条件路由在图内 | 图继续到完成节点 |
| 被动（捕获 `GraphRecursionError`） | 超过限制后 | try/catch 在图外            | 图执行终止         |

**主动方法的优势：**

* 在图内优雅降级
* 可以在检查点中保存中间状态 (Checkpoint)
* 更好的用户体验，提供部分结果
* 图正常完成（没有异常）

**被动方法的优势：**

* 实现更简单
* 无需修改图逻辑
* 集中式错误处理

#### 其他可用的元数据

除了 `langgraph_step`，以下元数据也可在 `config["metadata"]` 中使用：

```python  theme={null}
def inspect_metadata(state: dict, config: RunnableConfig) -> dict:
    metadata = config["metadata"]

    print(f"Step: {metadata['langgraph_step']}")
    print(f"Node: {metadata['langgraph_node']}")
    print(f"Triggers: {metadata['langgraph_triggers']}")
    print(f"Path: {metadata['langgraph_path']}")
    print(f"Checkpoint NS: {metadata['langgraph_checkpoint_ns']}")

    return state
```

## 可视化 (Visualization)

能够可视化图通常很好，尤其是当它们变得更复杂时。LangGraph 具有多种内置的图可视化方式。查看[这个 how-to 指南](/oss/python/langgraph/use-graph-api#visualize-your-graph)了解更多信息。

## 可观测性和追踪 (Observability and Tracing)

要追踪、调试和评估你的智能体 (Agent)，请使用 [LangSmith](/langsmith/home)。

## 了解更多

* [如何使用图 API (Graph API)](/oss/python/langgraph/use-graph-api)
* [函数式 API (Functional API) 概念概览](/oss/python/langgraph/functional-api)
* [在图 API (Graph API) 和函数式 API (Functional API) 之间选择](/oss/python/langgraph/choosing-apis)

***

<Callout icon="edit">
  [在 GitHub 上编辑这个页面](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/graph-api.mdx)或[提交一个问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 连接这些文档](/use-these-docs)到 Claude、VSCode 等，获取实时答案。
</Callout>