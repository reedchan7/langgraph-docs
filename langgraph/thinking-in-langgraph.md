<!--
  LangGraph 官方文档 · 中文翻译版
  标题：用 LangGraph 的思维方式
  原文：https://docs.langchain.com/oss/python/langgraph/thinking-in-langgraph
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

# 用 LangGraph 的思维方式思考

> 学习如何用 LangGraph 构建智能体 (Agent) 的思维方式

当你用 LangGraph 构建智能体时，你首先要将其分解为离散的步骤，称为**节点 (Node)**。然后，你需要描述每个节点之间的不同决策和转换。最后，你通过每个节点都可以读写的共享**状态 (State)**将这些节点连接在一起。

在本教程中，我们将指导你通过构建一个客户支持邮件智能体 (Agent) 的思维过程。

## 从你要自动化的流程开始

想象你需要构建一个处理客户支持邮件的 AI 智能体。你的产品团队给了你这些需求：

```txt  theme={null}
智能体应该：

- 读取传入的客户邮件
- 按紧急程度和主题分类
- 搜索相关文档来回答问题
- 起草适当的回复
- 将复杂问题升级给人工代理
- 在需要时安排后续跟进

需要处理的示例场景：

1. 简单产品问题："我如何重置密码？"
2. 错误报告："选择 PDF 格式时导出功能崩溃"
3. 紧急账单问题："我的订阅被收费了两次！"
4. 功能请求："能否在移动应用中添加深色模式？"
5. 复杂技术问题："我们的 API 集成间歇性出现 504 错误失败"
```

要在 LangGraph 中实现智能体，你通常需要遵循相同的五个步骤。

## 步骤 1：将工作流映射为离散步骤

首先，确定流程中的不同步骤。每个步骤都将成为一个**节点 (Node)**（一个执行特定操作的函数）。然后，草拟这些步骤如何相互连接。

```mermaid  theme={null}
flowchart TD
    A[开始] --> B[读取邮件]
    B --> C[分类意图]

    C -.-> D[文档搜索]
    C -.-> E[错误追踪]
    C -.-> F[人工审查]

    D --> G[起草回复]
    E --> G
    F --> G

    G -.-> H[人工审查]
    G -.-> I[发送回复]

    H --> J[结束]
    I --> J[结束]
```

此图中的箭头显示了可能的路径，但实际选择哪条路径的决定发生在每个节点内部。

既然我们已经确定了工作流中的组件，让我们理解每个节点需要做什么：

* `读取邮件`：提取和解析邮件内容
* `分类意图`：使用 LLM 对紧急程度和主题进行分类，然后路由到相应的操作
* `文档搜索`：查询你的知识库以获取相关信息
* `错误追踪`：在跟踪系统中创建或更新问题
* `起草回复`：生成适当的回复
* `人工审查`：升级给人工代理进行批准或处理
* `发送回复`：发送邮件回复

<Tip>
  注意，有些节点决定下一步去哪里（`分类意图`、`起草回复`、`人工审查`），而其他节点总是继续到同一个下一步（`读取邮件`总是转到`分类意图`，`文档搜索`总是转到`起草回复`）。
</Tip>

## 步骤 2：确定每个步骤需要做什么

对于图中的每个节点，确定它代表什么类型的操作以及它需要什么上下文才能正常工作。

<CardGroup cols={2}>
  <Card title="LLM 步骤" icon="brain" href="#llm-步骤">
    当你需要理解、分析、生成文本或做出推理决策时使用
  </Card>

  <Card title="数据步骤" icon="database" href="#数据步骤">
    当你需要从外部来源检索信息时使用
  </Card>

  <Card title="操作步骤" icon="bolt" href="#操作步骤">
    当你需要执行外部操作时使用
  </Card>

  <Card title="用户输入步骤" icon="user" href="#用户输入步骤">
    当你需要人工干预时使用
  </Card>
</CardGroup>

### LLM 步骤

当一个步骤需要理解、分析、生成文本或做出推理决策时：

<AccordionGroup>
  <Accordion title="分类意图">
    * 静态上下文（提示词）：分类类别、紧急程度定义、响应格式
    * 动态上下文（来自状态）：邮件内容、发送者信息
    * 期望结果：确定路由的结构化分类
  </Accordion>

  <Accordion title="起草回复">
    * 静态上下文（提示词）：语气指南、公司政策、回复模板
    * 动态上下文（来自状态）：分类结果、搜索结果、客户历史
    * 期望结果：准备好审查的专业邮件回复
  </Accordion>
