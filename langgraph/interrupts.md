<!--
  LangGraph 官方文档 · 中文翻译版
  标题：中断 (Interrupts) / Human-in-the-Loop
  原文：https://docs.langchain.com/oss/python/langgraph/interrupts
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

# 中断 (Interrupts)

中断允许你在特定点暂停图执行，并等待外部输入后再继续。这支持人工介入 (Human-in-the-loop) 模式，即需要外部输入才能继续的场景。当触发中断时，LangGraph 使用其[持久化 (Persistence)](/oss/python/langgraph/persistence) 层保存图状态，并无限期地等待，直到你恢复执行。

中断的工作原理是在图节点 (Node) 的任何位置调用 `interrupt()` 函数。该函数接受任何 JSON 可序列化的值，这个值会被返回给调用者。当你准备继续时，通过使用 `Command` 重新调用图来恢复执行，该命令然后成为节点内部 `interrupt()` 调用的返回值。

与静态断点（在特定节点前后暂停）不同，中断是**动态的**——它们可以放在代码的任何地方，并且可以基于应用程序逻辑进行条件判断。

* **检查点 (Checkpoint) 保持你的位置**：检查点器写入确切的图状态，以便你稍后恢复，即使在错误状态也能恢复。
* **`thread_id` 是你的指针**：设置 `config={"configurable": {"thread_id": ...}}` 来告诉检查点器加载哪个状态。
* **中断负载表现为 `__interrupt__`**：传递给 `interrupt()` 的值返回给调用者时位于 `__interrupt__` 字段，这样你就知道图在等待什么。

你选择的 `thread_id` 实际上是你的持久光标。重用它会恢复同一检查点；使用新值会启动一个全新的线程 (Thread)，状态为空。

## 使用 `interrupt` 暂停

