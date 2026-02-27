<!--
  LangGraph 官方文档 · 中文翻译版
  标题：内存概览 (Memory Concepts)
  原文：https://docs.langchain.com/oss/python/concepts/memory
  翻译时间：2026-02-25
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

# 内存概览

[内存](/oss/python/langgraph/add-memory) 是一个能够记住之前交互信息的系统。对于 AI 智能体 (Agent) 来说，内存至关重要，因为它能让智能体记住之前的交互、从反馈中学习，并适应用户偏好。随着智能体处理越来越复杂的任务，涉及更多的用户交互，这种能力对于提高效率和用户满意度都变得必不可少。

本概念指南涵盖两种类型的内存，基于它们的回忆范围分类：

* [短期内存](#短期内存)，或 [线程 (Thread)](/oss/python/langgraph/persistence#threads) 作用域内存，通过在会话中维护消息历史来跟踪正在进行的对话。LangGraph 将短期内存作为智能体 [状态 (State)](/oss/python/langgraph/graph-api#state) 的一部分进行管理。状态通过 [检查点 (Checkpoint)](/oss/python/langgraph/persistence#checkpoints) 持久化到数据库，以便线程可以随时恢复。短期内存在调用图时或完成一个步骤时更新，并在每个步骤开始时读取状态。
* [长期内存](#长期内存)存储跨会话和 [线程 (Thread)](/oss/python/langgraph/persistence#threads) 共享的用户特定或应用级数据。它可以随时在任何线程中被回忆。内存的作用域为任何自定义命名空间，而不仅限于单个线程 ID。LangGraph 提供 [存储 (Store)](/oss/python/langgraph/persistence#memory-store)（[参考文档](https://langchain-ai.github.io/langgraph/reference/store/#langgraph.store.base.BaseStore)）来帮助你保存和回忆长期内存。

<img src="https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/short-vs-long.png?fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=62665893848db800383dffda7367438a" alt="Short vs long" data-og-width="571" width="571" data-og-height="372" height="372" data-path="oss/images/short-vs-long.png" data-optimize="true" data-opv="3" srcset="https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/short-vs-long.png?w=280&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=b4f9851d9d5e9537fd9b4beeed7eefd5 280w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/short-vs-long.png?w=560&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=52fb6135668273aa8dfc615536c489b3 560w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/short-vs-long.png?w=840&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=0b6a2c6fe724a7db64dd4ad2677f5721 840w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/short-vs-long.png?w=1100&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=0e7ed889aef106cc3190b8b58a159b9c 1100w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/short-vs-long.png?w=1650&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=1997d5223d23ada411cce7d1170d6795 1650w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/short-vs-long.png?w=2500&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=731fe49d8d020f517e88cc90302618a5 2500w" />

## 短期内存

[短期内存](/oss/python/langgraph/add-memory#add-short-term-memory)让你的应用在单个 [线程 (Thread)](/oss/python/langgraph/persistence#threads) 或对话中记住之前的交互。一个 [线程 (Thread)](/oss/python/langgraph/persistence#threads) 将会话中的多个交互组织在一起，类似于电子邮件在单个会话中分组消息的方式。

LangGraph 将短期内存作为智能体状态的一部分进行管理，通过线程作用域的检查点 (Checkpoint) 进行持久化。这个状态通常可以包括对话历史以及其他有状态数据，例如上传的文件、检索的文档或生成的工件。通过将这些信息存储在图的状态中，机器人可以访问给定对话的完整上下文，同时保持不同线程之间的分离。

### 管理短期内存

对话历史是最常见的短期内存形式，但长对话对当今的大语言模型 (LLM) 提出了挑战。完整的历史可能无法适应 LLM 的上下文窗口，导致无法恢复的错误。即使你的 LLM 支持完整的上下文长度，大多数 LLM 在长上下文上的表现仍然很差。它们会被陈旧或离题的内容"分散注意力"，同时还会遭受更慢的响应时间和更高的成本。

聊天模型使用消息接收上下文，包括开发者提供的指令（系统消息）和用户输入（人工消息）。在聊天应用中，消息在人工输入和模型响应之间交替，形成一个随着时间推移而不断增长的消息列表。由于上下文窗口受限，且令牌丰富的消息列表成本高昂，许多应用可以受益于使用手动删除或遗忘陈旧信息的技术。

<img src="https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/filter.png?fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=89c50725dda7add80732bd2096e07ef2" alt="Filter" data-og-width="594" width="594" data-og-height="200" height="200" data-path="oss/images/filter.png" data-optimize="true" data-opv="3" srcset="https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/filter.png?w=280&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=c5ffb27755202e7b13498e8c5e1c2765 280w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/filter.png?w=560&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=5abdad922fc7ea2770fa48825eb210ed 560w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/filter.png?w=840&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=d4dd4837a3a08a42b14f267c45f9e73e 840w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/filter.png?w=1100&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=ea09b560d904b68a4d7f370c88b908ef 1100w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/filter.png?w=1650&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=a83c084c37d9a34547f5435d9c6a6cc6 1650w, https://mintcdn.com/langchain-5e9cc07a/-_xGPoyjhyiDWTPJ/oss/images/filter.png?w=2500&fit=max&auto=format&n=-_xGPoyjhyiDWTPJ&q=85&s=164042153f379621c9d1558ea129caac 2500w" />

有关管理消息的常见技术的更多信息，请参阅 [添加和管理内存](/oss/python/langgraph/add-memory#manage-short-term-memory) 指南。

## 长期内存

[长期内存](/oss/python/langgraph/add-memory#add-long-term-memory) 会跨 [线程 (Thread)](/oss/python/langgraph/persistence#threads) 存储和回忆数据。与存储在单个线程 [状态 (State)](/oss/python/langgraph/graph-api#state) 中的短期内存不同，长期内存在所有线程中是共享的，允许你在任何对话中访问用户信息。

长期内存通常用于存储用户偏好、历史交互摘要或其他跨对话相关的数据。通过在 [存储 (Store)](/oss/python/langgraph/persistence#memory-store) 中持久化这些数据，你可以在将来的任何交互中检索和利用这些信息。

有关如何实现长期内存的更多信息，请参阅 [添加和管理内存](/oss/python/langgraph/add-memory#add-long-term-memory) 指南。

---

## 长期记忆

[LangGraph 中的长期记忆](/oss/python/langgraph/add-memory#add-long-term-memory)允许系统在不同的对话或会话中保留信息。与**线程 (Thread) 作用域**的短期记忆不同，长期记忆保存在自定义的"命名空间"中。

长期记忆是一个复杂的挑战，没有一成不变的解决方案。但是，以下问题提供了一个框架来帮助你理解不同的技术：

* 记忆的类型是什么？人类使用记忆来记住事实（[语义记忆](#semantic-memory)）、体验（[情节记忆](#episodic-memory)）和规则（[程序记忆](#procedural-memory)）。AI 智能体 (Agent) 可以用相同的方式使用记忆。例如，AI 智能体 (Agent) 可以使用记忆来记住关于用户的特定事实以完成任务。
* [何时更新记忆？](#writing-memories)记忆可以作为智能体 (Agent) 应用逻辑的一部分进行更新（例如，"在热路径上"）。在这种情况下，智能体 (Agent) 通常在响应用户之前决定记住事实。或者，记忆可以作为后台任务更新（在后台运行/异步运行并生成记忆的逻辑）。我们在[下面的部分](#writing-memories)中解释了这些方法之间的权衡。

不同的应用程序需要各种类型的记忆。虽然这个比喻并不完美，但研究[人类记忆类型](https://www.psychologytoday.com/us/basics/memory/types-of-memory?ref=blog.langchain.dev)可能会很有见地。一些研究（例如，[CoALA 论文](https://arxiv.org/pdf/2309.02427)）甚至将这些人类记忆类型映射到 AI 智能体 (Agent) 中使用的类型。

| 记忆类型                          | 存储内容 | 人类示例               | 智能体示例        |
| -------------------------------- | -------------- | -------------------------- | ------------------- |
| [语义](#semantic-memory)     | 事实          | 我在学校学到的东西 | 关于用户的事实  |
| [情节](#episodic-memory)     | 体验    | 我做过的事情               | 过去的智能体行动  |
| [程序](#procedural-memory) | 指令   | 本能或运动技能  | 智能体系统提示 |

### 语义记忆

[语义记忆](https://en.wikipedia.org/wiki/Semantic_memory)在人类和 AI 智能体 (Agent) 中都涉及特定事实和概念的保留。在人类中，它可以包括在学校学到的信息以及对概念及其关系的理解。对于 AI 智能体 (Agent) 来说，语义记忆通常用于通过记住来自过去交互的事实或概念来个性化应用。

<Note>
  语义记忆不同于"语义搜索"，后者是一种使用"含义"（通常作为嵌入）查找相似内容的技术。语义记忆是心理学中的一个术语，指的是存储事实和知识，而语义搜索是一种基于含义而非精确匹配检索信息的方法。
</Note>

语义记忆可以用不同的方式进行管理：

#### 档案 (Profile)

记忆可以是关于用户、组织或其他实体（包括智能体本身）的范围明确且具体的信息的单一、持续更新的"档案"。档案通常只是一个 JSON 文档，包含你为你的领域选择的各种键值对。

当记住档案时，你需要确保每次都**更新**档案。因此，你需要传入之前的档案并[要求模型生成新档案](https://github.com/langchain-ai/memory-template)（或某个[JSON 补丁](https://github.com/hinthornw/trustcall)以应用于旧档案）。随着档案变得越来越大，这可能变得容易出错，并可能受益于将档案拆分为多个文档或**严格**的解码以确保记忆模式保持有效。

<img src="https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-profile.png?fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=8843788f6afd855450986c4cc4cd6abf" alt="更新档案" data-og-width="507" width="507" data-og-height="516" height="516" data-path="oss/images/update-profile.png" data-optimize="true" data-opv="3" srcset="https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-profile.png?w=280&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=0e40fc4d0951eccd4786df184513d73c 280w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-profile.png?w=560&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=3724f1b77f1f2fee60fa9fe5e8479fc7 560w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-profile.png?w=840&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=ba05c4768f99f62034c863fc7d824a1a 840w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-profile.png?w=1100&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=055289accf7ad32f8e884697c1dcdab3 1100w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-profile.png?w=1650&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=0ae25038922234d8fd5bc6b5eb5585ac 1650w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-profile.png?w=2500&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=bb4c602c662cdc2104825deec43f113f 2500w" />

#### 集合 (Collection)

或者，记忆可以是随时间不断更新和扩展的文档集合。每个单独的记忆可以范围更窄并且更容易生成，这意味着你不太可能随时间**丢失**信息。对于 LLM 来说，为新信息生成*新*对象比使用现有档案调和新信息更容易。因此，文档集合往往会导致[更高的下游召回率](https://en.wikipedia.org/wiki/Precision_and_recall)。

但是，这转移了一些记忆更新的复杂性。模型现在必须*删除*或*更新*列表中的现有项目，这可能很棘手。此外，某些模型可能默认过度插入，而其他模型可能默认过度更新。有关如何管理这一点的一种方法，请参见 [Trustcall](https://github.com/hinthornw/trustcall) 包，并考虑评估（例如，使用 [LangSmith](/langsmith/evaluation) 之类的工具）来帮助你调整行为。

使用文档集合也将记忆**搜索**的复杂性转移到列表中。`Store` 目前支持[语义搜索](https://langchain-ai.github.io/langgraph/reference/store/#langgraph.store.base.SearchOp.query)和[按内容筛选](https://langchain-ai.github.io/langgraph/reference/store/#langgraph.store.base.SearchOp.filter)。

最后，使用记忆集合可能很难为模型提供全面的上下文。虽然单个记忆可能遵循特定的模式，但这个结构可能无法捕捉记忆之间的完整上下文或关系。因此，在使用这些记忆生成响应时，模型可能缺少在统一档案方法中更容易获得的重要上下文信息。

<img src="https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-list.png?fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=38851b242981cc87128620091781f7c9" alt="更新列表" data-og-width="483" width="483" data-og-height="491" height="491" data-path="oss/images/update-list.png" data-optimize="true" data-opv="3" srcset="https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-list.png?w=280&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=1086a0d1728b213a85180db2c327b038 280w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-list.png?w=560&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=1e1b85bbc04bfef17f131e5b65cababc 560w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-list.png?w=840&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=77eb8e9b9d8afd4a2e7a05626b98afa4 840w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-list.png?w=1100&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=2745997869c9e572b3b2fe2826aa3b7f 1100w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-list.png?w=1650&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=3f69fc65b91598673364628ffe989b89 1650w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-list.png?w=2500&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=f8d229bd8bc606b6471b1619aed75be3 2500w" />

无论采用哪种记忆管理方法，关键是智能体 (Agent) 将使用语义记忆来[支撑其响应](/oss/python/langchain/retrieval)，这通常会导致更个性化和相关的交互。

### 情节记忆

[情节记忆](https://en.wikipedia.org/wiki/Episodic_memory)在人类和 AI 智能体 (Agent) 中都涉及回忆过去的事件或行动。[CoALA 论文](https://arxiv.org/pdf/2309.02427)很好地阐述了这一点：事实可以写入语义记忆，而*体验*可以写入情节记忆。对于 AI 智能体 (Agent) 来说，情节记忆通常用于帮助智能体 (Agent) 记住如何完成任务。

在实践中，情节记忆通常通过少样本示例提示来实现，其中智能体 (Agent) 从过去的序列中学习以正确执行任务。有时候，"展示"比"讲述"更容易，LLM 从示例中学习效果很好。少样本学习让你通过使用输入-输出示例更新提示来["编程"](https://x.com/karpathy/status/1627366413840322562) LLM，以说明预期的行为。虽然可以使用各种最佳实践来生成少样本示例，但通常挑战在于根据用户输入选择最相关的示例。

请注意，记忆[存储](/oss/python/langgraph/persistence#memory-store)只是存储数据作为少样本示例的一种方法。如果你想让开发人员更多地参与，或者将少样本更紧密地与评估工具相关联，你也可以使用 [LangSmith 数据集](/langsmith/index-datasets-for-dynamic-few-shot-example-selection)来存储你的数据。然后可以使用动态少样本示例选择器开箱即用地实现这个目标。LangSmith 将为你索引数据集并启用检索与用户输入最相关的少样本示例，基于关键字相似性（[使用 BM25 类似算法](/langsmith/index-datasets-for-dynamic-few-shot-example-selection)进行关键字相似性）。

有关 LangSmith 中动态少样本示例选择的使用示例，请参见此[视频](https://www.youtube.com/watch?v=37VaU7e7t5o)。另请参见此[博客文章](https://blog.langchain.dev/few-shot-prompting-to-improve-tool-calling-performance/)，展示使用少样本提示改进工具调用性能，以及此[博客文章](https://blog.langchain.dev/aligning-llm-as-a-judge-with-human-preferences/)使用少样本示例将 LLM 与人类偏好相一致。

### 程序记忆

[程序记忆](https://en.wikipedia.org/wiki/Procedural_memory)在人类和 AI 智能体 (Agent) 中都涉及记住用于执行任务的规则。在人类中，程序记忆就像通过基本运动技能和平衡感骑自行车的内在知识。另一方面，情节记忆涉及回忆特定的体验，例如你第一次成功骑着自行车而不需要训练轮或通过风景优美路线的难忘自行车之旅。对于 AI 智能体 (Agent) 来说，程序记忆是模型权重、智能体 (Agent) 代码和智能体 (Agent) 提示的组合，这些共同决定了智能体 (Agent) 的功能。

在实践中，智能体 (Agent) 修改其模型权重或重写代码的情况相当少见。但是，智能体 (Agent) 修改自己提示的情况更为常见。

改进智能体 (Agent) 指令的一种有效方法是通过["反思"](https://blog.langchain.dev/reflection-agents/)或元提示。这涉及使用其当前指令（例如，系统提示）以及最近的对话或明确的用户反馈来提示智能体 (Agent)。然后，智能体 (Agent) 根据这个输入来改进其自己的指令。这种方法对于指令在前期很难指定的任务特别有用，因为它允许智能体 (Agent) 从其交互中学习和适应。

例如，我们使用外部反馈和提示重写建立了一个[推文生成器](https://www.youtube.com/watch?v=Vn8A3BxfplE)，以为 Twitter 制作高质量的论文摘要。在这种情况下，具体的总结提示很难事先指定，但用户很容易对生成的推文进行批评并提供关于如何改进总结过程的反馈。

下面的伪代码展示了你如何使用 LangGraph 记忆[存储](/oss/python/langgraph/persistence#memory-store)实现这一点，使用存储来保存提示，`update_instructions` 节点 (Node) 来获取当前提示（以及从与用户的对话中捕获的反馈，存在于 `state["messages"]`），更新提示，并将新提示保存回存储。然后，`call_model` 从存储中获取更新的提示并使用它来生成响应。

```python  theme={null}
# 使用指令的节点
def call_model(state: State, store: BaseStore):
    namespace = ("agent_instructions", )
    instructions = store.get(namespace, key="agent_a")[0]
    # 应用逻辑
    prompt = prompt_template.format(instructions=instructions.value["instructions"])
    ...

# 更新指令的节点
def update_instructions(state: State, store: BaseStore):
    namespace = ("instructions",)
    instructions = store.search(namespace)[0]
    # 记忆逻辑
    prompt = prompt_template.format(instructions=instructions.value["instructions"], conversation=state["messages"])
    output = llm.invoke(prompt)
    new_instructions = output['new_instructions']
    store.put(("agent_instructions",), "agent_a", {"instructions": new_instructions})
    ...
```

<img src="https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-instructions.png?fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=13644c954ed79a45b8a1a762b3e39da1" alt="更新指令" data-og-width="493" width="493" data-og-height="515" height="515" data-path="oss/images/update-instructions.png" data-optimize="true" data-opv="3" srcset="https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-instructions.png?w=280&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=90632c71febee5777be6ae2c338f0880 280w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-instructions.png?w=560&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=aefcc771a030a2d6a89f815b87e60fd4 560w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-instructions.png?w=840&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=9115490b76daffe987e3867bc9176386 840w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-instructions.png?w=1100&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=0df26f2e6f669f2fbea59a9a49482fb4 1100w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-instructions.png?w=1650&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=132e7b1f377e0b57c03ab31c6d788df4 1650w, https://mintcdn.com/langchain-5e9cc07a/ybiAaBfoBvFquMDz/oss/images/update-instructions.png?w=2500&fit=max&auto=format&n=ybiAaBfoBvFquMDz&q=85&s=651cd1bb14e445a972a671a196b6a893 2500w" />

### 写入记忆

智能体 (Agent) 写入记忆有两种主要方法：["在热路径上"](#in-the-hot-path)和["在后台"](#in-the-background)。

<img src="https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/hot_path_vs_background.png?fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=edd006d6189dc29a2edcba57c41fd744" alt="热路径 vs 后台" data-og-width="842" width="842" data-og-height="418" height="418" data-path="oss/images/hot_path_vs_background.png" data-optimize="true" data-opv="3" srcset="https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/hot_path_vs_background.png?w=280&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=3efd9962012347a64b596d1d36925b33 280w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/hot_path_vs_background.png?w=560&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=add54b5469d7b4a8f22d7da250c19ddf 560w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/hot_path_vs_background.png?w=840&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=1e1b85b4f2ee8aa4f5b302ad44bc19d2f 840w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/hot_path_vs_background.png?w=1100&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=ce84a68af250e53a4693332d39179136 1100w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/hot_path_vs_background.png?w=1650&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=5f807accb9c63dae57c27c9a1d17f29a 1650w, https://mintcdn.com/langchain-5e9cc07a/dL5Sn6Cmy9pwtY0V/oss/images/hot_path_vs_background.png?w=2500&fit=max&auto=format&n=dL5Sn6Cmy9pwtY0V&q=85&s=ecef974859d58f691dbb22a4a1cc1572 2500w" />

#### 在热路径上

在运行时创建记忆提供了优势和挑战。在积极方面，这种方法允许实时更新，使新记忆可以立即用于后续交互。它还支持透明性，因为用户可以在创建和存储记忆时获得通知。

但是，这种方法也存在挑战。如果智能体 (Agent) 需要新工具来决定提交什么到记忆，它可能会增加复杂性。此外，关于要保存到记忆中的内容的推理过程可能会影响智能体 (Agent) 延迟。最后，智能体 (Agent) 必须在创建记忆及其他责任之间多任务处理，可能会影响创建的记忆的数量和质量。

例如，ChatGPT 使用 [save_memories](https://openai.com/index/memory-and-new-controls-for-chatgpt/) 工具来将记忆作为内容字符串进行 upsert，根据每条用户消息决定是否以及如何使用此工具。请参见我们的 [memory-agent](https://github.com/langchain-ai/memory-agent) 模板作为参考实现。

#### 在后台

创建记忆作为单独的后台任务提供了几个优势。它消除了主应用程序中的延迟，将应用逻辑与记忆管理分离，并允许智能体 (Agent) 更专注地完成任务。这种方法还提供了灵活性，可以在避免冗余工作的时间创建记忆。

但是，这种方法有其自身的挑战。确定记忆写入的频率变得至关重要，因为频率不足的更新可能会导致其他线程 (Thread) 没有新的上下文。决定何时触发记忆形成也很重要。常见的策略包括在设定时间段之后进行调度（如果发生新事件则重新调度）、使用 cron 计划或允许用户或应用程序逻辑的手动触发。

请参见我们的 [memory-service](https://github.com/langchain-ai/memory-template) 模板作为参考实现。

### 记忆存储

LangGraph 将长期记忆存储为[存储](/oss/python/langgraph/persistence#memory-store)中的 JSON 文档。每个记忆都在自定义的`命名空间`（类似于文件夹）和不同的`键`（如文件名）下进行组织。命名空间通常包括用户或组织 ID 或其他标签，使其更容易组织信息。这个结构启用了记忆的分层组织。然后通过内容过滤器支持跨命名空间搜索。

```python  theme={null}
from langgraph.store.memory import InMemoryStore


def embed(texts: list[str]) -> list[list[float]]:
    # 用实际的嵌入函数或 LangChain 嵌入对象替换
    return [[1.0, 2.0] * len(texts)]


# InMemoryStore 将数据保存到内存中的字典。在生产中使用数据库支持的存储。
store = InMemoryStore(index={"embed": embed, "dims": 2})
user_id = "my-user"
application_context = "chitchat"
namespace = (user_id, application_context)
store.put(
    namespace,
    "a-memory",
    {
        "rules": [
            "用户喜欢简短、直接的语言",
            "用户只说英语和 Python",
        ],
        "my-key": "my-value",
    },
)
# 按 ID 获取"记忆"
item = store.get(namespace, "a-memory")
# 在此命名空间中搜索"记忆"，按内容等价性筛选，按向量相似性排序
items = store.search(
    namespace, filter={"my-key": "my-value"}, query="language preferences"
)
```

有关记忆存储的更多信息，请参见[持久化](/oss/python/langgraph/persistence#memory-store)指南。

---

## 了解更多

* [上下文概念概览](/oss/python/concepts/context)
* [LangChain 中的短期记忆](/oss/python/langchain/short-term-memory)
* [LangGraph 中的记忆](/oss/python/langgraph/add-memory)

***

<Callout icon="edit">
  [在 GitHub 上编辑此页面](https://github.com/langchain-ai/docs/edit/main/src/oss/concepts/memory.mdx) 或 [提交问题](https://github.com/langchain-ai/docs/issues/new/choose)。
</Callout>

<Callout icon="terminal-2">
  [通过 MCP 将这些文档连接](/use-these-docs)到 Claude、VSCode 等，以获取实时答案。
</Callout>