<!--
  LangGraph 官方文档 · 中文翻译版
  标题：v1 新特性
  原文：https://docs.langchain.com/oss/python/releases/langgraph-v1
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

## LangGraph v1 新特性

**LangGraph v1 是一个以稳定性为中心的智能体运行时发布版本。** 它保持核心图 API 和执行模型不变，同时改进了类型安全性、文档和开发者人体工学。

它被设计为与 [LangChain v1](/oss/python/releases/langchain-v1) 配合使用（其 `create_agent` 建立在 LangGraph 之上），以便您可以从高级别开始，在需要时下降到精细控制。

<CardGroup cols={1}>
  <Card title="稳定的核心 API" icon="sitemap">
    图基元（状态、节点、边）和执行/运行时模型保持不变，使升级变得简单明了。
  </Card>

  <Card title="默认可靠性" icon="database">
    具有检查点、持久化、流式输出和人工介入的持久执行继续是一流的功能。
  </Card>

  <Card title="与 LangChain v1 无缝协作" icon="link">
    LangChain 的 `create_agent` 运行在 LangGraph 上。使用 LangChain 快速开始；使用 LangGraph 进行自定义编排。
  </Card>
</CardGroup>

要升级，

<CodeGroup>
  ```bash pip theme={null}
  pip install -U langgraph
  ```

  ```bash uv theme={null}
  uv add langgraph
  ```
</CodeGroup>

## `create_react_agent` 弃用

LangGraph 的 [`create_react_agent`](https://reference.langchain.com/python/langchain-classic/agents/react/agent/create_react_agent) 预建组件已弃用，取而代之的是 LangChain 的 [`create_agent`](https://reference.langchain.com/python/langchain/agents/factory/create_agent)。它提供了更简单的界面，并通过引入中间件提供了更高的定制潜力。

* 有关新的 [`create_agent`](https://reference.langchain.com/python/langchain/agents/factory/create_agent) API 的信息，请参阅 [LangChain v1 发布说明](/oss/python/releases/langchain-v1#create-agent)。
* 有关从 [`create_react_agent`](https://reference.langchain.com/python/langchain-classic/agents/react/agent/create_react_agent) 迁移到 [`create_agent`](https://reference.langchain.com/python/langchain/agents/factory/create_agent) 的信息，请参阅 [LangChain v1 迁移指南](/oss/python/migrate/langchain-v1#create-agent)。

## 报告问题

请在 [GitHub](https://github.com/langchain-ai/langgraph/issues) 上报告任何在 1.0 中发现的问题，使用 [`'v1'` 标签](https://github.com/langchain-ai/langgraph/issues?q=state%3Aopen%20label%3Av1)。

## 其他资源

<CardGroup cols={3}>
  <Card title="LangGraph 1.0" icon="rocket" href="https://blog.langchain.com/langchain-langchain-1-0-alpha-releases/">
    阅读公告
  </Card>

  <Card title="概述" icon="book" href="/oss/python/langgraph/overview" arrow>
    什么是 LangGraph 以及何时使用它
  </Card>

  <Card title="图 API (Graph API)" icon="sitemap" href="/oss/python/langgraph/graph-api" arrow>
    使用状态、节点和边构建图
  </Card>

  <Card title="LangChain 智能体" icon="robot" href="/oss/python/langchain/agents" arrow>
    建立在 LangGraph 之上的高级智能体
  </Card>

  <Card title="迁移指南" icon="arrows-exchange" href="/oss/python/migrate/langgraph-v1" arrow>
    如何迁移到 LangGraph v1
  </Card>

  <Card title="GitHub" icon="brand-github" href="https://github.com/langchain-ai/langgraph">
    报告问题或贡献代码
  </Card>
</CardGroup>

## 另请参阅

* [版本控制](/oss/python/versioning) – 理解版本号
* [发布政策](/oss/python/release-policy) – 详细发布政策

***

<Callout icon="edit">
  [在 GitHub 上编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/python/releases/langgraph-v1.mdx) 或 [提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 将这些文档](/use-these-docs)连接到 Claude、VSCode 等，以获得实时答案。
</Callout>