[`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 函数暂停图执行并向调用者返回值。当在节点内调用 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 时，LangGraph 保存当前图状态并等待你用输入恢复执行。

要使用 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt)，你需要：

1. **检查点器 (Checkpointer)** 来持久化图状态（在生产环境中使用持久检查点器）
2. **线程 ID** 在你的配置中，以便运行时知道从哪个状态恢复
3. 在你想暂停的地方调用 `interrupt()`（负载必须是 JSON 可序列化的）

```python  theme={null}
from langgraph.types import interrupt

def approval_node(state: State):
    # 暂停并请求批准
    approved = interrupt("Do you approve this action?")

    # 当你恢复时，Command(resume=...) 返回该值到这里
    return {"approved": approved}
```

当你调用 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 时，这是发生的情况：

1. **图执行被暂停** 在调用 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 的确切位置
2. **状态被保存** 使用检查点器，以便稍后可以恢复执行。在生产环境中，这应该是持久检查点器（例如由数据库支持）
3. **值被返回** 给调用者，位于 `__interrupt__` 下；它可以是任何 JSON 可序列化的值（字符串、对象、数组等）
4. **图无限期等待** 直到你用响应恢复执行
5. **响应被传回** 到节点，当你恢复时，成为 `interrupt()` 调用的返回值

## 恢复中断

中断暂停执行后，你通过使用包含恢复值的 `Command` 再次调用图来恢复图。恢复值被传回到 `interrupt` 调用，允许节点继续执行外部输入。

```python  theme={null}
from langgraph.types import Command

# 初始运行 - 触发中断并暂停
# thread_id 是持久指针（在生产环境中存储稳定 ID）
config = {"configurable": {"thread_id": "thread-1"}}
result = graph.invoke({"input": "data"}, config=config)

# 检查中断的内容
# __interrupt__ 包含传递给 interrupt() 的负载
print(result["__interrupt__"])
# > [Interrupt(value='Do you approve this action?')]

# 用人工的响应恢复
# 恢复负载成为节点内部 interrupt() 的返回值
graph.invoke(Command(resume=True), config=config)
```

**关于恢复的关键点**：

* 你必须在恢复时使用**相同的线程 ID**，该 ID 在中断发生时被使用
* 传递给 `Command(resume=...)` 的值成为 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 调用的返回值
* 当恢复时，节点从调用 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 的节点的开始处重新启动，所以中断之前的任何代码会再次运行
* 你可以传递任何 JSON 可序列化的值作为恢复值

---

## 常见模式

中断 (Interrupt) 解锁的关键能力是暂停执行并等待外部输入。这对多种用例很有用，包括：

* <Icon icon="circle-check" /> [审批工作流](#approve-or-reject)：在执行关键操作（API 调用、数据库更改、金融交易）之前暂停
* <Icon icon="link" /> [处理多个中断](#handling-multiple-interrupts)：在单次调用中恢复多个中断时，将中断 ID 与恢复值配对
* <Icon icon="pencil" /> [审查和编辑](#review-and-edit-state)：让人工审查和修改 LLM 输出或工具调用，然后继续
* <Icon icon="tool" /> [中断工具调用](#interrupts-in-tools)：在执行工具调用之前暂停，以审查和编辑工具调用
* <Icon icon="shield-check" /> [验证人工输入](#validating-human-input)：在继续执行下一步之前暂停以验证人工输入

### 使用人工介入 (Human-in-the-Loop, HITL) 中断的流式输出

构建包含人工介入工作流的交互式智能体时，你可以同时流式输出消息块和节点 (Node) 更新，以在处理中断时提供实时反馈。

使用多种流模式（`"messages"` 和 `"updates"`）并配合 `subgraphs=True`（如果存在子图 (Subgraph)）来：

* 在 AI 响应生成时实时流式输出
* 检测图何时遇到中断
* 处理用户输入并无缝恢复执行

```python  theme={null}
async for metadata, mode, chunk in graph.astream(
    initial_input,
    stream_mode=["messages", "updates"],
    subgraphs=True,
    config=config
):
    if mode == "messages":
        # 处理流式消息内容
        msg, _ = chunk
        if isinstance(msg, AIMessageChunk) and msg.content:
            # 实时显示内容
            display_streaming_content(msg.content)

    elif mode == "updates":
        # 检查中断
        if "__interrupt__" in chunk:
            # 停止流式显示
            interrupt_info = chunk["__interrupt__"][0].value

            # 处理用户输入
            user_response = get_user_input(interrupt_info)

            # 使用更新的输入恢复图
            initial_input = Command(resume=user_response)
            break

        else:
            # 追踪节点转换
            current_node = list(chunk.keys())[0]
```

* **`stream_mode=["messages", "updates"]`**：启用消息块和图状态更新的双流式输出
* **`subgraphs=True`**：嵌套图中检测中断所需
* **`"__interrupt__"` 检测**：表示需要人工输入时的信号
* **`Command(resume=...)`**：使用用户提供的数据恢复图执行

### 处理多个中断

当平行分支同时中断（例如，扇出到多个各自调用 `interrupt()` 的节点）时，你可能需要在单次调用中恢复多个中断。
当用单次调用恢复多个中断时，将每个中断 ID 映射到其恢复值。
这确保每个响应在运行时与正确的中断配对。

```python  theme={null}
from typing import Annotated, TypedDict
import operator

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, END, StateGraph
from langgraph.types import Command, interrupt


class State(TypedDict):
    vals: Annotated[list[str], operator.add]


def node_a(state):
    answer = interrupt("question_a")
    return {"vals": [f"a:{answer}"]}


def node_b(state):
    answer = interrupt("question_b")
    return {"vals": [f"b:{answer}"]}


graph = (
    StateGraph(State)
    .add_node("a", node_a)
    .add_node("b", node_b)
    .add_edge(START, "a")
    .add_edge(START, "b")
    .add_edge("a", END)
    .add_edge("b", END)
    .compile(checkpointer=InMemorySaver())
)

config = {"configurable": {"thread_id": "1"}}

# 步骤 1：invoke — 两个平行节点都触发 interrupt() 并暂停
interrupted_result = graph.invoke({"vals": []}, config)
print(interrupted_result)
"""
{
    'vals': [],
    '__interrupt__': [
        Interrupt(value='question_a', id='bd4f3183600f2c41dddafbf8f0f7be7b'),
        Interrupt(value='question_b', id='29963e3d3585f0cef025dd0f14323f55')
    ]
}
"""

# 步骤 2：一次性恢复所有待处理中断
resume_map = {
    i.id: f"answer for {i.value}"
    for i in interrupted_result["__interrupt__"]
}
result = graph.invoke(Command(resume=resume_map), config)

print("Final state:", result)
#> Final state: {'vals': ['a:answer for question_a', 'b:answer for question_b']}
```

### 审批或拒绝

中断最常见的用途之一是在执行关键操作前暂停并请求批准。例如，你可能希望要求人工批准 API 调用、数据库更改或任何其他重要决定。

```python  theme={null}
from typing import Literal
from langgraph.types import interrupt, Command

def approval_node(state: State) -> Command[Literal["proceed", "cancel"]]:
    # 暂停执行；有效负载显示在 result["__interrupt__"] 下
    is_approved = interrupt({
        "question": "Do you want to proceed with this action?",
        "details": state["action_details"]
    })

    # 根据响应进行路由
    if is_approved:
        return Command(goto="proceed")  # 提供恢复有效负载后运行
    else:
        return Command(goto="cancel")
```

恢复图时，传递 `true` 批准或 `false` 拒绝：

```python  theme={null}
# 批准
graph.invoke(Command(resume=True), config=config)

# 拒绝
graph.invoke(Command(resume=False), config=config)
```

<Accordion title="完整示例">
  ```python  theme={null}
  from typing import Literal, Optional, TypedDict

  from langgraph.checkpoint.memory import MemorySaver
  from langgraph.graph import StateGraph, START, END
  from langgraph.types import Command, interrupt


  class ApprovalState(TypedDict):
      action_details: str
      status: Optional[Literal["pending", "approved", "rejected"]]


  def approval_node(state: ApprovalState) -> Command[Literal["proceed", "cancel"]]:
      # 暴露细节，以便调用者可以在 UI 中呈现它们
      decision = interrupt({
          "question": "Approve this action?",
          "details": state["action_details"],
      })

      # 恢复后路由到适当的节点
      return Command(goto="proceed" if decision else "cancel")


  def proceed_node(state: ApprovalState):
      return {"status": "approved"}


  def cancel_node(state: ApprovalState):
      return {"status": "rejected"}


  builder = StateGraph(ApprovalState)
  builder.add_node("approval", approval_node)
  builder.add_node("proceed", proceed_node)
  builder.add_node("cancel", cancel_node)
  builder.add_edge(START, "approval")
  builder.add_edge("proceed", END)
  builder.add_edge("cancel", END)

  # 在生产中使用更耐久的检查点保护程序
  checkpointer = MemorySaver()
  graph = builder.compile(checkpointer=checkpointer)

  config = {"configurable": {"thread_id": "approval-123"}}
  initial = graph.invoke(
      {"action_details": "Transfer $500", "status": "pending"},
      config=config,
  )
  print(initial["__interrupt__"])  # -> [Interrupt(value={'question': ..., 'details': ...})]

  # 使用决定进行恢复；True 路由到 proceed，False 路由到 cancel
  resumed = graph.invoke(Command(resume=True), config=config)
  print(resumed["status"])  # -> "approved"
  ```
</Accordion>

### 审查和编辑状态

有时你希望让人工审查和编辑图状态的一部分，然后继续。这对于纠正 LLM、添加缺失信息或进行调整很有用。

```python  theme={null}
from langgraph.types import interrupt

def review_node(state: State):
    # 暂停并显示当前内容以供审查（显示在 result["__interrupt__"] 中）
    edited_content = interrupt({
        "instruction": "Review and edit this content",
        "content": state["generated_text"]
    })

    # 使用编辑后的版本更新状态
    return {"generated_text": edited_content}
```

恢复时，提供编辑后的内容：

```python  theme={null}
graph.invoke(
    Command(resume="The edited and improved text"),  # 该值成为 interrupt() 的返回值
    config=config
)
```

<Accordion title="完整示例">
  ```python  theme={null}
  import sqlite3
  from typing import TypedDict

  from langgraph.checkpoint.memory import MemorySaver
  from langgraph.graph import StateGraph, START, END
  from langgraph.types import Command, interrupt


  class ReviewState(TypedDict):
      generated_text: str


  def review_node(state: ReviewState):
      # 要求审查者编辑生成的内容
      updated = interrupt({
          "instruction": "Review and edit this content",
          "content": state["generated_text"],
      })
      return {"generated_text": updated}


  builder = StateGraph(ReviewState)
  builder.add_node("review", review_node)
  builder.add_edge(START, "review")
  builder.add_edge("review", END)

  checkpointer = MemorySaver()
  graph = builder.compile(checkpointer=checkpointer)

  config = {"configurable": {"thread_id": "review-42"}}
  initial = graph.invoke({"generated_text": "Initial draft"}, config=config)
  print(initial["__interrupt__"])  # -> [Interrupt(value={'instruction': ..., 'content': ...})]

  # 使用审查者编辑后的文本进行恢复
  final_state = graph.invoke(
      Command(resume="Improved draft after review"),
      config=config,
  )
  print(final_state["generated_text"])  # -> "Improved draft after review"
  ```
</Accordion>

### 工具中的中断

你也可以直接在工具函数中放置中断。这使得工具本身在每次调用时暂停以获得批准，并允许在执行前对工具调用进行人工审查和编辑。

首先，定义一个使用 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 的工具：

```python  theme={null}
from langchain.tools import tool
from langgraph.types import interrupt

@tool
def send_email(to: str, subject: str, body: str):
    """Send an email to a recipient."""

    # 发送前暂停；有效负载显示在 result["__interrupt__"] 中
    response = interrupt({
        "action": "send_email",
        "to": to,
        "subject": subject,
        "body": body,
        "message": "Approve sending this email?"
    })

    if response.get("action") == "approve":
        # 恢复值可以在执行前覆盖输入
        final_to = response.get("to", to)
        final_subject = response.get("subject", subject)
        final_body = response.get("body", body)
        return f"Email sent to {final_to} with subject '{final_subject}'"
    return "Email cancelled by user"
```

这种方法很有用，当你希望批准逻辑与工具本身相关联时，使其可在图的不同部分中重复使用。LLM 可以自然地调用工具，中断将在工具被调用时暂停执行，让你批准、编辑或取消操作。

<Accordion title="完整示例">
  ```python  theme={null}
  import sqlite3
  from typing import TypedDict

  from langchain.tools import tool
  from langchain_anthropic import ChatAnthropic
  from langgraph.checkpoint.sqlite import SqliteSaver
  from langgraph.graph import StateGraph, START, END
  from langgraph.types import Command, interrupt


  class AgentState(TypedDict):
      messages: list[dict]


  @tool
  def send_email(to: str, subject: str, body: str):
      """Send an email to a recipient."""

      # 发送前暂停；有效负载显示在 result["__interrupt__"] 中
      response = interrupt({
          "action": "send_email",
          "to": to,
          "subject": subject,
          "body": body,
          "message": "Approve sending this email?",
      })

      if response.get("action") == "approve":
          final_to = response.get("to", to)
          final_subject = response.get("subject", subject)
          final_body = response.get("body", body)

          # 实际发送电子邮件（你的实现代码）
          print(f"[send_email] to={final_to} subject={final_subject} body={final_body}")
          return f"Email sent to {final_to}"

      return "Email cancelled by user"


  model = ChatAnthropic(model="claude-sonnet-4-5-20250929").bind_tools([send_email])


  def agent_node(state: AgentState):
      # LLM 可能会决定调用工具；中断在发送前暂停
      result = model.invoke(state["messages"])
      return {"messages": state["messages"] + [result]}


  builder = StateGraph(AgentState)
  builder.add_node("agent", agent_node)
  builder.add_edge(START, "agent")
  builder.add_edge("agent", END)

  checkpointer = SqliteSaver(sqlite3.connect("tool-approval.db"))
  graph = builder.compile(checkpointer=checkpointer)

  config = {"configurable": {"thread_id": "email-workflow"}}
  initial = graph.invoke(
      {
          "messages": [
              {"role": "user", "content": "Send an email to alice@example.com about the meeting"}
          ]
      },
      config=config,
  )
  print(initial["__interrupt__"])  # -> [Interrupt(value={'action': 'send_email', ...})]

  # 使用批准和可选编辑的参数进行恢复
  resumed = graph.invoke(
      Command(resume={"action": "approve", "subject": "Updated subject"}),
      config=config,
  )
  print(resumed["messages"][-1])  # -> send_email 返回的工具结果
  ```
</Accordion>

### 验证人工输入

有时你需要验证来自人工的输入，如果输入无效则再次询问。你可以在循环中使用多个 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 调用来执行此操作。

```python  theme={null}
from langgraph.types import interrupt

def get_age_node(state: State):
    prompt = "What is your age?"

    while True:
        answer = interrupt(prompt)  # 有效负载显示在 result["__interrupt__"] 中

        # 验证输入
        if isinstance(answer, int) and answer > 0:
            # 有效输入 - 继续
            break
        else:
            # 无效输入 - 使用更具体的提示再次询问
            prompt = f"'{answer}' is not a valid age. Please enter a positive number."

    return {"age": answer}
```

每次用无效输入恢复图时，它都会用更清晰的消息再次询问。一旦提供了有效的输入，节点完成，图继续。

<Accordion title="完整示例">
  ```python  theme={null}
  import sqlite3
  from typing import TypedDict

  from langgraph.checkpoint.sqlite import SqliteSaver
  from langgraph.graph import StateGraph, START, END
  from langgraph.types import Command, interrupt


  class FormState(TypedDict):
      age: int | None


  def get_age_node(state: FormState):
      prompt = "What is your age?"

      while True:
          answer = interrupt(prompt)  # 有效负载显示在 result["__interrupt__"] 中

          if isinstance(answer, int) and answer > 0:
              return {"age": answer}

          prompt = f"'{answer}' is not a valid age. Please enter a positive number."


  builder = StateGraph(FormState)
  builder.add_node("collect_age", get_age_node)
  builder.add_edge(START, "collect_age")
  builder.add_edge("collect_age", END)

  checkpointer = SqliteSaver(sqlite3.connect("forms.db"))
  graph = builder.compile(checkpointer=checkpointer)

  config = {"configurable": {"thread_id": "form-1"}}
  first = graph.invoke({"age": None}, config=config)
  print(first["__interrupt__"])  # -> [Interrupt(value='What is your age?', ...)]

  # 提供无效数据；节点重新提示
  retry = graph.invoke(Command(resume="thirty"), config=config)
  print(retry["__interrupt__"])  # -> [Interrupt(value="'thirty' is not a valid age...", ...)]

  # 提供有效数据；循环退出并状态更新
  final = graph.invoke(Command(resume=30), config=config)
  print(final["age"])  # -> 30
  ```
</Accordion>

---

## 中断 (Interrupts) 的规则

当你在节点内调用 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 时，LangGraph 会通过抛出异常来暂停执行，该异常会向运行时发出信号以暂停。异常会在调用栈中传播，并被运行时捕获，运行时通知图保存当前状态并等待外部输入。

当执行恢复时（在你提供所需的输入后），运行时会从头开始重新启动整个节点——它不会从调用 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 的确切行恢复。这意味着在 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 之前运行的任何代码都会再次执行。因此，在使用中断 (Interrupt) 时需要遵循几条重要的规则，以确保它们的行为符合预期。

### 不要将 `interrupt` 调用包裹在 try/except 中

[`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 暂停执行的方式是通过抛出一个特殊的异常。如果你将 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 调用包裹在 try/except 块中，你会捕获这个异常，中断 (Interrupt) 将不会传回图。

* ✅ 将 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 调用与容易出错的代码分开
* ✅ 在 try/except 块中使用具体的异常类型

```python
def node_a(state: State):
    # ✅ Good: interrupting first, then handling
    # error conditions separately
    interrupt("What's your name?")
    try:
        fetch_data()  # This can fail
    except Exception as e:
        print(e)
    return state
```

```python
def node_a(state: State):
    # ✅ Good: catching specific exception types
    # will not catch the interrupt exception
    try:
        name = interrupt("What's your name?")
        fetch_data()  # This can fail
    except NetworkException as e:
        print(e)
    return state
```

* 🔴 不要将 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 调用包裹在泛型 try/except 块中

```python
def node_a(state: State):
    # ❌ Bad: wrapping interrupt in bare try/except
    # will catch the interrupt exception
    try:
        interrupt("What's your name?")
    except Exception as e:
        print(e)
    return state
```

### 不要重新排序节点内的 `interrupt` 调用

在单个节点中使用多个中断 (Interrupt) 是常见的，但如果处理不当，可能会导致意外行为。

当节点包含多个中断 (Interrupt) 调用时，LangGraph 保持一个特定于执行该节点的任务的恢复值列表。每当执行恢复时，它都会从节点的开头开始。对于遇到的每个中断 (Interrupt)，LangGraph 检查任务的恢复列表中是否存在匹配的值。匹配是**严格基于索引的**，因此节点内中断 (Interrupt) 调用的顺序很重要。

* ✅ 保持 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 调用在节点执行中的顺序一致

```python
def node_a(state: State):
    # ✅ Good: interrupt calls happen in the same order every time
    name = interrupt("What's your name?")
    age = interrupt("What's your age?")
    city = interrupt("What's your city?")

    return {
        "name": name,
        "age": age,
        "city": city
    }
```

* 🔴 不要在节点内有条件地跳过 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 调用
* 🔴 不要使用在执行间不确定的逻辑来循环 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 调用

```python
def node_a(state: State):
    # ❌ Bad: conditionally skipping interrupts changes the order
    name = interrupt("What's your name?")

    # On first run, this might skip the interrupt
    # On resume, it might not skip it - causing index mismatch
    if state.get("needs_age"):
        age = interrupt("What's your age?")

    city = interrupt("What's your city?")

    return {"name": name, "city": city}
```

```python
def node_a(state: State):
    # ❌ Bad: looping based on non-deterministic data
    # The number of interrupts changes between executions
    results = []
    for item in state.get("dynamic_list", []):  # List might change between runs
        result = interrupt(f"Approve {item}?")
        results.append(result)

    return {"results": results}
```

### 不要在 `interrupt` 调用中返回复杂值

根据使用的检查点 (Checkpoint)，复杂值可能无法序列化（例如，你不能序列化函数）。为了使你的图适应任何部署方式，最佳实践是仅使用可以合理序列化的值。

* ✅ 将简单的、JSON 可序列化的类型传递给 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt)
* ✅ 传递包含简单值的字典/对象

