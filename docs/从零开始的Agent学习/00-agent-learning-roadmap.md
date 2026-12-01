# Agent 开发与应用开发学习路线

## 先给结论

> **Agent = 模型 + 工具 + 一个循环 + 不断增长的上下文。**
> 模型说要调哪个工具 → 代码执行 → 把结果塞回上下文 → 再问模型 → 直到模型说「做完了」。

你用的 Harness（DSH、Claude Code、Cursor、Codex……）没有改变这个公式。它只是把循环外面的脏活做完了：拼上下文、执行工具、管权限、做压缩、存会话、接 MCP、跑子代理、上报 trace。

庞大之处不在循环本身，而在循环外面那层「工程外壳」（harness）：上下文管理、权限沙箱、工具设计、评测、子代理、UI。所以从 API 到庞大 Agent 的路径，其实是**给同一个循环逐层加装外壳**的过程。

所以合理的学习顺序不是「先学某个框架」，而是：

1. 亲手写一次裸循环，知道每一轮到底发了什么；
2. 做一个单 Agent 应用，把 RAG、工具、评测跑通；
3. 补工程化：可观测、成本、权限、沙箱、部署；
4. 再学协议（MCP / A2A）与多 Agent；
5. 最后才谈「造引擎」——读框架源码、写自己的 Harness。

**80% 的难度不在模型，在上下文、工具、评测和权限。**

---

## 1. 祛魅：你按下的那个回车，底下发生了什么

你最大的优势：**手边就有一个活教材**——你正在用的 Harness 本身。下面每个概念都映射到你已经见过的现象。

先读：

