<!--
  LangGraph 官方文档 · 中文翻译版
  标题：使用 Functional API
  原文：https://docs.langchain.com/oss/python/langgraph/use-functional-api
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

## 文档索引
在以下网址获取完整文档索引：https://docs.langchain.com/llms.txt
使用此文件在进一步探索之前发现所有可用页面。

# 使用函数式 API (Functional API)

**函数式 API (Functional API)** 允许你将 LangGraph 的关键功能——[持久化 (Persistence)](/oss/python/langgraph/persistence)、[内存 (Memory)](/oss/python/langgraph/add-memory)、[人工介入 (Human-in-the-loop)](/oss/python/langgraph/interrupts) 和[流式输出 (Streaming)](/oss/python/langgraph/streaming)——添加到你的应用程序，只需对现有代码进行最小化更改。

<Tip>
  关于函数式 API (Functional API) 的概念信息，见 [函数式 API (Functional API)](/oss/python/langgraph/functional-api)。
</Tip>

## 创建简单工作流

定义 `entrypoint` 时，输入限制为函数的第一个参数。要传递多个输入，你可以使用字典。

```python  theme={null}
@entrypoint(checkpointer=checkpointer)
def my_workflow(inputs: dict) -> int:
    value = inputs["value"]
    another_value = inputs["another_value"]
    ...

my_workflow.invoke({"value": 1, "another_value": 2})
```

<Accordion title="扩展示例：简单工作流">
  ```python  theme={null}
  import uuid
  from langgraph.func import entrypoint, task
  from langgraph.checkpoint.memory import InMemorySaver

  # 检查数字是否为偶数的任务 (Task)
  @task
  def is_even(number: int) -> bool:
      return number % 2 == 0

  # 格式化消息的任务 (Task)
  @task
  def format_message(is_even: bool) -> str:
      return "The number is even." if is_even else "The number is odd."

  # 创建检查点 (Checkpoint) 以实现持久化 (Persistence)
  checkpointer = InMemorySaver()

  @entrypoint(checkpointer=checkpointer)
  def workflow(inputs: dict) -> str:
      """简单工作流来分类数字。"""
      even = is_even(inputs["number"]).result()
      return format_message(even).result()

  # 使用唯一的线程 (Thread) ID 运行工作流
  config = {"configurable": {"thread_id": str(uuid.uuid4())}}
  result = workflow.invoke({"number": 7}, config=config)
  print(result)
  ```
</Accordion>

<Accordion title="扩展示例：使用 LLM 撰写论文">
  此示例演示如何在语法上使用 `@task` 和 `@entrypoint` 装饰器。
  由于提供了检查点 (Checkpoint)，工作流结果将被持久化 (Persistence) 到检查点中。

  ```python  theme={null}
  import uuid
  from langchain.chat_models import init_chat_model
  from langgraph.func import entrypoint, task
  from langgraph.checkpoint.memory import InMemorySaver

  model = init_chat_model('gpt-3.5-turbo')

  # 任务 (Task)：使用 LLM 生成论文
  @task
  def compose_essay(topic: str) -> str:
      """生成关于给定主题的论文。"""
      return model.invoke([
          {"role": "system", "content": "You are a helpful assistant that writes essays."},
          {"role": "user", "content": f"Write an essay about {topic}."}
      ]).content

  # 创建检查点 (Checkpoint) 以实现持久化 (Persistence)
  checkpointer = InMemorySaver()

  @entrypoint(checkpointer=checkpointer)
  def workflow(topic: str) -> str:
      """使用 LLM 生成论文的简单工作流。"""
      return compose_essay(topic).result()

  # 执行工作流
  config = {"configurable": {"thread_id": str(uuid.uuid4())}}
  result = workflow.invoke("the history of flight", config=config)
  print(result)
  ```
</Accordion>

## 并行执行

