<!--
  LangGraph 官方文档 · 中文翻译版
  标题：持久执行 (Durable Execution)
  原文：https://docs.langchain.com/oss/python/langgraph/durable-execution
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

# 持久执行

**持久执行** (Durable Execution) 是一种技术，通过在关键点保存过程或工作流的进度，允许其暂停并在之后从中断处恢复。这在需要 [人工介入](/oss/python/langgraph/interrupts) 的场景中特别有用，用户可以在继续之前检查、验证或修改该过程，以及在可能遇到中断或错误的长时间运行任务中很有用（例如，对 LLM 的调用超时）。通过保存已完成的工作，持久执行使过程能够恢复而无需重新处理之前的步骤 -- 即使在显著延迟后（例如，一周后）。

LangGraph 的内置 [持久化](/oss/python/langgraph/persistence) 层为工作流提供持久执行，确保每个执行步骤的状态都保存到持久存储中。此功能保证，如果工作流被中断 -- 无论是由于系统故障还是 [人工介入](/oss/python/langgraph/interrupts) 交互 -- 都可以从最后记录的状态恢复。

<Tip>
  如果您在使用 LangGraph 时带有检查点器，您已经启用了持久执行。您可以在任何时刻暂停和恢复工作流，即使在中断或故障后。
  为了最大程度地利用持久执行，请确保您的工作流设计为 [确定性](#确定性和一致重放) 和 [幂等性](#确定性和一致重放)，并将任何副作用或非确定性操作包装在 [任务](/oss/python/langgraph/functional-api#task) 中。您可以在 [StateGraph (图 API)](/oss/python/langgraph/graph-api) 和 [函数式 API](/oss/python/langgraph/functional-api) 中使用 [任务](/oss/python/langgraph/functional-api#task)。
</Tip>

## 要求

要在 LangGraph 中利用持久执行，您需要：

1. 通过指定一个将保存工作流进度的 [检查点器](/oss/python/langgraph/persistence#checkpointer-libraries)，在您的工作流中启用 [持久化](/oss/python/langgraph/persistence)。

2. 在执行工作流时指定一个 [线程标识符](/oss/python/langgraph/persistence#threads)。这将跟踪工作流特定实例的执行历史。

3. 将任何非确定性操作（例如，随机数生成）或具有副作用的操作（例如，文件写入、API 调用）包装在 [任务](https://reference.langchain.com/python/langgraph/func/task) 中，以确保当工作流恢复时，这些操作不会对特定运行重复，而是从持久化层检索其结果。有关更多信息，请参阅 [确定性和一致重放](#确定性和一致重放)。

## 确定性和一致重放

当您恢复工作流运行时，代码 **不会** 从 **同一代码行** 恢复执行；相反，它将识别一个合适的 [起点](#恢复工作流的起点)，从该起点继续工作。这意味着工作流将从 [起点](#恢复工作流的起点) 重新播放所有步骤，直到达到停止的点。

因此，当您为持久执行编写工作流时，您必须将任何非确定性操作（例如，随机数生成）和任何具有副作用的操作（例如，文件写入、API 调用）包装在 [任务](/oss/python/langgraph/functional-api#task) 或 [节点](/oss/python/langgraph/graph-api#nodes) 中。

为了确保您的工作流是确定性的并且可以一致地重放，请遵循以下指南：

* **避免重复工作**：如果一个 [节点](/oss/python/langgraph/graph-api#nodes) 包含多个具有副作用的操作（例如，日志记录、文件写入或网络调用），请将每个操作包装在一个单独的 **任务** 中。这确保当工作流恢复时，操作不会重复，其结果从持久化层检索。
* **封装非确定性操作**：将任何可能产生非确定性结果的代码（例如，随机数生成）包装在 **任务** 或 **节点** 中。这确保在恢复时，工作流遵循完全记录的步骤序列，具有相同的结果。
* **使用幂等操作**：在可能的情况下，确保副作用（例如，API 调用、文件写入）是幂等的。这意味着如果在工作流中故障后重试操作，它将产生与第一次执行相同的效果。这对于导致数据写入的操作特别重要。在 **任务** 开始但未成功完成的情况下，工作流的恢复将重新运行 **任务**，依靠记录的结果来维持一致性。使用幂等性密钥或验证现有结果以避免意外重复，确保平稳且可预测的工作流执行。

有关要避免的陷阱的一些示例，请参阅函数式 API 中的 [常见陷阱](/oss/python/langgraph/functional-api#common-pitfalls) 部分，该部分展示了如何使用 **任务** 结构化您的代码以避免这些问题。相同的原则适用于 [StateGraph (图 API)](https://reference.langchain.com/python/langgraph/graph/state/StateGraph)。

## 持久性模式

LangGraph 支持三种持久性模式，允许您根据应用程序的要求在性能和数据一致性之间取得平衡。更高的持久性模式会为工作流执行增加更多开销。您可以在调用任何图执行方法时指定持久性模式：

```python  theme={null}
graph.stream(
    {"input": "test"},
    durability="sync"
)
```

从最不持久到最持久，持久性模式如下：

* `"exit"`：LangGraph 仅在图执行成功退出、出错或由于人工介入中断时保存更改。这为长时间运行的图提供了最佳性能，但意味着中间状态不会被保存，因此您无法从执行中期发生的系统故障（如进程崩溃）中恢复。
* `"async"`：LangGraph 在下一步执行时异步保存更改。这提供了良好的性能和持久性，但有一个小风险，即如果进程在执行期间崩溃，LangGraph 不会写入检查点。
* `"sync"`：LangGraph 在下一步开始前同步保存更改。这确保 LangGraph 在继续执行前写入每个检查点，提供高持久性但会带来一些性能开销。

## 在节点中使用任务

如果一个 [节点](/oss/python/langgraph/graph-api#nodes) 包含多个操作，您可能会发现将每个操作转换为一个 **任务** 比将操作重构为单独的节点更容易。

<Tabs>
  <Tab title="原始版本">
    ```python  theme={null}
    from typing import NotRequired
    from typing_extensions import TypedDict
    import uuid

    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.graph import StateGraph, START, END
    import requests

    # 定义 TypedDict 来表示状态
    class State(TypedDict):
        url: str
        result: NotRequired[str]

    def call_api(state: State):
        """示例节点，发起 API 请求。"""
        result = requests.get(state['url']).text[:100]  # 副作用  # [!code highlight]
        return {
            "result": result
        }

    # 创建 StateGraph 构建器并为 call_api 函数添加节点
    builder = StateGraph(State)
    builder.add_node("call_api", call_api)

    # 将起始和结束节点连接到 call_api 节点
    builder.add_edge(START, "call_api")
    builder.add_edge("call_api", END)

    # 指定检查点器
    checkpointer = InMemorySaver()

    # 使用检查点器编译图
    graph = builder.compile(checkpointer=checkpointer)

    # 定义一个包含线程 ID 的配置。
    thread_id = uuid.uuid4()
    config = {"configurable": {"thread_id": thread_id}}

    # 调用图
    graph.invoke({"url": "https://www.example.com"}, config)
    ```
  </Tab>

  <Tab title="带任务">
    ```python  theme={null}
    from typing import NotRequired
    from typing_extensions import TypedDict
    import uuid

    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.func import task
    from langgraph.graph import StateGraph, START, END
    import requests

    # 定义 TypedDict 来表示状态
    class State(TypedDict):
        urls: list[str]
        result: NotRequired[list[str]]


    @task
    def _make_request(url: str):
        """发起请求。"""
        return requests.get(url).text[:100]  # [!code highlight]

    def call_api(state: State):
        """示例节点，发起 API 请求。"""
        requests = [_make_request(url) for url in state['urls']]  # [!code highlight]
        results = [request.result() for request in requests]
        return {
            "results": results
        }

    # 创建 StateGraph 构建器并为 call_api 函数添加节点
    builder = StateGraph(State)
    builder.add_node("call_api", call_api)

    # 将起始和结束节点连接到 call_api 节点
    builder.add_edge(START, "call_api")
    builder.add_edge("call_api", END)

    # 指定检查点器
    checkpointer = InMemorySaver()

    # 使用检查点器编译图
    graph = builder.compile(checkpointer=checkpointer)

    # 定义一个包含线程 ID 的配置。
    thread_id = uuid.uuid4()
    config = {"configurable": {"thread_id": thread_id}}

    # 调用图
    graph.invoke({"urls": ["https://www.example.com"]}, config)
    ```
  </Tab>
</Tabs>

## 恢复工作流

启用工作流的持久执行后，您可以在以下场景恢复执行：

* **暂停和恢复工作流**：使用 [interrupt](https://reference.langchain.com/python/langgraph/types/interrupt) 函数在特定点暂停工作流，并使用 [`Command`](https://reference.langchain.com/python/langgraph/types/Command) 原语使用更新的状态恢复它。有关更多详情，请参阅 [**中断**](/oss/python/langgraph/interrupts)。
* **从故障中恢复**：在异常后从最后成功的检查点自动恢复工作流（例如，LLM 提供商中断）。这涉及通过提供 `None` 作为输入值来使用相同的线程标识符执行工作流（请参阅函数式 API 的 [示例](/oss/python/langgraph/use-functional-api#resuming-after-an-error)）。

## 恢复工作流的起点

* 如果您正在使用 [StateGraph (图 API)](/oss/python/langgraph/graph-api)，起点是执行停止的 [**节点**](/oss/python/langgraph/graph-api#nodes) 的开始。
* 如果您在节点内进行子图 (Subgraph) 调用，起点将是调用被中止的子图的 **父** 节点。
  在子图内，起点将是执行停止的特定 [**节点**](/oss/python/langgraph/graph-api#nodes)。
* 如果您正在使用函数式 API，起点是执行停止的 [**入口点**](/oss/python/langgraph/functional-api#entrypoint) 的开始。

***

<Callout icon="edit">
  在 GitHub 上 [编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/durable-execution.mdx) 或 [报告问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  通过 MCP [连接这些文档](/use-these-docs) 到 Claude、VSCode 等，获得实时答案。
</Callout>