</AccordionGroup>

### 数据步骤

当一个步骤需要从外部来源检索信息时：

<AccordionGroup>
  <Accordion title="文档搜索">
    * 参数：从意图和主题构建的查询
    * 重试策略：是，使用指数退避策略处理瞬时失败
    * 缓存：可以缓存常见查询以减少 API 调用
  </Accordion>

  <Accordion title="客户历史查找">
    * 参数：来自状态的客户电子邮件或 ID
    * 重试策略：是，但如果不可用可以回退到基本信息
    * 缓存：是，使用生存时间以平衡新鲜度和性能
  </Accordion>
</AccordionGroup>

### 操作步骤

当一个步骤需要执行外部操作时：

<AccordionGroup>
  <Accordion title="发送回复">
    * 何时执行节点：批准后（人工或自动）
    * 重试策略：是，使用指数退避策略处理网络问题
    * 应不缓存：每次发送都是独特的操作
  </Accordion>

  <Accordion title="错误追踪">
    * 何时执行节点：当意图是"bug"时总是执行
    * 重试策略：是，关键是不要丢失错误报告
    * 返回：要包含在回复中的工单 ID
  </Accordion>
</AccordionGroup>

### 用户输入步骤

当一个步骤需要人工干预时：

<AccordionGroup>
  <Accordion title="人工审查节点">
    * 决策的上下文：原始邮件、起草的回复、紧急程度、分类
    * 预期输入格式：批准布尔值加可选的编辑回复
    * 何时触发：高紧急程度、复杂问题或质量问题
  </Accordion>
</AccordionGroup>

## 步骤 3：设计你的状态

状态是图中所有节点都可以访问的共享[内存](/oss/python/concepts/memory)。将其视为你的智能体用来跟踪工作过程中学到和决定的所有内容的笔记本。

### 什么应该在状态中？

对每个数据片段问自己这些问题：

<CardGroup cols={2}>
  <Card title="包括在状态中" icon="check">
    它需要在步骤之间持久化吗？如果是，它就放在状态中。
  </Card>

  <Card title="不要存储" icon="code">
    你能从其他数据导出吗？如果是，在需要时计算它，而不是在状态中存储。
  </Card>
</CardGroup>

对于我们的邮件智能体，我们需要跟踪：

* 原始邮件和发送者信息（以后无法重建）
* 分类结果（后续多个节点需要）
* 搜索结果和客户数据（重新获取成本高）
* 起草的回复（需要在审查过程中保持）
* 执行元数据（用于调试和恢复）

### 保持状态原始，按需格式化提示词

<Tip>
  一个关键原则：你的状态应该存储原始数据，而不是格式化的文本。在节点内需要时格式化提示词。
</Tip>

这种分离意味着：

* 不同的节点可以以不同的方式格式化同样的数据以满足它们的需求
* 你可以改变提示词模板而无需修改状态架构
* 调试更清晰——你可以看到每个节点收到的确切数据
* 你的智能体可以演进而不破坏现有状态

让我们定义我们的状态：

```python  theme={null}
from typing import TypedDict, Literal

# 定义邮件分类的结构
class EmailClassification(TypedDict):
    intent: Literal["question", "bug", "billing", "feature", "complex"]
    urgency: Literal["low", "medium", "high", "critical"]
    topic: str
    summary: str

class EmailAgentState(TypedDict):
    # 原始邮件数据
    email_content: str
    sender_email: str
    email_id: str

    # 分类结果
    classification: EmailClassification | None

    # 原始搜索/API 结果
    search_results: list[str] | None  # 原始文档块列表
    customer_history: dict | None  # 来自 CRM 的原始客户数据

    # 生成的内容
    draft_response: str | None
    messages: list[str] | None
```

注意状态只包含原始数据——没有提示词模板、没有格式化的字符串、没有指令。分类输出以单个字典的形式存储，直接来自 LLM。

## 步骤 4：构建你的节点

现在我们将每个步骤实现为一个函数。LangGraph 中的节点只是一个 Python 函数，它接受当前状态并返回对其的更新。

### 适当处理错误

不同的错误需要不同的处理策略：

