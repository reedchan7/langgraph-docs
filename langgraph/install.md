<!--
  LangGraph 官方文档 · 中文翻译版
  标题：安装 LangGraph
  原文：https://docs.langchain.com/oss/python/langgraph/install
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

## 文档索引
在以下位置获取完整的文档索引：https://docs.langchain.com/llms.txt
在进一步浏览之前，使用此文件来发现所有可用页面。

# 安装 LangGraph

要安装基础 LangGraph 包：

<CodeGroup>
  ```bash pip theme={null}
  pip install -U langgraph
  ```

  ```bash uv theme={null}
  uv add langgraph
  ```
</CodeGroup>

要使用 LangGraph，你通常需要访问 LLM 并定义工具。
你可以按照你的方式进行此操作。

其中一种方法（我们在文档中会使用）是使用 [LangChain](/oss/python/langchain/overview)。

安装 LangChain：

<CodeGroup>
  ```bash pip theme={null}
  pip install -U langchain
  # 需要 Python 3.10+
  ```

  ```bash uv theme={null}
  uv add langchain
  # 需要 Python 3.10+
  ```
</CodeGroup>

要使用特定的 LLM 提供商包，你需要单独安装它们。

请参考[集成](/oss/python/integrations/providers/overview)页面以获取提供商特定的安装说明。

***

<Callout icon="edit">
  [在 GitHub 上编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/install.mdx)或[提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 将这些文档连接](/use-these-docs)到 Claude、VSCode 等，以获得实时答案。
</Callout>