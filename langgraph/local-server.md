<!--
  LangGraph 官方文档 · 中文翻译版
  标题：本地服务器 (Local Server)
  原文：https://docs.langchain.com/oss/python/langgraph/local-server
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

# 运行本地服务器

本指南向您展示如何在本地运行 LangGraph 应用程序。

## 前置条件

在开始之前，请确保您具备以下条件：

* [LangSmith](https://smith.langchain.com/settings) 的 API 密钥 - 注册免费

## 1. 安装 LangGraph CLI

<CodeGroup>
  ```bash pip theme={null}
  # Python >= 3.11 is required.
  pip install -U "langgraph-cli[inmem]"
  ```

  ```bash uv theme={null}
  # Python >= 3.11 is required.
  uv add "langgraph-cli[inmem]"
  ```
</CodeGroup>

## 2. 创建 LangGraph 应用程序

从 [`new-langgraph-project-python` 模板](https://github.com/langchain-ai/new-langgraph-project)创建新应用程序。此模板演示了一个单节点 (Node) 应用程序，您可以使用自己的逻辑扩展它。

```shell  theme={null}
langgraph new path/to/your/app --template new-langgraph-project-python
```

<Tip>
  **额外的模板**
  如果您使用 `langgraph new` 但不指定模板，将向您展示交互式菜单，允许您从可用模板列表中进行选择。
</Tip>

## 3. 安装依赖项

在新 LangGraph 应用程序的根目录中，以`编辑`模式安装依赖项，以便服务器使用您的本地更改：

<CodeGroup>
  ```bash pip theme={null}
  cd path/to/your/app
  pip install -e .
  ```

  ```bash uv theme={null}
  cd path/to/your/app
  uv sync
  ```
</CodeGroup>

## 4. 创建 `.env` 文件

您会在新 LangGraph 应用程序的根目录中找到 `.env.example`。在新 LangGraph 应用程序的根目录中创建 `.env` 文件，并将 `.env.example` 文件的内容复制到其中，填入必要的 API 密钥：

```bash  theme={null}
LANGSMITH_API_KEY=lsv2...
```

## 5. 启动智能体 (Agent) 服务器

在本地启动 LangGraph API 服务器：

```shell  theme={null}
langgraph dev
```

示例输出：

```
INFO:langgraph_api.cli:

        欢迎来到

╦  ┌─┐┌┐┌┌─┐╔═╗┬─┐┌─┐┌─┐┬ ┬
║  ├─┤││││ ┬║ ╦├┬┘├─┤├─┘├─┤
╩═╝┴ ┴┘└┘└─┘╚═╝┴└─┴ ┴┴  ┴ ┴

- 🚀 API: http://127.0.0.1:2024
- 🎨 Studio UI: https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024
- 📚 API Docs: http://127.0.0.1:2024/docs

这个内存中服务器设计用于开发和测试。
对于生产使用，请使用 LangSmith 部署。
```

`langgraph dev` 命令以内存中 (in-memory) 模式启动智能体 (Agent) 服务器。此模式适合开发和测试目的。对于生产使用，使用访问持久化 (Persistence) 存储后端的智能体 (Agent) 服务器进行部署。有关更多信息，请参见[平台设置概览](/langsmith/platform-setup)。

## 6. 在 Studio 中测试应用程序

[Studio](/langsmith/studio) 是一个专用的 UI，您可以连接到 LangGraph API 服务器以在本地可视化、与应用程序交互并进行调试。通过访问 `langgraph dev` 命令输出中提供的 URL 来在 Studio 中测试图 (Graph)：

```
>    - LangGraph Studio Web UI: https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024
```

对于在自定义主机/端口上运行的智能体 (Agent) 服务器，更新 URL 中的 `baseUrl` 查询参数。例如，如果您的服务器在 `http://myhost:3000` 上运行：

```
https://smith.langchain.com/studio/?baseUrl=http://myhost:3000
```

<Accordion title="Safari 兼容性">
  对 `--tunnel` 标志使用命令来创建安全隧道，因为 Safari 在连接到本地主机服务器时有限制：

  ```shell  theme={null}
  langgraph dev --tunnel
  ```
</Accordion>

## 7. 测试 API

<Tabs>
  <Tab title="Python SDK (异步)">
    1. 安装 LangGraph Python SDK：
       ```shell  theme={null}
       pip install langgraph-sdk
       ```
    2. 向助手发送消息（无线程 (Thread) 运行）：
       ```python  theme={null}
       from langgraph_sdk import get_client
       import asyncio

       client = get_client(url="http://localhost:2024")

       async def main():
           async for chunk in client.runs.stream(
               None,  # Threadless run
               "agent", # Name of assistant. Defined in langgraph.json.
               input={
               "messages": [{
                   "role": "human",
                   "content": "What is LangGraph?",
                   }],
               },
           ):
               print(f"Receiving new event of type: {chunk.event}...")
               print(chunk.data)
               print("\n\n")

       asyncio.run(main())
       ```
  </Tab>

  <Tab title="Python SDK (同步)">
    1. 安装 LangGraph Python SDK：
       ```shell  theme={null}
       pip install langgraph-sdk
       ```
    2. 向助手发送消息（无线程 (Thread) 运行）：
       ```python  theme={null}
       from langgraph_sdk import get_sync_client

       client = get_sync_client(url="http://localhost:2024")

       for chunk in client.runs.stream(
           None,  # Threadless run
           "agent", # Name of assistant. Defined in langgraph.json.
           input={
               "messages": [{
                   "role": "human",
                   "content": "What is LangGraph?",
               }],
           },
           stream_mode="messages-tuple",
       ):
           print(f"Receiving new event of type: {chunk.event}...")
           print(chunk.data)
           print("\n\n")
       ```
  </Tab>

  <Tab title="Rest API">
    ```bash  theme={null}
    curl -s --request POST \
        --url "http://localhost:2024/runs/stream" \
        --header 'Content-Type: application/json' \
        --data "{
            \"assistant_id\": \"agent\",
            \"input\": {
                \"messages\": [
                    {
                        \"role\": \"human\",
                        \"content\": \"What is LangGraph?\"
                    }
                ]
            },
            \"stream_mode\": \"messages-tuple\"
        }"
    ```
  </Tab>
</Tabs>

## 后续步骤

现在您已有 LangGraph 应用程序在本地运行，通过探索部署和高级功能来进一步推进您的旅程：

* [部署快速开始](/langsmith/deployment-quickstart)：使用 LangSmith 部署您的 LangGraph 应用程序。

* [LangSmith](/langsmith/home)：了解基础 LangSmith 概念。

* [SDK 参考](https://reference.langchain.com/python/langsmith/deployment/sdk/)：探索 SDK API 参考。

***

<Callout icon="edit">
  [在 GitHub 上编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/local-server.mdx)或[提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 连接这些文档](/use-these-docs)到 Claude、VSCode 等以获取实时答案。
</Callout>