```python
def node_a(state: State):
    # ✅ Good: passing simple types that are serializable
    name = interrupt("What's your name?")
    count = interrupt(42)
    approved = interrupt(True)

    return {"name": name, "count": count, "approved": approved}
```

```python
def node_a(state: State):
    # ✅ Good: passing dictionaries with simple values
    response = interrupt({
        "question": "Enter user details",
        "fields": ["name", "email", "age"],
        "current_values": state.get("user", {})
    })

    return {"user": response}
```

* 🔴 不要将函数、类实例或其他复杂对象传递给 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt)

```python
def validate_input(value):
    return len(value) > 0

def node_a(state: State):
    # ❌ Bad: passing a function to interrupt
    # The function cannot be serialized
    response = interrupt({
        "question": "What's your name?",
        "validator": validate_input  # This will fail
    })
    return {"name": response}
```

```python
class DataProcessor:
    def __init__(self, config):
        self.config = config

def node_a(state: State):
    processor = DataProcessor({"mode": "strict"})

    # ❌ Bad: passing a class instance to interrupt
    # The instance cannot be serialized
    response = interrupt({
        "question": "Enter data to process",
        "processor": processor  # This will fail
    })
    return {"result": response}
```

### 在 `interrupt` 之前调用的副作用必须是幂等的

