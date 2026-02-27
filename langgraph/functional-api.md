<!--
  LangGraph 官方文档 · 中文翻译版
  标题：Functional API 概览
  原文：https://docs.langchain.com/oss/python/langgraph/functional-api
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

# 函数式 API 概览

**函数式 API (Functional API)** 允许你将 LangGraph 的关键功能 — [持久化](/oss/python/langgraph/persistence)、[记忆](/oss/python/langgraph/add-memory)、[人工介入](/oss/python/langgraph/interrupts)和[流式输出](/oss/python/langgraph/streaming) — 整合到你的应用中，只需对现有代码进行最少的修改。

它的设计目的是将这些功能集成到可能使用标准语言原语来进行分支和控制流的现有代码中，例如 `if` 语句、`for` 循环和函数调用。与许多数据编排框架不同，它们需要将代码重构为显式管道或 DAG，函数式 API 允许你无需强制执行严格的执行模型就能使用这些功能。

函数式 API 使用两个关键构建块：

* **`@entrypoint`** – 将函数标记为工作流的起始点，封装逻辑并管理执行流，包括处理长期运行的任务和中断。
* **[`@task`](https://reference.langchain.com/python/langgraph/func/task)** – 表示一个离散的工作单元，例如 API 调用或数据处理步骤，可以在入口点 (entrypoint) 内异步执行。任务返回一个类似 future 的对象，可以被等待或同步解析。

这为构建具有状态管理和流式输出的工作流提供了最少的抽象。

<Tip>
  有关如何使用函数式 API 的信息，请参阅 [使用函数式 API](/oss/python/langgraph/use-functional-api)。
</Tip>

## 函数式 API vs. 图 API (Graph API)

对于偏好更具声明式方法的用户，LangGraph 的[图 API (Graph API)](/oss/python/langgraph/graph-api) 允许你使用图范式定义工作流。两个 API 共享相同的底层运行时，因此你可以在同一应用中一起使用它们。

以下是一些关键差异：

* **控制流**: 函数式 API (Functional API) 不需要考虑图的结构。你可以使用标准的 Python 构造来定义工作流。这通常会减少你需要编写的代码量。
* **短期记忆**: **图 API (Graph API)** 需要声明一个[**状态 (State)**](/oss/python/langgraph/graph-api#state)，并且可能需要定义[**归约器 (Reducer)**](/oss/python/langgraph/graph-api#reducers) 来管理对图状态的更新。`@entrypoint` 和 `@task` 不需要显式状态管理，因为它们的状态限定在函数范围内，不在函数之间共享。
* **检查点 (Checkpoint)**: 两个 API 都生成和使用检查点。在**图 API (Graph API)** 中，每个[超步骤 (superstep)](/oss/python/langgraph/graph-api) 后会生成一个新检查点。在**函数式 API (Functional API)** 中，当执行任务时，其结果将保存到与给定入口点 (entrypoint) 关联的现有检查点，而不是创建新检查点。
* **可视化**: 图 API (Graph API) 使得可视化工作流作为一个图变得容易，这对于调试、理解工作流和与他人共享非常有用。函数式 API (Functional API) 不支持可视化，因为图是在运行时动态生成的。

## 示例

下面我们演示了一个简单的应用程序，它编写一篇文章并[中断](/oss/python/langgraph/interrupts)来请求人工审查。

```python  theme={null}
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import entrypoint, task
from langgraph.types import interrupt

@task
def write_essay(topic: str) -> str:
    """Write an essay about the given topic."""
    time.sleep(1) # A placeholder for a long-running task.
    return f"An essay about topic: {topic}"

@entrypoint(checkpointer=InMemorySaver())
def workflow(topic: str) -> dict:
    """A simple workflow that writes an essay and asks for a review."""
    essay = write_essay("cat").result()
    is_approved = interrupt({
        # Any json-serializable payload provided to interrupt as argument.
        # It will be surfaced on the client side as an Interrupt when streaming data
        # from the workflow.
        "essay": essay, # The essay we want reviewed.
        # We can add any additional information that we need.
        # For example, introduce a key called "action" with some instructions.
        "action": "Please approve/reject the essay",
    })

    return {
        "essay": essay, # The essay that was generated
        "is_approved": is_approved, # Response from HIL
    }
```

<Accordion title="详细说明">
  这个工作流将编写一篇关于"猫"主题的文章，然后暂停以获取人工审查。工作流可以无限期地中断，直到提供审查。

  当工作流被恢复时，它从最开始执行，但因为 `writeEssay` 任务的结果已经被保存，任务结果将从检查点加载，而不是被重新计算。

  ```python  theme={null}
  import time
  import uuid
  from langgraph.func import entrypoint, task
  from langgraph.types import interrupt
  from langgraph.checkpoint.memory import InMemorySaver


  @task
  def write_essay(topic: str) -> str:
      """Write an essay about the given topic."""
      time.sleep(1)  # This is a placeholder for a long-running task.
      return f"An essay about topic: {topic}"

  @entrypoint(checkpointer=InMemorySaver())
  def workflow(topic: str) -> dict:
      """A simple workflow that writes an essay and asks for a review."""
      essay = write_essay("cat").result()
      is_approved = interrupt(
          {
              # Any json-serializable payload provided to interrupt as argument.
              # It will be surfaced on the client side as an Interrupt when streaming data
              # from the workflow.
              "essay": essay,  # The essay we want reviewed.
              # We can add any additional information that we need.
              # For example, introduce a key called "action" with some instructions.
              "action": "Please approve/reject the essay",
          }
      )
      return {
          "essay": essay,  # The essay that was generated
          "is_approved": is_approved,  # Response from HIL
      }


  thread_id = str(uuid.uuid4())
  config = {"configurable": {"thread_id": thread_id}}
  for item in workflow.stream("cat", config):
      print(item)
  # > {'write_essay': 'An essay about topic: cat'}
  # > {
  # >     '__interrupt__': (
  # >        Interrupt(
  # >            value={
  # >                'essay': 'An essay about topic: cat',
  # >                'action': 'Please approve/reject the essay'
  # >            },
  # >            id='b9b2b9d788f482663ced6dc755c9e981'
  # >        ),
  # >    )
  # > }
  ```

  一篇文章已被编写并准备好供审查。一旦提供了审查，我们可以恢复工作流：

  ```python  theme={null}
  from langgraph.types import Command

  # Get review from a user (e.g., via a UI)
  # In this case, we're using a bool, but this can be any json-serializable value.
  human_review = True

  for item in workflow.stream(Command(resume=human_review), config):
      print(item)
  ```

  ```pycon  theme={null}
  {'workflow': {'essay': 'An essay about topic: cat', 'is_approved': False}}
  ```

  工作流已完成，审查已添加到文章中。
</Accordion>

## 入口点 (Entrypoint)

[`@entrypoint`](https://reference.langchain.com/python/langgraph/func/entrypoint) 装饰器可用于从函数创建工作流。它封装工作流逻辑并管理执行流，包括处理*长期运行的任务*和[中断](/oss/python/langgraph/interrupts)。

### 定义

**入口点 (Entrypoint)** 通过使用 `@entrypoint` 装饰器装饰函数来定义。

该函数**必须接受单个位置参数**，该参数用作工作流输入。如果你需要传递多个数据片段，请将字典用作第一个参数的输入类型。

使用 `entrypoint` 装饰函数会产生一个 [`Pregel`](https://reference.langchain.com/python/langgraph/pregel/#langgraph.pregel.Pregel.stream) 实例，该实例有助于管理工作流的执行（例如，处理流式输出、恢复和检查点）。

通常你会想向 `@entrypoint` 装饰器传递一个**检查点 (Checkpointer)** 以启用持久化并使用**人工介入 (Human-in-the-loop)** 等功能。

<Tabs>
  <Tab title="同步">
    ```python  theme={null}
    from langgraph.func import entrypoint

    @entrypoint(checkpointer=checkpointer)
    def my_workflow(some_input: dict) -> int:
        # some logic that may involve long-running tasks like API calls,
        # and may be interrupted for human-in-the-loop.
        ...
        return result
    ```
  </Tab>

  <Tab title="异步">
    ```python  theme={null}
    from langgraph.func import entrypoint

    @entrypoint(checkpointer=checkpointer)
    async def my_workflow(some_input: dict) -> int:
        # some logic that may involve long-running tasks like API calls,
        # and may be interrupted for human-in-the-loop
        ...
        return result
    ```
  </Tab>
</Tabs>

<Warning>
  **序列化 (Serialization)**
  **入口点 (Entrypoint)** 的**输入**和**输出**必须是 JSON 可序列化的，以支持检查点。请参阅[序列化](#serialization)部分了解更多详情。
</Warning>

### 可注入参数

声明 `entrypoint` 时，你可以请求访问将在运行时自动注入的其他参数。这些参数包括：

| 参数    | 描述                                                                                                                                                                 |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **previous** | 访问与给定线程 (Thread) 的前一个`检查点 (Checkpoint)` 关联的状态。请参阅[短期记忆](#short-term-memory)。                                               |
| **store**    | 一个 \[BaseStore]\[langgraph.store.base.BaseStore] 实例。适用于[长期记忆](/oss/python/langgraph/use-functional-api#long-term-memory)。                     |
| **writer**   | 用于在使用异步 Python \< 3.11 时访问 StreamWriter。请参阅[函数式 API 的流式输出了解详情](/oss/python/langgraph/use-functional-api#streaming)。 |
| **config**   | 用于访问运行时配置。有关信息，请参阅 [RunnableConfig](https://python.langchain.com/docs/concepts/runnables/#runnableconfig)。                           |

<Warning>
  使用适当的名称和类型注解声明参数。
</Warning>

<Accordion title="请求可注入参数">
  ```python  theme={null}
  from langchain_core.runnables import RunnableConfig
  from langgraph.func import entrypoint
  from langgraph.store.base import BaseStore
  from langgraph.store.memory import InMemoryStore
  from langgraph.checkpoint.memory import InMemorySaver
  from langgraph.types import StreamWriter

  in_memory_checkpointer = InMemorySaver(...)
  in_memory_store = InMemoryStore(...)  # An instance of InMemoryStore for long-term memory

  @entrypoint(
      checkpointer=in_memory_checkpointer,  # Specify the checkpointer
      store=in_memory_store  # Specify the store
  )
  def my_workflow(
      some_input: dict,  # The input (e.g., passed via `invoke`)
      *,
      previous: Any = None, # For short-term memory
      store: BaseStore,  # For long-term memory
      writer: StreamWriter,  # For streaming custom data
      config: RunnableConfig  # For accessing the configuration passed to the entrypoint
  ) -> ...:
  ```
</Accordion>

### 执行

使用 [`@entrypoint`](#entrypoint) 会产生一个 [`Pregel`](https://reference.langchain.com/python/langgraph/pregel/#langgraph.pregel.Pregel.stream) 对象，可以使用 `invoke`、`ainvoke`、`stream` 和 `astream` 方法执行。

<Tabs>
  <Tab title="Invoke">
    ```python  theme={null}
    config = {
        "configurable": {
            "thread_id": "some_thread_id"
        }
    }
    my_workflow.invoke(some_input, config)  # Wait for the result synchronously
    ```
  </Tab>

  <Tab title="异步 Invoke">
    ```python  theme={null}
    config = {
        "configurable": {
            "thread_id": "some_thread_id"
        }
    }
    await my_workflow.ainvoke(some_input, config)  # Await result asynchronously
    ```
  </Tab>

  <Tab title="Stream">
    ```python  theme={null}
    config = {
        "configurable": {
            "thread_id": "some_thread_id"
        }
    }

    for chunk in my_workflow.stream(some_input, config):
        print(chunk)
    ```
  </Tab>

  <Tab title="异步 Stream">
    ```python  theme={null}
    config = {
        "configurable": {
            "thread_id": "some_thread_id"
        }
    }

    async for chunk in my_workflow.astream(some_input, config):
        print(chunk)
    ```
  </Tab>
</Tabs>

### 恢复

在[中断](/oss/python/langgraph/types/interrupt)后恢复执行可以通过将**恢复**值传递给[`Command`](https://reference.langchain.com/python/langgraph/types/Command) 原语来完成。

<Tabs>
  <Tab title="Invoke">
    ```python  theme={null}
    from langgraph.types import Command

    config = {
        "configurable": {
            "thread_id": "some_thread_id"
        }
    }

    my_workflow.invoke(Command(resume=some_resume_value), config)
    ```
  </Tab>

  <Tab title="异步 Invoke">
    ```python  theme={null}
    from langgraph.types import Command

    config = {
        "configurable": {
            "thread_id": "some_thread_id"
        }
    }

    await my_workflow.ainvoke(Command(resume=some_resume_value), config)
    ```
  </Tab>

  <Tab title="Stream">
    ```python  theme={null}
    from langgraph.types import Command

    config = {
        "configurable": {
            "thread_id": "some_thread_id"
        }
    }

    for chunk in my_workflow.stream(Command(resume=some_resume_value), config):
        print(chunk)
    ```
  </Tab>

  <Tab title="异步 Stream">
    ```python  theme={null}
    from langgraph.types import Command

    config = {
        "configurable": {
            "thread_id": "some_thread_id"
        }
    }

    async for chunk in my_workflow.astream(Command(resume=some_resume_value), config):
        print(chunk)
    ```
  </Tab>
</Tabs>

**在错误后恢复**

要在错误后恢复，请使用 `None` 和相同的**线程 ID (Thread ID)**（配置）运行 `entrypoint`。

这假设基础**错误**已被解决，执行可以顺利进行。

<Tabs>
  <Tab title="Invoke">
    ```python  theme={null}

    config = {
        "configurable": {
            "thread_id": "some_thread_id"
        }
    }

    my_workflow.invoke(None, config)
    ```
  </Tab>

  <Tab title="异步 Invoke">
    ```python  theme={null}

    config = {
        "configurable": {
            "thread_id": "some_thread_id"
        }
    }

    await my_workflow.ainvoke(None, config)
    ```
  </Tab>

  <Tab title="Stream">
    ```python  theme={null}

    config = {
        "configurable": {
            "thread_id": "some_thread_id"
        }
    }

    for chunk in my_workflow.stream(None, config):
        print(chunk)
    ```
  </Tab>

  <Tab title="异步 Stream">
    ```python  theme={null}

    config = {
        "configurable": {
            "thread_id": "some_thread_id"
        }
    }

    async for chunk in my_workflow.astream(None, config):
        print(chunk)
    ```
  </Tab>
</Tabs>

### 短期记忆

当使用 `checkpointer` 定义 `entrypoint` 时，它在[检查点](/oss/python/langgraph/persistence#checkpoints)中存储有关相同**线程 ID (Thread ID)** 上连续调用之间的信息。

这允许使用 `previous` 参数访问前一次调用的状态。

默认情况下，`previous` 参数是前一次调用的返回值。

```python  theme={null}
@entrypoint(checkpointer=checkpointer)
def my_workflow(number: int, *, previous: Any = None) -> int:
    previous = previous or 0
    return number + previous

config = {
    "configurable": {
        "thread_id": "some_thread_id"
    }
}

my_workflow.invoke(1, config)  # 1 (previous was None)
my_workflow.invoke(2, config)  # 3 (previous was 1 from the previous invocation)
```

#### `entrypoint.final`

[`entrypoint.final`](https://reference.langchain.com/python/langgraph/func/entrypoint/final) 是一个特殊原语，可以从入口点返回，允许**解耦**在检查点中**保存的值**与**入口点的返回值**。

第一个值是入口点的返回值，第二个值是将保存在检查点中的值。类型注解是 `entrypoint.final[return_type, save_type]`。

```python  theme={null}
@entrypoint(checkpointer=checkpointer)
def my_workflow(number: int, *, previous: Any = None) -> entrypoint.final[int, int]:
    previous = previous or 0
    # This will return the previous value to the caller, saving
    # 2 * number to the checkpoint, which will be used in the next invocation
    # for the `previous` parameter.
    return entrypoint.final(value=previous, save=2 * number)

config = {
    "configurable": {
        "thread_id": "1"
    }
}

my_workflow.invoke(3, config)  # 0 (previous was None)
my_workflow.invoke(1, config)  # 6 (previous was 3 * 2 from the previous invocation)
```

## 任务 (Task)

**任务 (Task)** 表示一个离散的工作单元，例如 API 调用或数据处理步骤。它有两个关键特性：

* **异步执行 (Asynchronous Execution)**: 任务被设计为异步执行，允许多个操作并发运行而不会被阻止。
* **检查点 (Checkpointing)**: 任务结果保存到检查点，启用从最后保存状态恢复工作流。（有关详细信息，请参阅[持久化](/oss/python/langgraph/persistence)）。

### 定义

任务使用 `@task` 装饰器定义，该装饰器包装一个常规 Python 函数。

```python  theme={null}
from langgraph.func import task

@task()
def slow_computation(input_value):
    # Simulate a long-running operation
    ...
    return result
```

<Warning>
  **序列化 (Serialization)**
  **任务**的**输出**必须是 JSON 可序列化的，以支持检查点。
</Warning>

### 执行

**任务 (Task)** 只能从**入口点 (Entrypoint)** 内、另一个**任务 (Task)** 或一个[状态图 (State Graph) 节点](/oss/python/langgraph/graph-api#nodes)中调用。

**任务 (Task)** *不能*从主应用代码直接调用。

当你调用一个**任务 (Task)** 时，它立即返回一个 future 对象。Future 是一个占位符，表示稍后将可用的结果。

要获取**任务 (Task)** 的结果，你可以同步等待它（使用 `result()`）或异步等待它（使用 `await`）。

<Tabs>
  <Tab title="同步调用">
    ```python  theme={null}
    @entrypoint(checkpointer=checkpointer)
    def my_workflow(some_input: int) -> int:
        future = slow_computation(some_input)
        return future.result()  # Wait for the result synchronously
    ```
  </Tab>

  <Tab title="异步调用">
    ```python  theme={null}
    @entrypoint(checkpointer=checkpointer)
    async def my_workflow(some_input: int) -> int:
        return await slow_computation(some_input)  # Await result asynchronously
    ```
  </Tab>
</Tabs>

---

## 何时使用任务

**任务（Tasks）** 在以下场景中很有用：

* **检查点（Checkpointing）**：当你需要将长时间运行的操作的结果保存到检查点 (Checkpoint)，以便在恢复工作流时不需要重新计算它。
* **人工介入（Human-in-the-loop）**：如果你正在构建需要人工干预的工作流，必须使用 **任务（Tasks）** 来封装任何随机性（例如，API 调用），以确保工作流能够正确恢复。更多详细信息请参阅 [确定性](#确定性) 部分。
* **并行执行（Parallel Execution）**：对于 I/O 密集型任务，**任务（Tasks）** 支持并行执行，允许多个操作并发运行而不会相互阻塞（例如，调用多个 API）。
* **可观测性（Observability）**：将操作包装在 **任务（Tasks）** 中提供了一种方式来追踪工作流的进度，并使用 [LangSmith](/langsmith/home) 监控各个操作的执行。
* **可重试工作（Retryable Work）**：当需要重试工作以处理故障或不一致时，**任务（Tasks）** 提供了一种方式来封装和管理重试逻辑。

## 序列化

LangGraph 中序列化有两个关键方面：

1. `entrypoint` 的输入和输出必须是 JSON 可序列化的。
2. `task` 的输出必须是 JSON 可序列化的。

这些要求对于启用检查点 (Checkpoint) 和工作流恢复是必要的。使用 Python 原始类型，如字典、列表、字符串、数字和布尔值，以确保你的输入和输出是可序列化的。

序列化确保工作流状态（如任务结果和中间值）可以可靠地保存和恢复。这对于启用人工介入 (Human-in-the-loop) 交互、容错能力和并行执行至关重要。

提供不可序列化的输入或输出将在工作流配置了检查点 (Checkpoint) 时导致运行时错误。

## 确定性

为了使用 **人工介入（Human-in-the-loop）** 等功能，任何随机性应该被封装在 **任务（Tasks）** 内。这保证了当执行被暂停（例如，用于人工介入）然后恢复时，它将遵循相同的 *执行步骤序列*，即使 **任务（Tasks）** 的结果是非确定性的。

LangGraph 通过在执行时持久化 **任务（Tasks）** 和 [**子图（Subgraph）**](/oss/python/langgraph/use-subgraphs) 的结果来实现这种行为。设计良好的工作流确保恢复执行遵循 *相同的步骤序列*，允许正确检索先前计算的结果而不必重新执行它们。这对于长时间运行的 **任务（Tasks）** 或具有非确定性结果的 **任务（Tasks）** 特别有用，因为它避免了重复之前的工作，并允许从本质上相同的位置恢复。

虽然工作流的不同运行可能产生不同的结果，但恢复一个 **特定的** 运行应该始终遵循相同的记录步骤序列。这允许 LangGraph 有效地查找在图被中断 (Interrupt) 之前执行的 **任务（Tasks）** 和 **子图（Subgraph）** 结果，并避免重新计算它们。

## 幂等性

幂等性确保多次运行相同的操作会产生相同的结果。这有助于防止重复的 API 调用和冗余处理，如果由于失败而重新运行一个步骤。始终将 API 调用放在 **任务（Tasks）** 函数内用于检查点 (Checkpoint)，并设计它们在重新执行时具有幂等性。如果 **任务（Tasks）** 启动但未成功完成，可能会重新执行。然后，如果工作流被恢复，**任务（Tasks）** 将再次运行。使用幂等性密钥或验证现有结果以避免重复。

## 常见陷阱

### 处理副作用

将副作用（例如，写入文件、发送电子邮件）封装在任务中，以确保在恢复工作流时它们不会被多次执行。

<Tabs>
  <Tab title="不正确">
    在此示例中，副作用（写入文件）直接包含在工作流中，因此在恢复工作流时它将被执行第二次。

    ```python  theme={null}
    @entrypoint(checkpointer=checkpointer)
    def my_workflow(inputs: dict) -> int:
        # This code will be executed a second time when resuming the workflow.
        # Which is likely not what you want.
        with open("output.txt", "w") as f:  # [!code highlight]
            f.write("Side effect executed")  # [!code highlight]
        value = interrupt("question")
        return value
    ```
  </Tab>

  <Tab title="正确">
    在此示例中，副作用被封装在任务中，确保在恢复时的一致执行。

    ```python  theme={null}
    from langgraph.func import task

    @task  # [!code highlight]
    def write_to_file():  # [!code highlight]
        with open("output.txt", "w") as f:
            f.write("Side effect executed")

    @entrypoint(checkpointer=checkpointer)
    def my_workflow(inputs: dict) -> int:
        # The side effect is now encapsulated in a task.
        write_to_file().result()
        value = interrupt("question")
        return value
    ```
  </Tab>
</Tabs>

### 非确定性控制流

可能每次给出不同结果的操作（如获取当前时间或随机数）应该被封装在任务中，以确保在恢复时返回相同的结果。

* 在任务中：获取随机数 (5) → 中断 (Interrupt) → 恢复 → （再次返回 5）→ ...
* 不在任务中：获取随机数 (5) → 中断 (Interrupt) → 恢复 → 获取新的随机数 (7) → ...

这在使用具有多个中断 (Interrupt) 调用的 **人工介入（Human-in-the-loop）** 工作流时特别重要。LangGraph 为每个任务/入口点维护一个恢复值列表。当遇到中断 (Interrupt) 时，它与相应的恢复值匹配。此匹配严格基于 **索引**，因此恢复值的顺序应与中断的顺序匹配。

如果恢复时执行顺序没有保持，一个 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 调用可能会与错误的 `resume` 值匹配，导致不正确的结果。

更多详细信息请阅读 [确定性](#确定性) 部分。

<Tabs>
  <Tab title="不正确">
    在此示例中，工作流使用当前时间来确定执行哪个任务。这是非确定性的，因为工作流的结果取决于执行时的时间。

    ```python  theme={null}
    from langgraph.func import entrypoint

    @entrypoint(checkpointer=checkpointer)
    def my_workflow(inputs: dict) -> int:
        t0 = inputs["t0"]
        t1 = time.time()  # [!code highlight]

        delta_t = t1 - t0

        if delta_t > 1:
            result = slow_task(1).result()
            value = interrupt("question")
        else:
            result = slow_task(2).result()
            value = interrupt("question")

        return {
            "result": result,
            "value": value
        }
    ```
  </Tab>

  <Tab title="正确">
    在此示例中，工作流使用输入 `t0` 来确定执行哪个任务。这是确定性的，因为工作流的结果仅取决于输入。

    ```python  theme={null}
    import time

    from langgraph.func import task

    @task  # [!code highlight]
    def get_time() -> float:  # [!code highlight]
        return time.time()

    @entrypoint(checkpointer=checkpointer)
    def my_workflow(inputs: dict) -> int:
        t0 = inputs["t0"]
        t1 = get_time().result()  # [!code highlight]

        delta_t = t1 - t0

        if delta_t > 1:
            result = slow_task(1).result()
            value = interrupt("question")
        else:
            result = slow_task(2).result()
            value = interrupt("question")

        return {
            "result": result,
            "value": value
        }
    ```
  </Tab>
</Tabs>

## 了解更多

* [如何使用函数式 API (Functional API)](/oss/python/langgraph/use-functional-api)
* [图 API (Graph API) 概念概述](/oss/python/langgraph/graph-api)
* [在图 API (Graph API) 和函数式 API (Functional API) 之间进行选择](/oss/python/langgraph/choosing-apis)

***

<Callout icon="edit">
  [在 GitHub 上编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/functional-api.mdx) 或 [提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 将这些文档连接](/use-these-docs) 到 Claude、VSCode 等，以获得实时答案。
</Callout>