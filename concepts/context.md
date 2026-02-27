<!--
  LangGraph 官方文档 · 中文翻译版
  标题：上下文概览 (Context)
  原文：https://docs.langchain.com/oss/python/concepts/context
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

# 上下文概览

**上下文工程 (Context Engineering)** 是构建动态系统的实践，这些系统提供正确的信息和工具，采用正确的格式，使得 AI 应用能够完成任务。上下文可以沿着两个关键维度来表征：

1. 按**可变性 (Mutability)**：

* **静态上下文 (Static context)**：不可变数据，在执行期间不会改变（例如，用户元数据、数据库连接、工具）
* **动态上下文 (Dynamic context)**：可变数据，随着应用运行而演变（例如，对话历史、中间结果、工具调用观察）

2. 按**生命周期 (Lifetime)**：

* **运行时上下文 (Runtime context)**：作用域限于单次运行或调用的数据
* **跨对话上下文 (Cross-conversation context)**：跨越多个对话或会话持久存在的数据

<Tip>
  运行时上下文指的是本地上下文：代码运行所需的数据和依赖项。它**不**指：

  * LLM 上下文，即传入 LLM 提示的数据。
  * "上下文窗口 (Context window)"，即可以传入 LLM 的最大令牌数。

  运行时上下文是一种依赖注入形式，可用于优化 LLM 上下文。它允许在运行时向你的工具和节点提供依赖项（如数据库连接、用户 ID 或 API 客户端），而不是硬编码它们。例如，你可以使用运行时上下文中的用户元数据来获取用户偏好设置，并将其反馈到上下文窗口中。
</Tip>

LangGraph 提供三种管理上下文的方式，结合了可变性和生命周期维度：