通过并发调用任务 (Task) 并等待结果，可以并行执行任务。这对于改进 IO 密集型任务（例如，调用 LLM API）的性能很有用。

```python  theme={null}
@task
def add_one(number: int) -> int:
    return number + 1

@entrypoint(checkpointer=checkpointer)
def graph(numbers: list[int]) -> list[str]:
    futures = [add_one(i) for i in numbers]
    return [f.result() for f in futures]
```

<Accordion title="扩展示例：并行 LLM 调用">
  此示例演示如何使用 `@task` 运行多个 LLM 调用。每个调用生成关于不同主题的段落，并将结果合并为单个文本输出。

  ```python  theme={null}
  import uuid
  from langchain.chat_models import init_chat_model
  from langgraph.func import entrypoint, task
  from langgraph.checkpoint.memory import InMemorySaver

  # 初始化 LLM 模型
  model = init_chat_model("gpt-3.5-turbo")

  # 生成关于给定主题的段落的任务 (Task)
  @task
  def generate_paragraph(topic: str) -> str:
      response = model.invoke([
          {"role": "system", "content": "You are a helpful assistant that writes educational paragraphs."},
          {"role": "user", "content": f"Write a paragraph about {topic}."}
      ])
      return response.content

  # 创建检查点 (Checkpoint) 以实现持久化 (Persistence)
  checkpointer = InMemorySaver()

  @entrypoint(checkpointer=checkpointer)
  def workflow(topics: list[str]) -> str:
      """并行生成多个段落并将其合并。"""
      futures = [generate_paragraph(topic) for topic in topics]
      paragraphs = [f.result() for f in futures]
      return "\n\n".join(paragraphs)

  # 运行工作流
  config = {"configurable": {"thread_id": str(uuid.uuid4())}}
  result = workflow.invoke(["quantum computing", "climate change", "history of aviation"], config=config)
  print(result)
  ```

  此示例使用 LangGraph 的并发模型来改进执行时间，特别是当任务涉及 I/O（如 LLM 完成）时。
</Accordion>

## 调用图 (Graph)

**函数式 API (Functional API)** 和[**图 API (Graph API)**](/oss/python/langgraph/graph-api) 可以在同一应用程序中一起使用，因为它们共享相同的基础运行时。

```python  theme={null}
from langgraph.func import entrypoint
from langgraph.graph import StateGraph

builder = StateGraph()
...
some_graph = builder.compile()

@entrypoint()
def some_workflow(some_input: dict) -> int:
    # 调用使用图 API (Graph API) 定义的图 (Graph)
    result_1 = some_graph.invoke(...)
    # 调用使用图 API (Graph API) 定义的另一个图 (Graph)
    result_2 = another_graph.invoke(...)
    return {
        "result_1": result_1,
        "result_2": result_2
    }
```

<Accordion title="扩展示例：从函数式 API (Functional API) 调用简单图 (Graph)">
  ```python  theme={null}
  import uuid
  from typing import TypedDict
  from langgraph.func import entrypoint
  from langgraph.checkpoint.memory import InMemorySaver
  from langgraph.graph import StateGraph

  # 定义共享状态 (State) 类型
  class State(TypedDict):
      foo: int

  # 定义简单转换节点 (Node)
  def double(state: State) -> State:
      return {"foo": state["foo"] * 2}

  # 使用图 API (Graph API) 构建图 (Graph)
  builder = StateGraph(State)
  builder.add_node("double", double)
  builder.set_entry_point("double")
  graph = builder.compile()

  # 定义函数式 API (Functional API) 工作流
  checkpointer = InMemorySaver()

  @entrypoint(checkpointer=checkpointer)
  def workflow(x: int) -> dict:
      result = graph.invoke({"foo": x})
      return {"bar": result["foo"]}

  # 执行工作流
  config = {"configurable": {"thread_id": str(uuid.uuid4())}}
  print(workflow.invoke(5, config=config))  # 输出：{'bar': 10}
  ```
</Accordion>

