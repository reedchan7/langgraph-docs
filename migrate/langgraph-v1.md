<!--
  LangGraph 官方文档 · 中文翻译版
  标题：迁移指南 v1
  原文：https://docs.langchain.com/oss/python/migrate/langgraph-v1
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

# LangGraph v1 迁移指南

## 文档索引
在以下链接获取完整文档索引：https://docs.langchain.com/llms.txt
使用此文件来发现所有可用页面，然后进一步探索。

# LangGraph v1 迁移指南

本指南概述了 LangGraph v1 中的变更以及如何从之前的版本迁移。有关变更的高级概述，请参见[新增功能](/oss/python/releases/langgraph-v1)页面。

要升级：

<CodeGroup>
  ```bash pip theme={null}
  pip install -U langgraph langchain-core
  ```

  ```bash uv theme={null}
  uv add langgraph langchain-core
  ```
</CodeGroup>

## 变更摘要

LangGraph v1 在很大程度上与之前的版本向后兼容。主要变更是弃用了 [`create_react_agent`](https://reference.langchain.com/python/langchain-classic/agents/react/agent/create_react_agent)，改为使用 LangChain 的新 [`create_agent`](https://reference.langchain.com/python/langchain/agents/factory/create_agent) 函数。

## 弃用项

下表列出了 LangGraph v1 中所有弃用的项：

| 弃用项                                    | 替代方案                                                                                                                                                                                                 |
| ------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `create_react_agent`                       | [`langchain.agents.create_agent`](https://reference.langchain.com/python/langchain/agents/factory/create_agent)                                                                                         |
| `AgentState`                               | [`langchain.agents.AgentState`](https://reference.langchain.com/python/langchain/agents/middleware/types/AgentState)                                                                                    |
| `AgentStatePydantic`                       | `langchain.agents.AgentState`（不再使用 pydantic 状态）                                                                                                                                                   |
| `AgentStateWithStructuredResponse`         | `langchain.agents.AgentState`                                                                                                                                                                            |
| `AgentStateWithStructuredResponsePydantic` | `langchain.agents.AgentState`（不再使用 pydantic 状态）                                                                                                                                                   |
| `HumanInterruptConfig`                     | `langchain.agents.middleware.human_in_the_loop.InterruptOnConfig`                                                                                                                                        |
| `ActionRequest`                            | `langchain.agents.middleware.human_in_the_loop.InterruptOnConfig`                                                                                                                                        |
| `HumanInterrupt`                           | `langchain.agents.middleware.human_in_the_loop.HITLRequest`                                                                                                                                               |
| `ValidationNode`                           | 使用 [`create_agent`](https://reference.langchain.com/python/langchain/agents/factory/create_agent) 时工具会自动验证输入                                                                              |
| `MessageGraph`                             | [`StateGraph`](https://reference.langchain.com/python/langgraph/graph/state/StateGraph)（带有 `messages` 键），如同 [`create_agent`](https://reference.langchain.com/python/langchain/agents/factory/create_agent) 提供的那样 |

## `create_react_agent` → `create_agent`

LangGraph v1 弃用了 [`create_react_agent`](https://reference.langchain.com/python/langchain-classic/agents/react/agent/create_react_agent) 预构建函数。请使用 LangChain 的 [`create_agent`](https://reference.langchain.com/python/langchain/agents/factory/create_agent)，它在 LangGraph 上运行并添加了灵活的中间件系统。

有关详情，请参见 LangChain v1 文档：

* [发布说明](/oss/python/releases/langchain-v1#createagent)
* [迁移指南](/oss/python/migrate/langchain-v1#migrate-to-create_agent)

<CodeGroup>
  ```python v1 (new) theme={null}
  from langchain.agents import create_agent

  agent = create_agent(  # [!code highlight]
      model,
      tools,
      system_prompt="You are a helpful assistant.",
  )
  ```

  ```python v0 (old) theme={null}
  from langgraph.prebuilt import create_react_agent

  agent = create_react_agent(  # [!code highlight]
      model,
      tools,
      prompt="You are a helpful assistant.",  # [!code highlight]
  )
  ```
</CodeGroup>

## 破坏性变更

### 停止支持 Python 3.9

所有 LangChain 包现在需要 **Python 3.10 或更高版本**。Python 3.9 已在 2025 年 10 月[生命周期结束](https://devguide.python.org/versions/)。

***

<Callout icon="edit">
  在 GitHub 上[编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/python/migrate/langgraph-v1.mdx)或[提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  通过 MCP 将[这些文档](/use-these-docs)连接到 Claude、VSCode 等，获得实时答案。
</Callout>