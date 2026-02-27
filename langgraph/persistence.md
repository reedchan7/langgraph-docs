<!--
  LangGraph 官方文档 · 中文翻译版
  标题：持久化 (Persistence)
  原文：https://docs.langchain.com/oss/python/langgraph/persistence
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

# 持久化 (Persistence)

LangGraph 具有内置的持久化层，通过检查点器 (Checkpointer) 实现。当你使用检查点器编译一个图时，检查点器会在每个超步 (Super-step) 中保存图状态的一个"检查点 (Checkpoint)"。这些检查点被保存到一个"线程 (Thread)"中，可以在图执行后被访问。由于线程允许在执行后访问图的状态，因此人工介入 (Human-in-the-loop)、记忆、时间旅行和容错等多种强大的功能都成为可能。下面我们将更详细地讨论这些概念。

<img src="https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/checkpoints.jpg?fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=966566aaae853ed4d240c2d0d067467c" alt="Checkpoints" data-og-width="2316" width="2316" data-og-height="748" height="748" data-path="oss/images/checkpoints.jpg" data-optimize="true" data-opv="3" srcset="https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/checkpoints.jpg?w=280&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=7bb8525bfcd22b3903b3209aa7497f47 280w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/checkpoints.jpg?w=560&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=e8d07fc2899b9a13c7b00eb9b259c3c9 560w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/checkpoints.jpg?w=840&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=46a2f9ed3b131a7c78700711e8c314d6 840w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/checkpoints.jpg?w=1100&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=c339bd49757810dad226e1846f066c94 1100w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/checkpoints.jpg?w=1650&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=8333dfdb9d766363f251132f2dfa08a1 1650w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/checkpoints.jpg?w=2500&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=33ba13937eed043ba4a7a87b36d3046f 2500w" />

<Info>
  **Agent Server 自动处理检查点保存**
  使用 [Agent Server](/langsmith/agent-server) 时，你无需手动实现或配置检查点器。服务器会在后台为你处理所有持久化基础设施。
</Info>

## 线程 (Thread)