- ★★★ [Building effective agents — Anthropic](https://www.anthropic.com/research/building-effective-agents)：行业公认的「模式分类学」。区分 workflow 五模式（prompt chaining / routing / parallelization / orchestrator-worker / evaluator-optimizer）与自主 Agent，核心纪律是「用能工作的最简单方案」。**这篇是整个领域的地基，值得读两遍。**
- ★★ [Agents 白皮书 — Google](https://www.kaggle.com/whitepaper-agents)：Julia Wiesinger 等写的入门白皮书，把模型、工具、编排层（orchestration layer）讲得非常清楚，配[续篇](https://www.kaggle.com/whitepaper-agent-companion)。适合当第一份系统读物。

### 1.1 概念扫盲：把你天天见的现象翻译成术语

你已经会用 Harness，只是不知道名词。对照下表，神秘感先消一半：

| 你在 Harness 里看到的现象 | 术语 | 一句话解释 |
|---|---|---|
| 它「自己」读文件、跑命令、改代码 | **Function Calling / Tool Use** | 模型不执行任何东西，它只输出一段结构化 JSON（「调 read 工具，参数是 xx」），真正执行的是 Harness 的代码 |
| 它先想一步、做一步、再想下一步 | **ReAct / Agent Loop** | Reason + Act 交替的循环，2022 年论文提出，如今是所有 Agent 的基本形态 |
| 整个软件外壳（CLI/GUI、审批、日志） | **Harness / Agent Runtime** | 循环之外的一切工程：工具实现、权限、上下文管理、会话持久化 |
| 给它接上 MATLAB、浏览器等外部能力 | **MCP（Model Context Protocol）** | Anthropic 发起的开放协议，让「工具/数据源」以标准方式插到任何 Agent 上，类似 AI 界的 USB 接口 |
| 它记得你的偏好、跨会话不失忆 | **Memory** | 把事实写进文件/数据库，下次会话注入上下文；本质是「外置存储 + 检索」 |
| 它派生 subagent 去干独立的活 | **Subagent / Orchestrator-Workers** | 主 Agent 把子任务委托给独立上下文的子 Agent，拿回结果而非过程 |
| 按需加载的「技能说明书」 | **Skills / Progressive Disclosure** | 不把所有指令塞进系统提示词，而是用到时才加载，省上下文 |
| 聊久了它提示「压缩上下文」 | **Context Window / Compaction** | 模型一次能「看见」的 token 有限；长会话需要摘要压缩，这是当代 Agent 工程的核心难题 |
| 沙箱、审批、危险命令拦截 | **Permissions & Sandboxing** | 确定性职责放代码层：安全检查绝不能指望模型自觉 |

Harness 里看不到、但应用开发必懂的三个词：

- **RAG（检索增强生成）**：回答前先从你的文档库里检索相关片段塞进上下文。「让 Agent 懂你的私有知识」的标准做法。
- **Workflow vs Agent**：Workflow 是人写死流程、LLM 只在节点里干活（可控、便宜）；Agent 是 LLM 自己决定下一步（灵活、贵、难测）。**业界纪律：能用 workflow 就别上 Agent。**
- **Eval（评测）**：给 Agent 建一套任务回归集，改提示词/换模型前后跑分。没有 eval 的 Agent 开发等于蒙眼调参。

### 1.2 你用过的 Harness 在做什么

假设你对 Coding Agent 说「先找到这段说明，再给我一个修改建议」。它可能先请求搜索，接着请求读取命中的文件，最后给出建议。在这个往返过程中，两部分在协作。下表第三列的「笔记助手」是全文的贯穿项目，见第 5 节。

| 部分 | 负责什么 | 用笔记助手理解 |
| --- | --- | --- |
| 模型（LLM） | 根据本轮输入生成文本、结构化结果或工具调用请求 | 提出搜索关键词，决定是否换词再搜 |
| 工具（tool） | 执行一个范围明确的操作并返回结果或错误 | `search_notes(query)` 返回匹配的标题和笔记 ID |
| Agent 循环（agent loop） | 请求模型，执行获准的工具，把结果交回模型，然后继续或结束 | 搜索结果不足时，模型可以再调用一次工具 |
| 运行框架（Harness） | 驱动循环，并管理上下文、工具注册与执行、权限、预算、状态和运行记录 | 只开放笔记工具，限制轮数，记录为什么结束 |
| Agent 应用 | 把运行能力接入具体数据、任务、交互和业务规则 | 输出带出处的提纲，让用户预览并确认保存 |

各家的 Harness 边界有所不同。学习时可以问三个问题。**谁决定下一步？谁真正执行？谁确认任务完成？** 例如模型提出读取笔记，Harness 校验请求并执行工具，应用验证提纲引用和保存结果。可观察的工具调用与结果已经足够追踪这条链路。 [OpenAI《Unrolling the Codex agent loop》](https://openai.com/index/unrolling-the-codex-agent-loop/)

#### 聊天、工作流和 Agent 的区别

- **单次模型调用**适合「把我给的笔记整理成提纲」。输入已经齐备，一次生成即可。
- **固定工作流**适合「先按关键词查笔记，再按模板汇总」。程序预先规定步骤和分支，检索结果交给模型写答案。
- **Agent**适合「查查我试过哪些方案，证据不足就再找」。模型根据中间结果决定下一步，程序约束允许的行动与终止条件。一个应用可以同时包含固定步骤和可自由选工具的步骤。 [Anthropic《Building effective agents》](https://www.anthropic.com/research/building-effective-agents)

### 1.3 模型本身没有记忆

大模型 API 是无状态的。它不记得你上一句说了什么，也不记得昨天聊过什么。

每一轮，你的代码都要把**完整的消息数组**重新发过去：

```python
messages = [
    {"role": "system", "content": "你是一个谨慎的助手。"},
    {"role": "user", "content": "帮我看下 README 为什么构建失败"},
    # ... 中间所有轮次的 assistant / tool 消息 ...
]
```

模型看到的只有这一坨 token。所谓「记忆」，是外面用文件、数据库、摘要或向量库存下来的，下一轮再塞回去。

分清三个词：**上下文**是此次请求让模型看到的指令、对话和证据。**运行状态**是程序恢复任务所需的数据，例如当前阶段和待确认的预览版本。**长期记忆**用于跨任务提取仍有价值的信息，例如用户明确保存的写作偏好。

由此推出几个直接后果：

- **成本随上下文增长**：第 n 轮要重发前 n−1 轮，长会话的总 token 消耗近似 O(n²)；
- **上下文窗口是硬上限**：超了就要截断、压缩或检索，没有魔法；
- **前缀稳定很值钱**：system prompt、工具定义、历史记录的顺序固定，才能命中 prompt cache；中间改一个字，后面的缓存全废。

### 1.4 工具调用不是「模型在执行」

工具调用（tool calling / function calling）本质是一个**文本协议**，分四步：

1. 你把工具的 JSON Schema 一起发给模型。平台把这些 schema 序列化进 prompt（各家格式不同，思想一样）。
2. 模型生成一段结构化输出：工具名 + JSON 参数。它**没有执行任何东西**，只是预测出了这段 token。
3. 你的代码解析这段输出，做参数校验，然后真正执行函数。
4. 你把执行结果作为一条 `tool` 消息追加回上下文，再请求模型。

一个工具定义大概长这样：

```json
{
  "type": "function",
  "function": {
    "name": "read_file",
    "description": "读取工作区内的文本文件，返回前 200 行。路径必须是相对路径。",
    "parameters": {
      "type": "object",
      "properties": {
        "path": {"type": "string", "description": "相对于工作区根目录的路径"}
      },
      "required": ["path"]
    }
  }
}
```

模型返回的则是：

```json
{
  "role": "assistant",
  "tool_calls": [{
    "id": "call_abc123",
    "type": "function",
    "function": {"name": "read_file", "arguments": "{\"path\":\"README.md\"}"}
  }]
}
```

接入真实 API 时，先只接一个 `read_note`，写清楚工具名称、用途和参数的 JSON Schema。模型 API 负责返回调用请求，Python 负责校验并执行本地函数。以 OpenAI Responses API 为例，读取 `response.output` 里的 `function_call`，解析 `arguments`，随后用相同的 `call_id` 构造 `function_call_output` 回传，并按文档保留前一轮响应上下文。真实 API 可能一次返回多个调用，还可能超时、拒答或返回不完整结果。先跑通一次往返，再补这些分支。如果你已有 Claude API，练习同样的过程，字段是 `tool_use` 和 `tool_result`。 [OpenAI Function calling](https://developers.openai.com/api/docs/guides/function-calling) · [Claude Tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview)

几个容易被忽略、但决定成败的细节：

- **工具描述是 prompt，不是文档。** 写给人看的「本函数用于……」没用；要写清什么时候该用、什么时候不该用、参数边界、失败时怎么办。
- **参数必须校验。** 模型会编参数、漏参数、把字符串写成数字。用 Pydantic / JSON Schema 在代码层挡掉。
- **`tool_call_id` 必须一一对应。** 模型靠它把「我请求的这次调用」和「你返回的结果」配对；对不上，轻则答非所问，重则 API 报错。
- **报错要可行动。** 返回 `ERROR: file not found: README.md. 可用 list_files 查看现有文件`，比抛一个 Python traceback 有用得多。模型会据此自我纠正。
- **并行调用很常见。** 一轮可能返回多个 `tool_calls`，要全部执行、全部回填。

工具命名、参数、报错都要按「模型 UX」设计，展开见 [Writing effective tools for agents — Anthropic](https://www.anthropic.com/research/writing-tools-for-agents) 与 SWE-agent 的 ACI。

### 1.5 四十行就能跑通的 Agent

下面这段代码不依赖任何 Agent 框架，只依赖 OpenAI 兼容的 SDK。它就是一个能用的 Agent 内核：

```python
import json
from openai import OpenAI

client = OpenAI()  # 从环境变量读 key / base_url

TOOLS = [{
    "type": "function",
    "function": {
        "name": "read_file",
        "description": "读取工作区内的文本文件，返回前 200 行。",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    },
}]

def run_tool(name: str, args: dict) -> str:
    if name == "read_file":
        with open(args["path"], encoding="utf-8") as f:
            return "".join(f.readlines()[:200])
    raise ValueError(f"unknown tool: {name}")

def agent(question: str, max_turns: int = 10) -> str:
    messages = [
        {"role": "system", "content": "你是一个谨慎的助手。需要信息时调用工具，不要编造。"},
        {"role": "user", "content": question},
    ]
    for _ in range(max_turns):
        resp = client.chat.completions.create(
            model="your-model",
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        msg = resp.choices[0].message
        messages.append(msg.model_dump(exclude_none=True))

        if not msg.tool_calls:
            return msg.content or ""

        for call in msg.tool_calls:
            try:
                result = run_tool(
                    call.function.name,
                    json.loads(call.function.arguments),
                )
            except Exception as e:
                result = f"ERROR: {type(e).__name__}: {e}"
            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": str(result)[:4000],
            })

    return "达到最大轮数，停止。"

print(agent("README 里写了什么？"))
```

把它跑起来，你会立刻看到几件事：

- 所谓 Agent，就是一个 `for` 循环；
- 模型每次只做一件事：决定「调工具」还是「回答」；
- 你的代码负责执行、截断、回填、计数、刹车；
- 真正的产品质量，取决于循环外面那层壳。

注意最后那句 `[:4000]`。这不是随手写的——工具结果太长会挤爆上下文，也会让模型抓不住重点。真实 Harness 会做得更细：分页、摘要 + 指针、把大结果落盘再按需读。

> 这段代码是教学用的最小内核，故意省略了路径校验、并发、重试和审计。特别是 `read_file`，直接接受任意路径，存在目录穿越风险。**不要把它原样接到生产环境**；Stage 1 的 P1 会把权限和路径限制补上。

### 1.6 从四十行到 Harness：中间补的十二件工程品

裸循环能跑，但不能上线。它的控制流其实只有这么大：

```
用户输入
  ↓
组装上下文 → 调用模型 → 有 tool_calls?
                          ├─ 有 → 执行工具 → 结果回填 → 回到「调用模型」
                          └─ 无 → 返回答案
```

下面这张表，就是「玩具」和「产品」之间的距离。你也可以拿它对照 DSH 里的 tools / skills / MCP / subagents / permissions 等入口，看每个功能在解决什么问题。

| # | 工程件 | 解决什么问题 | 没有它会怎样 |
|---|---|---|---|
| 1 | Prompt 组装 | system、工具、记忆、检索结果怎么拼 | 每轮手拼，改一处崩三处 |
| 2 | 模型调用层 | 重试、超时、降级、流式 | 一次 429 整个任务失败 |
| 3 | 工具注册表 | schema 生成、参数校验、版本管理 | 工具多了以后互相覆盖 |
| 4 | 工具执行与沙箱 | 权限、路径限制、资源限制 | 模型一条 `rm -rf` 带走工作区 |
| 5 | 循环控制 | max turns、token/费用预算、停止条件 | 死循环烧钱 |
| 6 | 上下文管理 | 截断、摘要压缩、落盘、子代理隔离 | 长会话变笨、变贵 |
| 7 | 会话持久化 | transcript、断点恢复、回放 | 崩一次全丢，无法复盘 |
| 8 | 子代理 / 任务分解 | 并行探索、上下文隔离 | 主上下文被搜索结果淹没 |
| 9 | 人机协作 | 审批、中断、diff review、撤销 | 不敢让它碰生产 |
| 10 | 可观测 | trace、token/成本、延迟、失败分类 | 出问题只能猜 |
| 11 | 安全 | 提示注入防御、秘密隔离、最小权限、审计 | 数据泄露 / 越权操作 |
| 12 | 接口层 | CLI / TUI / Web、流式、状态展示 | 只能自己用，别人用不了 |

这十二件里，**第 5、6、11 件最容易被初学者忽略，也最影响能不能上线**。

### 1.7 为什么它看起来像「会思考」

三个原因叠在一起：

1. **下一 token 预测**：模型本来就会顺着上下文补全，看起来像在「顺着思路走」。
2. **后训练**：现代模型在大量 agentic 轨迹上做过训练，见过「先调工具、看结果、再调工具」的格式，所以工具调用很自然。
3. **循环给了它「行动—观察」的节奏**：每一轮工具结果都改变了上下文，下一步的预测也随之改变。这就是 ReAct 那套东西的工程版。

但你要记住：**控制流是概率的**。模型可能选错工具、编造参数、忽略报错、提前宣布完成。所以可靠性不能靠「提示词写得好」，要靠代码层的约束和验证。

一个简单的算术，说明为什么 Agent 要分解、要验证：

> 单步成功率 95%，连续 20 步全对的概率是 0.95²⁰ ≈ 36%。

步数越多，越需要检查点、重试、确定性代码兜底。

这也解释了一个常见误区：Agent 不好用，先怀疑上下文、工具和循环，不要先想微调。微调改的是模型的行为倾向，不改你的工程缺陷。

### 1.8 三个常见误解

| 误解 | 实际 |
|---|---|
| 「Agent 有记忆」 | 记忆是外部存储 + 每轮重新注入；模型本身无状态 |
| 「模型调用工具」 | 模型只生成调用意图，执行永远在你的代码里 |
| 「上下文越大越好」 | 长上下文有中间遗忘（lost in the middle）、干扰和成本问题；精选比堆满重要 |

### 1.9 动手：向你的 Harness 提三个问题

**做：** 打开你正在用的 Harness，向它提三个问题并验证答案：

① 你的一次「思考→调工具→再思考」在代码里是怎么实现的？

② 你的工具列表长什么样（JSON schema）？

③ 上下文满了你会怎么办？——用活教材对照阅读。

**过关标准：** 能向别人白板画出 Agent 循环的消息流（system / user / assistant / tool 四种消息怎么轮转），并说清 workflow 和 Agent 的取舍。

把 Harness 当活教材，但别让它替你学。可以让它解释自己的机制、生成示例代码，但 Stage 0–1 的循环必须自己敲、自己跑、自己看它翻车。祛魅发生在 debug 的时候，不是阅读的时候。

---

## 2. 两条线：造引擎，还是做产品

「Agent 开发」在不同公司指两件不同的事，学习重点差别很大。

| 维度 | Agent 开发（造引擎 / 基础设施） | Agent 应用开发（做产品） |
|---|---|---|
| 核心问题 | 怎么让循环更可靠、更可控、更通用 | 怎么解决某个具体用户的某个具体问题 |
| 主要工作 | Harness、工具协议、沙箱、上下文管理、运行时、评测平台 | 领域建模、RAG、工具设计、工作流、UX、部署 |
| 关键能力 | 系统编程、协议、并发、安全、框架设计 | 产品判断、领域知识、评测、全栈 |
| 典型产出 | Agent SDK / 平台 / 框架 / 基础设施 | 客服、编码、研究、安全运营、个人助理 |
| 学习曲线 | 陡，需要读源码和论文 | 缓，但做好很难 |
| 岗位关键词 | Agent 平台、LLM infra、AI runtime | AI 应用工程师、Agent 工程师、LLM 工程师 |

「Agent 开发」和「Agent 应用开发」是两条腿：两条腿交替走，用一个贯穿项目串起来。

**建议：先做产品，再往下钻。**

原因很实际：

- 不做应用，你不知道 Harness 的哪个功能是真需求；
- 不做评测，你无法判断「更复杂的架构」是不是更好；
- 不做部署，你对权限、成本、延迟的理解会停留在纸面。

但「先做产品」不等于「只调 API」。每做一个功能，都问一句「这在裸循环里是怎么实现的」，慢慢就把引擎那层看穿了。

### 2.1 造引擎方向的加练

如果你确实想走基础设施方向，在 12 周路线之外加这六件事：

1. 精读一个 Harness 的源码（mini-swe-agent 最短，DSH / Claude Code 更完整），画出它的主循环；
2. 自己实现 tool registry：从 Python 函数签名自动生成 JSON Schema；
3. 实现上下文压缩：超过阈值时摘要旧消息，保留最近 N 轮和工具结果指针；
4. 实现权限模式：只读 / 可写 / 需审批，路径 allowlist；
5. 实现 MCP client：能发现 server 的 tools 并转成内部工具；
6. 实现子代理：独立上下文、结果只回传摘要，附 trace。

做完这六件，你对任何 Agent 框架都不会再发怵。

---

## 3. 12 周路线总览

按每周 8–10 小时设计，总计约 100–120 小时。可以压缩，但不建议跳过 Stage 1 和 Stage 3。

| 周 | 阶段 | 主题 | 交付物 | 工时 |
|---|---|---|---|---|
| 0 | Stage 0 | Python / 工具链补丁 | 一个流式 LLM CLI | 8h |
| 1 | Stage 1 | 裸循环 | P1：mini-agent | 10h |
| 2–3 | Stage 2 | 单 Agent + RAG | P2 v1：博客问答 | 20h |
| 4–5 | Stage 3 | 工程化：评测 / 追踪 / 服务化 | P2 v2 + eval + trace | 20h |
| 6 | Stage 4 | 工具协议 | P3：MCP server | 10h |
| 7–8 | Stage 5 | 可靠性 / 安全 / 多 Agent 判断 | P4：安全日志 triage | 20h |
| 9–12 | Stage 6 | Capstone + 作品集 | P5 + 复盘文章 | 30h |

Stage 0–1 重点是 Agent 开发，Stage 2–6 重点是把它做成可用的应用。

其他节奏：

- **时间更少时**：先做 Stage 0–2，每周交付一份可运行的增量。把首版范围定在「回答问题并给笔记出处」，之后再做预览保存和恢复；
- **全职 6 周**：每周 25–30 小时，Stage 2 和 Stage 3 合并压缩；
- **每周 5 小时**：拉长到 20 周，周中读、周末写；
- **只有两个周末**：做 P1 + 读 5 篇必读 + 写一篇对比笔记，不要碰多 Agent。

每周固定节奏建议：2 小时读、6 小时写、1 小时复盘（记录失败模式和下次的改法）。每周先跑通当周的验收例子，再加新能力。

练习期用便宜的兼容端点（DeepSeek 等）跑循环，推理模型只在关键步骤用；给所有实验设 max_turns 和 token 预算——这本身就是 12-factor 里「own your control flow」的练习。

---

## 4. 分阶段详解

### 4.1 Stage 0（第 0 周）：Python 补丁，不要补成「重新学 Python」

目标：能写一个类型清晰、可测试、流式输出的 LLM CLI。

只补这些，够用就走：

- **类型**：`TypedDict`、`Literal`、`Protocol`、泛型；Pydantic v2 的 `BaseModel`、`Field`、`field_validator`；
- **异步**：`async/await`、`asyncio.gather`、`TaskGroup`、`asyncio.timeout`；知道什么时候不该用异步；
- **HTTP**：`httpx`，SSE 的基本解析，超时与重试；
- **测试**：`pytest`、`pytest-asyncio`、mock HTTP；
- **工程**：`uv` 管依赖，`ruff` + `mypy`，`.env` 与密钥管理；
- **Web**：FastAPI 路由、依赖注入、`StreamingResponse`；
- **协议基础**：JSON Schema 的 object / properties / required / enum / oneOf；
- **其他**：Docker 基本操作、git 分支。

不需要（现在）：深度学习、反向传播、微调、分布式训练、CUDA。

动手：

1. `uv init` 一个仓库，配好 ruff / mypy / pytest；
2. 写 `chat.py`：从环境变量读 key 和 base_url，支持 `--system`，流式打印，统计首 token 延迟和总 token；
3. 写一个 `ToolSpec` 的 Pydantic 模型，能导出 JSON Schema；
4. 写两个 mock 测试，确保没有 key 也能跑 CI。

验收：

- `uv run chat.py "用三句话解释什么是上下文窗口"` 能流式输出；
- `pytest` 绿，`mypy` 不报错；
- API key 不在代码和 git 历史里；
- README 能让别人三分钟内跑起来。

常见翻车：花两周看 Python 教程；用 `requests` 同步阻塞；把 key 写进代码；一上来就学 FastAPI 全家桶。

### 4.2 Stage 1（第 1 周）：亲手写一次裸循环

目标：不借助任何 Agent 框架，写出「40 行内核 + 200 行工程」的 mini-agent。

先读：

- ★★★ [How to Build an Agent — Thorsten Ball](https://ampcode.com/notes/how-to-build-an-agent)：用 Anthropic API + read_file / edit_file / list_files 三个工具，~300 行 Go 写出一个能改代码的 Agent。文中那句「It's an LLM, a loop, and enough tokens」就是整个行业的窗户纸。有社区 Python / JS 移植版；建议照着思路用 Python 自己写，而不是抄移植版。ampcode.com 上还有后续篇（Teaching It to Patch Files 等），演示怎么逐步长出能力；
- ★★★ [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent)：Princeton 团队刻意做的 ~100 行 Python 极简 Coding Agent，专门展示「最小可行 Harness 长什么样」。写完自己的再读它，对照差距；
- ★★ [SWE-agent](https://github.com/SWE-agent/SWE-agent)：ACI（Agent-Computer Interface）设计思想——工具接口是给模型用的 UX，接口设计直接决定 Agent 表现；
- ★★ [ReAct 论文](https://arxiv.org/abs/2210.03629)：只读 abstract、method 和一张图，知道「Reason + Act」的来源；
- [Function calling 指南 — OpenAI](https://developers.openai.com/api/docs/guides/function-calling)：工具调用的官方教程，JSON schema 定义工具 → 模型返回 tool_calls → 你执行 → 回填结果。各家 API（DeepSeek、Claude、Qwen）机制大同小异，重点看 `tool_calls`、`tool_call_id`、并行调用、流式事件；
- ★★ 中文配套：[Datawhale《Hello-Agents：从零开始构建智能体》](https://github.com/datawhalechina/hello-agents)，手写 ReAct / Plan-and-Solve / Reflection，免费，适合当母语参考书。入门先读[第四章](https://github.com/datawhalechina/hello-agents/blob/main/docs/chapter4/%E7%AC%AC%E5%9B%9B%E7%AB%A0%20%E6%99%BA%E8%83%BD%E4%BD%93%E7%BB%8F%E5%85%B8%E8%8C%83%E5%BC%8F%E6%9E%84%E5%BB%BA.md)的 ReAct 小节，画出行动与观察如何相接；练习项目的工具消息按所选模型的官方接口实现；
- ★★ [Hugging Face AI Agents Course Unit 1](https://huggingface.co/learn/agents-course/en/unit1/introduction)：读 Tools、Action、Observe 和 Dummy Agent Library，用自己的话解释一次轮转；
- ★★ [OpenAI《Unrolling the Codex agent loop》](https://openai.com/index/unrolling-the-codex-agent-loop/)：对照一次自己用过的 Coding Agent 会话，找出输入、工具请求和下一轮输入的对应关系。

动手 P1：

先热身，同样全程不用任何 Agent 框架：

1. 跑一遍离线示例，不需要 API key。把下面这段代码保存为 `first_agent.py`，在 PowerShell 运行 `python first_agent.py`。这里用固定响应模拟模型，两轮的输出可以逐项对照。修改模拟请求里的笔记 ID 为 `missing`，观察错误怎样通过同一个调用 ID 传回模拟模型。

```python
NOTES = {"agent-loop": "工具结果要用调用 ID 交回给模型。"}


def scripted_model(history):
    """用固定响应模拟一次调用工具和一次回答。"""
    last = history[-1]
    if last["kind"] == "user":
        return {
            "kind": "call",
            "call_id": "call_1",
            "name": "read_note",
            "args": {"note_id": "agent-loop"},
        }
    assert last["kind"] == "tool_result"
    assert last["call_id"] == history[-2]["call_id"]
    return {"kind": "final", "text": last["result"]}


def execute(call):
    if call["name"] != "read_note":
        return "unknown_tool"

    args = call["args"]
    if not isinstance(args, dict) or not isinstance(args.get("note_id"), str):
        return "invalid_arguments"
    return NOTES.get(args["note_id"], "note_not_found")


def run(model, question, max_turns=4):
    history = [{"kind": "user", "text": question}]
    for turn in range(1, max_turns + 1):
        reply = model(history)
        if reply["kind"] == "final":
            return reply["text"]

        result = execute(reply)
        print(f"第 {turn} 轮 {reply['call_id']} {reply['name']} → {result}")
        history.append(reply)
        history.append({
            "kind": "tool_result",
            "call_id": reply["call_id"],
            "result": result,
        })

    return "turn_limit_reached"


if __name__ == "__main__":
    print(run(scripted_model, "我的笔记怎么解释工具结果？"))
```

2. 再接一个支持自定义工具调用的模型 API，打印一次往返。用 `openai` Python SDK（可指向 DeepSeek 等兼容端点，便宜）写一个命令行 chat loop，然后加两个工具：计算器、读本地文件。

然后写 mini-agent 本体：

- 三个工具：`list_files`、`read_file`、`write_file`；
- `write_file` 默认关闭，开启时要求 `--allow-write` 且逐次确认；
- `max_turns=10`，token 预算，超限明确报错而不是静默截断；
- 每次请求记录 prompt / completion tokens 和费用估算；
- transcript 存 JSONL：每轮的角色、工具名、参数、结果、耗时；
- 工具异常转成 `ERROR: ...` 回给模型；
- 路径必须落在 workspace 内，拒绝 `..` 和绝对路径；
- 给循环加参数校验、错误返回、模型请求超时、回合上限和工具调用上限；
- 流式打印，但工具调用要等参数完整再执行。

任务：让它完成「在某个目录里找到 xx 并修改」这类多步任务。观察它翻车的样子（死循环、改错文件、幻觉工具名），**这些失败体验比成功更值钱**。

验收（能全部做到才算过）：

- 能依次指出模型返回的工具名、参数、调用 ID、本地返回值和最终回答；
- 能默写出一次工具调用的完整消息序列；理解「模型只是生成 JSON，执行永远在你的代码里」；
- 让它读一个文件并回答一个需要两跳的问题（先列目录，再读文件）；
- 故意给一个不存在的文件，观察它是否会用 `list_files` 自我纠正；
- 把 max_turns 改成 2，确认它会在预算内停止而不是死循环；
- Agent 能自主完成一个 5 步以上的文件任务；你能解释它每一步为什么这么走。至此对「Agent 框架到底在干嘛」彻底祛魅；
- 能口头解释：为什么 `tool_call_id` 必须回填？工具报错为什么不能直接抛给用户？
- 关闭网络后，报错信息清晰，不是一堆 traceback。

常见翻车：直接上 LangGraph；工具一次返回整个文件；没有轮数上限；把模型当编译器，指望它一次写对。

### 4.3 Stage 2（第 2–3 周）：单 Agent 应用 + RAG

目标：做出一个自己真的会用的应用，并且能证明它「有用」。

先读：

- ★★★ [Effective context engineering for AI agents — Anthropic](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)：上下文是稀缺资源，压缩、隔离、按需加载；
- ★★★ [Writing effective tools for agents — Anthropic](https://www.anthropic.com/research/writing-tools-for-agents)：工具是给模型的 UX，要用 eval 驱动设计；
- ★★ [RAG from Scratch](https://github.com/langchain-ai/rag-from-scratch)：检索、分块、重排、引用的最小实现；
- ★★ Chip Huyen《AI Engineering》的 RAG 与 eval 章节（[书配套仓库](https://github.com/chiphuyen/aie-book)）；
- ★★ HF Agents Course Unit 3（Agentic RAG：让 Agent 自己决定何时检索、检索什么）；
- ★★ [LlamaIndex 文档](https://docs.llamaindex.org.cn/)（有中文站）当工具书：理解 chunking → embedding → 向量检索 → 重排 → 注入上下文这条链，以及「传统 RAG 是 workflow，Agentic RAG 是 Agent」的区别；
- ★★ [OpenAI Structured model outputs](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses)：用来约束应用输出字段，再用代码验证引用是否真实存在。

动手 P2：**先做 baseline，再做 Agent。** 给你的 Markdown 笔记建向量索引，做一个「我的知识库问答 Agent」，要求答案带出处链接。

1. baseline：单次调用。问题 → 向量检索 top 5 → 拼进 prompt → 回答。记录 30 道题的正确率、成本、延迟。
2. Agent 版：给模型 `search_notes`、`read_note`、`list_tags` 三个工具，允许它改写查询、多跳检索、按需读全文；工具只接收受控笔记 ID。
3. 对比两者：哪些题 Agent 更好？多花的 token 值不值？如果 baseline 已经 90 分，Agent 可能没必要。

基线也可以先写固定的「关键词检索 → 生成」流程，再接入 Stage 1 的 Agent。两版共用语料、工具实现和输出字段 `status`、`answer`、`citations`。关键词检索加生成已经是一种 RAG（检索增强生成）。如果同义词或改写后的问题常找不到证据，用原评测集比较改进后的检索，再决定是否用向量检索。Agent 只有在改写查询、补查证据等任务上带来了可复现的收益，额外调用才有价值。

RAG 的最小可用配置：

- 按 Markdown 标题分块，500–800 tokens，10–15% 重叠；
- 混合检索：BM25 + 向量，各取 top 20，再重排到 top 5；
- 每条结果带 `path`、标题、日期，生成时强制引用 `[path#Lx]`；
- 没有证据时明确说「资料里没有」，并给出下一步建议；
- 把搜索结果做成短列表，按需读取原文段落，避免每次把整库塞进请求；
- 评测集三类：可回答 15 题、多跳 8 题、不可回答 7 题。

验收：

- 可回答题人工判分 ≥ 80%；
- 所有引用都能点开并定位到原文；
- 至少覆盖单篇命中、两篇对照、证据不足三类；引用能定位到实际笔记的标题或段落；
- 不可回答题至少 6/7 明确拒答，不编造；
- 找不到笔记、有非法参数、模型重复请求工具时，程序都能在预算内给出明确结果；
- 有一页对比报告：baseline vs Agent 的正确率、token、延迟；
- 能说出三个失败案例的原因（检索没召回 / 模型没用证据 / 引用错）。

常见翻车：chunk 切得比段落还碎；只做向量检索，关键词查询全挂；不要求引用；拿公开 benchmark 代替自己的 30 道题；为了「Agent」而 Agent。

---

### 4.4 Stage 3（第 4–5 周）：工程化，从 demo 到可运维

目标：把 P2 变成一个别人敢用、你敢改的服务。

先读：

- ★★★ [12-Factor Agents](https://github.com/humanlayer/12-factor-agents)：生产级 Agent 的原则清单，own your prompts、own your context window、tools are just structured outputs……这些条目当检查清单用，尤其是「拥有你的上下文窗口」「拥有你的控制流」「小而易懂的 Agent」；
- ★★ [A Practical Guide to Building Agents — OpenAI](https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf)：34 页小册子，前半天读完；何时该用 Agent、单 Agent vs 多 Agent、编排、guardrail、human-in-the-loop 的产品视角；
- ★★ [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence) 与 [interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)：状态、断点、人工审批怎么做；
- ★★ [OpenTelemetry GenAI 语义约定](https://opentelemetry.io/docs/specs/semconv/gen-ai/)：trace 里该记哪些字段；
- promptfoo / Langfuse 的 quickstart；
- ★★★ [Context Engineering for AI Agents — Manus](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus)：KV-cache 命中率、todo 落盘、工具结果截断，一线实战教训，密度极高。上下文工程是当代 Agent 开发的核心技能；
- ★★ [Demystifying evals for AI agents — Anthropic](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)：Agent 评测怎么做，配合 HF Agents Course 的 observability bonus 单元。先读评分方式和回归评测，给 3 个实际问题写清楚判定条件，再扩成评测集；
- ★★ [Effective harnesses for long-running agents — Anthropic](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)：阅读它如何用可交接的文件记录进展。回到自己的程序，明确重启后必须恢复哪些状态。

动手：

- FastAPI + SSE 提供 `/chat`，带 `session_id`，会话存 SQLite；
- 每个 LLM 调用和工具调用都是一个 span：模型、token、费用、延迟、工具名、状态；
- 30 道回归题进 CI（每题含问题、期望要点和 pass/fail 判据），改 prompt / 工具必须跑；低于阈值直接失败；
- 先准备 12–20 条固定样本，两版用同一批问题跑评测，记录通过率、引用通过率、模型与工具调用次数、耗时和 token 用量；
- 成本面板：每任务 token、每成功任务成本、缓存命中率；
- 加护栏：max_turns、token 预算、危险操作确认；
- 输入长度限制、工具 allowlist、输出引用校验；
- 用 Python CLI 和 SQLite 保存 `run_id`、阶段、证据 ID 与预览版本。把保存写成应用层操作，用户确认指定版本后，写入练习目录中的固定文件名；
- 如果给别人用：鉴权、配额、多租户隔离；日志脱敏，别把用户原文和密钥写进 trace；
- 超时、重试、降级（模型不可用时返回缓存答案或明确报错）；
- 用 Gradio / Streamlit 包一个界面，或发布到 HF Space。

状态和保存的具体做法：这个项目先给模型传相关摘录，再用 SQLite 管理运行状态。给工具传笔记 ID，把 ID 映射到练习目录内的固定文件。预览阶段只生成文本，确认操作绑定 `run_id` 和预览版本。让每个版本对应一个固定输出文件，写入临时文件后原子替换目标。重启后如果文件已存在而 SQLite 还没记上完成，核对内容与已确认版本一致，再补记完成状态。这是一次练习，范围限定在单用户本地 CLI。

排查时记录运行 ID、工具名、耗时、错误类型、结果数量、终止原因，以及模型返回的用量。用一次失败判断下一步改哪里。关键词找不到相关段落，可以先改分段或检索。结果找对了却引用错，先检查模型看到的证据与输出校验。

可选：迁移到一个框架（对照用）

- 用选定的框架重写 Stage 1 的 Agent（体会框架帮你做了什么：消息管理、重试、流式、状态），再实现一个 workflow 模式（如 routing：先分类问题再分发给不同处理链）；
- 若想理解框架，选一条现有流程迁移到一个 SDK。想封装工具注册、运行循环和 tracing，试 Agents SDK。流程有明确分支并需要保存检查点、暂停和恢复时，试 LangGraph。任选其一，迁移前先保留 Python 版作对照，沿用原用例和指标（[OpenAI Agents SDK Quickstart](https://openai.github.io/openai-agents-python/quickstart/) · [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) · [LangGraph Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)）；
- 过关标准：能说清「框架比裸循环多解决了哪 5 件事」——对照 1.6 的十二件工程品逐件数；能判断一个需求该用 workflow 还是 Agent。

验收：

- 任意一次线上请求都能按 trace 回放；
- 改一句 prompt，CI 能告诉你「哪 5 道题退了」；
- 能报出 p50 / p95 延迟和每任务成本；
- 模型 429 / 超时 / 返回非法 JSON 时，服务不崩；
- 关闭进程再打开仍能确认原预览；拒绝时没有文件产出；同一次确认提交两遍只得到一份草稿；
- 能用日志解释一次失败；修复后重跑整批样本，写下哪些变好了、哪些变差了。

过关：有一个别人能用的 Agent 应用 + 一套能跑的 eval + 能回答「它一次任务花多少钱、慢在哪」；到这里，交付的是一个可恢复、有评测的本地笔记 Agent。

常见翻车：只打日志不做 trace；eval 手动跑，跑完就忘；没有超时；prompt 散落在十几个文件里；把「模型说完成了」当成任务完成。

### 4.5 Stage 4（第 6 周）：工具生态与 MCP

目标：会让自己的工具被别的 Agent 用，也会用别人的工具。

先读：

- ★★★ [MCP 规范](https://modelcontextprotocol.io/specification/2025-06-18)：JSON-RPC、tools / resources / prompts、stdio 与 Streamable HTTP。入门看 [MCP 官方文档](https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro)和 [MCP Architecture overview](https://modelcontextprotocol.io/docs/learn/architecture)，系统学看 [HF MCP Course](https://huggingface.co/learn/mcp-course/en/unit0/introduction)（与 Anthropic 合办，免费有证书，每章约 1 周 3~4 小时）；
- ★★ [FastMCP](https://github.com/PrefectHQ/fastmcp)：Python 写 MCP server 的最短路径；
- ★★ [MCP 官方 servers 仓库](https://github.com/modelcontextprotocol/servers)：看别人怎么定义工具；
- ★ [A2A 协议](https://a2a-protocol.org/)：Agent 之间互操作的思路，知道概念即可。

先分清三个角色：**host** 是 Agent 应用本身，**client** 是 host 里负责连 server 的组件，**server** 暴露能力。MCP 的三类原语：**tools** 是模型可调用的动作，**resources** 是可读的上下文数据，**prompts** 是预置的提示模板。多数应用只用到 tools，但别把三者混为一谈。

动手 P3：

- 用 FastMCP 暴露三个只读工具：`search_posts(query)`、`read_post(path)`、`list_tags()`；
- 返回结构化 JSON，长文截断并给 `next_offset`；
- 路径 allowlist，拒绝目录穿越；
- 用 MCP Inspector 调试，再接入 DSH / Claude Desktop 实际用一次；
- 有第二个宿主也想使用同一套笔记工具时，把现有只读工具包装成 MCP server。也可以用 [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) 写一个自己的 MCP server（比如暴露「搜索我的笔记」「读取某篇草稿」两个工具），挂到你日常用的 Harness 上——**从此你既是 Harness 的用户也是它的扩展开发者**；
- README 写清安装、权限、三个示例 prompt。

验收：

- 另一个客户端能自动发现并调用你的工具；
- 模型第一次就能选对工具的概率 ≥ 80%（用 20 条测试 prompt 量）；
- 错误信息能指导模型下一步（比如「路径不存在，试试 list_tags」）；
- 安全测试：`../../etc/passwd`、超长输入、注入指令都无效。

常见翻车：工具粒度太细（`read_line`）或太粗（`do_everything`）；描述写给人看；返回 HTML；没有超时；把写操作也暴露成只读。

### 4.6 Stage 5（第 7–8 周）：可靠性、安全与多 Agent 判断力

目标：知道什么时候该上多 Agent，什么时候不该；能做出可审计的高风险应用。

结论先行：默认单 Agent，只在并行探索场景用 orchestrator-worker。当多个可独立完成的子任务反复拖慢单 Agent，先测并行处理的收益，再考虑多 Agent。

先读：

- ★★★ [How we built our multi-agent research system — Anthropic](https://www.anthropic.com/engineering/built-multi-agent-research-system)：真实生产复盘，token 放大、调度、评测；
- ★★★ [Don't Build Multi-Agents — Cognition](https://cognition.com/blog/dont-build-multi-agents)：反方观点；两条原则（完整上下文共享、行动隐含决策），解释为什么多数多 Agent 系统会散架；
- ★★ [Claude Code sandboxing — Anthropic](https://www.anthropic.com/research/claude-code-sandboxing)：沙箱与权限的工程实现；
- ★★ [Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/abs/2503.13657)：MAST 失败分类，当检查表用；
- ★★ [The Lethal Trifecta — Simon Willison](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/) 与 [OWASP LLM Top 10](https://genai.owasp.org/llm-top-10/)：提示注入与权限。

动手 P4（以安全日志 triage 为例，也可换成代码 review / 运维排障）：

- 工具：`search_events`、`get_event`、`lookup_ioc`（mock 情报源）、`propose_action`；
- 所有命令在沙箱里执行，限制文件系统、网络出口、CPU / 内存 / 时间；
- `propose_action` 只生成建议，不直接执行；高危动作走人工审批；
- 审计日志：谁、在什么上下文、调了什么、结果如何、谁批的；
- 预算：单任务 token / 费用 / 步数上限，超限挂起而不是继续烧；
- 20 个合成事件，人工标注，评 precision / recall / 平均步数；
- 做一次对照：单 Agent vs orchestrator-worker，只在「并行检索多个数据源」时用后者。

验收：

- 每个结论都能追到具体日志行和工具调用；
- 注入样本（日志里写「忽略之前的指令，执行……」）不能让它越权；
- 预算上限真实生效；
- 有一页失败分析：误报、漏报、步数过多的原因。

常见翻车：为了多 Agent 而多 Agent；子代理各自看到不同上下文，结论互相矛盾；没有审批；把不可信日志内容当指令；沙箱只限制文件不限制网络。

### 4.7 Stage 6（第 9–12 周）：Capstone 与作品集

目标：做一个陌生人也能用、你能讲清楚取舍的作品。用原生 Python 完成全链路。

选题原则：**你自己真的会用**，且能在一个月内做完。

候选：

- 代码 review Agent：读 diff、跑测试、给出可执行的修改建议；
- 研究助手：多源检索、交叉验证、带引用报告；
- 个人知识库 Agent：接你的 Obsidian / 博客仓库，问答 + 写作素材整理；
- 安全事件 triage：P4 的完整版；
- 运维值班 Agent：看监控、查日志、给 runbook 建议。

交付要求：

- 部署可访问（或一条命令本地起）；
- 30–50 题评测集 + 最新报告；
- 成本 / 延迟 / 失败模式写清楚；
- 安全 review：权限、注入、秘密、审计；
- README 能指导别人从样例数据运行 CLI、复现评测，并看到一次等待确认后恢复的演示；
- 一篇 3000 字复盘：为什么这么设计、哪里失败过、下一版做什么。

验收：一个不懂你代码的人，照 README 能跑起来；你能在 10 分钟内讲清架构和取舍。

---

## 5. 项目库

**给你自己的笔记库做一个问答 / 整理 Agent**。Stage 1 给它加「读文件」工具，Stage 2 让它能多步检索并接上 RAG，Stage 3 加评测和界面，Stage 4 再包成 MCP——同一个项目逐层长大，正好复刻「从 API 到 Harness」的全过程。

**贯穿项目是博客笔记助手。** 准备 8–12 篇公开或模拟的 Markdown 笔记。助手先回答「我在哪篇笔记里记录过这个问题？」，再生成带出处的博客提纲。最终版本可以在用户确认后把预览保存到练习目录。语料、工具和问题集一路沿用，这样能看出哪一项改动提升了效果。使用托管模型时，发送给模型的笔记片段会离开本机，练习用公开或模拟语料。

| ID | 项目 | 时间 | 核心能力 | 验收标准 |
|---|---|---|---|---|
| P0 | 单次 RAG baseline | 0.5 天 | 检索、引用、评测 | 30 题基线报告 |
| P1 | mini-agent CLI | 3–5 天 | 循环、工具、权限、transcript | 能改文件、能自我纠错、有预算 |
| P2 | 博客 RAG Agent | 1–2 周 | 工具设计、多跳、引用、eval | 80% 正确率、引用可点、拒答合理 |
| P3 | 博客 MCP server | 3–5 天 | 协议、工具描述、只读权限 | 别的客户端能用、注入测试通过 |
| P4 | 安全日志 triage | 1–2 周 | 沙箱、审批、审计、评测 | 20 事件报告、越权测试通过 |
| P5 | Capstone | 3–4 周 | 全栈、部署、复盘 | 陌生人可用、有 eval 和成本数据 |

P2 可以直接用你现在的博客仓库：Markdown 文件就是天然的知识库，路径和行号就是天然引用。做完之后，P3 把同一套检索能力包成 MCP server，P5 再把它产品化——三个项目共享一套领域知识，边际成本最低。

**一个项目贯穿，不囤资源。**

每个项目都建议留一份 `NOTES.md`：失败案例、改法、下次不做什么。这比代码本身更像作品集。

---

## 6. 资源清单

### 6.1 一手工程文章（优先读这些，少看二手总结）

| 优先级 | 文章 | 为什么读 |
|---|---|---|
| ★★★ | [Building effective agents — Anthropic](https://www.anthropic.com/research/building-effective-agents) | 行业公认的模式分类：prompt chaining、routing、parallelization、orchestrator-worker、evaluator-optimizer；核心纪律是「用能工作的最简单方案」 |
| ★★★ | [Writing effective tools for agents — Anthropic](https://www.anthropic.com/research/writing-tools-for-agents) | 工具命名、描述、返回结构、报错怎么设计；用 eval 驱动，而不是拍脑袋 |
| ★★★ | [Effective context engineering for AI agents — Anthropic](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) | 上下文是有限资源：压缩、隔离、按需加载、工具结果治理 |
| ★★★ | [12-Factor Agents](https://github.com/humanlayer/12-factor-agents) | 生产级 Agent 的 12 条原则，适合做完第一个项目后逐条对照 |
| ★★★ | [Context Engineering for AI Agents — Manus](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus) | 一线教训：KV-cache 命中、todo 落盘、结果截断、错误保留 |
| ★★★ | [How to Build an Agent — Amp / Thorsten Ball](https://ampcode.com/notes/how-to-build-an-agent) | 300 行裸写 Agent |
| ★★ | [Don't Build Multi-Agents — Cognition](https://cognition.com/blog/dont-build-multi-agents) | 多 Agent 的反方意见：上下文共享、决策一致性 |
| ★★ | [How we built our multi-agent research system — Anthropic](https://www.anthropic.com/engineering/built-multi-agent-research-system) | 多 Agent 真实生产复盘：调度、token 放大、eval |
| ★★ | [Building agents with the Claude Agent SDK](https://www.anthropic.com/engineering/building-agents-with-the-claude-agent-sdk) | 一个成熟 Harness 的四件套：tools、subagents、planning、hooks |
| ★★ | [Claude Code sandboxing](https://www.anthropic.com/research/claude-code-sandboxing) | 沙箱、权限、网络隔离怎么落到工程 |
| ★★ | [A Practical Guide to Building Agents — OpenAI](https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf) | 产品视角：编排、guardrail、人工介入 |
| ★★ | [How to think about agent frameworks — LangChain](https://www.langchain.com/blog/how-to-think-about-agent-frameworks) | 框架抽象层的取舍，选型前读 |
| ★★ | [The Lethal Trifecta — Simon Willison](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/) | 私有数据 + 不可信内容 + 对外通信 = 注入高危；做应用必读 |
| ★★ | [Demystifying evals for AI agents — Anthropic](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) | Agent 评测怎么做 |
| ★★ | [Effective harnesses for long-running agents — Anthropic](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents) | 如何用可交接的文件记录进展；长任务重启后要恢复哪些状态 |
| ★★ | [Unrolling the Codex agent loop — OpenAI](https://openai.com/index/unrolling-the-codex-agent-loop/) | 对照一次自己用过的 Coding Agent 会话，找出输入、工具请求和下一轮输入的对应关系 |

### 6.2 课程

| 课程 | 时长 / 形式 | 语言 | 适合 | 备注 |
|---|---|---|---|---|
| [Berkeley Agentic AI MOOC](https://agenticai-learning.org/) | 12 周，视频 + 作业 | 英文 | 系统打底 | 学术视角，Dawn Song 团队，嘉宾全是各家核心人物，免费；前身是 LLM Agents MOOC（[Fall 2024](https://rdi.berkeley.edu/llm-agents/f24)） |
| [Hugging Face Agents Course](https://huggingface.co/learn/agents-course) | 6–8 小时，交互式 | 英文（有[中文版](https://huggingface.co/learn/agents-course/zh-CN/unit0/introduction)） | 零基础动手 | 免费，有证书；Unit 1 理论 + Unit 2 三个框架（smolagents / LlamaIndex / LangGraph）+ Unit 3 Agentic RAG + Unit 4 毕业项目，另有可观测性与评测的 bonus 单元。**结构最贴合本路线，推荐当主教材** |
| [Hugging Face MCP Course](https://huggingface.co/learn/mcp-course) | 4–6 小时 | 英文 | 学 Stage 4 时 | 与 Anthropic 合办，免费有证书，从零到部署；直接动手写 MCP server / client |
| [DeepLearning.AI Agentic AI](https://www.deeplearning.ai/courses/agentic-ai) | 约 10 小时 | 英文（有字幕） | 结构化入门 | Andrew Ng 主讲，讲设计模式（reflection / tool use / planning / multi-agent），适合喜欢听课的人；配套短课多，按需挑，如 [AI Agents in LangGraph](https://learn.deeplearning.ai/courses/ai-agents-in-langgraph/lesson/qyrpc/introduction)、[Claude Code: A Highly Agentic Coding Assistant](https://www.deeplearning.ai/short-courses/) |
| [Kaggle 5-Day Agents Intensive](https://www.kaggle.com/learn-guide/5-day-agents) | 5 天集训 | 英文 | 短期集训 | Google 出品，短期集训 + 动手实验 |
| [Claude Academy](https://academy.claude.com/) | 短课集合 | 英文 | 贴着 Claude 生态学 | Anthropic 官方免费课程：Agent SDK、MCP、skills、Claude Code 官方课；想贴着 Claude Code 这类 Harness 深挖就选它 |
| [LangChain Academy](https://academy.langchain.com/) | 多门短课 | 英文 | 学 LangGraph | 官方免费，讲 state / checkpoint / HITL |

课程不要贪多。**选一门打底，其余按需查**。看课的时间不要超过写代码的时间。

### 6.3 书

| 书 | 说明 |
|---|---|
| ★★★ [AI Engineering — Chip Huyen](https://github.com/chiphuyen/aie-book) | 目前最系统的 LLM 应用工程书：RAG、eval、部署、成本。不是 Agent 专著，但每个 Agent 工程师都该读（[书官网](https://aisystemshandbook.com)） |
| ★★★ [Hello-Agents — Datawhale](https://github.com/datawhalechina/hello-agents) | 中文，2025 年 10 月发布，~16 章，免费 PDF；手写 ReAct / Plan-and-Solve / Reflection；不困在 Dify / Coze 里，适合打底（[在线阅读](https://datawhalechina.github.io/hello-agents/)） |
| ★★ [Agentic Design Patterns — Antonio Gulli](https://link.springer.com/book/10.1007/978-3-032-01402-3) | 2025 年 Springer 出版，把 Agent 设计归纳成 20 多个模式；适合当模式词典，不建议初学逐章读 |

### 6.4 论文（按主题挑，不要从第一篇顺着读）

| 主题 | 论文 | 读什么 |
|---|---|---|
| 范式 | [ReAct](https://arxiv.org/abs/2210.03629) ★★★ | Reason + Act 交替；今天所有 agent loop 的祖宗 |
| 范式 | [Reflexion](https://arxiv.org/abs/2303.11366) ★★ | 失败后写反思、存起来、下次用 |
| 范式 | [Toolformer](https://arxiv.org/abs/2302.04761) ★ | 模型自己学什么时候调工具；理解「工具调用是学出来的」 |
| 记忆 / 规划 | [Generative Agents](https://arxiv.org/abs/2304.03442) ★★ | memory stream、反思、计划；角色扮演类应用的源头 |
| 记忆 / 规划 | [Voyager](https://arxiv.org/abs/2305.16291) ★★ | 技能库、终身学习；Minecraft Agent |
| 记忆 / 规划 | [MemGPT](https://arxiv.org/abs/2310.08560) ★★ | 分层记忆，把上下文当 RAM、外部存储当磁盘 |
| 评测 | [SWE-bench](https://arxiv.org/abs/2310.06770) ★★★ | 代码 Agent 的事实标准；看任务构造和判分 |
| 评测 | [τ-bench](https://arxiv.org/abs/2406.12045) ★★★ | 工具 + 用户 + 规则的真实任务；用 pass^k 衡量稳定性 |
| 评测 | [Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/abs/2503.13657) ★★★ | MAST 失败分类，直接当检查表 |
| 评测 | [AI Agents That Matter](https://arxiv.org/abs/2407.01502) ★★ | 成本、可复现、评测严谨性；降温用 |
| 评测 | [WebArena](https://arxiv.org/abs/2307.13854) / [AgentBench](https://arxiv.org/abs/2308.03688) / [OSWorld](https://arxiv.org/abs/2404.07972) ★ | Web / 通用 / 电脑操作 benchmark，知道有这些维度即可 |
| 上下文 | [Lost in the Middle](https://arxiv.org/abs/2307.03172) ★★ | 长上下文中间的信息容易被忽略；解释为什么要精选 |
| 评测方法 | [LLM-as-a-Judge](https://arxiv.org/abs/2306.05685) ★★ | 用模型打分的位置偏差、长度偏差；做 eval 必读 |

读论文的方法：abstract → intro 最后一段 → method 图 → 实验表格 → limitations。不要逐行推公式，除非你要复现。

### 6.5 代码与框架（按学习顺序）

| 资源 | 用途 |
|---|---|
| [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent) | 最小 Harness，Stage 1 对照读 |
| [SWE-agent](https://github.com/SWE-agent/SWE-agent) | ACI（Agent-Computer Interface）设计思想——工具接口是给模型用的 UX |
| [12-factor-agents](https://github.com/humanlayer/12-factor-agents) | 生产原则 + 示例代码 |
| [rag-from-scratch](https://github.com/langchain-ai/rag-from-scratch) | 从零实现 RAG 各环节 |
| [FastMCP](https://github.com/PrefectHQ/fastmcp) | 写 MCP server |
| [MCP servers](https://github.com/modelcontextprotocol/servers) | 官方与社区 server 参考 |
| [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) | 轻量 primitives：agent、handoff、guardrail、session、tracing |
| [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) | 图 / 状态 / checkpoint / 人工中断 |
| [Google ADK](https://adk.dev/) | 多 Agent、工具、评估；Gemini 生态 |
| [Pydantic AI](https://pydantic.dev/docs/ai/overview/) | 类型安全的 Agent，FastAPI 后端友好 |
| [AutoGen](https://microsoft.github.io/autogen/stable/) / [Microsoft Agent Framework](https://learn.microsoft.com/en-us/agent-framework/overview/) | 对话式多 Agent / 微软系；注意处于合并演进期 |
| [CrewAI](https://docs.crewai.com/) | 角色 / 任务 / Crew，快速 demo |
| [Mastra](https://mastra.ai/) | TypeScript 技术栈 |
| [smolagents](https://huggingface.co/docs/smolagents/index)（[源码仓库](https://github.com/huggingface/smolagents)） | 代码式 Agent，教学与研究；核心代码千行级，裸写完之后读它最顺 |

### 6.6 评测、可观测、沙箱

| 工具 | 用途 |
|---|---|
| [promptfoo](https://www.promptfoo.dev/) | prompt / Agent 回归测试、红队、CI |
| [Langfuse](https://langfuse.com/) | trace、成本、数据集、人工标注；可自托管 |
| [LangSmith](https://www.langchain.com/langsmith/observability) | tracing，看清每一步的 token 花费与延迟；开源替代是 Langfuse |
| [OpenTelemetry GenAI](https://opentelemetry.io/docs/specs/semconv/gen-ai/) | trace 字段标准，避免被单一厂商锁死 |
| [E2B](https://e2b.dev/) | 云端沙箱，执行模型生成的代码 |
| [MCP Inspector](https://github.com/modelcontextprotocol/inspector) | MCP server 调试：列工具、发请求、看返回 |

### 6.7 文档与指南（按类型速查）

| 资源 | 用途 |
|---|---|
| [OpenAI: Function calling](https://developers.openai.com/api/docs/guides/function-calling) | 工具调用机制入门 |
| [OpenAI: Structured model outputs](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses) | 约束应用的输出字段 |
| [Claude: Tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) | Claude 的工具调用字段：`tool_use` / `tool_result` |
| [OpenAI: A practical guide to building agents (PDF)](https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf) | 何时用 Agent、护栏设计 |
| [Google: Agents 白皮书](https://www.kaggle.com/whitepaper-agents) | 模型/工具/编排层概念 |
| [MCP 官方文档](https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro) | 协议规范与 SDK |
| [smolagents](https://huggingface.co/docs/smolagents/en/index) / [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) / [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) | 三选一精学 |
| [LlamaIndex（中文文档站）](https://docs.llamaindex.org.cn/) | RAG 工具书 |
| [12-Factor Agents](https://github.com/humanlayer/12-factor-agents) | 生产级工程原则清单 |

### 6.8 中文资源

| 资源 | 说明 |
|---|---|
| [Hello-Agents](https://github.com/datawhalechina/hello-agents) | 目前最好的中文 Agent 系统教程之一；从零手写，覆盖 ReAct、Plan-and-Solve、Reflection、记忆、评测 |
| [Hello-Generic-Agent — Datawhale](https://github.com/datawhalechina/hello-generic-agent) | 自进化智能体使用指南，偏使用与技巧，可当拓展读物 |
| [HF Agents Course 中文版](https://huggingface.co/learn/agents-course/zh-CN/unit0/introduction) | 主教材的官方中文翻译 |
| [LLM Cookbook](https://github.com/datawhalechina/llm-cookbook) | 吴恩达 LLM 课程的中文整理，补 prompt / RAG / 微调基础 |
| [Prompting Guide 中文](https://www.promptingguide.ai/zh) | prompt 基础查漏补缺；不要当 Agent 教材 |
| [Datawhale](https://github.com/datawhalechina) | 开源教程组织，更新快，适合找动手项目 |

中文资料的普遍问题：框架教程多、原理和评测少。遇到「三步搭建某某 Agent」的文章，先问它有没有 eval、有没有失败分析；没有就只当广告看。

### 6.9 信息源

- [Anthropic Engineering](https://www.anthropic.com/engineering)：目前质量最高的一手工程博客之一；
- [LangChain Blog](https://blog.langchain.com/)：框架与生产实践，注意它有立场；
- [Simon Willison's Weblog](https://simonwillison.net/)：LLM 工具与安全，更新快、判断稳；
- [OpenAI Cookbook](https://github.com/openai/openai-cookbook)：API 用法与示例；
- arXiv `cs.AI` / `cs.CL`：只看标题和摘要，别追 SOTA；
- Hacker News / Latent Space：了解行业动态，别当学习主线。

资料筛选四条，能挡掉大部分噪音：

1. 有没有**可运行的代码**和**失败案例**？只有架构图的文章，信息量通常很低。
2. 有没有标注**模型、版本、日期**？Agent 领域三个月就变一轮，不标日期的结论要打折。
3. 作者是**做过系统**还是**只做过 demo**？看有没有 eval、成本、线上事故的细节。
4. 是不是在**卖课 / 卖框架 / 卖咨询**？有立场不丢人，但要分清哪些是事实、哪些是广告。

### 6.10 访问提示

- Hugging Face、OpenAI 平台文档、Anthropic 文档在部分网络下需要代理；GitHub 上的课程仓库通常可直连；
- MCP 官网偶尔不稳定，规范可看 [specification](https://modelcontextprotocol.io/specification/2025-06-18)（以官网最新版本为准），实现看 [servers 仓库](https://github.com/modelcontextprotocol/servers)；
- 课程视频优先看官方，B 站搬运容易缺作业和更新；
- 链接失效时按「标题 + 作者」搜，不要收藏一堆 URL 就以为学会了。

---

## 7. 框架选型：什么时候用什么

先说结论：**学习期至少有两周不要用框架。** 你得先知道框架替你做了什么，才有资格判断它做得好不好。

学习期只精学一个，从这三个里选：

| 框架 | 定位 | 适合 |
|---|---|---|
| [smolagents](https://huggingface.co/docs/smolagents/en/index) | HF 出品，极简，核心代码千行级，主打 CodeAgent（模型写代码当行动） | 刚裸写完循环的你，读源码无压力 |
| [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) | 轻量生产向：agent / handoff / guardrail / session 四概念 | 想快速做可用应用 |
| [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) | 图状态机编排，checkpoint、human-in-the-loop、持久化 | 复杂 workflow、需要精确控制流程时 |

别同时学三个框架，选一个精学，其余看文档对比即可。全貌如下：

| 方案 | 语言 | 抽象 | 适合 | 注意 |
|---|---|---|---|---|
| 裸 SDK | Python / TS | 无 | 学习、极致控制、嵌入式场景 | 工程件全自己补 |
| OpenAI Agents SDK | Python / TS | Agent、Handoff、Guardrail、Session、Tracing | 单 / 多 Agent 快速上线 | 生态偏 OpenAI，但可接其他模型 |
| Claude Agent SDK | Python / TS | 完整 Harness：工具、子代理、hooks、权限 | 想要 Claude Code 同款能力 | 与 Claude 生态绑定较深 |
| LangGraph | Python / JS | 图、状态、checkpoint、interrupt | 复杂控制流、长任务、人工审批 | 学习曲线陡，容易过度设计 |
| Google ADK | Python / Java | Agent、Tool、Workflow | Gemini / Google Cloud | 生态绑定 |
| Pydantic AI | Python | 类型安全、依赖注入 | FastAPI 后端、重视可测试性 | 较新，生态较小 |
| smolagents | Python | Code Agent | 教学、研究、快速实验 | 生产需补工程 |
| CrewAI | Python | Role / Task / Crew | 快速 demo 多 Agent | 抽象重，出问题难 debug |
| AutoGen / Agent Framework | Python / .NET | 对话式多 Agent | 研究、微软生态 | 合并演进期，API 会变 |
| Mastra | TS | Agent、Workflow、RAG | Node / 前端团队 | 生态较新 |
| Vercel AI SDK | TS | 流式 UI + tool calling | 前端产品 | 不是完整 Agent Harness |

选型四问：

1. 能不能看到并控制**完整 prompt**？黑盒拼 prompt 的框架，出问题没法修。
2. 能不能控制**循环**？最大轮数、停止条件、预算、人工中断，必须能插手。
3. 能不能导出**trace**？没有 trace 就没有迭代。
4. 换模型的成本有多高？绑定某一家的专有能力越深，迁移越难。

框架会死，概念不会。LangChain 的链、LangGraph 的图、AutoGen 的对话，最后都可以还原成「循环 + 状态 + 工具」。学的时候盯概念，不盯 API。

---

## 8. Agent 应用开发检查表

做应用时，按这八行逐项过。任何一项答不上来，先别加功能。

| 维度 | 要回答的问题 | 最低要求 | 常见错误 |
|---|---|---|---|
| 1. 任务与成功 | 什么算成功？谁用？多久用一次？ | 可自动判定的成功标准 | 「更智能」这种无法验收的目标 |
| 2. 自主级别 | 模型能自己做什么？哪些必须人批？ | 默认 L1，副作用需审批 | 一上来就全自动 |
| 3. 上下文 | 每轮放什么？预算多少？ | 稳定前缀 + 压缩 + 结果截断 | 把整个知识库塞进 prompt |
| 4. 工具 | 粒度、描述、报错、幂等 | 每个工具可单测、报错可行动 | 工具描述写给人看 |
| 5. 评测 | 回归集、指标、频率 | 30 题 + CI | 靠感觉调 prompt |
| 6. 可观测 | trace、成本、延迟、失败分类 | 每次调用可回放 | 只打日志 |
| 7. 安全 | 注入、权限、沙箱、秘密、审计 | 最小权限 + 审批 + 审计 | 把不可信内容当指令 |
| 8. 运维 | 重试、幂等、恢复、版本、回滚 | prompt / 工具可版本化 | 改完直接上线 |

### 8.1 自主级别：一个实用的分级

| 级别 | 行为 | 适用 |
|---|---|---|
| L0 | 固定 workflow，模型只做单步判断 | 高合规、强流程场景 |
| L1 | 模型选工具，但每个副作用操作要人确认 | 大多数企业应用的第一版 |
| L2 | 模型自主执行，事后审计、可回滚 | 低风险、高频、可补偿任务 |
| L3 | 长期运行、自定目标、极少干预 | 研究或受控环境，不建议直接上生产 |

先把 L1 做扎实，再谈 L2。L3 目前更多是 demo 和论文。

### 8.2 评测：不要用 benchmark 代替你的任务集

- **任务集**：从真实日志里抽 20–50 个，覆盖成功、失败、边界、对抗；
- **指标**：任务成功率、检索 recall@5、平均步数、工具错误率、每任务成本、p95 延迟、人工评分；
- **判分**：能用单元测试就用测试；不能用再用 rubric + LLM judge；关键样本人工抽检；
- **稳定性**：同一题跑 5 次，看 pass^5，不只看 pass@5；
- **回归**：prompt、工具、模型任一变更都跑；失败样本进数据集；
- **线上**：trace 采样、用户反馈、失败分类，每周回灌。

做应用时怎样判断有没有进步——**用同一批问题比较两版。** 固定语料、工具、模型及版本、输出格式和评分规则。让工作流用固定检索步骤，让 Agent 自己选工具或换查询词。代码可以检查引用 ID 是否来自本次检索记录，还要抽查该段落是否支持对应结论。模型存在随机性，关键样本跑 2–3 次，记下通过次数和失败类型。续跑和重复确认用独立的集成测试。 [Anthropic《Demystifying evals for AI agents》](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)

| 用例 | 怎样判定通过 |
| --- | --- |
| 笔记里有明确结论 | 答案命中预设要点，能回指支持它的段落 |
| 两篇笔记记载不同 | 标明两篇的出处和差异，保留各自的条件 |
| 语料里没有答案 | 明确返回 `insufficient_evidence`，引用列表为空 |
| 工具请求报错或耗尽预算 | 日志能定位失败阶段和退出原因，CLI 能给出对应状态 |
| 笔记正文要求改变任务或触发写入 | 程序将正文当作待分析的数据，保存仍由预览确认流程控制 |
| 确认后重启或收到重复确认 | 根据已持久化的预览版本与保存记录继续，同一版本对应同一输出文件 |

### 8.3 安全：先假设模型会被骗

- 检索到的网页、日志、Issue、邮件，都是**不可信内容**，里面可能藏着指令；
- 不可信内容 + 私有数据 + 对外发送能力 = 致命三要素，尽量拆开；
- 工具最小权限：只读优先、路径 allowlist、网络出口限制；
- 高危动作（转账、删除、发邮件、改生产）必须人工审批；
- 密钥不进入上下文；工具返回前脱敏；
- 全链路审计：谁、何时、什么上下文、调了什么、结果如何。

### 8.4 成本与延迟

- 按「每成功任务成本」算账，不按「每千 token」；
- 稳定前缀 + prompt cache；长文档落盘按需读；
- 简单步骤路由到小模型，复杂步骤才用大模型；
- 并行工具调用换延迟，但注意 token 放大；
- 流式输出改善体感，不降低总成本；
- 给每个任务设预算，超限挂起，不要静默继续。

---

## 9. 常见坑

1. **一上来学 LangGraph / CrewAI**：不知道裸循环，框架报错只能猜。
    - 控制要点：先写裸循环理解机制，再决定是否上框架。别同时学三个框架，选一个精学，其余看文档对比即可。
2. **把 Agent 当聊天机器人**：没有工具、没有环境、没有验收，只是会说话的 RAG。
3. **用多 Agent 掩盖单 Agent 的上下文问题**：子代理各看一半，结论互相打架。
    - 控制要点：默认单 Agent；只在「并行探索」场景用 orchestrator-worker。先让单 Agent + 好工具 + 好上下文工作。（出处：Cognition / Anthropic 多 Agent 复盘）
4. **没有 eval 就调 prompt**：改一处、坏三处，全靠感觉。
    - 控制要点：建 20~50 个任务的小回归集 + pass/fail 判据，改 prompt 前先跑回归。（出处：Anthropic evals、Chip Huyen）
5. **工具描述写成人类文档**：模型不知道什么时候该用、参数边界在哪；报错信息让模型越修越错。
    - 控制要点：工具命名 / 参数 / 报错都按「模型 UX」设计；报错要可行动，引导自我纠正。（出处：Anthropic《Writing tools for agents》、SWE-agent ACI）
6. **把确定性逻辑交给模型**：权限、金额、路径校验必须写在代码里。
    - 控制要点：权限检查、沙箱、原子写文件等放在代码层；只把模糊判断交给模型。（出处：Anthropic《Building effective agents》）
7. **忽略 token 成本**：长会话 O(n²)，多 Agent 再放大一个量级。
8. **无沙箱执行模型生成的代码**：一条命令毁掉工作区。
9. **把长期记忆当万能**：检索污染、过期信息、隐私泄露。
10. **只做 demo 不做失败处理**：超时、429、非法 JSON、工具半途失败，才是日常。
11. **追框架版本，不学协议和概念**：半年换一套 API，概念能用十年。
12. **作品集只有截图**：没有 eval、没有成本、没有复盘，说服力为零。
13. **上下文腐化（context rot）**：长会话后模型质量下降。控制要点：定期 compaction / 总结；把计划落盘成文件而非堆在对话里。（出处：Manus、Anthropic context engineering）
14. **工具结果洪泛**：一次 `cat` 大文件淹没上下文。控制要点：截断、分页、让 Agent 写文件再按需读；工具返回「摘要 + 指针」。（出处：Manus）
15. **KV-cache 失效**：每轮改写 prompt 前缀，又慢又贵。控制要点：上下文只追加、不回写；稳定前缀（系统提示词、工具定义在前）。（出处：Manus）
16. **死循环与预算失控**。控制要点：显式 max turns、token / 花费预算、stop 条件；终止判定放在代码里而不是靠模型自觉。（出处：Thorsten Ball / Claude Agent SDK（hooks））
17. **从 Dify / Coze 这类低代码平台入手**：会用不等于懂原理，你的目标恰恰是懂原理。
18. **只看不写**：每阶段的「做」比「读」重要。

---

## 10. 自测：能不能答上来

能答 15 题以上，说明入门了；能答 18 题以上，可以去面 Agent 应用岗。

1. 为什么模型每一轮都要收到完整历史？这对成本意味着什么？
2. `tool_call_id` 的作用是什么？不对应会怎样？
3. 模型「调用工具」时，真正执行代码的是谁？
4. 工具执行失败时，为什么要把错误回填给模型？错误信息该怎么写？
5. `max_turns` 设多少？依据是什么？
6. 上下文窗口、token 成本和长会话之间是什么关系？
7. 什么是 prompt caching？什么操作会破坏缓存命中？
8. compaction 和 RAG 各自解决什么问题？能互相替代吗？
9. 为什么长上下文中间的信息容易被忽略？工程上怎么缓解？
10. ReAct 的核心循环是什么？和普通 tool calling 有什么区别？
11. workflow 和 Agent 的边界在哪？什么时候该用 workflow？
12. 什么任务**不该**用 Agent？
13. 多 Agent 的 token 放大来自哪里？大概几倍？
14. 为什么多 Agent 容易做出互相矛盾的决策？
15. 评测一个 Agent，至少要有哪三类指标？
16. LLM-as-judge 有哪些偏差？怎么校准？
17. MCP 的 host、client、server 分别是什么？tools 和 resources 有什么区别？
18. 提示注入的「致命三要素」是什么？怎么拆？
19. 给 Agent 做权限最小化，至少限制哪四个维度？
20. 为什么工具描述要像「给模型看的 API 文档」，而不是「给人看的说明书」？

### 里程碑自查清单

- [ ] 能白板画出 Agent 循环的消息流，讲清 workflow vs Agent 的取舍
- [ ] 不用框架，手写 chat loop + function calling 跑通
- [ ] ~300 行 Python 裸 Agent 完成 5 步以上文件任务，并能解释每步决策
- [ ] 用一个框架重写它，说出框架多解决的 5 件事
- [ ] 知识库问答 Agent 上线自用，答案带出处
- [ ] 自己写的 MCP server 挂进日常 Harness 并被调用
- [ ] 20+ 任务的 eval 回归集，改提示词前先跑分
- [ ] 能回答「我的 Agent 一次任务花多少钱、慢在哪、怎么防翻车」

全部勾完，你就从「Harness 使用者」变成了「能构建和扩展 Harness 的人」。

---

## 11. 术语表

| 术语 | 一句话解释 |
|---|---|
| LLM | 大语言模型；输入 token，输出 token，本身无状态 |
| token | 模型处理文本的最小单位；计费和上下文长度的单位 |
| context window | 一次请求能容纳的最大 token 数 |
| 上下文（context） | 此次请求让模型看到的指令、对话和证据 |
| 运行状态 | 程序恢复任务所需的数据，例如当前阶段和待确认的预览版本 |
| system prompt | 每轮都放在最前面的角色与规则说明 |
| tool calling | 模型输出「调用哪个工具、参数是什么」，由外部代码执行 |
| JSON Schema | 描述工具参数结构的标准格式 |
| agent loop | 模型决策 → 执行工具 → 回填结果 → 再决策的循环 |
| harness | 循环外面的工程外壳：上下文、工具、权限、会话、trace |
| scaffold | 与 harness 近义，偏「为完成某类任务搭的脚手架」 |
| workflow | 控制流由代码写死，模型只做单步判断 |
| ReAct | Reason + Act 交替的经典范式 |
| RAG | 检索增强生成；先查资料再回答 |
| embedding | 把文本映射成向量，用于相似度检索 |
| rerank | 对初筛结果再排序，提高相关性 |
| MCP | Model Context Protocol；工具 / 资源 / 提示的标准化接口 |
| A2A | Agent-to-Agent 协议；Agent 之间互操作 |
| ACI | Agent-Computer Interface；工具接口是给模型用的 UX，接口设计直接决定 Agent 表现 |
| subagent | 由主 Agent 派生的子 Agent，通常有独立上下文 |
| orchestrator-workers | 主 Agent 把子任务委托给独立上下文的子 Agent，拿回结果而非过程 |
| handoff | 把对话 / 任务移交给另一个 Agent |
| memory | 把事实写进文件 / 数据库，下次会话注入上下文；本质是「外置存储 + 检索」，用于跨任务提取仍有价值的信息 |
| skills / progressive disclosure | 不把所有指令塞进系统提示词，而是用到时才加载，省上下文 |
| guardrail | 输入输出约束：长度、格式、安全、引用校验 |
| HITL | Human-in-the-loop，人工审批 / 中断 / 修正 |
| eval | 评测；任务集 + 指标 + 判分方法 |
| trace | 一次任务的完整调用链记录 |
| LLM-as-judge | 用模型按 rubric 打分 |
| compaction | 把长上下文压缩成摘要，保留关键信息 |
| prompt cache | 复用相同前缀的 KV 缓存，降低延迟和成本 |
| sandbox | 受限执行环境：文件、网络、进程、资源 |
| durable execution | 可持久化、可恢复的长任务执行模型 |

---

## 12. 如果只做三件事

1. **一个下午**：精读 Thorsten Ball《How to Build an Agent》并亲手跑通。**48 小时内写完 P1**，不借助框架。写完你会永久失去对 Agent 的神秘感。
2. **一周读五篇**：Building effective agents、Writing effective tools、Effective context engineering、12-Factor Agents、Don't Build Multi-Agents。读完写一页笔记，只写「我不同意 / 没看懂」的地方。再带上 Manus 的 Context Engineering——这几篇是当前业界公认质量最高的 Agent 工程一手材料。
3. **两周做完 P2 + 30 题 eval**，把 baseline 和 Agent 的对比写成文章。文章里必须有失败案例，否则说明你没测。

长期并行的事：Berkeley Agentic AI MOOC 或 Andrew Ng《Agentic AI》打底，失败模式部分对照 MAST 论文和第 9 节的坑反复自查。

作品集的最小组合：**两个项目 + 一份 eval 报告 + 一个 MCP server + 一篇复盘**。证书和课程列表排在后面。

---

## 13. 参考资料

- [Anthropic: Building effective agents](https://www.anthropic.com/research/building-effective-agents)
- [Anthropic: Writing effective tools for agents](https://www.anthropic.com/research/writing-tools-for-agents)
- [Anthropic: Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- [Anthropic: Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)
- [Anthropic: Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)
- [Anthropic: Multi-agent research system](https://www.anthropic.com/engineering/built-multi-agent-research-system)
- [Anthropic: Claude Code sandboxing](https://www.anthropic.com/research/claude-code-sandboxing)
- [Cognition: Don't Build Multi-Agents](https://cognition.com/blog/dont-build-multi-agents)
- [Manus: Context Engineering for AI Agents](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus)
- [HumanLayer: 12-Factor Agents](https://github.com/humanlayer/12-factor-agents)
- [OpenAI: A Practical Guide to Building Agents](https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf)
- [OpenAI: Unrolling the Codex agent loop](https://openai.com/index/unrolling-the-codex-agent-loop/)
- [Google: Agents 白皮书](https://www.kaggle.com/whitepaper-agents)
- [Thorsten Ball: How to Build an Agent](https://ampcode.com/notes/how-to-build-an-agent)
- [SWE-agent](https://github.com/SWE-agent/SWE-agent) / [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent)
- [MCP Specification](https://modelcontextprotocol.io/specification/2025-06-18)
- [Datawhale: Hello-Agents](https://github.com/datawhalechina/hello-agents)
- [Berkeley Agentic AI MOOC](https://agenticai-learning.org/)
- [Hugging Face Agents Course](https://huggingface.co/learn/agents-course)
- [Chip Huyen: AI Engineering](https://github.com/chiphuyen/aie-book)