因为中断 (Interrupt) 通过重新运行调用它们的节点来工作，所以在 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 之前调用的副作用应该（理想情况下）是幂等的。幂等性意味着同一操作可以应用多次而不会改变初始执行之外的结果。

例如，你可能在节点内有一个 API 调用来更新记录。如果在该调用后调用 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt)，当节点恢复时，它会被多次重新运行，可能会覆盖初始更新或创建重复记录。

* ✅ 在 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 之前使用幂等操作
* ✅ 在 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 调用之后放置副作用
* ✅ 尽可能将副作用分离到单独的节点中

```python
def node_a(state: State):
    # ✅ Good: using upsert operation which is idempotent
    # Running this multiple times will have the same result
    db.upsert_user(
        user_id=state["user_id"],
        status="pending_approval"
    )

    approved = interrupt("Approve this change?")

    return {"approved": approved}
```

```python
def node_a(state: State):
    # ✅ Good: placing side effect after the interrupt
    # This ensures it only runs once after approval is received
    approved = interrupt("Approve this change?")

    if approved:
        db.create_audit_log(
            user_id=state["user_id"],
            action="approved"
        )

    return {"approved": approved}
```

```python
def approval_node(state: State):
    # ✅ Good: only handling the interrupt in this node
    approved = interrupt("Approve this change?")

    return {"approved": approved}

def notification_node(state: State):
    # ✅ Good: side effect happens in a separate node
    # This runs after approval, so it only executes once
    if (state.approved):
        send_notification(
            user_id=state["user_id"],
            status="approved"
        )

    return state
```