## 调用其他入口点 (Entrypoint)

你可以从**入口点 (Entrypoint)** 或**任务 (Task)** 内调用其他**入口点 (Entrypoint)**。

```python  theme={null}
@entrypoint() # 将自动使用父入口点 (Entrypoint) 中的检查点 (Checkpoint)
def some_other_workflow(inputs: dict) -> int:
    return inputs["value"]

@entrypoint(checkpointer=checkpointer)
def my_workflow(inputs: dict) -> int:
    value = some_other_workflow.invoke({"value": 1})
    return value
```

<Accordion title="扩展示例：调用另一个入口点 (Entrypoint)">
  ```python  theme={null}
  import uuid
  from langgraph.func import entrypoint
  from langgraph.checkpoint.memory import InMemorySaver

  # 初始化检查点 (Checkpoint)
  checkpointer = InMemorySaver()

  # 可重用的子工作流，将数字相乘
  @entrypoint()
  def multiply(inputs: dict) -> int:
      return inputs["a"] * inputs["b"]

  # 调用子工作流的主工作流
  @entrypoint(checkpointer=checkpointer)
  def main(inputs: dict) -> dict:
      result = multiply.invoke({"a": inputs["x"], "b": inputs["y"]})
      return {"product": result}

  # 执行主工作流
  config = {"configurable": {"thread_id": str(uuid.uuid4())}}
  print(main.invoke({"x": 6, "y": 7}, config=config))  # 输出：{'product': 42}
  ```
</Accordion>

## 流式输出 (Streaming)

**函数式 API (Functional API)** 使用与**图 API (Graph API)** 相同的流式输出 (Streaming) 机制。请
阅读[**流式输出指南**](/oss/python/langgraph/streaming)部分了解更多详情。

使用流式输出 API 来流式输出更新和自定义数据的示例。

```python  theme={null}
from langgraph.func import entrypoint
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.config import get_stream_writer   # [!code highlight]

checkpointer = InMemorySaver()

@entrypoint(checkpointer=checkpointer)
def main(inputs: dict) -> int:
    writer = get_stream_writer()   # [!code highlight]
    writer("Started processing")   # [!code highlight]
    result = inputs["x"] * 2
    writer(f"Result is {result}")   # [!code highlight]
    return result

config = {"configurable": {"thread_id": "abc"}}

for mode, chunk in main.stream(   # [!code highlight]
    {"x": 5},
    stream_mode=["custom", "updates"],   # [!code highlight]
    config=config
):
    print(f"{mode}: {chunk}")
```