线程是由检查点器分配给每个保存的检查点的唯一 ID 或线程标识符。它包含一系列 [运行 (Run)](/langsmith/assistants#execution) 累积的状态。当执行一个运行时，底层图的 [状态 (State)](/oss/python/langgraph/graph-api#state) 会被持久化到该线程。

使用检查点器调用图时，你**必须**在配置的 `configurable` 部分指定一个 `thread_id`：

```python  theme={null}
{"configurable": {"thread_id": "1"}}
```

线程的当前和历史状态都可以被检索。要持久化状态，必须在执行运行之前创建线程。LangSmith API 提供了多个用于创建和管理线程与线程状态的端点。有关详细信息，请参见 [API 参考](https://reference.langchain.com/python/langsmith/)。

检查点器使用 `thread_id` 作为存储和检索检查点的主键。没有它，检查点器无法保存状态或在中断 (Interrupt) 后恢复执行，因为检查点器使用 `thread_id` 来加载保存的状态。

## 检查点 (Checkpoint)

线程在特定时刻的状态称为检查点 (Checkpoint)。检查点是在每个超步中保存的图状态快照，由 `StateSnapshot` 对象表示，具有以下关键属性：

* `config`：与此检查点关联的配置。
* `metadata`：与此检查点关联的元数据。
* `values`：此时刻状态通道的值。
* `next`：图中下一个要执行的节点名称的元组。
* `tasks`：包含有关下一个要执行的任务信息的 `PregelTask` 对象的元组。如果该步骤之前曾尝试过，它将包括错误信息。如果图从节点内 [动态中断](/oss/python/langgraph/interrupts#pause-using-interrupt)，tasks 将包含与中断关联的其他数据。

检查点被持久化，可以用于在后续时间恢复线程的状态。

让我们看看简单图被调用时会保存什么检查点，如下所示：

```python  theme={null}
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langchain_core.runnables import RunnableConfig
from typing import Annotated
from typing_extensions import TypedDict
from operator import add

class State(TypedDict):
    foo: str
    bar: Annotated[list[str], add]

def node_a(state: State):
    return {"foo": "a", "bar": ["a"]}

def node_b(state: State):
    return {"foo": "b", "bar": ["b"]}


workflow = StateGraph(State)
workflow.add_node(node_a)
workflow.add_node(node_b)
workflow.add_edge(START, "node_a")
workflow.add_edge("node_a", "node_b")
workflow.add_edge("node_b", END)

checkpointer = InMemorySaver()
graph = workflow.compile(checkpointer=checkpointer)

config: RunnableConfig = {"configurable": {"thread_id": "1"}}
graph.invoke({"foo": "", "bar":[]}, config)
```

运行图后，我们预计会看到恰好 4 个检查点：

* 包含 [`START`](https://reference.langchain.com/python/langgraph/constants/START) 作为下一个要执行节点的空检查点
* 包含用户输入 `{'foo': '', 'bar': []}` 和 `node_a` 作为下一个要执行节点的检查点
* 包含 `node_a` 的输出 `{'foo': 'a', 'bar': ['a']}` 和 `node_b` 作为下一个要执行节点的检查点
* 包含 `node_b` 的输出 `{'foo': 'b', 'bar': ['a', 'b']}` 和没有下一个节点要执行的检查点

注意 `bar` 通道值包含两个节点的输出，因为我们对 `bar` 通道有一个归约器 (Reducer)。

### 获取状态 (Get state)

与保存的图状态交互时，你**必须**指定一个 [线程标识符](#threads)。你可以通过调用 `graph.get_state(config)` 查看图的**最新**状态。这将返回一个 `StateSnapshot` 对象，对应于与配置中提供的线程 ID 关联的最新检查点，或与线程的检查点 ID 关联的检查点（如果提供了 checkpoint_id）。

```python  theme={null}
# 获取最新状态快照
config = {"configurable": {"thread_id": "1"}}
graph.get_state(config)

# 获取特定 checkpoint_id 的状态快照
config = {"configurable": {"thread_id": "1", "checkpoint_id": "1ef663ba-28fe-6528-8002-5a559208592c"}}
graph.get_state(config)
```

在我们的示例中，`get_state` 的输出将如下所示：

```
StateSnapshot(
    values={'foo': 'b', 'bar': ['a', 'b']},
    next=(),
    config={'configurable': {'thread_id': '1', 'checkpoint_ns': '', 'checkpoint_id': '1ef663ba-28fe-6528-8002-5a559208592c'}},
    metadata={'source': 'loop', 'writes': {'node_b': {'foo': 'b', 'bar': ['b']}}, 'step': 2},
    created_at='2024-08-29T19:19:38.821749+00:00',
    parent_config={'configurable': {'thread_id': '1', 'checkpoint_ns': '', 'checkpoint_id': '1ef663ba-28f9-6ec4-8001-31981c2c39f8'}}, tasks=()
)
```

### 获取状态历史 (Get state history)

你可以通过调用 [`graph.get_state_history(config)`](https://reference.langchain.com/python/langgraph/graphs/#langgraph.graph.state.CompiledStateGraph.get_state_history) 获取给定线程的完整图执行历史。这将返回与配置中提供的线程 ID 关联的 `StateSnapshot` 对象列表。重要的是，检查点将按时间顺序排列，最新的检查点 / `StateSnapshot` 是列表中的第一个。

```python  theme={null}
config = {"configurable": {"thread_id": "1"}}
list(graph.get_state_history(config))
```

在我们的示例中，[`get_state_history`](https://reference.langchain.com/python/langgraph/graphs/#langgraph.graph.state.CompiledStateGraph.get_state_history) 的输出将如下所示：

```
[
    StateSnapshot(
        values={'foo': 'b', 'bar': ['a', 'b']},
        next=(),
        config={'configurable': {'thread_id': '1', 'checkpoint_ns': '', 'checkpoint_id': '1ef663ba-28fe-6528-8002-5a559208592c'}},
        metadata={'source': 'loop', 'writes': {'node_b': {'foo': 'b', 'bar': ['b']}}, 'step': 2},
        created_at='2024-08-29T19:19:38.821749+00:00',
        parent_config={'configurable': {'thread_id': '1', 'checkpoint_ns': '', 'checkpoint_id': '1ef663ba-28f9-6ec4-8001-31981c2c39f8'}},
        tasks=(),
    ),
    StateSnapshot(
        values={'foo': 'a', 'bar': ['a']},
        next=('node_b',),
        config={'configurable': {'thread_id': '1', 'checkpoint_ns': '', 'checkpoint_id': '1ef663ba-28f9-6ec4-8001-31981c2c39f8'}},
        metadata={'source': 'loop', 'writes': {'node_a': {'foo': 'a', 'bar': ['a']}}, 'step': 1},
        created_at='2024-08-29T19:19:38.819946+00:00',
        parent_config={'configurable': {'thread_id': '1', 'checkpoint_ns': '', 'checkpoint_id': '1ef663ba-28f4-6b4a-8000-ca575a13d36a'}},
        tasks=(PregelTask(id='6fb7314f-f114-5413-a1f3-d37dfe98ff44', name='node_b', error=None, interrupts=()),),
    ),
    StateSnapshot(
        values={'foo': '', 'bar': []},
        next=('node_a',),
        config={'configurable': {'thread_id': '1', 'checkpoint_ns': '', 'checkpoint_id': '1ef663ba-28f4-6b4a-8000-ca575a13d36a'}},
        metadata={'source': 'loop', 'writes': None, 'step': 0},
        created_at='2024-08-29T19:19:38.817813+00:00',
        parent_config={'configurable': {'thread_id': '1', 'checkpoint_ns': '', 'checkpoint_id': '1ef663ba-28f0-6c66-bfff-6723431e8481'}},
        tasks=(PregelTask(id='f1b14528-5ee5-579c-949b-23ef9bfbed58', name='node_a', error=None, interrupts=()),),
    ),
    StateSnapshot(
        values={'bar': []},
        next=('__start__',),
        config={'configurable': {'thread_id': '1', 'checkpoint_ns': '', 'checkpoint_id': '1ef663ba-28f0-6c66-bfff-6723431e8481'}},
        metadata={'source': 'input', 'writes': {'foo': ''}, 'step': -1},
        created_at='2024-08-29T19:19:38.816205+00:00',
        parent_config=None,
        tasks=(PregelTask(id='6d27aa2e-d72b-5504-a36f-8620e54a76dd', name='__start__', error=None, interrupts=()),),
    )
]
```

<img src="https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/get_state.jpg?fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=38ffff52be4d8806b287836295a3c058" alt="State" data-og-width="2692" width="2692" data-og-height="1056" height="1056" data-path="oss/images/get_state.jpg" data-optimize="true" data-opv="3" srcset="https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/get_state.jpg?w=280&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=e932acac5021614d0eb99b90e54be004 280w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/get_state.jpg?w=560&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=2eaf153fd49ba728e1d679c12bb44b6f 560w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/get_state.jpg?w=840&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=0ac091c7dbe8b1f0acff97615a3683ee 840w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/get_state.jpg?w=1100&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=9921a482f1c4f86316fca23a5150b153 1100w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/get_state.jpg?w=1650&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=9412cd906f6d67a9fe1f50a5d4f4c674 1650w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/get_state.jpg?w=2500&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=ccc5118ed85926bda3715c81ce728fcc 2500w" />

### 重放 (Replay)

也可以重放之前的图执行。如果你使用 `thread_id` 和 `checkpoint_id` 调用图，我们将**重放**对应于 `checkpoint_id` 的检查点**之前**的先前执行的步骤，并仅执行检查点**之后**的步骤。

* `thread_id` 是线程的 ID。
* `checkpoint_id` 是指线程内特定检查点的标识符。

你必须在调用图时将这些作为配置的 `configurable` 部分传递：

```python  theme={null}
config = {"configurable": {"thread_id": "1", "checkpoint_id": "0c62ca34-ac19-445d-bbb0-5b4984975b2a"}}
graph.invoke(None, config=config)
```

重要的是，LangGraph 知道一个特定步骤是否已被执行过。如果已执行，LangGraph 仅**重放**该特定步骤，对于位于所提供 `checkpoint_id` **之前**的步骤，不会重新执行该步骤，但仅限于之前的步骤。位于 `checkpoint_id` **之后**的所有步骤都将被执行（即创建一个新分支），即使它们之前已被执行过。有关时间旅行的更多信息，请参见 [这个操作指南](/oss/python/langgraph/use-time-travel)。

<img src="https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/re_play.png?fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=d7b34b85c106e55d181ae1f4afb50251" alt="Replay" data-og-width="2276" width="2276" data-og-height="986" height="986" data-path="oss/images/re_play.png" data-optimize="true" data-opv="3" srcset="https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/re_play.png?w=280&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=627d1fb4cb0ce3e5734784cc4a841cca 280w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/re_play.png?w=560&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=ab462e9559619778d1bdfced578ee0ba 560w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/re_play.png?w=840&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=7cc304a2a0996e22f783e9a5f7a69f89 840w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/re_play.png?w=1100&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=b322f66ef96d6734dcac38213104f080 1100w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/re_play.png?w=1650&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=922f1b014b33fae4fda1e576d57a9983 1650w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/re_play.png?w=2500&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=efae9196c69a2908846c9d23ad117a90 2500w" />

### 更新状态 (Update state)

除了从特定检查点重放图外，我们还可以**编辑**图状态。我们使用 [`update_state`](https://reference.langchain.com/python/langgraph/graphs/#langgraph.graph.state.CompiledStateGraph.update_state) 实现这一点。此方法接受三个不同的参数：

#### `config`

配置应包含 `thread_id` 指定要更新的线程。当仅传递 `thread_id` 时，我们更新（或分叉）当前状态。可选地，如果我们包含 `checkpoint_id` 字段，那么我们分叉该选定的检查点。

#### `values`

这些是将用于更新状态的值。注意此更新的处理方式完全相同于来自节点的任何更新。这意味着这些值将被传递给 [归约器 (Reducer)](/oss/python/langgraph/graph-api#reducers) 函数，如果图状态中的某些通道定义了归约器。这意味着 [`update_state`](https://reference.langchain.com/python/langgraph/graphs/#langgraph.graph.state.CompiledStateGraph.update_state) 不会自动覆盖每个通道的通道值，而仅覆盖没有归约器的通道。让我们通过一个例子来演示。

假设你已使用以下模式定义了图的状态（参见上面的完整示例）：

```python  theme={null}
from typing import Annotated
from typing_extensions import TypedDict
from operator import add

class State(TypedDict):
    foo: int
    bar: Annotated[list[str], add]
```

现在假设图的当前状态是

```
{"foo": 1, "bar": ["a"]}
```

如果你按以下方式更新状态：

```python  theme={null}
graph.update_state(config, {"foo": 2, "bar": ["b"]})
```

那么图的新状态将是：

```
{"foo": 2, "bar": ["a", "b"]}
```

`foo` 键（通道）完全改变（因为该通道未指定归约器，所以 [`update_state`](https://reference.langchain.com/python/langgraph/graphs/#langgraph.graph.state.CompiledStateGraph.update_state) 覆盖它）。然而，为 `bar` 键指定了归约器，因此它将 `"b"` 追加到 `bar` 的状态中。

#### `as_node`

调用 [`update_state`](https://reference.langchain.com/python/langgraph/graphs/#langgraph.graph.state.CompiledStateGraph.update_state) 时，你可以选择性地指定 `as_node` 的最后一件事。如果你提供了它，更新将被应用，就好像它来自节点 `as_node`。如果未提供 `as_node`，它将设置为最后更新状态的节点（如果不模糊的话）。这之所以重要，是因为下一个要执行的步骤取决于最后给出更新的节点，因此这可用于控制哪个节点接下来执行。有关时间旅行的更多信息，请参见 [这个操作指南上的关于分叉状态](/oss/python/langgraph/use-time-travel)。

<img src="https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/checkpoints_full_story.jpg?fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=a52016b2c44b57bd395d6e1eac47aa36" alt="Update" data-og-width="3705" width="3705" data-og-height="2598" height="2598" data-path="oss/images/checkpoints_full_story.jpg" data-optimize="true" data-opv="3" srcset="https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/checkpoints_full_story.jpg?w=280&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=06de1669d4d62f0e8013c4ffef021437 280w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/checkpoints_full_story.jpg?w=560&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=b149bed4f842c4f179e55247a426befe 560w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/checkpoints_full_story.jpg?w=840&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=58cfc0341a77e179ce443a89d667784c 840w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/checkpoints_full_story.jpg?w=1100&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=29776799d5a22c3aec7d4a45f675ba14 1100w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/checkpoints_full_story.jpg?w=1650&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=5600d9dd7c52dda79e4eb240c344f84a 1650w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/checkpoints_full_story.jpg?w=2500&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=e428c9c4fc060579c0b7fead1d4a54cb 2500w" />

---

## 内存存储

<img src="https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/shared_state.png?fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=354526fb48c5eb11b4b2684a2df40d6c" alt="共享状态模型" data-og-width="1482" width="1482" data-og-height="777" height="777" data-path="oss/images/shared_state.png" data-optimize="true" data-opv="3" srcset="https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/shared_state.png?w=280&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=1965b83f077aea6301b95b59a9a1e318 280w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/shared_state.png?w=560&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=02898a7498e355e04919ac4121678179 560w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/shared_state.png?w=840&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=4ef92e64d1151922511c78afde7abdca 840w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/shared_state.png?w=1100&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=abddd799a170aa9af9145574e46cff6f 1100w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/shared_state.png?w=1650&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=14025324ecb0c462ee1919033d2ae9c5 1650w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/shared_state.png?w=2500&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=a4f7989c4392a7ba8160f559d6fd8942 2500w" />

[状态 (State) 模式](/oss/python/langgraph/graph-api#schema) 指定了在执行图 (Graph) 时会被填充的一组键。如上所述，状态可以被检查点 (Checkpoint) 在每个图执行步骤时写入到线程 (Thread) 中，实现状态持久化。

但是，如果我们想要在 **多个线程间** 保留一些信息呢？考虑一个聊天机器人的场景，我们想要在与用户的 **所有** 聊天对话（即多个线程）中保留关于该用户的特定信息！

仅使用检查点 (Checkpoint) 是无法在线程间共享信息的。这促使我们需要 [`Store`](https://reference.langchain.com/python/langgraph/store/) 接口。举例来说，我们可以定义一个 `InMemoryStore` 来存储用户在多个线程间的信息。我们可以像之前一样使用检查点 (Checkpoint) 编译我们的图，并传入存储。

<Info>
  **LangGraph API 会自动处理存储**
  使用 LangGraph API 时，您不需要手动实现或配置存储。API 会在后台自动处理所有存储基础设施。
</Info>

<Note>
  [InMemoryStore](https://reference.langchain.com/python/langchain-core/stores/InMemoryStore) 适合开发和测试。生产环境中，使用持久存储如 `PostgresStore` 或 `RedisStore`。所有实现都扩展了 [BaseStore](https://reference.langchain.com/python/langchain-core/stores/BaseStore)，这是在节点 (Node) 函数签名中使用的类型注解。
</Note>

### 基本用法

首先，让我们在没有 LangGraph 的情况下单独展示这一点。

```python  theme={null}
from langgraph.store.memory import InMemoryStore
store = InMemoryStore()
```

内存通过一个 `tuple` 进行命名空间划分，在这个特定例子中将是 `(<user_id>, "memories")`。命名空间可以是任意长度并代表任何内容，不一定非要是用户特定的。

```python  theme={null}
user_id = "1"
namespace_for_memory = (user_id, "memories")
```

我们使用 `store.put` 方法将内存保存到存储中的命名空间。这样做时，我们指定命名空间（如上所定义），以及一个键值对用于内存：键是内存的唯一标识符（`memory_id`），值（一个字典）就是内存本身。

```python  theme={null}
memory_id = str(uuid.uuid4())
memory = {"food_preference" : "I like pizza"}
store.put(namespace_for_memory, memory_id, memory)
```

我们可以使用 `store.search` 方法读取命名空间中的内存，它将返回给定用户的所有内存列表。最新的内存是列表中的最后一个。

```python  theme={null}
memories = store.search(namespace_for_memory)
memories[-1].dict()
{'value': {'food_preference': 'I like pizza'},
 'key': '07e0caf4-1631-47b7-b15f-65515d4c1843',
 'namespace': ['1', 'memories'],
 'created_at': '2024-10-02T17:22:31.590602+00:00',
 'updated_at': '2024-10-02T17:22:31.590605+00:00'}
```

每个内存类型都是一个 Python 类（[`Item`](https://langchain-ai.github.io/langgraph/reference/store/#langgraph.store.base.Item)），具有某些属性。我们可以通过上面的 `.dict` 方法将其作为字典访问。

它具有的属性是：

* `value`：此内存的值（本身是一个字典）

* `key`：此命名空间中此内存的唯一键

* `namespace`：一个字符串元组，此内存类型的命名空间

  <Note>
    虽然类型是 `tuple[str, ...]`，但当转换为 JSON 时它可能被序列化为列表（例如，`['1', 'memories']`）。
  </Note>

* `created_at`：此内存创建时的时间戳

* `updated_at`：此内存更新时的时间戳

### 语义搜索

除了简单检索外，存储还支持语义搜索，允许您根据语义而不是精确匹配来查找内存。要启用此功能，请使用嵌入模型 (Embedding Model) 配置存储：

```python  theme={null}
from langchain.embeddings import init_embeddings

store = InMemoryStore(
    index={
        "embed": init_embeddings("openai:text-embedding-3-small"),  # 嵌入提供者
        "dims": 1536,                              # 嵌入维度
        "fields": ["food_preference", "$"]              # 要嵌入的字段
    }
)
```

现在在搜索时，您可以使用自然语言查询来查找相关内存：

```python  theme={null}
# 查找关于食物偏好的内存
# （这可以在将内存放入存储后完成）
memories = store.search(
    namespace_for_memory,
    query="What does the user like to eat?",
    limit=3  # 返回前 3 个匹配项
)
```

您可以通过配置 `fields` 参数或在存储内存时指定 `index` 参数来控制内存的哪些部分被嵌入：

```python  theme={null}
# 存储具有特定字段以进行嵌入
store.put(
    namespace_for_memory,
    str(uuid.uuid4()),
    {
        "food_preference": "I love Italian cuisine",
        "context": "Discussing dinner plans"
    },
    index=["food_preference"]  # 仅嵌入 "food_preferences" 字段
)

# 存储而不嵌入（仍可检索，但不可搜索）
store.put(
    namespace_for_memory,
    str(uuid.uuid4()),
    {"system_info": "Last updated: 2024-01-01"},
    index=False
)
```

### 在 LangGraph 中使用

在所有这些就位的情况下，我们在 LangGraph 中使用存储。存储与检查点 (Checkpoint) 联手工作：检查点将状态保存到线程，如上所述，而存储允许我们存储任意信息以在 **多个线程间** 访问。我们按如下方式使用检查点和存储编译图：

```python  theme={null}
from dataclasses import dataclass
from langgraph.checkpoint.memory import InMemorySaver

@dataclass
class Context:
    user_id: str

# 我们需要这个是因为我们想要启用线程（对话）
checkpointer = InMemorySaver()

# ... 定义图 ...

# 使用检查点和存储编译图
builder = StateGraph(MessagesState, context_schema=Context)
# ... 添加节点和边 ...
graph = builder.compile(checkpointer=checkpointer, store=store)
```

我们使用 `thread_id` 调用图，如前所述，以及使用 `user_id`，我们将使用它来将内存命名空间划分给特定用户，如我们上面所示。

```python  theme={null}
# 调用图
config = {"configurable": {"thread_id": "1"}}

# 首先让我们与 AI 打个招呼
for update in graph.stream(
    {"messages": [{"role": "user", "content": "hi"}]},
    config,
    stream_mode="updates",
    context=Context(user_id="1"),
):
    print(update)
```

您可以通过使用 `Runtime` 对象在 **任何节点** 中访问存储和 `user_id`。`Runtime` 由 LangGraph 在您将其作为参数添加到节点函数时自动注入。以下是您可能如何使用它来保存内存的示例：

```python  theme={null}
from langgraph.runtime import Runtime
from dataclasses import dataclass

@dataclass
class Context:
    user_id: str

async def update_memory(state: MessagesState, runtime: Runtime[Context]):

    # 从运行时上下文获取用户 ID
    user_id = runtime.context.user_id

    # 命名空间内存
    namespace = (user_id, "memories")

    # ... 分析对话并创建新内存

    # 创建新的内存 ID
    memory_id = str(uuid.uuid4())

    # 我们创建一个新内存
    await runtime.store.aput(namespace, memory_id, {"memory": memory})

```

如我们上面所示，我们也可以在任何节点中访问存储并使用 `store.search` 方法来获取内存。回想一下内存作为可转换为字典的对象列表返回。

```python  theme={null}
memories[-1].dict()
{'value': {'food_preference': 'I like pizza'},
 'key': '07e0caf4-1631-47b7-b15f-65515d4c1843',
 'namespace': ['1', 'memories'],
 'created_at': '2024-10-02T17:22:31.590602+00:00',
 'updated_at': '2024-10-02T17:22:31.590605+00:00'}
```

我们可以访问内存并在我们的模型调用中使用它们。

```python  theme={null}
from dataclasses import dataclass
from langgraph.runtime import Runtime

@dataclass
class Context:
    user_id: str

async def call_model(state: MessagesState, runtime: Runtime[Context]):
    # 从运行时上下文获取用户 ID
    user_id = runtime.context.user_id

    # 命名空间内存
    namespace = (user_id, "memories")

    # 根据最新消息进行搜索
    memories = await runtime.store.asearch(
        namespace,
        query=state["messages"][-1].content,
        limit=3
    )
    info = "\n".join([d.value["memory"] for d in memories])

    # ... 在模型调用中使用内存
```

如果我们创建一个新线程，只要 `user_id` 相同，我们仍然可以访问相同的内存。

```python  theme={null}
# 在新线程上调用图
config = {"configurable": {"thread_id": "2"}}

# 让我们再说一次 hi
for update in graph.stream(
    {"messages": [{"role": "user", "content": "hi, tell me about my memories"}]},
    config,
    stream_mode="updates",
    context=Context(user_id="1"),
):
    print(update)
```

使用 LangSmith 时，无论是本地（如 [Studio](/langsmith/studio)）还是[使用 LangSmith 托管](/langsmith/platform-setup)，基础存储可供默认使用，不需要在图编译期间指定。不过，要启用语义搜索，您**确实**需要在您的 `langgraph.json` 文件中配置索引设置。例如：

```json  theme={null}
{
    ...
    "store": {
        "index": {
            "embed": "openai:text-embeddings-3-small",
            "dims": 1536,
            "fields": ["$"]
        }
    }
}
```

有关更多详情和配置选项，请参阅[部署指南](/langsmith/semantic-search)。

## 检查点库

在幕后，检查点由符合 [`BaseCheckpointSaver`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.base.BaseCheckpointSaver) 接口的检查点对象支持。LangGraph 提供了多个检查点实现，所有都通过独立的、可安装的库实现：

* `langgraph-checkpoint`：检查点保存程序的基础接口（[`BaseCheckpointSaver`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.base.BaseCheckpointSaver)）和序列化/反序列化接口（[`SerializerProtocol`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.serde.base.SerializerProtocol)）。包含用于实验的内存检查点实现（[`InMemorySaver`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.memory.InMemorySaver)）。LangGraph 自带 `langgraph-checkpoint`。
* `langgraph-checkpoint-sqlite`：使用 SQLite 数据库的 LangGraph 检查点实现（[`SqliteSaver`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.sqlite.SqliteSaver) / [`AsyncSqliteSaver`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.sqlite.aio.AsyncSqliteSaver)）。适合实验和本地工作流。需要单独安装。
* `langgraph-checkpoint-postgres`：使用 Postgres 数据库的高级检查点实现（[`PostgresSaver`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.postgres.PostgresSaver) / [`AsyncPostgresSaver`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.postgres.aio.AsyncPostgresSaver)），在 LangSmith 中使用。适合生产环境使用。需要单独安装。
* `langgraph-checkpoint-cosmosdb`：使用 Azure Cosmos DB 的 LangGraph 检查点实现（@\[`CosmosDBSaver`] / @\[`AsyncCosmosDBSaver`]）。适合在 Azure 生产环境使用。支持同步和异步操作。需要单独安装。

### 检查点接口

每个检查点都符合 [`BaseCheckpointSaver`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.base.BaseCheckpointSaver) 接口并实现以下方法：

* `.put` - 使用其配置和元数据存储检查点。
* `.put_writes` - 存储链接到检查点的中间写入（即[待处理写入](#pending-writes)）。
* `.get_tuple` - 为给定配置（`thread_id` 和 `checkpoint_id`）获取检查点元组。这用于在 `graph.get_state()` 中填充 `StateSnapshot`。
* `.list` - 列出与给定配置和过滤条件匹配的检查点。这用于在 `graph.get_state_history()` 中填充状态历史

如果检查点与异步图执行一起使用（即通过 `.ainvoke`、`.astream`、`.abatch` 执行图），将使用上述方法的异步版本（`.aput`、`.aput_writes`、`.aget_tuple`、`.alist`）。

<Note>
  对于异步运行您的图，您可以使用 [`InMemorySaver`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.memory.InMemorySaver)，或 Sqlite/Postgres 检查点的异步版本 -- [`AsyncSqliteSaver`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.sqlite.aio.AsyncSqliteSaver) / [`AsyncPostgresSaver`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.postgres.aio.AsyncPostgresSaver) 检查点。
</Note>

### 序列化器

当检查点保存图状态时，它们需要序列化状态中的通道值。这是使用序列化器对象完成的。

`langgraph_checkpoint` 定义了用于实现序列化器的[协议](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.serde.base.SerializerProtocol)，并提供了一个默认实现（[`JsonPlusSerializer`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.serde.jsonplus.JsonPlusSerializer)），可处理各种类型，包括 LangChain 和 LangGraph 原语、日期时间、枚举等。

#### 使用 `pickle` 进行序列化

默认序列化器 [`JsonPlusSerializer`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.serde.jsonplus.JsonPlusSerializer) 在底层使用 ormsgpack 和 JSON，这不适合所有类型的对象。

如果您想要为我们的 msgpack 编码器当前不支持的对象（如 Pandas 数据框架）回退到 pickle，
您可以使用 [`JsonPlusSerializer`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.serde.jsonplus.JsonPlusSerializer) 的 `pickle_fallback` 参数：

```python  theme={null}
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

# ... 定义图 ...
graph.compile(
    checkpointer=InMemorySaver(serde=JsonPlusSerializer(pickle_fallback=True))
)
```

#### 加密

检查点可以选择加密所有持久化的状态。要启用此功能，将 [`EncryptedSerializer`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.serde.encrypted.EncryptedSerializer) 的实例传递给任何 [`BaseCheckpointSaver`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.base.BaseCheckpointSaver) 实现的 `serde` 参数。创建加密序列化器的最简单方法是通过 [`from_pycryptodome_aes`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.serde.encrypted.EncryptedSerializer.from_pycryptodome_aes)，它从 `LANGGRAPH_AES_KEY` 环境变量读取 AES 密钥（或接受 `key` 参数）：

```python  theme={null}
import sqlite3

from langgraph.checkpoint.serde.encrypted import EncryptedSerializer
from langgraph.checkpoint.sqlite import SqliteSaver

serde = EncryptedSerializer.from_pycryptodome_aes()  # 读取 LANGGRAPH_AES_KEY
checkpointer = SqliteSaver(sqlite3.connect("checkpoint.db"), serde=serde)
```

```python  theme={null}
from langgraph.checkpoint.serde.encrypted import EncryptedSerializer
from langgraph.checkpoint.postgres import PostgresSaver

serde = EncryptedSerializer.from_pycryptodome_aes()
checkpointer = PostgresSaver.from_conn_string("postgresql://...", serde=serde)
checkpointer.setup()
```

在 LangSmith 上运行时，只要存在 `LANGGRAPH_AES_KEY`，加密会自动启用，因此您只需提供环境变量。其他加密方案可以通过实现 [`CipherProtocol`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.serde.base.CipherProtocol) 并将其提供给 [`EncryptedSerializer`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.serde.encrypted.EncryptedSerializer) 来使用。

---

## 能力

### 人工介入 (Human-in-the-loop)

首先，检查点 (Checkpoint) 便于[人工介入工作流](/oss/python/langgraph/interrupts)，使人类能够检查、中断 (Interrupt) 和批准图步骤。这些工作流需要检查点，因为人类必须能够在任何时间点查看图的状态，并且在人类对状态做出更新后图需要能够恢复执行。有关示例，请参阅[操作指南](/oss/python/langgraph/interrupts)。

### 内存

其次，检查点 (Checkpoint) 允许在交互之间建立["内存"](/oss/python/concepts/memory)。在重复的人类交互（如对话）的情况下，任何后续消息可以发送到该线程 (Thread)，该线程将保留其对先前消息的内存。有关如何使用检查点 (Checkpoint) 添加和管理对话内存的信息，请参阅[添加内存](/oss/python/langgraph/add-memory)。

### 时间旅行

第三，检查点 (Checkpoint) 允许["时间旅行"](/oss/python/langgraph/use-time-travel)，使用户能够重放先前的图执行以审查和/或调试特定的图步骤。此外，检查点 (Checkpoint) 使得可以在任意检查点处分叉图状态以探索替代轨迹。

### 容错性

最后，检查点还提供容错性和错误恢复：如果一个或多个节点 (Node) 在给定的超步骤处失败，您可以从最后一个成功步骤重新启动您的图。此外，当图节点 (Node) 在给定超步骤处的执行中途失败时，LangGraph 存储在该超步骤处成功完成的任何其他节点 (Node) 的待处理检查点写入，因此每当我们从该超步骤恢复图执行时，我们不会重新运行成功的节点 (Node)。

#### 待处理写入

此外，当图节点 (Node) 在给定超步骤处的执行中途失败时，LangGraph 存储在该超步骤处成功完成的任何其他节点 (Node) 的待处理检查点写入，因此每当我们从该超步骤恢复图执行时，我们不会重新运行成功的节点 (Node)。

***

<Callout icon="edit">
  [在 GitHub 上编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/persistence.mdx)或[提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 连接这些文档](/use-these-docs)到 Claude、VSCode 等，获得实时答案。
</Callout>