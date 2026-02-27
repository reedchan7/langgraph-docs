<!--
  LangGraph 官方文档 · 中文翻译版
  标题：产品框架对比
  原文：https://docs.langchain.com/oss/python/concepts/products
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

## 框架、运行时和工具

> 了解 LangChain、LangGraph 和 Deep Agents 之间的区别以及何时使用各个框架

<div class="products-page">
  LangChain 维护多个开源包来帮助你构建智能体。每个包在智能体开发栈中有不同的用途。理解 [智能体框架](#智能体框架-like-langchain)、[智能体运行时](#智能体运行时-like-langgraph) 和 [智能体工具](#智能体工具-like-the-deep-agents-sdk) 之间的区别有助于你为自己的需求选择合适的工具。

  <table>
    <thead>
      <tr>
        <th />

        <th>框架</th>
        <th>运行时</th>
        <th>工具</th>
      </tr>
    </thead>

    <tbody>
      <tr>
        <td>价值增加</td>
        <td class="tdlist"><ul><li>抽象层</li><li>集成</li></ul></td>
        <td class="tdlist"><ul><li>持久执行 (Durable Execution)</li><li>流式输出 (Streaming)</li><li>人工介入 (HITL)</li><li>持久化 (Persistence)</li></ul></td>
        <td class="tdlist"><ul><li>预定义工具</li><li>提示词</li><li>子智能体</li></ul></td>
      </tr>

      <tr>
        <td>何时使用</td>
        <td class="tdlist"><ul><li>快速开始</li><li>标准化团队构建方式</li></ul></td>
        <td class="tdlist"><ul><li>低级控制</li><li>长时间运行的有状态工作流和智能体</li></ul></td>
        <td class="tdlist"><ul><li>更自主的智能体</li><li>面对复杂、非确定性任务的智能体</li></ul></td>
      </tr>

      <tr>
        <td>选项</td>
        <td class="tdlist"><ul><li>LangChain</li><li>Vercel 的 AI SDK</li><li>CrewAI</li><li>OpenAI Agents SDK</li><li>Google ADK</li><li>LlamaIndex</li></ul></td>
        <td class="tdlist"><ul><li>LangGraph</li><li>Temporal</li><li>Inngest</li></ul></td>
        <td class="tdlist"><ul><li>Deep Agents SDK</li><li>Claude Agent SDK</li><li>Manus</li></ul></td>
      </tr>
    </tbody>
  </table>

  ## 智能体框架（如 LangChain）

  智能体框架提供了抽象层，使得使用 LLM 进行开发时更容易上手。

  [LangChain](/oss/python/langchain/overview) 是一个智能体框架，它提供了结构化内容块、智能体循环和中间件等抽象。

  LangChain 的抽象设计既易于上手，又能为高级用例提供足够的灵活性。

  虽然 LangChain 构建在 [LangGraph](/oss/python/langgraph/overview) 之上，但你无需了解 LangGraph 就能使用 LangChain。

  其他智能体框架示例包括 [Vercel 的 AI SDK](https://ai-sdk.dev/docs/introduction)、[CrewAI](https://www.crewai.com/)、[OpenAI Agents SDK](https://openai.github.io/openai-agents-python/)、[Google ADK](https://google.github.io/adk-docs/)、[LlamaIndex](https://www.llamaindex.ai/) 等。

  ### 何时使用 LangChain

  在以下情况下使用 LangChain：

  * 你想快速构建智能体和自主应用程序。
  * 你需要用于模型、工具和智能体循环的标准抽象。
  * 你想要一个易于使用但仍然提供灵活性的框架。
  * 你正在构建没有复杂编排需求的直观智能体应用程序。

  ## 智能体运行时（如 LangGraph）

  智能体运行时提供了在生产环境中运行智能体的工具。
  支持的工具可能包括：

  * **持久执行 (Durable Execution)**：智能体通过故障而持久化，能够运行较长时间，从中断处恢复。
  * **流式输出 (Streaming)**：支持工作流和响应的流式输出。
  * **人工介入 (Human-in-the-loop)**：通过检查和修改智能体状态来纳入人工监督。
  * **持久化 (Persistence)**：线程级和跨线程的状态管理持久化。
  * **低级控制**：直接控制智能体编排，无需高级抽象。

  [LangGraph](/oss/python/langgraph/overview) 是一个用于构建、管理和部署长时间运行的有状态智能体的低级编排框架和运行时。

  智能体框架通常是更高级的，运行在智能体运行时之上。
  例如，LangChain 1.0 构建在 LangGraph 之上。

  其他智能体运行时示例包括 [Temporal](https://temporal.io/)、[Inngest](https://www.inngest.com/) 和其他持久执行引擎。

  ### 何时使用 LangGraph

  在以下情况下使用 LangGraph：

  * 你需要对智能体编排的精细化、低级控制。
  * 你需要长时间运行的有状态智能体的持久执行。
  * 你正在构建结合确定性步骤和智能体步骤的复杂工作流。
  * 你需要用于智能体部署的生产就绪基础设施。

  ## 智能体工具（如 Deep Agents SDK）

  智能体工具是富有观点的智能体框架，开箱即用，配备内置工具和功能，使构建复杂、长时间运行的智能体变得更容易。
  支持的工具可能包括：

  * **规划功能**：通过待办事项列表跟踪多个任务。
  * **任务委派**：委派工作并通过子智能体保持上下文清晰。
  * **文件系统**：对不同可插拔存储后端上的文件进行读写访问。
  * **令牌管理**：对话历史总结和大型工具结果驱逐。

  [Deep Agents SDK](/oss/python/deepagents/overview) 构建在 LangGraph 之上，并添加了规划功能、用于上下文管理的文件系统、生成子智能体的能力等。
  DeepAgents 为需要规划和分解的复杂多步任务而设计。
  示例任务包括在状态中处理搜索结果、脚本和其他工件。

  其他智能体工具示例包括 [Claude Agent SDK](https://platform.claude.com/docs/en/agent-sdk/overview)、[Manus](https://manus.im/) 和其他编码 CLI。

  ### 何时使用 Deep Agents SDK

  在以下情况下使用 [Deep Agents SDK](/oss/python/deepagents/overview)：

  * 你正在构建运行较长时间的智能体。
  * 你正在构建需要处理复杂多步任务的智能体。
  * 你想使用预定义工具，例如文件系统操作、bash 执行和自动化上下文工程。
  * 你想使用预定义提示词和子智能体。

  ## 功能对比

  虽然你可以使用 LangChain、LangGraph 和 Deep Agents 完成类似的任务，但整合它们的级别不同：

  | 功能           | LangChain                                                               | LangGraph                                                                   | Deep Agents                                                                  |
  | -------------- | ----------------------------------------------------------------------- | --------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
  | 短期记忆 | [短期记忆](/oss/python/langchain/short-term-memory)            | [短期记忆](/oss/python/langgraph/add-memory#add-short-term-memory) | [`StateBackend`](/oss/python/deepagents/backends#statebackend-ephemeral)     |
  | 长期记忆  | [长期记忆](/oss/python/langchain/long-term-memory)              | [长期记忆](/oss/python/langgraph/add-memory#add-long-term-memory)   | [长期记忆](/oss/python/deepagents/long-term-memory)                  |
  | 技能            | [多智能体技能](/oss/python/langchain/multi-agent/skills)          | -                                                                           | [技能](/oss/python/deepagents/skills)                                      |
  | 子智能体         | [多智能体子智能体](/oss/python/langchain/multi-agent/subagents)    | [子图 (Subgraph)](/oss/python/langgraph/use-subgraphs)                            | [子智能体](/oss/python/deepagents/subagents)                                |
  | 人工介入 | [人工介入中间件](/oss/python/langchain/human-in-the-loop) | [中断 (Interrupt)](/oss/python/langgraph/interrupts)                              | [`interrupt_on` 参数](/oss/python/deepagents/harness#human-in-the-loop) |
  | 流式输出         | [智能体流式输出](/oss/python/langchain/streaming/overview)             | [流式输出](/oss/python/langgraph/streaming)                                | [流式输出](/oss/python/deepagents/harness#streaming)                        |

  ## 了解更多

  * [LangChain 概览](/oss/python/langchain/overview)
  * [LangGraph 概览](/oss/python/langgraph/overview)
  * [Deep Agents 概览](/oss/python/deepagents/overview)
</div>

***

<Callout icon="edit">
  [在 GitHub 上编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/concepts/products.mdx) 或 [提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 将这些文档连接](/use-these-docs) 到 Claude、VSCode 等以获取实时答案。
</Callout>