* 🔴 不要在 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 之前执行非幂等操作
* 🔴 不要在未检查记录是否存在的情况下创建新记录

```python
def node_a(state: State):
    # ❌ Bad: creating a new record before interrupt
    # This will create duplicate records on each resume
    audit_id = db.create_audit_log({
        "user_id": state["user_id"],
        "action": "pending_approval",
        "timestamp": datetime.now()
    })

    approved = interrupt("Approve this change?")

    return {"approved": approved, "audit_id": audit_id}
```

```python
def node_a(state: State):
    # ❌ Bad: appending to a list before interrupt
    # This will add duplicate entries on each resume
    db.append_to_history(state["user_id"], "approval_requested")

    approved = interrupt("Approve this change?")

    return {"approved": approved}
```

## 与作为函数调用的子图一起使用

当在节点内调用子图 (Subgraph) 时，父图将从调用子图 (Subgraph) 的节点的**开头**恢复执行，其中触发了 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt)。同样，**子图 (Subgraph)** 也将从调用 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 的节点的开头恢复。

```python
def node_in_parent_graph(state: State):
    some_code()  # <-- This will re-execute when resumed
    # Invoke a subgraph as a function.
    # The subgraph contains an `interrupt` call.
    subgraph_result = subgraph.invoke(some_input)
    # ...

def node_in_subgraph(state: State):
    some_other_code()  # <-- This will also re-execute when resumed
    result = interrupt("What's your name?")
    # ...
```

