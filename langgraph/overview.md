<!--
  LangGraph 官方文档 · 中文翻译版
  标题：LangGraph 概览
  原文：https://docs.langchain.com/oss/python/langgraph/overview
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

## 文档索引

> 在以下位置获取完整的文档索引：https://docs.langchain.com/llms.txt
> 使用此文件在进一步探索之前了解所有可用页面。

# LangGraph 概览

> 使用 LangGraph 获得控制权，设计可靠处理复杂任务的智能体 (Agent)

LangGraph 是一个低级编排框架和运行时，由多家塑造智能体未来的公司信任（包括 Klarna、Replit、Elastic 等），用于构建、管理和部署长期运行的有状态智能体 (Agent)。

LangGraph 非常低级，完全专注于智能体 (Agent) **编排**。在使用 LangGraph 之前，我们建议您先熟悉一些用于构建智能体的组件，从 [模型](/oss/python/langchain/models) 和 [工具](/oss/python/langchain/tools) 开始。

我们会在整个文档中经常使用 [LangChain](/oss/python/langchain/overview) 组件来集成模型和工具，但您不需要使用 LangChain 来使用 LangGraph。如果您刚刚开始使用智能体或想要更高级别的抽象，我们建议您使用 LangChain 的 [智能体](/oss/python/langchain/agents)，它为常见的 LLM 和工具调用循环提供预构建的架构。

LangGraph 专注于对智能体编排很重要的基础能力：持久执行 (Durable Execution)、流式输出 (Streaming)、人工介入 (Human-in-the-loop) 等。

## 安装

<CodeGroup>
  ```bash pip theme={null}
  pip install -U langgraph
  ```

  ```bash uv theme={null}
  uv add langgraph
  ```
</CodeGroup>

然后，创建一个简单的 hello world 示例：

```python  theme={null}
from langgraph.graph import StateGraph, MessagesState, START, END

def mock_llm(state: MessagesState):
    return {"messages": [{"role": "ai", "content": "hello world"}]}

graph = StateGraph(MessagesState)
graph.add_node(mock_llm)
graph.add_edge(START, "mock_llm")
graph.add_edge("mock_llm", END)
graph = graph.compile()

graph.invoke({"messages": [{"role": "user", "content": "hi!"}]})
```

## 核心优势

LangGraph 为*任何*长期运行的有状态工作流或智能体 (Agent) 提供低级支持基础设施。LangGraph 不抽象提示或架构，并提供以下核心优势：

* [持久执行 (Durable Execution)](/oss/python/langgraph/durable-execution)：构建可以持久化处理故障并可以长期运行的智能体，从中断处恢复。
* [人工介入 (Human-in-the-loop)](/oss/python/langgraph/interrupts)：通过在任何位置检查和修改智能体状态来纳入人工监督。
* [综合记忆](/oss/python/concepts/memory)：创建具有进行中推理的短期工作记忆和跨会话长期记忆的有状态智能体。
* [使用 LangSmith 调试](/langsmith/home)：通过追踪执行路径、捕获状态转换和提供详细运行时指标的可视化工具，深入了解复杂智能体行为。
* [生产就绪部署](/langsmith/deployments)：使用为处理有状态长期运行工作流的独特挑战而设计的可扩展基础设施，自信地部署复杂的智能体系统。

## LangGraph 生态

虽然 LangGraph 可以独立使用，但它也可以与任何 LangChain 产品无缝集成，为开发人员提供一整套用于构建智能体的工具。要改进您的 LLM 应用程序开发，请将 LangGraph 与以下工具配对：

<Columns cols={1}>
  <Card title="LangSmith" icon="chart-line" href="http://www.langchain.com/langsmith" arrow cta="Learn more">
    在一个位置追踪请求、评估输出和监控部署。使用 LangGraph 进行本地原型设计，然后通过集成的可观测性和评估转移到生产环境，以构建更可靠的智能体系统。
  </Card>

  <Card title="LangSmith Agent Server" icon="server" href="/langsmith/agent-server" arrow cta="Learn more">
    使用为长期运行的有状态工作流设计的专用部署平台，轻松部署和扩展智能体。发现、重用、配置和跨团队共享智能体——并使用 Studio 中的可视化原型设计快速迭代。
  </Card>

  <Card title="LangChain" icon="link" href="/oss/python/langchain/overview" arrow cta="Learn more">
    提供集成和可组合组件以简化 LLM 应用程序开发。包含构建在 LangGraph 之上的智能体抽象。
  </Card>
</Columns>

## 致谢

LangGraph 受到 [Pregel](https://research.google/pubs/pub37252/) 和 [Apache Beam](https://beam.apache.org/) 的启发。公共接口从 [NetworkX](https://networkx.org/documentation/latest/) 获得灵感。LangGraph 由 LangChain Inc（LangChain 的创建者）构建，但可以在没有 LangChain 的情况下使用。

***

<Callout icon="edit">
  在 GitHub 上 [编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/overview.mdx) 或 [提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  通过 MCP [连接这些文档](/use-these-docs) 到 Claude、VSCode 等以获得实时答案。
</Callout>