| 上下文类型 | 描述 | 可变性 | 生命周期 | 访问方法 |
| --- | --- | --- | --- | --- |
| [**静态运行时上下文**](#static-runtime-context) | 在启动时传入的用户元数据、工具、数据库连接 | 静态 | 单次运行 | `context` 参数到 `invoke`/`stream` |
| [**动态运行时上下文（状态）**](#dynamic-runtime-context-state) | 在单次运行期间演变的可变数据 | 动态 | 单次运行 | LangGraph 状态对象 |
| [**动态跨对话上下文（存储）**](#dynamic-cross-conversation-context-store) | 跨对话共享的持久数据 | 动态 | 跨对话 | LangGraph 存储 |

## 静态运行时上下文

**静态运行时上下文**代表不可变的数据，如用户元数据、工具和数据库连接，这些数据通过 `invoke`/`stream` 的 `context` 参数在运行开始时传入应用。此数据在执行期间不会改变。

```python  theme={null}
@dataclass
class ContextSchema:
    user_name: str

graph.invoke(
    {"messages": [{"role": "user", "content": "hi!"}]},
    context={"user_name": "John Smith"}  # [!code highlight]
)
```

<Tabs>
  <Tab title="智能体 (Agent) 提示">
    ```python  theme={null}
    from dataclasses import dataclass
    from langchain.agents import create_agent
    from langchain.agents.middleware import dynamic_prompt, ModelRequest


    @dataclass
    class ContextSchema:
        user_name: str

    @dynamic_prompt  # [!code highlight]
    def personalized_prompt(request: ModelRequest) -> str:  # [!code highlight]
        user_name = request.runtime.context.user_name
        return f"You are a helpful assistant. Address the user as {user_name}."

    agent = create_agent(
        model="claude-sonnet-4-5-20250929",
        tools=[get_weather],
        middleware=[personalized_prompt],
        context_schema=ContextSchema
    )

    agent.invoke(
        {"messages": [{"role": "user", "content": "what is the weather in sf"}]},
        context=ContextSchema(user_name="John Smith")  # [!code highlight]
    )
    ```

    详见 [智能体](/oss/python/langchain/agents)。
  </Tab>

  <Tab title="工作流节点 (Workflow node)">
    ```python  theme={null}
    from langgraph.runtime import Runtime

    def node(state: State, runtime: Runtime[ContextSchema]):  # [!code highlight]
        user_name = runtime.context.user_name
        ...
    ```

    * 详见 [图 API (Graph API)](/oss/python/langgraph/graph-api#add-runtime-configuration)。
  </Tab>

  <Tab title="在工具中">
    ```python  theme={null}
    from langchain.tools import tool, ToolRuntime

    @tool
    def get_user_email(runtime: ToolRuntime[ContextSchema]) -> str:
        """根据用户 ID 检索用户信息。"""
        # 模拟从数据库获取用户信息
        email = get_user_email_from_db(runtime.context.user_name)  # [!code highlight]
        return email
    ```

    详见 [工具调用指南](/oss/python/langchain/tools#configuration)。
  </Tab>
</Tabs>

<Tip>
  `Runtime` 对象可用于访问静态上下文和其他实用程序，如活动存储和流编写器。
  详见 [`Runtime`](https://reference.langchain.com/python/langgraph/runtime/Runtime) 文档。
</Tip>

<a id="state" />

## 动态运行时上下文

**动态运行时上下文**代表可变数据，可在单次运行期间演变，并通过 LangGraph 状态对象进行管理。这包括对话历史、中间结果和从工具或 LLM 输出派生的值。在 LangGraph 中，状态对象在运行期间充当[短期记忆](/oss/python/concepts/memory)。

<Tabs>
  <Tab title="在智能体中">
    示例展示了如何将状态纳入智能体**提示**中。

    状态也可由智能体的**工具**访问，工具可根据需要读取或更新状态。详见 [工具调用指南](/oss/python/langchain/tools#short-term-memory)。

    ```python  theme={null}
    from langchain.agents import create_agent
    from langchain.agents.middleware import dynamic_prompt, ModelRequest
    from langchain.agents import AgentState


    class CustomState(AgentState):  # [!code highlight]
        user_name: str

    @dynamic_prompt  # [!code highlight]
    def personalized_prompt(request: ModelRequest) -> str:  # [!code highlight]
        user_name = request.state.get("user_name", "User")
        return f"You are a helpful assistant. User's name is {user_name}"

    agent = create_agent(
        model="claude-sonnet-4-5-20250929",
        tools=[...],
        state_schema=CustomState,  # [!code highlight]
        middleware=[personalized_prompt],  # [!code highlight]
    )

    agent.invoke({
        "messages": "hi!",
        "user_name": "John Smith"
    })
    ```
  </Tab>

  <Tab title="在工作流中">
    ```python  theme={null}
    from typing_extensions import TypedDict
    from langchain.messages import AnyMessage
    from langgraph.graph import StateGraph

    class CustomState(TypedDict):  # [!code highlight]
        messages: list[AnyMessage]
        extra_field: int

    def node(state: CustomState):  # [!code highlight]
        messages = state["messages"]
        ...
        return {  # [!code highlight]
            "extra_field": state["extra_field"] + 1  # [!code highlight]
        }

    builder = StateGraph(State)
    builder.add_node(node)
    builder.set_entry_point("node")
    graph = builder.compile()
    ```
  </Tab>
</Tabs>

<Tip>
  **开启记忆**
  请详见 [记忆指南](/oss/python/langgraph/add-memory) 了解更多关于如何启用记忆的详情。这是一个强大的功能，允许你在多次调用中持久化智能体的状态。否则，状态仅限于单次运行。
</Tip>

<a id="store" />

## 动态跨对话上下文

**动态跨对话上下文**代表跨越多个对话或会话的持久、可变数据，通过 LangGraph 存储进行管理。这包括用户档案、偏好设置和历史交互。LangGraph 存储在多次运行中充当[长期记忆](/oss/python/concepts/memory#long-term-memory)。这可用于读取或更新持久事实（例如，用户档案、偏好设置、之前的交互）。

## 了解更多

* [记忆概念概览](/oss/python/concepts/memory)
* [LangChain 中的短期记忆](/oss/python/langchain/short-term-memory)
* [LangGraph 中的记忆](/oss/python/langgraph/add-memory)

***

<Callout icon="edit">
  [在 GitHub 上编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/concepts/context.mdx) 或 [提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 将这些文档连接](/use-these-docs)到 Claude、VSCode 及其他应用，获取实时答案。
</Callout>