## 使用中断进行调试

要调试和测试图，你可以使用静态中断 (Static Interrupt) 作为断点，一次一个节点地逐步执行图。静态中断 (Static Interrupt) 在定义的点要么在节点执行之前，要么在节点执行之后触发。你可以在编译图时通过指定 `interrupt_before` 和 `interrupt_after` 来设置这些。

> 静态中断 (Static Interrupt) **不**推荐用于人工介入 (Human-in-the-loop) 工作流程。改用 [`interrupt`](https://reference.langchain.com/python/langgraph/types/interrupt) 函数。

### 在编译时

```python
graph = builder.compile(
    interrupt_before=["node_a"],  # [!code highlight]
    interrupt_after=["node_b", "node_c"],  # [!code highlight]
    checkpointer=checkpointer,
)

# Pass a thread ID to the graph
config = {
    "configurable": {
        "thread_id": "some_thread"
    }
}

# Run the graph until the breakpoint
graph.invoke(inputs, config=config)  # [!code highlight]

# Resume the graph
graph.invoke(None, config=config)  # [!code highlight]
```

1. 在 `compile` 时设置断点。
2. `interrupt_before` 指定执行应在节点执行前暂停的节点。
3. `interrupt_after` 指定执行应在节点执行后暂停的节点。
4. 需要检查点 (Checkpoint) 来启用断点。
5. 运行图直到到达第一个断点。
6. 通过为输入传递 `None` 来恢复图。这将运行图直到到达下一个断点。

### 在运行时

```python
config = {
    "configurable": {
        "thread_id": "some_thread"
    }
}

# Run the graph until the breakpoint
graph.invoke(
    inputs,
    interrupt_before=["node_a"],  # [!code highlight]
    interrupt_after=["node_b", "node_c"],  # [!code highlight]
    config=config,
)

# Resume the graph
graph.invoke(None, config=config)  # [!code highlight]
```

1. 使用 `interrupt_before` 和 `interrupt_after` 参数调用 `graph.invoke`。这是一个运行时配置，可以为每次调用更改。
2. `interrupt_before` 指定执行应在节点执行前暂停的节点。
3. `interrupt_after` 指定执行应在节点执行后暂停的节点。
4. 运行图直到到达第一个断点。
5. 通过为输入传递 `None` 来恢复图。这将运行图直到到达下一个断点。

> 要调试你的中断 (Interrupt)，使用 [LangSmith](/langsmith/home)。

### 使用 LangSmith Studio

你可以使用 [LangSmith Studio](/langsmith/studio) 在运行图之前在 UI 中为图设置静态中断 (Static Interrupt)。你还可以使用 UI 检查执行中任何点的图状态。

![image](https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/static-interrupt.png?fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=5aa4e7cea2ab147cef5b4e210dd6c4a1)

***

编辑此页面在 [GitHub 上编辑](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/interrupts.mdx)或[提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。

通过 MCP 为 Claude、VSCode 等[连接这些文档](/use-these-docs)以获得实时答案。