| 错误类型                                                      | 谁修复它       | 策略                           | 何时使用                                      |
| --------------------------------------------------------------- | ------------------ | ---------------------------------- | ------------------------------------------------ |
| 瞬时错误（网络问题、速率限制）                  | 系统（自动） | 重试策略                       | 通常在重试时解决的临时失败 |
| LLM 可恢复错误（工具失败、解析问题）          | LLM                | 在状态中存储错误并循环回 | LLM 可以看到错误并调整其方法    |
| 用户可修复错误（缺失信息、不清楚的指令） | 人工              | 使用 `interrupt()` 暂停           | 需要用户输入才能继续                       |
| 意外错误                                               | 开发人员          | 让它们冒泡                 | 需要调试的未知问题               |

<Tabs>
  <Tab title="瞬时错误" icon="rotate">
    添加重试策略以自动重试网络问题和速率限制：

    ```python  theme={null}
    from langgraph.types import RetryPolicy

    workflow.add_node(
        "search_documentation",
        search_documentation,
        retry_policy=RetryPolicy(max_attempts=3, initial_interval=1.0)
    )
    ```
  </Tab>

  <Tab title="LLM 可恢复" icon="brain">
    在状态中存储错误并循环回，使 LLM 可以看到出了什么问题并重试：

    ```python  theme={null}
    from langgraph.types import Command


    def execute_tool(state: State) -> Command[Literal["agent", "execute_tool"]]:
        try:
            result = run_tool(state['tool_call'])
            return Command(update={"tool_result": result}, goto="agent")
        except ToolError as e:
            # 让 LLM 看到出了什么问题并尝试再次
            return Command(
                update={"tool_result": f"Tool error: {str(e)}"},
                goto="agent"
            )
    ```
  </Tab>

  <Tab title="用户可修复" icon="user">
    当需要时暂停并从用户那里收集信息（例如账户 ID、订单号或澄清）：

    ```python  theme={null}
    from langgraph.types import Command


    def lookup_customer_history(state: State) -> Command[Literal["draft_response"]]:
        if not state.get('customer_id'):
            user_input = interrupt({
                "message": "需要客户 ID",
                "request": "请提供客户的账户 ID 以查找其订阅历史"
            })
            return Command(
                update={"customer_id": user_input['customer_id']},
                goto="lookup_customer_history"
            )
        # 现在继续查找
        customer_data = fetch_customer_history(state['customer_id'])
        return Command(update={"customer_history": customer_data}, goto="draft_response")
    ```
  </Tab>

  <Tab title="意外" icon="alert-triangle">
    让它们冒泡以供调试。不要捕获你无法处理的内容：

    ```python  theme={null}
    def send_reply(state: EmailAgentState):
        try:
            email_service.send(state["draft_response"])
        except Exception:
            raise  # 显示意外错误
    ```
  </Tab>
</Tabs>

### 实现我们的邮件智能体节点

我们将每个节点实现为一个简单的函数。记住：节点接受状态、执行工作并返回更新。

