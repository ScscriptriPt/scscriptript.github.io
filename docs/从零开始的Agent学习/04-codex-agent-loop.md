# 04 OA-codex-agent-loop

> 原文：[Unrolling the Codex agent loop](https://openai.com/index/unrolling-the-codex-agent-loop/)

*OpenAI // 2026 年 1 月 23 日 // 工程（Engineering）*

*作者：Michael Bolin，技术组成员（Member of Technical Staff）*

[Codex CLI](https://developers.openai.com/codex/cli) 是我们的跨平台本地软件 Agent，旨在安全、高效地运行在你的机器上，同时产出高质量、可靠的软件变更。自 2025 年 4 月首次发布 CLI 以来，我们在构建世界一流软件 Agent 的过程中学到了太多东西。为了分享这些洞见，本文是一个持续系列的第一篇，我们将探讨 Codex 工作原理的各个方面，以及那些来之不易的经验教训。（如果想更细致地了解 Codex CLI 的构建方式，可以查看我们的开源仓库 <https://github.com/openai/codex>。许多设计决策的细节都记录在 GitHub 的 issue 和 pull request 中，供你深入研读。）

作为开篇，我们将聚焦于 _agent 循环（agent loop）_——这是 Codex CLI 的核心逻辑，负责协调用户、模型，以及模型为完成实际软件工作所调用的工具之间的交互。希望本文能让你清楚地看到我们的 agent（或称"框架"，harness）在运用 LLM 时所扮演的角色。

在深入之前，先说明一下术语：在 OpenAI，"Codex" 涵盖一整套软件 Agent 产品，包括 Codex CLI、Codex Cloud 和 Codex VS Code 扩展。本文聚焦于 Codex _框架（harness）_，它提供了所有 Codex 体验共用的核心 agent 循环与执行逻辑，并通过 Codex CLI 呈现。为行文方便，下文将互换使用"Codex"和"Codex CLI"这两个词。

## Agent 循环

每个 AI Agent 的核心都有一个所谓的"agent 循环"。它的简化示意如下：

![标题为"Agent 循环"的示意图：展示 AI 系统如何接收用户请求、调用工具、观察结果、更新计划并返回输出。箭头连接用户输入、模型推理、工具动作与最终响应等步骤。](../assets/从零开始的Agent学习/codex-agent-loop/01.svg)

首先，agent 获取用户的 _输入（input）_，并将其纳入为模型准备的一组文本指令——也就是 _提示词（prompt）_。

下一步是查询模型：把指令发给它、请它生成回复，这个过程称为 _推理（inference）_。推理时，文本提示词首先被翻译成一系列输入 [token](https://platform.openai.com/docs/concepts#tokens)——即用于索引模型词表的整数。这些 token 随后用于对模型采样（sampling），产生新的输出 token 序列。

输出 token 被翻译回文本，成为模型的回复。由于 token 是逐个产生的，这个翻译可以在模型运行的同时进行——这就是为什么许多基于 LLM 的应用会显示流式输出。在实践中，推理通常封装在基于文本操作的 API 之后，把分词（tokenization）的细节抽象掉。

推理这一步的结果要么是 (1) 针对用户原始输入给出最终回复，要么是 (2) 请求一个由 agent 去执行的 _工具调用（tool call）_（例如"运行 `ls` 并报告输出"）。对于情形 (2)，agent 执行该工具调用，把输出追加到原始提示词上。这个输出构成新的输入，用于再次查询模型；agent 于是能把这条新信息纳入考虑、再试一次。

这个过程不断重复，直到模型不再发出工具调用、转而产生一条给用户的消息（在 OpenAI 模型中称为 _assistant 消息_，即助手消息）。很多时候这条消息直接回答了用户的原始请求，但它也可能是一个向用户提出的后续问题。

由于 agent 能执行会修改本地环境的工具调用，它的"输出"并不局限于 assistant 消息。很多情况下，软件 Agent 的主要输出是它在你的机器上写入或编辑的代码。但每一轮（turn）总是以一条 assistant 消息收尾——比如"我已经加上了你要的 `architecture.md`"——这标志着 agent 循环的终止状态。从 agent 的视角看，它的工作已完成，控制权交还给用户。

图中从 _用户输入_ 到 _agent 响应_ 的这段旅程，称为对话的一个 _回合（turn）_（在 Codex 中称为一个线程，thread）。尽管这一个 _对话回合_ 内部可能包含 **模型推理** 与 **工具调用** 之间的多次迭代。每当你向已有对话发送新消息时，对话历史都会作为新回合提示词的一部分被一并带上，其中包含之前各回合的消息和工具调用：

![标题为"多回合 Agent 循环"的示意图：展示 AI Agent 如何迭代地接收用户输入、生成动作、查询工具、更新状态并返回结果。包含带标签的步骤、箭头以及示例工具输出，说明 agent 的推理循环。](../assets/从零开始的Agent学习/codex-agent-loop/02.svg)

这意味着随着对话增长，用于模型采样的提示词长度也在增长。这个长度很关键，因为每个模型都有一个 _上下文窗口（context window）_，即单次推理调用能使用的最大 token 数。注意，这个窗口同时包含输入 _和_ 输出 token。可以想见，agent 可能在单个回合里发起数百次工具调用，从而耗尽上下文窗口。正因如此，_上下文窗口管理_ 是 agent 的众多职责之一。下面我们就来看看 Codex 是如何运行 agent 循环的。

## 模型推理

Codex CLI 向 [Responses API](https://platform.openai.com/docs/api-reference/responses) 发送 HTTP 请求来执行模型推理。我们将考察信息在 Codex 中的流动方式——Codex 使用 Responses API 来驱动 agent 循环。

Codex CLI 使用的 Responses API 端点是[可配置的](https://developers.openai.com/codex/config-advanced#custom-model-providers)，因此它可以搭配任何[实现了 Responses API](https://www.openresponses.org) 的端点：

*   [使用 ChatGPT 登录](https://github.com/openai/codex/blob/d886a8646cb8d3671c3029d08ae8f13fa6536899/codex-rs/core/src/model_provider_info.rs#L141) Codex CLI 时，端点为 `https://chatgpt.com/backend-api/codex/responses`

*   [使用 API key 认证](https://github.com/openai/codex/blob/d886a8646cb8d3671c3029d08ae8f13fa6536899/codex-rs/core/src/model_provider_info.rs#L143) 调用 OpenAI 托管模型时，端点为 `https://api.openai.com/v1/responses`

*   以 `--oss` 运行 Codex CLI、配合 [ollama 0.13.4+](https://github.com/openai/codex/pull/8798) 或 [LM Studio 0.3.39+](https://lmstudio.ai/blog/openresponses) 使用 [gpt-oss](https://openai.com/index/introducing-gpt-oss/) 时，默认使用你本机上运行的 `http://localhost:11434/v1/responses`

*   Codex CLI 也可以搭配 Azure 等云服务商托管的 Responses API 使用

下面来看 Codex 如何为对话中的第一次推理调用构造提示词。

### 构建初始提示词

作为最终用户，你在查询 Responses API 时并不会逐字指定用于模型采样的提示词。相反，你在请求中给出各种类型的输入，由 Responses API 服务端决定如何把这些信息组织成模型设计用来消费的提示词。你可以把提示词想象成一份"条目列表（list of items）"；本节将解释你的请求如何被转换成这份列表。

在初始提示词中，列表里的每个条目都关联一个角色（role）。`role` 表明关联内容应有多大的权重，取值为以下之一（按优先级递减）：`system`、`developer`、`user`、`assistant`。

[Responses API](https://platform.openai.com/docs/api-reference/responses/create) 接收一个包含众多参数的 JSON 请求体。我们关注其中三个：

*   [`instructions`](https://platform.openai.com/docs/api-reference/responses/create#responses_create-instructions)：插入模型上下文的 system（或 developer）消息

*   [`tools`](https://platform.openai.com/docs/api-reference/responses/create#responses_create-tools)：模型在生成响应期间可以调用的工具列表

*   [`input`](https://platform.openai.com/docs/api-reference/responses/create#responses_create-input)：给模型的文本、图像或文件输入列表

在 Codex 中，`instructions` 字段若用户在 `~/.codex/config.toml` 里指定了 [`model_instructions_file`](https://github.com/openai/codex/blob/338f2d634b2360ef3c899cac7e61a22c6b49c94f/codex-rs/core/src/config/mod.rs#L1474-L1483)，则从中读取；否则使用[与该模型关联的 `base_instructions`](https://github.com/openai/codex/blob/338f2d634b2360ef3c899cac7e61a22c6b49c94f/codex-rs/core/src/codex.rs#L279-L288)。模型专属的指令存放于 Codex 仓库中，并打包进 CLI（例如 [`gpt-5.2-codex_prompt.md`](https://github.com/openai/codex/blob/e958d0337e98f6398771917867d7de689dab3b7a/codex-rs/core/gpt-5.2-codex_prompt.md)）。

`tools` 字段是一系列符合 Responses API 定义模式的工具描述。对 Codex 而言，这包括 Codex CLI 自带的工具、Responses API 提供且应当开放给 Codex 的工具，以及用户提供的工具（通常经由 MCP 服务器）：

```javascript
[
  // Codex 的[默认 shell 工具](https://github.com/openai/codex/blob/99f47d6e9a3546c14c43af99c7a58fa6bd130548/codex-rs/core/src/tools/spec.rs#L278-L340)，用于在本地派生新进程。
  {
    "type": "function",
    "name": "shell",
    "description": "Runs a shell command and returns its output...",
    "strict": false,
    "parameters": {
      "type": "object",
      "properties": {
        "command": {"type": "array", "description": "The command to execute", ...},
        "workdir": {"description": "The working directory...", ...},
        "timeout_ms": {"description": "The timeout for the command...", ...},
        ...
      },
      "required": ["command"],
    }
  },

  // Codex 的[内置计划工具](https://github.com/openai/codex/blob/99f47d6e9a3546c14c43af99c7a58fa6bd130548/codex-rs/core/src/tools/handlers/plan.rs#L20-L60)。
  {
    "type": "function",
    "name": "update_plan",
    "description": "Updates the task plan...",
    "strict": false,
    "parameters": {
      "type": "object",
      "properties": {"plan":..., "explanation":...},
      "required": ["plan"]
    }
  },

  // Responses API 提供的[网络搜索工具](https://platform.openai.com/docs/guides/tools-web-search)。
  {
    "type": "web_search",
    "external_web_access": false
  },

  // 用户在 ~/.codex/config.toml 中配置的获取天气的
  // MCP 服务器。
  {
    "type": "function",
    "name": "mcp__weather__get-forecast",
    "description": "Get weather alerts for a US state",
    "strict": false,
    "parameters": {
      "type": "object",
      "properties": {"latitude": {...}, "longitude": {...}},
      "required": ["latitude", "longitude"]
    }
  }
]
```

最后，JSON 请求体中的 `input` 字段是一份条目列表。Codex 在加入用户消息之前，会[向 `input` 插入以下条目](https://github.com/openai/codex/blob/99f47d6e9a3546c14c43af99c7a58fa6bd130548/codex-rs/core/src/codex.rs#L1387-L1415)：

1.  一条 `role=developer` 的消息，描述_仅适用于 Codex 提供的 `shell` 工具_的沙箱（sandbox）——即该沙箱只约束 `tools` 部分定义的 `shell` 工具。换句话说，其他工具（例如 MCP 服务器提供的工具）不受 Codex 沙箱保护，需要自行实施防护措施。

    这条消息由模板构建，其中的关键内容来自打包进 Codex CLI 的 Markdown 片段，例如 [`workspace_write.md`](https://github.com/openai/codex/blob/1fc72c647fd52e3e73d4309c3b568d4d5fe012b5/codex-rs/protocol/src/prompts/permissions/sandbox_mode/workspace_write.md) 和 [`on_request.md`](https://github.com/openai/codex/blob/1fc72c647fd52e3e73d4309c3b568d4d5fe012b5/codex-rs/protocol/src/prompts/permissions/approval_policy/on_request.md)：

    ```text
    <permissions instructions>
      - 说明文件权限与网络访问的沙箱描述
      - 关于何时须请求用户批准才能运行 shell 命令的指令
      - Codex 可写文件夹的列表（如有）
    </permissions instructions>
    ```

2.  （可选）一条 `role=developer` 的消息，内容为从用户 `config.toml` 读取的 `developer_instructions` 值。

3.  （可选）一条 `role=user` 的消息，内容是"用户指令（user instructions）"。这些指令并非来自单一文件，而是[跨多个来源聚合](https://github.com/openai/codex/blob/99f47d6e9a3546c14c43af99c7a58fa6bd130548/codex-rs/core/src/project_doc.rs#L37-L42)而来。总体上，越具体的指令排得越靠后：

    *   `$CODEX_HOME` 中 `AGENTS.override.md` 和 `AGENTS.md` 的内容

    *   在大小限制（默认 32 KiB）内，从 `cwd` 的 Git/项目根目录（如果存在）逐级向下直到 `cwd` 本身，检查每个文件夹：只要存在 `AGENTS.override.md`、`AGENTS.md`，或 `config.toml` 中 `project_doc_fallback_filenames` 指定的文件名，就把其内容加入

    *   如果配置了任何 [skills](https://developers.openai.com/codex/skills/)：

        *   一段关于 skills 的简短前言

        *   每个 skill 的 [skill 元数据](https://github.com/openai/codex/blob/99f47d6e9a3546c14c43af99c7a58fa6bd130548/codex-rs/core/src/skills/model.rs#L6-L13)

        *   一节关于[如何使用 skills](https://github.com/openai/codex/blob/99f47d6e9a3546c14c43af99c7a58fa6bd130548/codex-rs/core/src/skills/render.rs#L20) 的说明

4.  一条 `role=user` 的消息，描述 agent 当前运行的本地环境。它会[指明当前工作目录和用户的 shell](https://github.com/openai/codex/blob/99f47d6e9a3546c14c43af99c7a58fa6bd130548/codex-rs/core/src/environment_context.rs#L51-L71)：

    ```text
    <environment_context>
      <cwd>/Users/mbolin/code/codex5</cwd>
      <shell>zsh</shell>
    </environment_context>
    ```

Codex 完成以上全部初始化 `input` 的计算之后，再把用户消息追加上去，正式开始对话。

上面的例子聚焦于每条消息的内容，但请注意：`input` 的每个元素都是带有 `type`、[`role`](https://www.reddit.com/r/OpenAI/comments/1hgxcgi/what_is_the_purpose_of_the_new_developer_role_in/) 和 `content` 的 JSON 对象，形如：

```json
{
  "type": "message",
  "role": "user",
  "content": [
    {
      "type": "input_text",
      "text": "Add an architecture diagram to the README.md"
    }
  ]
}
```

Codex 构建好要发给 Responses API 的完整 JSON 请求体后，便发起 HTTP POST 请求，并按 `~/.codex/config.toml` 中对 Responses API 端点的配置附上 `Authorization` 头（若指定了额外的 HTTP 头或查询参数，也会一并加上）。

当 OpenAI 的 Responses API 服务端收到请求后，它会依据这份 JSON 推导出给模型的提示词，方式如下（当然，Responses API 的自定义实现也可以做出不同选择）：

![快照示意图：展示 agent 循环中的单个步骤。用户请求进入模型，模型产出一条思考（thought）、一个带工具名的动作（action）以及工具输入（tool input），高亮显示调用工具之前的这个中间推理步骤。](../assets/从零开始的Agent学习/codex-agent-loop/03.svg)

可以看到，提示词中前三个条目的顺序由服务端而非客户端决定。不过在这三个条目里，只有 _system 消息_ 的内容也由服务端控制，因为 `tools` 和 `instructions` 都由客户端决定。紧随其后的就是 JSON 请求体中的 `input`，共同构成完整提示词。

现在提示词备好了，可以给模型采样了。

### 第一个回合

这个发给 Responses API 的 HTTP 请求开启了 Codex 对话中的第一个"回合"。服务端以 Server-Sent Events（[SSE](https://en.wikipedia.org/wiki/Server-sent_events)）流回应。每个事件的 `data` 是一个 JSON 负载，其 `"type"` 以 `"response"` 开头，可能长这样（完整事件列表见我们的 [API 文档](https://platform.openai.com/docs/api-reference/responses-streaming)）：

```text
data: {"type":"response.reasoning_summary_text.delta","delta":"ah ", ...}
data: {"type":"response.reasoning_summary_text.delta","delta":"ha!", ...}
data: {"type":"response.reasoning_summary_text.done", "item_id":...}
data: {"type":"response.output_item.added", "item":{...}}
data: {"type":"response.output_text.delta", "delta":"forty-", ...}
data: {"type":"response.output_text.delta", "delta":"two!", ...}
data: {"type":"response.completed","response":{...}}
```

Codex [消费这个事件流](https://github.com/openai/codex/blob/2a68b74b9bf16b64e285495c1b149d7d6ac8bdf4/codex-rs/codex-api/src/sse/responses.rs#L334-L342)，并将其重新发布为供客户端使用的内部事件对象。像 `response.output_text.delta` 这样的事件用于支持 UI 的流式显示，而 `response.output_item.added` 等其他事件则被转换为对象，追加到后续 Responses API 调用的 `input` 中。

假设第一次 Responses API 请求产生了两个 `response.output_item.done` 事件：一个 `type=reasoning`，一个 `type=function_call`。当我们带着工具调用的结果再次查询模型时，这两个事件必须体现在 JSON 的 `input` 字段里：

```javascript
[
  /* ... 原 input 数组中的前 5 个条目 ... */
  {
    "type": "reasoning",
    "summary": [
      "type": "summary_text",
      "text": "**Adding an architecture diagram for README.md**\n\nI need to..."
    ],
    "encrypted_content": "gAAAAABpaDWNMxMeLw..."
  },
  {
    "type": "function_call",
    "name": "shell",
    "arguments": "{\"command\":\"cat README.md\",\"workdir\":\"/Users/mbolin/code/codex5\"}",
    "call_id": "call_8675309..."
  },
  {
    "type": "function_call_output",
    "call_id": "call_8675309...",
    "output": "<p align=\"center\"><code>npm i -g @openai/codex</code>..."
  }
]
```

于是，后续查询中用于模型采样的提示词就变成这样：

![标注为"Snapshot 2"的示意图：展示一次工具调用之后的 agent 状态。模型收到工具观察结果（observation），产出新的思考与动作。箭头连接输入、观察与输出，说明 agent 如何迭代其推理循环。](../assets/从零开始的Agent学习/codex-agent-loop/04.svg)

特别值得注意的是：旧提示词是新提示词的_精确前缀（exact prefix）_。这是有意为之，因为它能让后续请求高效得多——我们可以借此利用 _提示词缓存（prompt caching）_（下一节谈性能时会详述）。

回看第一张 agent 循环图，推理与工具调用之间可能来回迭代许多次。提示词会持续增长，直到我们最终收到一条 assistant 消息，标志本回合结束：

```text
data: {"type":"response.output_text.done","text": "I added a diagram to explain...", ...}
data: {"type":"response.completed","response":{...}}
```

在 Codex CLI 中，我们把 assistant 消息呈现给用户，并聚焦输入框，提示用户现在轮（turn）到他们继续对话了。如果用户回复，上一回合的 assistant 消息和用户的最新消息都必须追加到下一回合请求的 `input` 中：

```javascript
[
  /* ... 上一次 Responses API 请求的全部条目 ... */
  {
    "type": "message",
    "role": "assistant",
    "content": [
      {
        "type": "output_text",
        "text": "I added a diagram to explain the client/server architecture."
      }
    ]
  },
  {
    "type": "message",
    "role": "user",
    "content": [
      {
        "type": "input_text",
        "text": "That's not bad, but the diagram is missing the bike shed."
      }
    ]
  }
]
```

同样，由于对话在延续，我们发给 Responses API 的 `input` 长度持续增加：

![标注为"Snapshot 3"的示意图：展示 agent 循环的最后阶段。收到工具结果后，模型生成结论性思考与返回给用户的最终回答。箭头说明从工具输出到完成响应的转换。](../assets/从零开始的Agent学习/codex-agent-loop/05.svg)

接下来看看这个不断增长的提示词对性能意味着什么。

### 性能考量

你也许会问："等等，随着对话推进，发给 Responses API 的 JSON 总量岂不是按_二次方（quadratic）_增长？"你说得没错。虽然 Responses API 确实支持一个可选的 [`previous_response_id`](https://platform.openai.com/docs/api-reference/responses/create#responses_create-previous_response_id) 参数来缓解这个问题，但 Codex 目前并不使用它，主要是为了保持请求完全无状态，并支持零数据保留（Zero Data Retention，ZDR）配置。

避开 `previous_response_id` 也简化了 Responses API 提供方的工作，因为它确保每个请求都是_无状态的（stateless）_。这也让支持选择了 [零数据保留（ZDR）](https://platform.openai.com/docs/guides/migrate-to-responses#4-decide-when-to-use-statefulness) 的客户变得直接，因为存储支撑 `previous_response_id` 所需的数据与 ZDR 相冲突。注意，ZDR 客户并不会因此失去利用此前回合中专有推理消息的能力，因为相关的 `encrypted_content` 可以在服务端解密。（OpenAI 会持久化 ZDR 客户的解密密钥，但不持久化其数据。）相关改动见 Codex 的 PR [#642](https://github.com/openai/codex/pull/642) 和 [#1641](https://github.com/openai/codex/pull/1641)。

一般而言，模型采样的成本远高于网络传输的成本，因此采样才是我们效率优化的主要目标。这正是提示词缓存如此重要的原因——它让我们能复用上一次推理调用的计算成果。命中缓存时，_模型采样就退化为线性而非二次方开销_。我们的[提示词缓存](https://platform.openai.com/docs/guides/prompt-caching#structuring-prompts)文档对此有更详细的说明：

_缓存命中仅在提示词内的精确前缀匹配时才可能发生。要获得缓存收益，应把指令、示例等静态内容放在提示词开头，把用户信息之类的可变内容放在末尾。图像和工具也同样适用：它们在多次请求之间必须完全一致。_

明白了这一点，我们来想想 Codex 中哪些操作会导致"缓存未命中"：

*   在对话中途改变提供给模型的 `tools`。

*   改变 Responses API 请求的目标 `model`（实际上这会改动原始提示词的第三个条目，因为它包含模型专属指令）。

*   改变沙箱配置、审批模式（approval mode）或当前工作目录。

Codex 团队在引入可能破坏提示词缓存的新功能时必须格外谨慎。举个例子，我们最初的 MCP 工具支持就引入过一个[工具枚举顺序不一致的 bug](https://github.com/openai/codex/pull/2611)，导致缓存未命中。还要注意 MCP 工具可能特别棘手，因为 MCP 服务器可以通过 [`notifications/tools/list_changed`](https://modelcontextprotocol.io/specification/2025-11-25/server/tools#list-changed-notification) 通知动态改变其提供的工具列表。在一次长对话的中途响应这个通知，可能引发代价高昂的缓存未命中。

在可行的情况下，对于对话中途发生的配置变更，我们的处理方式是向 `input` _追加_一条新消息来反映变更，而不是修改更早的消息：

*   如果沙箱配置或审批模式发生变化，我们会[插入](https://github.com/openai/codex/blob/99f47d6e9a3546c14c43af99c7a58fa6bd130548/codex-rs/core/src/codex.rs#L1037-L1057)一条新的 `role=developer` 消息，格式与原来的 `<permissions instructions>` 条目相同。

*   如果当前工作目录发生变化，我们会[插入](https://github.com/openai/codex/blob/99f47d6e9a3546c14c43af99c7a58fa6bd130548/codex-rs/core/src/codex.rs#L1017-L1035)一条新的 `role=user` 消息，格式与原来的 `<environment_context>` 相同。

为了性能上的缓存命中，我们使出了浑身解数。但还有另一个必须管理的关键资源：上下文窗口。

对于避免上下文耗尽，我们的总体策略是：当 token 数超过某个阈值后，对对话进行 _压缩（compaction）_。具体来说，我们用一份更小的新条目列表替换 `input`，这份列表要能代表整个对话，让 agent 带着对"此前发生了什么"的理解继续运行。早期的[压缩实现](https://github.com/openai/codex/pull/1527)要求用户手动执行 `/compact` 命令，它会在现有对话之外，附带用于[摘要](https://github.com/openai/codex/blob/e2c994e32a31415e87070bef28ed698968d2e549/SUMMARY.md)的自定义指令去查询 Responses API。Codex 把所得的包含摘要的 assistant 消息[用作新的 `input`](https://github.com/openai/codex/blob/e2c994e32a31415e87070bef28ed698968d2e549/codex-rs/core/src/codex.rs#L1424)，供后续回合使用。

此后，Responses API 演进出了专门的 [`/responses/compact` 端点](https://platform.openai.com/docs/guides/conversation-state#compaction-advanced)，能更高效地执行压缩。它返回[一份条目列表](https://platform.openai.com/docs/api-reference/responses/compacted-object)，可替代原来的 `input` 用于继续对话，同时腾出上下文窗口。该列表包含一个特殊的 `type=compaction` 条目，携带不透明的 `encrypted_content`，保留了模型对原始对话的潜在理解（latent understanding）。如今，当超过 [`auto_compact_limit`](https://github.com/openai/codex/blob/99f47d6e9a3546c14c43af99c7a58fa6bd130548/codex-rs/core/src/codex.rs#L2558-L2560) 时，Codex 会自动调用这个端点压缩对话。

## 后续预告

我们已经介绍了 Codex 的 agent 循环，走了一遍 Codex 在查询模型时如何构建与管理其上下文。沿途强调的实践经验与最佳做法，适用于任何在 Responses API 之上构建 agent 循环的人。

agent 循环是 Codex 的地基，但这只是开始。在接下来的文章中，我们将深入 CLI 的架构、探索工具调用（tool use）的实现，并仔细研究 Codex 的沙箱模型。

## 作者

Michael Bolin

## 致谢

特别感谢打造 Codex CLI 的整个团队。
