<!--
  LangGraph 官方文档 · 中文翻译版
  标题：测试 (Test)
  原文：https://docs.langchain.com/oss/python/langgraph/test
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

## 文档索引
在以下网址获取完整的文档索引：https://docs.langchain.com/llms.txt
使用此文件在进一步探索之前发现所有可用页面。

# 测试 (Test)

在您完成了 LangGraph 智能体 (Agent) 的原型设计后，下一个自然的步骤是添加测试。本指南涵盖了一些在编写单元测试时可以使用的有用模式。

请注意，本指南特定于 LangGraph，涵盖了具有自定义结构的图 (Graph) 的场景 - 如果您刚开始使用，请查看[此部分](/oss/python/langchain/test/)，该部分使用 LangChain 的内置 [`create_agent`](https://reference.langchain.com/python/langchain/agents/factory/create_agent)。

## 前提条件

首先，确保您已安装 [`pytest`](https://docs.pytest.org/)：

```bash
$ pip install -U pytest
```

## 入门

由于许多 LangGraph 智能体 (Agent) 依赖于状态 (State)，一个有用的模式是在每个使用它的测试之前创建您的图 (Graph)，然后在测试中使用新的检查点 (Checkpoint) 实例进行编译。

下面的示例展示了这如何与一个简单的线性图 (StateGraph) 一起工作，该图通过 `node1` 和 `node2` 进行。每个节点 (Node) 都更新单个状态 (State) 键 `my_key`：

```python
import pytest

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

def create_graph() -> StateGraph:
    class MyState(TypedDict):
        my_key: str

    graph = StateGraph(MyState)
    graph.add_node("node1", lambda state: {"my_key": "hello from node1"})
    graph.add_node("node2", lambda state: {"my_key": "hello from node2"})
    graph.add_edge(START, "node1")
    graph.add_edge("node1", "node2")
    graph.add_edge("node2", END)
    return graph

def test_basic_agent_execution() -> None:
    checkpointer = MemorySaver()
    graph = create_graph()
    compiled_graph = graph.compile(checkpointer=checkpointer)
    result = compiled_graph.invoke(
        {"my_key": "initial_value"},
        config={"configurable": {"thread_id": "1"}}
    )
    assert result["my_key"] == "hello from node2"
```

## 测试单个节点和边

编译的 LangGraph 智能体 (Agent) 将每个单独的节点 (Node) 的引用暴露为 `graph.nodes`。您可以利用这一点来测试智能体 (Agent) 中的单个节点 (Node)。请注意，这将绕过编译图 (Graph) 时传递的任何检查点 (Checkpoint)：

```python
import pytest

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

def create_graph() -> StateGraph:
    class MyState(TypedDict):
        my_key: str

    graph = StateGraph(MyState)
    graph.add_node("node1", lambda state: {"my_key": "hello from node1"})
    graph.add_node("node2", lambda state: {"my_key": "hello from node2"})
    graph.add_edge(START, "node1")
    graph.add_edge("node1", "node2")
    graph.add_edge("node2", END)
    return graph

def test_individual_node_execution() -> None:
    # Will be ignored in this example
    checkpointer = MemorySaver()
    graph = create_graph()
    compiled_graph = graph.compile(checkpointer=checkpointer)
    # Only invoke node 1
    result = compiled_graph.nodes["node1"].invoke(
        {"my_key": "initial_value"},
    )
    assert result["my_key"] == "hello from node1"
```

## 部分执行

对于由较大图 (Graph) 组成的智能体 (Agent)，您可能希望测试智能体 (Agent) 中的部分执行路径，而不是端到端的整个流程。在某些情况下，[将这些部分重新构造为子图 (Subgraph)](/oss/python/langgraph/use-subgraphs) 在语义上可能更有意义，您可以像往常一样在隔离中调用这些子图。

但是，如果您不希望对智能体 (Agent) 图 (Graph) 的整体结构进行更改，您可以使用 LangGraph 的持久化 (Persistence) 机制来模拟智能体 (Agent) 在所需部分之前暂停的状态 (State)，并将在所需部分结束时再次暂停。步骤如下：

1. 使用检查点 (Checkpoint) 编译您的智能体 (Agent)（内存中的检查点 [`InMemorySaver`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.memory.InMemorySaver) 对测试来说就足够了）。
2. 使用 [`as_node`](/oss/python/langgraph/persistence#as-node) 参数调用您的智能体 (Agent) 的 [`update_state`](/oss/python/langgraph/use-time-travel) 方法，该参数设置为您想要开始测试的节点 (Node) *之前*的节点 (Node) 的名称。
3. 使用与更新状态 (State) 时使用的相同 `thread_id` 和设置为您想要停止的节点 (Node) 名称的 `interrupt_after` 参数调用您的智能体 (Agent)。

以下是一个仅执行线性图 (StateGraph) 中第二个和第三个节点 (Node) 的示例：

```python
import pytest

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

def create_graph() -> StateGraph:
    class MyState(TypedDict):
        my_key: str

    graph = StateGraph(MyState)
    graph.add_node("node1", lambda state: {"my_key": "hello from node1"})
    graph.add_node("node2", lambda state: {"my_key": "hello from node2"})
    graph.add_node("node3", lambda state: {"my_key": "hello from node3"})
    graph.add_node("node4", lambda state: {"my_key": "hello from node4"})
    graph.add_edge(START, "node1")
    graph.add_edge("node1", "node2")
    graph.add_edge("node2", "node3")
    graph.add_edge("node3", "node4")
    graph.add_edge("node4", END)
    return graph

def test_partial_execution_from_node2_to_node3() -> None:
    checkpointer = MemorySaver()
    graph = create_graph()
    compiled_graph = graph.compile(checkpointer=checkpointer)
    compiled_graph.update_state(
        config={
          "configurable": {
            "thread_id": "1"
          }
        },
        # The state passed into node 2 - simulating the state at
        # the end of node 1
        values={"my_key": "initial_value"},
        # Update saved state as if it came from node 1
        # Execution will resume at node 2
        as_node="node1",
    )
    result = compiled_graph.invoke(
        # Resume execution by passing None
        None,
        config={"configurable": {"thread_id": "1"}},
        # Stop after node 3 so that node 4 doesn't run
        interrupt_after="node3",
    )
    assert result["my_key"] == "hello from node3"
```

---

<Callout icon="edit">
  [在 GitHub 上编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/test.mdx)或[提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 将这些文档连接到 Claude、VSCode 等以获得实时答案](/use-these-docs)。
</Callout>