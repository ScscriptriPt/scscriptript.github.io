# 05 AN-writing-tools-for-agents

> 原文：[Writing effective tools for agents — with agents](https://www.anthropic.com/research/writing-tools-for-agents)

[Model Context Protocol（MCP）](https://modelcontextprotocol.io/docs/getting-started/intro)可以为 LLM Agent 提供可能多达数百个工具来解决真实世界的任务。但我们如何把这些工具变得尽可能高效？

在这篇文章中，我们介绍在各种 AI Agent 系统中提升性能最有效的技术¹。

我们将从以下几个方面展开：

*   构建并测试你的工具原型
*   与 Agent 协作，为你的工具创建并运行全面的评估（evaluation）
*   与 Claude Code 这样的 Agent 协作，自动提升你工具的性能

最后，我们总结一路发现的编写高质量工具的关键原则：

*   选择合适的工具来实现（以及决定哪些不实现）
*   为工具划分命名空间（namespacing），明确功能边界
*   让工具向 Agent 返回有意义的上下文
*   针对 token 效率优化工具的响应
*   对工具的描述和规约做提示工程

![这张图描绘了工程师如何使用 Claude Code 来评估 Agent 工具的有效性](../assets/从零开始的Agent学习/writing-tools-for-agents/01.png)

构建一个评估体系，你可以系统地度量工具的性能，还可以用 Claude Code 针对该评估自动优化工具。

## 什么是工具？

在计算领域，确定性（deterministic）系统在输入相同时每次都会产生相同输出，而非确定性（non-deterministic）系统——比如 Agent——即使起始条件相同也可能产生不同的响应。

我们传统地编写软件时，是在确定性系统之间建立契约。例如，`getWeather("NYC")` 这样的函数调用，每次被调用时都会以完全相同的方式获取纽约市的天气。

工具是一种新型软件，它反映的是确定性系统与非确定性 Agent 之间的契约。当用户问"我今天要不要带伞？"时，Agent 可能会调用天气工具、根据常识直接回答，甚至先反问一个关于地点的澄清问题。有时，Agent 也可能会产生幻觉（hallucinate），甚至搞不懂该怎么使用一个工具。

这意味着在为 Agent 编写软件时，我们需要从根本上重新思考方法：不是按照为其他开发者或系统编写函数和 API 的方式去写工具和 [MCP 服务器](https://modelcontextprotocol.io/)，而是要为 Agent 来设计它们。

我们的目标是扩大 Agent 能够有效解决广泛任务的"表面积"——让 Agent 可以通过工具追求多种成功的策略。幸运的是，根据我们的经验，对 Agent 来说最"符合人体工学（ergonomic）"的工具，往往对人类来说也出奇地直观易懂。

## 如何编写工具

本节介绍如何与 Agent 协作，既编写工具、也改进你交给 Agent 的工具。先快速搭建工具原型并在本地测试，然后运行全面的评估来衡量后续改动。与 Agent 并肩工作，反复进行"评估—改进"的循环，直到 Agent 在真实任务上取得强劲表现。

### 搭建原型

如果不亲自上手，很难预判 Agent 会觉得哪些工具顺手、哪些不顺手。先快速搭一个工具原型。如果你用 [Claude Code](https://www.anthropic.com/claude-code) 来编写工具（可能一次性生成），建议给 Claude 提供工具所依赖的任何软件库、API 或 SDK 的文档（包括 [MCP SDK](https://modelcontextprotocol.io/docs/sdk)）。对 LLM 友好的文档通常可以在官方文档站点的扁平 `llms.txt` 文件中找到（比如我们 [API 的](https://docs.anthropic.com/llms.txt)）。

把你的工具封装成一个[本地 MCP 服务器](https://modelcontextprotocol.io/docs/develop/connect-local-servers)或 [Desktop 扩展（Desktop extension，DXT）](https://www.anthropic.com/engineering/desktop-extensions)，你就能在 Claude Code 或 Claude Desktop 应用中连接并测试这些工具。

*   要把本地 MCP 服务器连接到 Claude Code，运行 `claude mcp add <name> <command> [args...]`。
*   要把本地 MCP 服务器或 DXT 连接到 Claude Desktop 应用，分别进入 `Settings > Developer` 或 `Settings > Extensions`。

工具也可以直接传入 [Anthropic API](https://docs.anthropic.com/en/docs/agents-and-tools/tool-use/overview) 调用进行程序化测试。

自己先测试这些工具，找出任何粗糙之处。收集用户反馈，建立对你期望工具支撑的用例和提示词的直觉。

### 运行评估

接下来，你需要通过运行评估来度量 Claude 使用你工具的表现。从生成大量基于真实使用场景的评估任务开始。我们建议与 Agent 协作来分析结果并决定如何改进工具。完整的端到端流程见我们的[工具评估 cookbook](https://platform.claude.com/cookbook/tool-evaluation-tool-evaluation)。

![这张图表测量了人工编写与 Claude 优化的 Slack MCP 服务器在测试集上的准确率](../assets/从零开始的Agent学习/writing-tools-for-agents/02.png)

我们内部 Slack 工具在保留测试集（held-out test set）上的表现

#### 生成评估任务

有了早期原型，Claude Code 可以快速探索你的工具并创建数十个提示-响应对。提示词应当源自从真实使用场景、基于真实的数据源和服务（例如内部知识库和微服务）。我们建议避免过于简单或表面的"沙盒（sandbox）"环境——它们无法以足够的复杂度对工具形成压力测试。强的评估任务可能需要多次工具调用——有时多达几十次。

以下是几个强任务的例子：

*   下周和 Jane 约个会讨论我们 Acme Corp 的最新项目。附上我们上次项目规划会议的纪要，并预订一间会议室。
*   客户 ID 9182 报告称单次购买尝试被扣款三次。找出所有相关日志条目，并判断是否有其他客户受到同一问题影响。
*   客户 Sarah Chen 刚提交了取消订阅请求。准备一份挽留方案。确定：(1) 他们离开的原因，(2) 什么样的挽留方案最有吸引力，(3) 在给出方案前我们应注意的风险因素。

以下是一些较弱的任务：

*   下周和 jane@acme.corp 约个会。
*   在支付日志中搜索 `purchase_complete` 和 `customer_id=9182`。
*   找出客户 ID 45892 的取消请求。

每个评估提示词都应当配一个可验证的响应或结果。验证器（verifier）可以简单到对标准答案和采样响应做精确字符串比较，也可以高级到请 Claude 来评判响应。要避免过于严格的验证器——它们会因为格式、标点或合法的替代表述这类无关差异而错误地拒绝正确答案。

对每个提示-响应对，你还可以（可选地）指定期望 Agent 在解题时调用的工具，以衡量 Agent 在评估中是否真正理解了每个工具的用途。但由于正确解题可能存在多条有效路径，尽量不要过度指定或过拟合到特定策略。

#### 运行评估

我们建议用直接的 LLM API 调用以编程方式运行评估。使用简单的 Agent 循环（把 LLM API 调用和工具调用交替包裹在 `while` 循环里）：每个评估任务一个循环。每个评估 Agent 拿到一个任务提示词和你的工具。

在评估 Agent 的系统提示词中，我们建议指示 Agent 不仅输出结构化的响应块（用于验证），还要输出推理与反馈块。指示 Agent 在工具调用与响应块*之前*输出这些内容，可以触发思维链（chain-of-thought，CoT）行为，从而提升 LLM 的有效智能水平。

如果你用 Claude 跑评估，可以直接开启[交错思考（interleaved thinking）](https://docs.anthropic.com/en/docs/build-with-claude/extended-thinking#interleaved-thinking)获得类似的"现成"功能。这会帮助你探究 Agent 为什么调用或不调用某些工具，并指出工具描述和规约中需要改进的具体位置。

除了顶层准确率，我们建议收集其他指标，如单次工具调用和单个任务的总运行时间、工具调用总次数、总 token 消耗以及工具错误。跟踪工具调用可以帮助揭示 Agent 常用的工作流，并为工具整合提供机会。

![这张图表测量了人工编写与 Claude 优化的 Asana MCP 服务器在测试集上的准确率](../assets/从零开始的Agent学习/writing-tools-for-agents/03.png)

我们内部 Asana 工具在保留测试集上的表现

#### 分析结果

Agent 是你发现问题的得力伙伴，能对从工具描述自相矛盾、工具实现低效到工具 schema 令人困惑等各种问题提供反馈。但请记住：Agent 在反馈和响应中*省略*了什么，往往比它说了什么更重要。LLM 并不总是[言由心声](https://www.anthropic.com/research/tracing-thoughts-language-model)。

观察你的 Agent 在哪些地方卡住或困惑。通读评估 Agent 的推理与反馈（或 CoT）来发现粗糙之处。检查原始对话记录（包括工具调用和工具响应），捕捉任何 CoT 中没有明确描述的行为。要学会读出言外之意；记住你的评估 Agent 并不一定知道正确答案和正确策略。

分析你的工具调用指标。大量冗余的工具调用可能意味着分页或 token 限制参数需要重新调整大小；大量因参数无效导致的工具错误可能意味着工具描述需要更清晰或需要更好的示例。当我们发布 Claude 的[网络搜索工具](https://www.anthropic.com/news/web-search)时，我们发现 Claude 会在工具的 `query` 参数后面不必要地追加 `2025`，这使搜索结果产生偏差、降低了性能（我们通过改进工具描述把 Claude 引回了正轨）。

### 与 Agent 协作

你甚至可以让 Agent 替你分析结果并改进工具。只需把评估 Agent 的对话记录拼接起来，粘贴进 Claude Code。Claude 非常擅长分析对话记录并一次性重构大量工具——例如确保在做出新改动时，工具实现与描述始终保持自洽。

事实上，本文的大部分建议都来自我们与 Claude Code 反复优化内部工具实现的过程。我们的评估构建在内部工作区之上，镜像了内部工作流的复杂度，包含真实的项目、文档和消息。

我们依赖保留测试集来确保没有过拟合到"训练"评估上。这些测试集显示，我们能榨取出的额外性能提升，甚至超过了"专家级"工具实现的成果——无论那些工具是我们的研究员手工写的，还是由 Claude 自己生成的。

下一节，我们将分享从这个过程中学到的一些经验。

## 编写高效工具的原则

本节把我们的经验提炼为几条指导原则。

### 为 Agent 选择合适的工具

更多的工具并不总是带来更好的结果。我们观察到的一个常见错误是：工具只是简单包装（wrap）现有软件功能或 API 端点——不管这些工具是否适合 Agent。这是因为 Agent 与传统软件有着不同的"可供性（affordances）"——也就是说，它们感知自己能用这些工具采取哪些行动的方式不同。

LLM Agent 的上下文（context）有限（即可同时处理的信息量有上限），而计算机内存既便宜又充足。考虑"在通讯录里查找一个联系人"这个任务。传统软件可以高效地逐个存储和处理联系人列表，逐一核对后再看下一个。

但如果一个 LLM Agent 使用了一个返回*全部*联系人的工具，然后不得不逐 token 读过去，那就是在把有限的上下文空间浪费在无关信息上（想象一下靠从上到下逐页翻阅通讯录来找联系人——也就是暴力搜索）。更好也更自然的做法（对 Agent 和人类都一样）是先跳到相关页面（比如按字母顺序定位）。

我们建议先构建少量瞄准特定高影响力工作流、与你的评估任务相匹配的深思熟虑的工具，然后再逐步扩展。在通讯录这个例子里，你可能选择实现 `search_contacts` 或 `message_contact` 工具，而不是 `list_contacts` 工具。

工具可以整合功能，在底层处理*多个*离散操作（或 API 调用）。例如，工具可以在响应中附带相关的元数据来丰富结果，或者把经常串联出现的多步任务合并为一次工具调用。

以下是一些例子：

*   与其实现 `list_users`、`list_events`、`create_event` 三个工具，考虑实现一个 `schedule_event` 工具，自动查找空闲时间并完成排期。
*   与其实现 `read_logs` 工具，考虑实现一个 `search_logs` 工具，只返回相关日志行及其周围上下文。
*   与其实现 `get_customer_by_id`、`list_transactions`、`list_notes`，实现一个 `get_customer_context` 工具，一次性汇总该客户所有近期且相关的信息。

确保你构建的每个工具都有清晰、独特的用途。工具应当让 Agent 能够像人类在拥有相同底层资源时那样分解并解决问题，同时减少本来会被中间输出消耗掉的上下文。

太多工具或功能重叠的工具也会干扰 Agent 采用高效策略。精心、有选择地规划你构建（或不构建）哪些工具，回报非常可观。

### 为工具划分命名空间

你的 AI Agent 可能会访问几十个 MCP 服务器、几百个不同的工具——包括其他开发者提供的。当工具功能重叠或用途模糊时，Agent 会搞不清该用哪个。

命名空间（把相关工具归到共同的词前缀下）可以帮助在众多工具之间划清边界；MCP 客户端有时会默认这么做。例如，按服务划分命名空间（如 `asana_search`、`jira_search`）以及按资源划分（如 `asana_projects_search`、`asana_users_search`），可以帮助 Agent 在正确的时机选对工具。

我们发现，前缀式与后缀式命名空间的选择对工具使用评估有不可忽视的影响。影响因 LLM 而异，我们鼓励你根据自己的评估来选择命名方案。

Agent 可能调错工具、用对的工具配错的参数、调用太少的工具，或者错误地处理工具响应。通过有选择地实现那些名称反映任务自然划分的工具，你既减少了加载到 Agent 上下文中的工具和工具描述数量，又把一部分 Agent 计算从上下文中卸载回工具调用本身。这就降低了 Agent 整体的犯错风险。

### 让工具返回有意义的上下文

同理，工具实现应当注意只向 Agent 返回高信号量（high signal）的信息。应当优先考虑上下文的关联性而非灵活性，避免返回底层技术标识符（例如 `uuid`、`256px_image_url`、`mime_type`）。像 `name`、`image_url`、`file_type` 这样的字段更可能直接支持 Agent 的后续行动和响应。

与晦涩的标识符相比，Agent 处理自然语言的名称、术语或标识符通常要成功得多。我们发现，仅仅把任意的字母数字 UUID 解析为更有语义、更可解释的语言（甚至是 0 起始的 ID 方案），就能显著减少幻觉、提升 Claude 在检索任务上的精确度。

在某些情况下，Agent 可能需要同时使用自然语言和技术标识符两种输出，哪怕只是为了触发下游工具调用（例如 `search_user(name='jane')` → `send_message(id=12345)`）。你可以通过在工具中暴露一个简单的 `response_format` 枚举参数来两者兼顾，让 Agent 控制工具返回 `"concise"`（简洁）还是 `"detailed"`（详细）的响应（见下图）。

你可以添加更多格式以获得更大灵活性，类似于 GraphQL——你可以精确选择要接收哪些信息。下面是控制工具响应详细程度的 ResponseFormat 枚举示例：

```
enum ResponseFormat {
   DETAILED = "detailed",
   CONCISE = "concise"
}
```

下面是一个详细工具响应的示例（206 个 token）：

![这段代码截图展示了一个详细的工具响应示例](../assets/从零开始的Agent学习/writing-tools-for-agents/04.png)

下面是一个简洁工具响应的示例（72 个 token）：

![这段代码截图展示了一个简洁的工具响应](../assets/从零开始的Agent学习/writing-tools-for-agents/05.png)

Slack 的会话帖（thread）和帖子回复由唯一的 `thread_ts` 标识，获取帖子回复时需要它。`thread_ts` 和其他 ID（`channel_id`、`user_id`）可以从 `"detailed"` 工具响应中取得，以支持需要这些 ID 的后续工具调用。`"concise"` 工具响应只返回帖子内容、不含 ID。在这个例子中，使用 `"concise"` 响应大约节省了三分之二的 token。

甚至你的工具响应结构——比如 XML、JSON 或 Markdown——也会影响评估表现：没有放之四海而皆准的方案。这是因为 LLM 是基于 next-token 预测训练的，在与训练数据匹配的格式上往往表现更好。最优的响应结构因任务和 Agent 而异，我们鼓励你根据自己的评估选择最佳响应结构。

### 针对 token 效率优化工具响应

优化上下文的*质量*很重要，但优化工具响应返回给 Agent 的上下文*数量*同样重要。

我们建议：对于可能消耗大量上下文的工具响应，实施分页、范围选择、过滤和/或截断的某种组合，并设置有合理默认值的参数。对于 Claude Code，我们默认把工具响应限制在 25,000 个 token。我们预期 Agent 的有效上下文长度会随时间增长，但对上下文高效工具的需求会一直存在。

如果你选择截断响应，务必用有帮助的指令引导 Agent。你可以直接鼓励 Agent 采用更节省 token 的策略，比如在知识检索任务中做多次小而精准的搜索，而不是一次大而泛的搜索。同理，如果某次工具调用抛出错误（例如输入校验失败），你可以对错误响应做提示工程，清晰传达具体、可执行的改进建议，而不是返回不透明的错误码或 traceback。

下面是一个被截断的工具响应示例：

![这张图展示了一个被截断的工具响应示例](../assets/从零开始的Agent学习/writing-tools-for-agents/06.png)

下面是一个没有帮助的错误响应示例：

![这张图展示了一个无帮助的工具响应示例](../assets/从零开始的Agent学习/writing-tools-for-agents/07.png)

下面是一个有帮助的错误响应示例：

![这张图展示了一个有帮助的错误响应示例](../assets/从零开始的Agent学习/writing-tools-for-agents/08.png)

工具的截断与错误响应可以引导 Agent 采用更节省 token 的工具使用行为（如使用过滤器或分页），或给出正确格式的工具输入示例。

### 为你的工具描述做提示工程

接下来是我们提升工具最有效的方法之一：为工具的描述和规约做提示工程。因为它们会被加载进 Agent 的上下文，可以集体性地引导 Agent 形成有效的工具调用行为。

编写工具描述和规约时，想象你会如何向团队新成员介绍这个工具。考虑你可能隐含带上的上下文——专门的查询格式、小众术语的定义、底层资源之间的关系——并把它们显式写出来。通过清晰描述（并用严格的数据模型强制执行）预期的输入和输出来消除歧义。尤其要注意输入参数命名不能含糊：与其用一个叫 `user` 的参数，不如用一个叫 `user_id` 的参数。

有了评估体系，你可以更有把握地度量提示工程的效果。即使是工具描述上的小改进也能带来显著的提升。在我们对工具描述做了精确的完善之后，Claude Sonnet 3.5 在 [SWE-bench Verified](https://www.anthropic.com/engineering/swe-bench-sonnet) 评估上达到了当时最优（state-of-the-art）的表现，错误率大幅下降、任务完成度显著提升。

更多工具定义的最佳实践见我们的[开发者指南](https://docs.anthropic.com/en/docs/agents-and-tools/tool-use/implement-tool-use#best-practices-for-tool-definitions)。如果你为 Claude 构建工具，我们还建议阅读工具如何被动态加载进 Claude 的[系统提示词](https://docs.anthropic.com/en/docs/agents-and-tools/tool-use/implement-tool-use#tool-use-system-prompt)。最后，如果你在为 MCP 服务器编写工具，[工具注解（tool annotations）](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)有助于声明哪些工具需要访问开放世界或会做出破坏性变更。

## 展望未来

要为 Agent 构建高效的工具，我们需要把软件开发实践从可预测的确定性模式转向非确定性模式。

通过本文描述的这种迭代、评估驱动的过程，我们总结出了成功工具的共同特征：精心且清晰地定义、审慎地使用 Agent 上下文、能够在多样工作流中彼此组合，并让 Agent 能够直观地解决真实世界任务。

未来，我们预期 Agent 与世界交互的具体机制会不断演进——从 MCP 协议的更新，到底层 LLM 本身的升级。用系统化的、评估驱动的方法来改进 Agent 的工具，我们就能确保：随着 Agent 能力越来越强，它们使用的工具也同步进化。

## 作者与致谢

### 致谢

本文由 Ken A 撰写，来自以下部门的同事做出了宝贵贡献：Research（Barry Zhang、Zachary Witten、Daniel Jiang、Matt Bell、Maggie Vo）、MCP（Theodora Chu、John Welsh、David Soria Parra、Adam Jones）、产品工程（Santiago Seira）、市场（Molly Vorwerck）、设计（Drew Roper）以及 Applied AI（Christian Ryan、Alexander Bricken）。

¹ 指在不改动底层 LLM 本身训练的前提下。
