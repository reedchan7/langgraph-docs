<!--
  LangGraph 官方文档 · 中文翻译版
  标题：可观测性 (Observability)
  原文：https://docs.langchain.com/oss/python/langgraph/observability
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

# LangSmith 可观测性

追踪是指应用从输入到输出所采取的一系列步骤。每个单独的步骤都由一个运行 (Run) 表示。你可以使用 [LangSmith](https://smith.langchain.com/) 来可视化这些执行步骤。要使用它，[为你的应用启用追踪](/langsmith/trace-with-langgraph)。这使你能够执行以下操作：

* [调试本地运行的应用](/langsmith/observability-studio#debug-langsmith-traces)。
* [评估应用性能](/oss/python/langchain/evals)。
* [监控应用](/langsmith/dashboards)。

## 先决条件

在开始之前，请确保你具有以下内容：

* **LangSmith 账户**：在 [smith.langchain.com](https://smith.langchain.com) 注册（免费）或登录。
* **LangSmith API 密钥**：遵循[创建 API 密钥](/langsmith/create-account-api-key#create-an-api-key)指南。

## 启用追踪

要为你的应用启用追踪，请设置以下环境变量：

```python  theme={null}
export LANGSMITH_TRACING=true
export LANGSMITH_API_KEY=<your-api-key>
```

默认情况下，追踪将记录到名称为 `default` 的项目。要配置自定义项目名称，请参阅[记录到项目](#log-to-a-project)。

有关更多信息，请参阅[使用 LangGraph 进行追踪](/langsmith/trace-with-langgraph)。

## 选择性追踪

你可以选择使用 LangSmith 的 `tracing_context` 上下文管理器来追踪特定的调用或应用的部分：

```python  theme={null}
import langsmith as ls

# 这将被追踪
with ls.tracing_context(enabled=True):
    agent.invoke({"messages": [{"role": "user", "content": "Send a test email to alice@example.com"}]})

# 这将不被追踪（如果未设置 LANGSMITH_TRACING）
agent.invoke({"messages": [{"role": "user", "content": "Send another email"}]})
```

## 记录到项目

<Accordion title="静态">
  你可以通过设置 `LANGSMITH_PROJECT` 环境变量为整个应用设置自定义项目名称：

  ```bash  theme={null}
  export LANGSMITH_PROJECT=my-agent-project
  ```
</Accordion>

<Accordion title="动态">
  你可以为特定操作以编程方式设置项目名称：

  ```python  theme={null}
  import langsmith as ls

  with ls.tracing_context(project_name="email-agent-test", enabled=True):
      response = agent.invoke({
          "messages": [{"role": "user", "content": "Send a welcome email"}]
      })
  ```
</Accordion>

## 向追踪添加元数据

你可以使用自定义元数据和标签来注释你的追踪：

```python  theme={null}
response = agent.invoke(
    {"messages": [{"role": "user", "content": "Send a welcome email"}]},
    config={
        "tags": ["production", "email-assistant", "v1.0"],
        "metadata": {
            "user_id": "user_123",
            "session_id": "session_456",
            "environment": "production"
        }
    }
)
```

`tracing_context` 也接受标签和元数据进行细粒度控制：

```python  theme={null}
with ls.tracing_context(
    project_name="email-agent-test",
    enabled=True,
    tags=["production", "email-assistant", "v1.0"],
    metadata={"user_id": "user_123", "session_id": "session_456", "environment": "production"}):
    response = agent.invoke(
        {"messages": [{"role": "user", "content": "Send a welcome email"}]}
    )
```

这个自定义元数据和标签将附加到 LangSmith 中的追踪。

<Tip>
  要了解如何使用追踪来调试、评估和监控你的智能体，请参阅 [LangSmith 文档](/langsmith/home)。
</Tip>

## 使用匿名化器防止在追踪中记录敏感数据

你可能希望屏蔽敏感数据以防止其被记录到 LangSmith。你可以创建[匿名化器](/langsmith/mask-inputs-outputs#rule-based-masking-of-inputs-and-outputs)并使用配置将其应用于你的图。此示例将从发送到 LangSmith 的追踪中编辑任何与社会保障号格式 XXX-XX-XXXX 匹配的内容。

```python Python theme={null}
from langchain_core.tracers.langchain import LangChainTracer
from langgraph.graph import StateGraph, MessagesState
from langsmith import Client
from langsmith.anonymizer import create_anonymizer

anonymizer = create_anonymizer([
    # 匹配 SSN
    { "pattern": r"\b\d{3}-?\d{2}-?\d{4}\b", "replace": "<ssn>" }
])

tracer_client = Client(anonymizer=anonymizer)
tracer = LangChainTracer(client=tracer_client)
# 定义图
graph = (
    StateGraph(MessagesState)
    ...
    .compile()
    .with_config({'callbacks': [tracer]})
)
```

***

<Callout icon="edit">
  [在 GitHub 上编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/observability.mdx)或[报告问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 将这些文档连接到 Claude、VSCode 等](/use-these-docs)以获得实时答案。
</Callout>