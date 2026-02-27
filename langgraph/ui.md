<!--
  LangGraph 官方文档 · 中文翻译版
  标题：Agent Chat UI
  原文：https://docs.langchain.com/oss/python/langgraph/ui
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

# 智能体聊天 UI

[智能体聊天 UI](https://github.com/langchain-ai/agent-chat-ui) 是一个 Next.js 应用程序，为与任何 LangChain 智能体 (Agent) 交互提供对话界面。它支持实时聊天、工具可视化以及时间旅行调试和状态分叉等高级功能。智能体聊天 UI 与使用 [`create_agent`](../langchain/agents) 创建的智能体 (Agent) 无缝配合，以最少的设置为你的智能体 (Agent) 提供交互式体验，无论是在本地运行还是在已部署的环境中运行（例如 [LangSmith](/langsmith/home)）。

智能体聊天 UI 是开源的，可以根据你的应用程序需求进行自定义。

<Frame>
  <iframe className="w-full aspect-video rounded-xl" src="https://www.youtube.com/embed/lInrwVnZ83o?si=Uw66mPtCERJm0EjU" title="Agent Chat UI" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowFullScreen />
</Frame>

<Tip>
  你可以在智能体聊天 UI 中使用生成式 UI。有关更多信息，请参阅 [使用 LangGraph 实现生成式用户界面](/langsmith/generative-ui-react)。
</Tip>

### 快速开始

开始使用的最快方式是使用托管版本：

1. **访问 [智能体聊天 UI](https://agentchat.vercel.app)**
2. **连接你的智能体 (Agent)** 输入你的部署 URL 或本地服务器地址
3. **开始聊天** - UI 将自动检测并渲染工具调用和中断 (Interrupt)

### 本地开发

如需自定义或本地开发，你可以在本地运行智能体聊天 UI：

<CodeGroup>
  ```bash 使用 npx theme={null}
  # 创建一个新的智能体聊天 UI 项目
  npx create-agent-chat-app --project-name my-chat-ui
  cd my-chat-ui

  # 安装依赖并启动
  pnpm install
  pnpm dev
  ```

  ```bash 克隆仓库 theme={null}
  # 克隆仓库
  git clone https://github.com/langchain-ai/agent-chat-ui.git
  cd agent-chat-ui

  # 安装依赖并启动
  pnpm install
  pnpm dev
  ```
</CodeGroup>

### 连接到你的智能体 (Agent)

智能体聊天 UI 可以连接到 [本地](/oss/python/langgraph/studio#setup-local-agent-server) 和 [已部署的智能体 (Agent)](/oss/python/langgraph/deploy)。

启动智能体聊天 UI 后，你需要配置它以连接到你的智能体 (Agent)：

1. **图 ID (Graph ID)**：输入你的图名称（在 `langgraph.json` 文件的 `graphs` 下找到）
2. **部署 URL (Deployment URL)**：你的智能体 (Agent) 服务器的端点（例如本地开发的 `http://localhost:2024`，或你已部署的智能体 (Agent) 的 URL）
3. **LangSmith API 密钥（可选）**：添加你的 LangSmith API 密钥（如果使用本地智能体 (Agent) 服务器则不需要）

配置完成后，智能体聊天 UI 将自动获取并显示来自你的智能体 (Agent) 的任何中断 (Interrupt) 线程 (Thread)。

<Tip>
  智能体聊天 UI 内置了渲染工具调用和工具结果消息的支持。要自定义显示的消息，请参阅 [隐藏聊天中的消息](https://github.com/langchain-ai/agent-chat-ui?tab=readme-ov-file#hiding-messages-in-the-chat)。
</Tip>

***

<Callout icon="edit">
  [在 GitHub 上编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/ui.mdx) 或 [提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 连接这些文档](/use-these-docs)到 Claude、VSCode 等获得实时答案。
</Callout>