<AccordionGroup>
  <Accordion title="读取和分类节点" icon="brain">
    ```python  theme={null}
    from typing import Literal
    from langgraph.graph import StateGraph, START, END
    from langgraph.types import interrupt, Command, RetryPolicy
    from langchain_openai import ChatOpenAI
    from langchain.messages import HumanMessage

    llm = ChatOpenAI(model="gpt-5-nano")

    def read_email(state: EmailAgentState) -> dict:
        """提取和解析邮件内容"""
        # 在生产环境中，这将连接到你的邮件服务
        return {
            "messages": [HumanMessage(content=f"处理邮件：{state['email_content']}")]
        }

    def classify_intent(state: EmailAgentState) -> Command[Literal["search_documentation", "human_review", "draft_response", "bug_tracking"]]:
        """使用 LLM 分类邮件意图和紧急程度，然后相应路由"""

        # 创建返回 EmailClassification 字典的结构化 LLM
        structured_llm = llm.with_structured_output(EmailClassification)

        # 按需格式化提示词，不存储在状态中
        classification_prompt = f"""
        分析这个客户邮件并分类：

        邮件：{state['email_content']}
        来自：{state['sender_email']}

        提供包括意图、紧急程度、主题和摘要的分类。
        """

        # 直接获取结构化响应作为字典
        classification = structured_llm.invoke(classification_prompt)

        # 根据分类确定下一个节点
        if classification['intent'] == 'billing' or classification['urgency'] == 'critical':
            goto = "human_review"
        elif classification['intent'] in ['question', 'feature']:
            goto = "search_documentation"
        elif classification['intent'] == 'bug':
            goto = "bug_tracking"
        else:
            goto = "draft_response"

        # 将分类作为单个字典存储在状态中
        return Command(
            update={"classification": classification},
            goto=goto
        )
    ```
  </Accordion>

  <Accordion title="搜索和跟踪节点" icon="database">
    ```python  theme={null}
    def search_documentation(state: EmailAgentState) -> Command[Literal["draft_response"]]:
        """搜索知识库以获取相关信息"""

        # 从分类构建搜索查询
        classification = state.get('classification', {})
        query = f"{classification.get('intent', '')} {classification.get('topic', '')}"

        try:
            # 在此实现你的搜索逻辑
            # 存储原始搜索结果，不是格式化的文本
            search_results = [
                "通过设置 > 安全 > 更改密码重置密码",
                "密码至少必须 12 个字符",
                "包括大写字母、小写字母、数字和符号"
            ]
        except SearchAPIError as e:
            # 对于可恢复的搜索错误，存储错误并继续
            search_results = [f"搜索暂时不可用：{str(e)}"]

        return Command(
            update={"search_results": search_results},  # 存储原始结果或错误
            goto="draft_response"
        )

    def bug_tracking(state: EmailAgentState) -> Command[Literal["draft_response"]]:
        """在错误追踪系统中创建或更新工单"""

        # 在错误追踪系统中创建工单
        ticket_id = "BUG-12345"  # 将通过 API 创建

        return Command(
            update={
                "search_results": [f"错误工单 {ticket_id} 已创建"],
                "current_step": "bug_tracked"
            },
            goto="draft_response"
        )
    ```
  </Accordion>

  <Accordion title="响应节点" icon="edit">
    ```python  theme={null}
    def draft_response(state: EmailAgentState) -> Command[Literal["human_review", "send_reply"]]:
        """使用上下文生成响应并根据质量路由"""

        classification = state.get('classification', {})

        # 按需从原始状态数据格式化上下文
        context_sections = []

        if state.get('search_results'):
            # 为提示词格式化搜索结果
            formatted_docs = "\n".join([f"- {doc}" for doc in state['search_results']])
            context_sections.append(f"相关文档：\n{formatted_docs}")

        if state.get('customer_history'):
            # 为提示词格式化客户数据
            context_sections.append(f"客户等级：{state['customer_history'].get('tier', 'standard')}")

        # 用格式化的上下文构建提示词
        draft_prompt = f"""
        草拟对这个客户邮件的回复：
        {state['email_content']}

        邮件意图：{classification.get('intent', 'unknown')}
        紧急程度：{classification.get('urgency', 'medium')}

        {chr(10).join(context_sections)}

        指南：
        - 专业且有帮助
        - 解决他们的具体问题
        - 在相关时使用提供的文档
        """

        response = llm.invoke(draft_prompt)

        # 根据紧急程度和意图确定是否需要人工审查
        needs_review = (
            classification.get('urgency') in ['high', 'critical'] or
            classification.get('intent') == 'complex'
        )

        # 路由到适当的下一个节点
        goto = "human_review" if needs_review else "send_reply"

        return Command(
            update={"draft_response": response.content},  # 只存储原始响应
            goto=goto
        )

    def human_review(state: EmailAgentState) -> Command[Literal["send_reply", END]]:
        """暂停人工审查并根据决定路由"""

        classification = state.get('classification', {})

        # interrupt() 必须首先出现 - 它之前的任何代码在恢复时将重新运行
        human_decision = interrupt({
            "email_id": state.get('email_id',''),
            "original_email": state.get('email_content',''),
            "draft_response": state.get('draft_response',''),
            "urgency": classification.get('urgency'),
            "intent": classification.get('intent'),
            "action": "请审查并批准/编辑此响应"
        })

        # 现在处理人工的决定
        if human_decision.get("approved"):
            return Command(
                update={"draft_response": human_decision.get("edited_response", state.get('draft_response',''))},
                goto="send_reply"
            )
        else:
            # 拒绝意味着人工将直接处理
            return Command(update={}, goto=END)

    def send_reply(state: EmailAgentState) -> dict:
        """发送邮件回复"""
        # 与邮件服务集成
        print(f"发送回复：{state['draft_response'][:100]}...")
        return {}
    ```
  </Accordion>
</AccordionGroup>

---

## 第 5 步：将其连接在一起

现在我们将节点连接到一个可工作的图中。由于我们的节点处理自己的路由决策，我们只需要几个必要的边。

