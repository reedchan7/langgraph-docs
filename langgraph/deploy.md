<!--
  LangGraph 官方文档 · 中文翻译版
  标题：部署 (Deploy)
  原文：https://docs.langchain.com/oss/python/langgraph/deploy
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

# LangSmith 部署

本指南向您展示如何将您的智能体部署到 **[LangSmith Cloud](/langsmith/deploy-to-cloud)**，一个为智能体工作负载设计的完全托管托管平台。通过 Cloud 部署，您可以直接从 GitHub 仓库部署——LangSmith 处理基础设施、扩展和运维问题。

传统托管平台是为无状态、短期的网络应用程序构建的。LangSmith Cloud **专为需要持久状态和后台执行的有状态、长期运行的智能体设计**。

<Tip>
  LangSmith 提供了超越 Cloud 的多种部署选项，包括使用 [控制平面（混合/自托管）](/langsmith/deploy-with-control-plane) 或作为 [独立服务器](/langsmith/deploy-standalone-server) 进行部署。有关更多信息，请参阅 [部署概览](/langsmith/deployments)。
</Tip>

## 前置条件

在开始之前，请确保您拥有以下内容：

* 一个 [GitHub 账户](https://github.com/)
* 一个 [LangSmith 账户](https://smith.langchain.com/)（免费注册）

## 部署您的智能体

### 1. 在 GitHub 上创建仓库

您的应用程序代码必须位于 GitHub 仓库中才能在 LangSmith 上部署。支持公开和私有仓库。对于此快速入门，首先按照 [本地服务器设置指南](/oss/python/langgraph/studio#setup-local-agent-server) 确保您的应用程序与 LangGraph 兼容。然后，将您的代码推送到仓库。

### 2. 部署到 LangSmith

<Steps>
  <Step title="导航到 LangSmith 部署">
    登录 [LangSmith](https://smith.langchain.com/)。在左侧边栏中，选择 **Deployments**（部署）。
  </Step>

  <Step title="创建新部署">
    点击 **+ New Deployment**（+ 新建部署）按钮。一个窗格将打开，您可以在其中填写必填字段。
  </Step>

  <Step title="链接仓库">
    如果您是首次用户或添加以前未连接过的私有仓库，请点击 **Add new account**（添加新账户）按钮并按照说明连接您的 GitHub 账户。
  </Step>

  <Step title="部署仓库">
    选择您应用程序的仓库。点击 **Submit**（提交）进行部署。这可能需要约 15 分钟才能完成。您可以在 **Deployment details**（部署详情）视图中检查状态。
  </Step>
</Steps>

### 3. 在 Studio 中测试您的应用程序

部署应用程序后：

1. 选择您刚刚创建的部署以查看更多详情。
2. 点击右上角的 **Studio** 按钮。Studio 将打开以显示您的图。

### 4. 获取您部署的 API URL

1. 在 LangGraph 的 **Deployment details**（部署详情）视图中，点击 **API URL** 将其复制到剪贴板。
2. 点击 `URL` 将其复制到剪贴板。

### 5. 测试 API

您现在可以测试 API：

<Tabs>
  <Tab title="Python">
    1. 安装 LangGraph SDK：

    ```shell  theme={null}
    pip install langgraph-sdk
    ```

    2. 向智能体发送消息：

    ```python  theme={null}
    from langgraph_sdk import get_sync_client # 或 get_client 用于异步

    client = get_sync_client(url="your-deployment-url", api_key="your-langsmith-api-key")

    for chunk in client.runs.stream(
        None,    # 无线程运行
        "agent", # 智能体的名称。在 langgraph.json 中定义。
        input={
            "messages": [{
                "role": "human",
                "content": "What is LangGraph?",
            }],
        },
        stream_mode="updates",
    ):
        print(f"Receiving new event of type: {chunk.event}...")
        print(chunk.data)
        print("\n\n")
    ```
  </Tab>

  <Tab title="Rest API">
    ```bash  theme={null}
    curl -s --request POST \
        --url <DEPLOYMENT_URL>/runs/stream \
        --header 'Content-Type: application/json' \
        --header "X-Api-Key: <LANGSMITH API KEY> \
        --data "{
            \"assistant_id\": \"agent\", `# 智能体的名称。在 langgraph.json 中定义。`
            \"input\": {
                \"messages\": [
                    {
                        \"role\": \"human\",
                        \"content\": \"What is LangGraph?\"
                    }
                ]
            },
            \"stream_mode\": \"updates\"
        }"
    ```
  </Tab>
</Tabs>

***

<Callout icon="edit">
  [在 GitHub 上编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/deploy.mdx) 或 [提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 连接这些文档](/use-these-docs) 到 Claude、VSCode 等，获取实时答案。
</Callout>