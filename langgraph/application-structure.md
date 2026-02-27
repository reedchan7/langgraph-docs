<!--
  LangGraph 官方文档 · 中文翻译版
  标题：应用结构 (Application Structure)
  原文：https://docs.langchain.com/oss/python/langgraph/application-structure
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

## 文档索引
在以下位置获取完整文档索引：https://docs.langchain.com/llms.txt
在探索更多内容之前，使用此文件发现所有可用页面。

# 应用结构

LangGraph 应用由一个或多个状态图 (StateGraph)、一个配置文件（`langgraph.json`）、指定依赖项的文件和一个可选的 `.env` 文件（指定环境变量）组成。

本指南展示了应用的典型结构，并说明如何提供所需配置以使用 [LangSmith Deployment](/langsmith/deployments) 部署应用。

<Info>
  LangSmith Deployment 是一个用于部署和扩展 LangGraph 智能体 (Agent) 的托管托管平台。它处理基础设施、扩展和运营方面的问题，让您可以直接从存储库部署有状态的、长期运行的智能体 (Agent)。在 [Deployment 文档](/langsmith/deployments) 中了解更多信息。
</Info>

## 关键概念

使用 LangSmith 部署时，应提供以下信息：

1. [LangGraph 配置文件](#configuration-file-concepts)（`langgraph.json`），指定应用程序要使用的依赖项、状态图 (StateGraph) 和环境变量。
2. 实现应用逻辑的[状态图 (StateGraph)](#graphs)。
3. 指定运行应用程序所需的[依赖项](#dependencies)的文件。
4. 应用程序运行所需的[环境变量](#environment-variables)。

## 文件结构

以下是应用程序目录结构的示例：

<Tabs>
  <Tab title="Python (requirements.txt)">
    ```plaintext  theme={null}
    my-app/
    ├── my_agent # 所有项目代码都在此目录中
    │   ├── utils # 状态图 (StateGraph) 的实用程序
    │   │   ├── __init__.py
    │   │   ├── tools.py # 状态图 (StateGraph) 的工具
    │   │   ├── nodes.py # 状态图 (StateGraph) 的节点 (Node) 函数
    │   │   └── state.py # 状态图 (StateGraph) 的状态 (State) 定义
    │   ├── __init__.py
    │   └── agent.py # 构造状态图 (StateGraph) 的代码
    ├── .env # 环境变量
    ├── requirements.txt # 包依赖项
    └── langgraph.json # LangGraph 的配置文件
    ```
  </Tab>

  <Tab title="Python (pyproject.toml)">
    ```plaintext  theme={null}
    my-app/
    ├── my_agent # 所有项目代码都在此目录中
    │   ├── utils # 状态图 (StateGraph) 的实用程序
    │   │   ├── __init__.py
    │   │   ├── tools.py # 状态图 (StateGraph) 的工具
    │   │   ├── nodes.py # 状态图 (StateGraph) 的节点 (Node) 函数
    │   │   └── state.py # 状态图 (StateGraph) 的状态 (State) 定义
    │   ├── __init__.py
    │   └── agent.py # 构造状态图 (StateGraph) 的代码
    ├── .env # 环境变量
    ├── langgraph.json  # LangGraph 的配置文件
    └── pyproject.toml # 项目的依赖项
    ```
  </Tab>
</Tabs>

<Note>
  LangGraph 应用的目录结构可能因编程语言和使用的包管理器而异。
</Note>

<a id="configuration-file-concepts" />

## 配置文件

`langgraph.json` 文件是一个 JSON 文件，指定部署 LangGraph 应用程序所需的依赖项、状态图 (StateGraph)、环境变量和其他设置。

有关 JSON 文件中所有支持的键的详细信息，请参见 [LangGraph 配置文件参考](/langsmith/cli#configuration-file)。

<Tip>
  [LangGraph CLI](/langsmith/cli) 默认使用当前目录中的配置文件 `langgraph.json`。
</Tip>

### 示例

* 依赖项涉及自定义本地包和 `langchain_openai` 包。
* 单个状态图 (StateGraph) 将从文件 `./your_package/your_file.py` 中加载，其变量为 `variable`。
* 环境变量从 `.env` 文件加载。

```json  theme={null}
{
  "dependencies": ["langchain_openai", "./your_package"],
  "graphs": {
    "my_agent": "./your_package/your_file.py:agent"
  },
  "env": "./.env"
}
```

## 依赖项

LangGraph 应用可能依赖于其他 Python 包。

通常需要指定以下信息以正确设置依赖项：

1. 目录中指定依赖项的文件（例如 `requirements.txt`、`pyproject.toml` 或 `package.json`）。

2. [LangGraph 配置文件](#configuration-file-concepts) 中的 `dependencies` 键，指定运行 LangGraph 应用程序所需的依赖项。

3. 任何其他二进制文件或系统库可以使用 [LangGraph 配置文件](#configuration-file-concepts) 中的 `dockerfile_lines` 键指定。

## 状态图 (StateGraph)

在 [LangGraph 配置文件](#configuration-file-concepts) 中使用 `graphs` 键指定哪些状态图 (StateGraph) 将在部署的 LangGraph 应用程序中可用。

可以在配置文件中指定一个或多个状态图 (StateGraph)。每个状态图 (StateGraph) 由唯一的名称和以下之一的路径标识：(1) 编译的状态图 (StateGraph) 或 (2) 定义的创建状态图 (StateGraph) 的函数。

## 环境变量

如果您在本地使用已部署的 LangGraph 应用程序，可以在 [LangGraph 配置文件](#configuration-file-concepts) 的 `env` 键中配置环境变量。

对于生产部署，通常需要在部署环境中配置环境变量。

***

<Callout icon="edit">
  在 GitHub 上[编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/application-structure.mdx)或[提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  通过 MCP 将这些文档[连接](/use-these-docs)到 Claude、VSCode 等，以获取实时答案。
</Callout>