1. 从 `langgraph.config` 导入 [`get_stream_writer`](https://reference.langchain.com/python/langgraph/config/get_stream_writer)。
2. 在入口点 (Entrypoint) 内获取流写入器 (Stream Writer) 实例。
3. 在计算开始前发出自定义数据。
4. 计算结果后发出另一条自定义消息。
5. 使用 `.stream()` 处理流式输出。
6. 指定要使用的流式输出模式。

```pycon  theme={null}
('updates', {'add_one': 2})
('updates', {'add_two': 3})
('custom', 'hello')
('custom', 'world')
('updates', {'main': 5})
```

<Warning>
  **Python < 3.11 的异步操作**
  如果使用 Python < 3.11 并编写异步代码，使用 [`get_stream_writer`](https://reference.langchain.com/python/langgraph/config/get_stream_writer) 将无法工作。请改为
  直接使用 `StreamWriter` 类。见 [Python < 3.11 的异步操作](/oss/python/langgraph/streaming#async) 了解更多详情。

  ```python  theme={null}
  from langgraph.types import StreamWriter

  @entrypoint(checkpointer=checkpointer)
  async def main(inputs: dict, writer: StreamWriter) -> int:  # [!code highlight]
  ...
  ```
</Warning>

## 重试策略 (Retry Policy)

```python  theme={null}
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import entrypoint, task
from langgraph.types import RetryPolicy

# 此变量仅用于演示目的以模拟网络故障。
# 这不是你实际代码中会有的东西。
attempts = 0

# 让我们配置重试策略 (RetryPolicy) 以在 ValueError 时重试。
# 默认的重试策略 (RetryPolicy) 针对重试特定网络错误进行了优化。
retry_policy = RetryPolicy(retry_on=ValueError)

@task(retry_policy=retry_policy)
def get_info():
    global attempts
    attempts += 1

    if attempts < 2:
        raise ValueError('Failure')
    return "OK"

checkpointer = InMemorySaver()

@entrypoint(checkpointer=checkpointer)
def main(inputs, writer):
    return get_info().result()

config = {
    "configurable": {
        "thread_id": "1"
    }
}

main.invoke({'any_input': 'foobar'}, config=config)
```

```pycon  theme={null}
'OK'
```

## 缓存任务 (Task)

```python  theme={null}
import time
from langgraph.cache.memory import InMemoryCache
from langgraph.func import entrypoint, task
from langgraph.types import CachePolicy


@task(cache_policy=CachePolicy(ttl=120))    # [!code highlight]
def slow_add(x: int) -> int:
    time.sleep(1)
    return x * 2


@entrypoint(cache=InMemoryCache())
def main(inputs: dict) -> dict[str, int]:
    result1 = slow_add(inputs["x"]).result()
    result2 = slow_add(inputs["x"]).result()
    return {"result1": result1, "result2": result2}


for chunk in main.stream({"x": 5}, stream_mode="updates"):
    print(chunk)

#> {'slow_add': 10}
#> {'slow_add': 10, '__metadata__': {'cached': True}}
#> {'main': {'result1': 10, 'result2': 10}}
```

1. `ttl` 以秒为单位指定。缓存将在此时间后失效。

## 错误后恢复

```python  theme={null}
import time
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import entrypoint, task
from langgraph.types import StreamWriter

# 此变量仅用于演示目的以模拟网络故障。
# 这不是你实际代码中会有的东西。
attempts = 0

@task()
def get_info():
    """
    模拟一次失败后成功的任务 (Task)。
    在第一次尝试时引发异常，然后在后续尝试中返回"OK"。
    """
    global attempts
    attempts += 1

    if attempts < 2:
        raise ValueError("Failure")  # 在第一次尝试时模拟故障
    return "OK"

# 初始化内存中的检查点 (Checkpoint) 以实现持久化 (Persistence)
checkpointer = InMemorySaver()

@task
def slow_task():
    """
    通过引入 1 秒延迟来模拟缓慢运行的任务 (Task)。
    """
    time.sleep(1)
    return "Ran slow task."

@entrypoint(checkpointer=checkpointer)
def main(inputs, writer: StreamWriter):
    """
    执行 slow_task 和 get_info 任务 (Task) 的主工作流函数。

    参数：
    - inputs：包含工作流输入值的字典。
    - writer：用于流式输出自定义数据的流写入器 (StreamWriter)。

    工作流首先执行 `slow_task`，然后尝试执行 `get_info`，
    这将在第一次调用时失败。
    """
    slow_task_result = slow_task().result()  # 对 slow_task 的阻塞调用
    get_info().result()  # 在第一次尝试时这里将引发异常
    return slow_task_result

# 具有唯一线程 (Thread) 标识符的工作流执行配置
config = {
    "configurable": {
        "thread_id": "1"  # 用于跟踪工作流执行的唯一标识符
    }
}

# 此调用将花费约 1 秒，因为 slow_task 的执行
try:
    # 第一次调用将由于 `get_info` 任务 (Task) 失败而引发异常
    main.invoke({'any_input': 'foobar'}, config=config)
except ValueError:
    pass  # 正常处理故障
```

当我们恢复执行时，我们不需要重新运行 `slow_task`，因为其结果已保存在检查点 (Checkpoint) 中。

```python  theme={null}
main.invoke(None, config=config)
```

```pycon  theme={null}
'Ran slow task.'
```

---

## 人工介入 (Human-in-the-loop)

函数式 API 支持使用 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 函数和 `Command` 原语的[人工介入 (Human-in-the-loop)](/oss/python/langgraph/interrupts) 工作流。

### 基础人工介入工作流

我们将创建三个[任务 (Task)](/oss/python/langgraph/functional-api#task)：

1. 追加 `"bar"`。
2. 暂停以获取人工输入。恢复时，追加人工输入。
3. 追加 `"qux"`。

```python  theme={null}
from langgraph.func import entrypoint, task
from langgraph.types import Command, interrupt


@task
def step_1(input_query):
    """Append bar."""
    return f"{input_query} bar"


@task
def human_feedback(input_query):
    """Append user input."""
    feedback = interrupt(f"Please provide feedback: {input_query}")
    return f"{input_query} {feedback}"


@task
def step_3(input_query):
    """Append qux."""
    return f"{input_query} qux"
```

现在我们可以在[入口点 (Entrypoint)](/oss/python/langgraph/functional-api#entrypoint) 中组合这些任务：

```python  theme={null}
from langgraph.checkpoint.memory import InMemorySaver

checkpointer = InMemorySaver()


@entrypoint(checkpointer=checkpointer)
def graph(input_query):
    result_1 = step_1(input_query).result()
    result_2 = human_feedback(result_1).result()
    result_3 = step_3(result_2).result()

    return result_3
```

[interrupt()](/oss/python/langgraph/interrupts#pause-using-interrupt) 在任务内调用，使人工可以审查和编辑前一个任务的输出。先前任务的结果——在这种情况下是 `step_1`——会被持久化，所以在 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 之后不会再次运行。

让我们发送一个查询字符串：

```python  theme={null}
config = {"configurable": {"thread_id": "1"}}

for event in graph.stream("foo", config):
    print(event)
    print("\n")
```

请注意，我们在 `step_1` 之后使用 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 暂停了。中断提供了恢复运行的说明。要恢复，我们发出包含 `human_feedback` 任务所期望数据的 [`Command`](/oss/python/langgraph/interrupts#resuming-interrupts)。

```python  theme={null}
# Continue execution
for event in graph.stream(Command(resume="baz"), config):
    print(event)
    print("\n")
```

恢复后，运行会通过剩余的步骤继续进行并按预期终止。

### 审查工具调用

要在执行前审查工具调用，我们添加一个 `review_tool_call` 函数，该函数调用 [`interrupt`](/oss/python/langgraph/interrupts#pause-using-interrupt)。当调用此函数时，执行将暂停，直到我们发出命令恢复它。

给定一个工具调用，我们的函数将 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 以供人工审查。此时我们可以：

* 接受工具调用
* 修改工具调用并继续
* 生成自定义工具消息（例如，指示模型重新格式化其工具调用）

```python  theme={null}
from typing import Union

def review_tool_call(tool_call: ToolCall) -> Union[ToolCall, ToolMessage]:
    """Review a tool call, returning a validated version."""
    human_review = interrupt(
        {
            "question": "Is this correct?",
            "tool_call": tool_call,
        }
    )
    review_action = human_review["action"]
    review_data = human_review.get("data")
    if review_action == "continue":
        return tool_call
    elif review_action == "update":
        updated_tool_call = {**tool_call, **{"args": review_data}}
        return updated_tool_call
    elif review_action == "feedback":
        return ToolMessage(
            content=review_data, name=tool_call["name"], tool_call_id=tool_call["id"]
        )
```

现在我们可以更新我们的[入口点 (Entrypoint)](/oss/python/langgraph/functional-api#entrypoint) 来审查生成的工具调用。如果工具调用被接受或修改，我们像以前一样执行它。否则，我们只是追加人工提供的 [`ToolMessage`](https://reference.langchain.com/python/langchain-core/messages/tool/ToolMessage)。先前任务的结果——在这种情况下初始模型调用——会被持久化，所以在 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 之后不会再次运行。

```python  theme={null}
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.message import add_messages
from langgraph.types import Command, interrupt


checkpointer = InMemorySaver()


@entrypoint(checkpointer=checkpointer)
def agent(messages, previous):
    if previous is not None:
        messages = add_messages(previous, messages)

    model_response = call_model(messages).result()
    while True:
        if not model_response.tool_calls:
            break

        # Review tool calls
        tool_results = []
        tool_calls = []
        for i, tool_call in enumerate(model_response.tool_calls):
            review = review_tool_call(tool_call)
            if isinstance(review, ToolMessage):
                tool_results.append(review)
            else:  # is a validated tool call
                tool_calls.append(review)
                if review != tool_call:
                    model_response.tool_calls[i] = review  # update message

        # Execute remaining tool calls
        tool_result_futures = [call_tool(tool_call) for tool_call in tool_calls]
        remaining_tool_results = [fut.result() for fut in tool_result_futures]

        # Append to message list
        messages = add_messages(
            messages,
            [model_response, *tool_results, *remaining_tool_results],
        )

        # Call model again
        model_response = call_model(messages).result()

    # Generate final response
    messages = add_messages(messages, model_response)
    return entrypoint.final(value=model_response, save=messages)
```

## 短期记忆 (Short-term Memory)

短期记忆允许在同一**线程 (Thread)** ID 的不同**调用**中存储信息。详见[短期记忆](/oss/python/langgraph/functional-api#short-term-memory)。

### 管理检查点 (Checkpoint)

您可以查看和删除检查点存储的信息。

<a id="checkpoint" />

#### 查看线程状态

```python  theme={null}
config = {
    "configurable": {
        "thread_id": "1",  # [!code highlight]
        # optionally provide an ID for a specific checkpoint,
        # otherwise the latest checkpoint is shown
        # "checkpoint_id": "1f029ca3-1f5b-6704-8004-820c16b69a5a"  # [!code highlight]

    }
}
graph.get_state(config)  # [!code highlight]
```

```
StateSnapshot(
    values={'messages': [HumanMessage(content="hi! I'm bob"), AIMessage(content='Hi Bob! How are you doing today?), HumanMessage(content="what's my name?"), AIMessage(content='Your name is Bob.')]}, next=(),
    config={'configurable': {'thread_id': '1', 'checkpoint_ns': '', 'checkpoint_id': '1f029ca3-1f5b-6704-8004-820c16b69a5a'}},
    metadata={
        'source': 'loop',
        'writes': {'call_model': {'messages': AIMessage(content='Your name is Bob.')}},
        'step': 4,
        'parents': {},
        'thread_id': '1'
    },
    created_at='2025-05-05T16:01:24.680462+00:00',
    parent_config={'configurable': {'thread_id': '1', 'checkpoint_ns': '', 'checkpoint_id': '1f029ca3-1790-6b0a-8003-baf965b6a38f'}},
    tasks=(),
    interrupts=()
)
```

<a id="checkpoints" />

#### 查看线程的历史记录

```python  theme={null}
config = {
    "configurable": {
        "thread_id": "1"  # [!code highlight]
    }
}
list(graph.get_state_history(config))  # [!code highlight]
```

```
[
    StateSnapshot(
        values={'messages': [HumanMessage(content="hi! I'm bob"), AIMessage(content='Hi Bob! How are you doing today? Is there anything I can help you with?'), HumanMessage(content="what's my name?"), AIMessage(content='Your name is Bob.')]},
        next=(),
        config={'configurable': {'thread_id': '1', 'checkpoint_ns': '', 'checkpoint_id': '1f029ca3-1f5b-6704-8004-820c16b69a5a'}},
        metadata={'source': 'loop', 'writes': {'call_model': {'messages': AIMessage(content='Your name is Bob.')}}, 'step': 4, 'parents': {}, 'thread_id': '1'},
        created_at='2025-05-05T16:01:24.680462+00:00',
        parent_config={'configurable': {'thread_id': '1', 'checkpoint_ns': '', 'checkpoint_id': '1f029ca3-1790-6b0a-8003-baf965b6a38f'}},
        tasks=(),
        interrupts=()
    ),
    StateSnapshot(
        values={'messages': [HumanMessage(content="hi! I'm bob"), AIMessage(content='Hi Bob! How are you doing today? Is there anything I can help you with?'), HumanMessage(content="what's my name?")]},
        next=('call_model',),
        config={'configurable': {'thread_id': '1', 'checkpoint_ns': '', 'checkpoint_id': '1f029ca3-1790-6b0a-8003-baf965b6a38f'}},
        metadata={'source': 'loop', 'writes': None, 'step': 3, 'parents': {}, 'thread_id': '1'},
        created_at='2025-05-05T16:01:23.863421+00:00',
        parent_config={...}
        tasks=(PregelTask(id='8ab4155e-6b15-b885-9ce5-bed69a2c305c', name='call_model', path=('__pregel_pull', 'call_model'), error=None, interrupts=(), state=None, result={'messages': AIMessage(content='Your name is Bob.')}),),
        interrupts=()
    ),
    StateSnapshot(
        values={'messages': [HumanMessage(content="hi! I'm bob"), AIMessage(content='Hi Bob! How are you doing today? Is there anything I can help you with?')]},
        next=('__start__',),
        config={...},
        metadata={'source': 'input', 'writes': {'__start__': {'messages': [{'role': 'user', 'content': "what's my name?"}]}}, 'step': 2, 'parents': {}, 'thread_id': '1'},
        created_at='2025-05-05T16:01:23.863173+00:00',
        parent_config={...}
        tasks=(PregelTask(id='24ba39d6-6db1-4c9b-f4c5-682aeaf38dcd', name='__start__', path=('__pregel_pull', '__start__'), error=None, interrupts=(), state=None, result={'messages': [{'role': 'user', 'content': "what's my name?"}]}),),
        interrupts=()
    ),
    StateSnapshot(
        values={'messages': [HumanMessage(content="hi! I'm bob"), AIMessage(content='Hi Bob! How are you doing today? Is there anything I can help you with?')]},
        next=(),
        config={...},
        metadata={'source': 'loop', 'writes': {'call_model': {'messages': AIMessage(content='Hi Bob! How are you doing today? Is there anything I can help you with?')}}, 'step': 1, 'parents': {}, 'thread_id': '1'},
        created_at='2025-05-05T16:01:23.862295+00:00',
        parent_config={...}
        tasks=(),
        interrupts=()
    ),
    StateSnapshot(
        values={'messages': [HumanMessage(content="hi! I'm bob")]},
        next=('call_model',),
        config={...},
        metadata={'source': 'loop', 'writes': None, 'step': 0, 'parents': {}, 'thread_id': '1'},
        created_at='2025-05-05T16:01:22.278960+00:00',
        parent_config={...}
        tasks=(PregelTask(id='8cbd75e0-3720-b056-04f7-71ac805140a0', name='call_model', path=('__pregel_pull', 'call_model'), error=None, interrupts=(), state=None, result={'messages': AIMessage(content='Hi Bob! How are you doing today? Is there anything I can help you with?')}),),
        interrupts=()
    ),
    StateSnapshot(
        values={'messages': []},
        next=('__start__',),
        config={'configurable': {'thread_id': '1', 'checkpoint_ns': '', 'checkpoint_id': '1f029ca3-0870-6ce2-bfff-1f3f14c3e565'}},
        metadata={'source': 'input', 'writes': {'__start__': {'messages': [{'role': 'user', 'content': "hi! I'm bob"}]}}, 'step': -1, 'parents': {}, 'thread_id': '1'},
        created_at='2025-05-05T16:01:22.277497+00:00',
        parent_config=None,
        tasks=(PregelTask(id='d458367b-8265-812c-18e2-33001d199ce6', name='__start__', path=('__pregel_pull', '__start__'), error=None, interrupts=(), state=None, result={'messages': [{'role': 'user', 'content': "hi! I'm bob"}]}),),
        interrupts=()
    )
]
```

### 解耦返回值和保存值

使用 `entrypoint.final` 来解耦返回给调用者的内容与持久化在检查点中的内容。这在以下情况下很有用：

* 您想返回计算的结果（例如，摘要或状态），但保存不同的内部值以在下一次调用中使用。
* 您需要控制在下一次运行时传递给 previous 参数的内容。

```python  theme={null}
from langgraph.func import entrypoint
from langgraph.checkpoint.memory import InMemorySaver

checkpointer = InMemorySaver()

@entrypoint(checkpointer=checkpointer)
def accumulate(n: int, *, previous: int | None) -> entrypoint.final[int, int]:
    previous = previous or 0
    total = previous + n
    # Return the *previous* value to the caller but save the *new* total to the checkpoint.
    return entrypoint.final(value=previous, save=total)

config = {"configurable": {"thread_id": "my-thread"}}

print(accumulate.invoke(1, config=config))  # 0
print(accumulate.invoke(2, config=config))  # 1
print(accumulate.invoke(3, config=config))  # 3
```

### 聊天机器人示例

一个使用函数式 API 和 [`InMemorySaver`](https://reference.langchain.com/python/langgraph/checkpoints/#langgraph.checkpoint.memory.InMemorySaver) 检查点保存器的简单聊天机器人示例。

该机器人能够记住之前的对话并从中断处继续。

```python  theme={null}
from langchain.messages import BaseMessage
from langgraph.graph import add_messages
from langgraph.func import entrypoint, task
from langgraph.checkpoint.memory import InMemorySaver
from langchain_anthropic import ChatAnthropic

model = ChatAnthropic(model="claude-sonnet-4-5-20250929")

@task
def call_model(messages: list[BaseMessage]):
    response = model.invoke(messages)
    return response

checkpointer = InMemorySaver()

@entrypoint(checkpointer=checkpointer)
def workflow(inputs: list[BaseMessage], *, previous: list[BaseMessage]):
    if previous:
        inputs = add_messages(previous, inputs)

    response = call_model(inputs).result()
    return entrypoint.final(value=response, save=add_messages(inputs, response))

config = {"configurable": {"thread_id": "1"}}
input_message = {"role": "user", "content": "hi! I'm bob"}
for chunk in workflow.stream([input_message], config, stream_mode="values"):
    chunk.pretty_print()

input_message = {"role": "user", "content": "what's my name?"}
for chunk in workflow.stream([input_message], config, stream_mode="values"):
    chunk.pretty_print()
```

## 长期记忆 (Long-term Memory)

[长期记忆](/oss/python/concepts/memory#long-term-memory)允许在不同的**线程 ID** 中存储信息。这对于在一个对话中学习关于给定用户的信息并在另一个对话中使用它很有用。

## 工作流 (Workflow)

* [工作流和智能体 (Agent)](/oss/python/langgraph/workflows-agents)指南，了解更多关于如何使用函数式 API 构建工作流的示例。

## 与其他库集成

* [使用函数式 API 将 LangGraph 的功能添加到其他框架](/langsmith/deploy-other-frameworks)：将 LangGraph 的持久化、记忆和流式输出等功能添加到其他不提供这些功能的智能体框架。

***

<Callout icon="edit">
  [在 GitHub 上编辑本页](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/use-functional-api.mdx)或[提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 将这些文档连接](/use-these-docs)到 Claude、VSCode 等，以获取实时答案。
</Callout>