要使用 `interrupt()` 启用[人工介入 (Human-in-the-loop)](/oss/python/langgraph/interrupts)，我们需要使用[检查点 (Checkpoint)](/oss/python/langgraph/persistence) 进行编译以在运行之间保存状态：

<Accordion title="Graph compilation code" icon="sitemap" defaultOpen={true}>
  ```python  theme={null}
  from langgraph.checkpoint.memory import MemorySaver
  from langgraph.types import RetryPolicy

  # Create the graph
  workflow = StateGraph(EmailAgentState)

  # Add nodes with appropriate error handling
  workflow.add_node("read_email", read_email)
  workflow.add_node("classify_intent", classify_intent)

  # Add retry policy for nodes that might have transient failures
  workflow.add_node(
      "search_documentation",
      search_documentation,
      retry_policy=RetryPolicy(max_attempts=3)
  )
  workflow.add_node("bug_tracking", bug_tracking)
  workflow.add_node("draft_response", draft_response)
  workflow.add_node("human_review", human_review)
  workflow.add_node("send_reply", send_reply)

  # Add only the essential edges
  workflow.add_edge(START, "read_email")
  workflow.add_edge("read_email", "classify_intent")
  workflow.add_edge("send_reply", END)

  # Compile with checkpointer for persistence, in case run graph with Local_Server --> Please compile without checkpointer
  memory = MemorySaver()
  app = workflow.compile(checkpointer=memory)
  ```
</Accordion>

图的结构是最小化的，因为路由通过[`Command`](https://reference.langchain.com/python/langgraph/types/Command) 对象在节点内部发生。每个节点使用类型提示（如 `Command[Literal["node1", "node2"]]`）声明它可以到达的位置，使流程明确且可追踪。

### 尝试你的智能体

让我们运行智能体来处理一个需要人工审查的紧急计费问题：

<Accordion title="Testing the agent" icon="flask">
  ```python  theme={null}
  # Test with an urgent billing issue
  initial_state = {
      "email_content": "I was charged twice for my subscription! This is urgent!",
      "sender_email": "customer@example.com",
      "email_id": "email_123",
      "messages": []
  }

  # Run with a thread_id for persistence
  config = {"configurable": {"thread_id": "customer_123"}}
  result = app.invoke(initial_state, config)
  # The graph will pause at human_review
  print(f"human review interrupt:{result['__interrupt__']}")

  # When ready, provide human input to resume
  from langgraph.types import Command

  human_response = Command(
      resume={
          "approved": True,
          "edited_response": "We sincerely apologize for the double charge. I've initiated an immediate refund..."
      }
  )

  # Resume execution
  final_result = app.invoke(human_response, config)
  print(f"Email sent successfully!")
  ```
</Accordion>

图在触发 `interrupt()` 时会暂停，将所有内容保存到检查点，然后等待。它可以在数天后恢复，从中断处准确地继续执行。`thread_id` 确保此对话的所有状态一起被保留。

## 总结和后续步骤

### 关键见解

构建此电子邮件智能体向我们展示了 LangGraph 的思维方式：

<CardGroup cols={2}>
  <Card title="分解成离散步骤" icon="sitemap" href="#step-1-map-out-your-workflow-as-discrete-steps">
    每个节点都做好一件事。这种分解使流式传输进度更新、可以暂停和恢复的持久执行以及清晰的调试成为可能，因为你可以检查步骤之间的状态。
  </Card>

  <Card title="状态是共享内存" icon="database" href="#step-3-design-your-state">
    存储原始数据，而不是格式化文本。这让不同的节点可以以不同的方式使用相同的信息。
  </Card>

  <Card title="节点是函数" icon="code" href="#step-4-build-your-nodes">
    它们获取状态、执行工作并返回更新。当需要做出路由决策时，它们指定状态更新和下一个目标。
  </Card>

  <Card title="错误是流程的一部分" icon="alert-triangle" href="#handle-errors-appropriately">
    临时故障获得重试、LLM 可恢复的错误循环返回相关上下文、用户可修复的问题暂停以获得输入，意外错误冒泡以进行调试。
  </Card>

  <Card title="人工输入是一等公民" icon="user" href="/oss/python/langgraph/interrupts">
    `interrupt()` 函数无限期地暂停执行、保存所有状态，并在你提供输入时从中断处恢复。当与节点中的其他操作结合时，它必须首先执行。
  </Card>

  <Card title="图结构自然出现" icon="sitemap" href="#step-5-wire-it-together">
    你定义基本连接，节点处理自己的路由逻辑。这保持控制流明确且可追踪——你总可以通过查看当前节点来理解智能体接下来会做什么。
  </Card>
</CardGroup>

### 高级注意事项

<Accordion title="Node granularity trade-offs" icon="adjustments">
  <Info>
    本部分探讨节点粒度设计中的权衡。大多数应用程序可以跳过此部分并使用上面显示的模式。
  </Info>

  你可能想知道：为什么不将"读取电子邮件"和"分类意图"合并到一个节点中？

  或者为什么将文档搜索与草稿回复分开？

  答案涉及弹性和可观察性之间的权衡。

  **弹性考虑：** LangGraph 的[持久执行 (Durable Execution)](/oss/python/langgraph/durable-execution) 在节点边界处创建检查点。当工作流在中断或故障后恢复时，它从执行停止的节点的开始处启动。较小的节点意味着更频繁的检查点，这意味着如果出现问题需要重复的工作更少。如果你将多个操作合并到一个大节点中，靠近末尾的故障意味着重新执行该节点开始的所有内容。

  我们为电子邮件智能体选择此分解的原因：

  * **外部服务隔离：** 文档搜索和错误跟踪是单独的节点，因为它们调用外部 API。如果搜索服务缓慢或失败，我们想将其与 LLM 调用隔离。我们可以为这些特定节点添加重试策略，而不会影响其他节点。

  * **中间可见性：** 将 `Classify Intent` 作为其自己的节点使我们可以在采取行动之前检查 LLM 的决定。这对于调试和监控很有价值——你可以准确地看到智能体何时以及为什么路由到人工审查。

  * **不同的故障模式：** LLM 调用、数据库查询和电子邮件发送有不同的重试策略。单独的节点让你独立配置这些。

  * **可重用性和测试：** 较小的节点更容易单独测试和在其他工作流中重用。

  不同的有效方法：你可以将"读取电子邮件"和"分类意图"合并为单个节点。你会失去在分类前检查原始电子邮件的能力，并会在该节点中的任何故障上重复两项操作。对于大多数应用程序，单独节点的可观察性和调试好处值得权衡。

  应用程序级别的关注：第 2 步中的缓存讨论（是否缓存搜索结果）是应用程序级别的决策，而不是 LangGraph 框架功能。你根据特定要求在节点函数中实现缓存——LangGraph 不规定这一点。

  性能考虑：更多节点不意味着执行更慢。LangGraph 默认在后台写入检查点（[异步持久性模式 (async durability mode)](/oss/python/langgraph/durable-execution#durability-modes)），因此你的图继续运行而无需等待检查点完成。这意味着你以最小的性能影响获得频繁的检查点。如果需要，你可以调整此行为——使用 `"exit"` 模式仅在完成时检查点，或使用 `"sync"` 模式阻止执行直到每个检查点被写入。
</Accordion>

### 从这里开始

这是关于使用 LangGraph 构建智能体思维方式的介绍。你可以使用以下内容扩展此基础：

<CardGroup cols={2}>
  <Card title="人工介入 (Human-in-the-loop) 模式" icon="user-check" href="/oss/python/langgraph/interrupts">
    了解如何在执行前添加工具批准、批量批准和其他模式
  </Card>

  <Card title="子图 (Subgraph)" icon="hierarchy" href="/oss/python/langgraph/use-subgraphs">
    为复杂的多步操作创建子图
  </Card>

  <Card title="流式输出 (Streaming)" icon="broadcast" href="/oss/python/langgraph/streaming">
    添加流式输出以向用户展示实时进度
  </Card>

  <Card title="可观察性 (Observability)" icon="chart-line" href="/oss/python/langgraph/observability">
    使用 LangSmith 添加可观察性以进行调试和监控
  </Card>

  <Card title="工具集成 (Tool Integration)" icon="tool" href="/oss/python/langchain/tools">
    集成更多工具以进行网页搜索、数据库查询和 API 调用
  </Card>

  <Card title="重试逻辑 (Retry Logic)" icon="rotate" href="/oss/python/langgraph/use-graph-api#add-retry-policies">
    实现带有指数退避的重试逻辑以处理失败的操作
  </Card>
</CardGroup>

***

<Callout icon="edit">
  [在 GitHub 上编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/thinking-in-langgraph.mdx)或[提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 将这些文档连接](/use-these-docs)到 Claude、VSCode 等以获得实时答案。
</Callout>