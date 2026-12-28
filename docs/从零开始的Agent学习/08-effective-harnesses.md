# 08 AN-effective-harnesses

> 原文：[Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)

随着 AI Agent 的能力不断增强，开发者越来越多地要求它们承担需要数小时甚至数天持续工作的复杂任务。然而，如何让 Agent 跨多个上下文窗口（context window）取得稳定一致的进展，仍然是一个开放问题。

长时运行 Agent 的核心挑战在于：它们必须在离散的会话（session）中工作，而每个新会话开始时对之前发生的事情毫无记忆。想象一个由轮班工程师组成的软件项目，每位新工程师到岗时都不记得上一班发生了什么。由于上下文窗口有限，而大多数复杂项目又无法在单个窗口内完成，Agent 需要一种在编码会话之间架桥的方法。

我们开发了一套两部分的方案，使 [Claude Agent SDK](https://platform.claude.com/docs/en/agent-sdk/overview) 能够跨多个上下文窗口有效工作：**初始化 Agent（initializer agent）**在首次运行时搭好环境，**编码 Agent（coding agent）**则负责在每个会话中取得增量进展，同时为下一个会话留下清晰的工件（artifact）。相关代码示例见配套的 [quickstart](https://github.com/anthropics/claude-quickstarts/tree/main/autonomous-coding)。

## 长时运行 Agent 问题

Claude Agent SDK 是一个强大的通用 Agent 框架（harness），擅长编程，也擅长其他需要模型使用工具来收集上下文、规划并执行的任务。它具备上下文管理能力（例如压缩 compaction），使 Agent 能在不耗尽上下文窗口的情况下持续处理任务。理论上，有了这样的配置，Agent 应该可以无限期地持续产出有用的工作。

然而，仅靠压缩并不够。即使是开箱即用的前沿编码模型——比如 Opus 4.5 跑在 Claude Agent SDK 上、跨多个上下文窗口循环执行——如果只给一个高层提示词（例如"构建一个 [claude.ai](https://claude.ai) 的克隆"），也达不到生产级 Web 应用的水准。

Claude 的失败表现为两种模式。第一，Agent 倾向于一次做太多事情——本质上就是想"一锤子"把整个应用做完。这常常导致模型在实现到一半时耗尽上下文，下一个会话开始时，某个功能实现了一半、又没有任何文档记录。Agent 不得不去猜之前发生了什么，并花大量时间先把应用恢复到能跑的基本状态。即便有压缩也一样——压缩传给下一个 Agent 的指令并不总是清晰完整。

第二种失败模式通常出现在项目后期。在一些功能已经建成之后，后来的 Agent 实例环顾四周、看到已有进展，就宣布任务完成。

这把问题分解成了两部分。第一，我们需要搭建一个初始环境，为给定提示词所要求的*全部*功能立下根基，让 Agent 得以按步骤、按功能逐个推进。第二，我们应当提示每个 Agent 在朝目标取得增量进展的同时，在会话结束时把环境留在干净状态。所谓"干净状态"，指的是适合合并进主干分支的代码：没有重大 bug，代码整洁、文档完善，总之一位开发者不需要先收拾无关的烂摊子就能轻松开始新功能开发。

在内部实验中，我们用一套两部分方案来解决这些问题：

1.  **初始化 Agent**：第一个 Agent 会话使用专门的提示词，要求模型搭建初始环境：一个 `init.sh` 脚本、一个记录各 Agent 工作日志的 `claude-progress.txt` 文件，以及一个显示新增了哪些文件的初始 git 提交。
2.  **编码 Agent**：此后每个会话都要求模型取得增量进展，并留下结构化的更新。¹

这里的关键洞察是：让 Agent 在用全新上下文窗口启动时，能够快速了解工作状态——这正是 `claude-progress.txt` 文件配合 git 历史所实现的。这些做法的灵感来自"高效的软件工程师每天都在做什么"。

## 环境管理

在更新版的 [Claude 4 提示指南](https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/claude-4-best-practices#multi-context-window-workflows)中，我们分享过多上下文窗口工作流的一些最佳实践，包括一种"第一个上下文窗口使用不同提示词"的框架结构。这个"不同的提示词"要求初始化 Agent 搭好环境，备齐未来编码 Agent 高效工作所需的全部上下文。这里我们深入讲讲这样环境中几个关键组件。

### 功能清单

为了解决 Agent 想一口气做完整个应用、或过早认为项目已完成的问题，我们提示初始化 Agent 基于用户的初始提示词编写一份详尽的功能需求文件。在 [claude.ai](https://claude.ai) 克隆这个例子里，这意味着 200 多项功能，比如"用户可以新建对话、输入查询、按下回车、看到 AI 回复"。这些功能起初全部被标记为"failing"（未通过），这样后来的编码 Agent 就对完整功能的样子有一张清晰的蓝图。

```json
{
    "category": "functional",
    "description": "New chat button creates a fresh conversation",
    "steps": [
      "Navigate to main interface",
      "Click the 'New Chat' button",
      "Verify a new conversation is created",
      "Check that chat area shows welcome state",
      "Verify conversation appears in sidebar"
    ],
    "passes": false
  }
```

我们提示编码 Agent 只能通过修改 passes 字段的状态来编辑这个文件，并使用措辞强硬的指令，比如"删除或修改测试是不可接受的，因为这会导致功能缺失或带 bug。"经过一些实验，我们最终选定用 JSON 存放这份清单——相比 Markdown 文件，模型不太会随意改动或覆盖 JSON 文件。

### 增量进展

有了初始环境脚手架之后，下一版编码 Agent 被要求一次只做一个功能。这个增量式方法恰好解决了 Agent 贪多求全的倾向。

在增量工作的前提下，模型在改动代码后把环境保持在干净状态仍然至关重要。实验发现，激发这种行为最好的方式是要求模型把进展提交到 git（附清晰的提交信息），并在进度文件中写下工作总结。这让模型可以用 git 回滚糟糕的代码改动、恢复到代码库的可用状态。

这些做法同时提升了效率——Agent 不必再猜测发生了什么、不必再把时间花在让基本可运行状态失而复得上。

### 测试

我们观察到的最后一个重要失败模式，是 Claude 倾向于在没有充分测试的情况下把功能标记为完成。若没有明确提示，Claude 通常会改完代码、甚至用单元测试或对开发服务器 `curl` 一下来测试，却意识不到该功能并没有端到端地跑通。

在构建 Web 应用的场景里，一旦明确提示 Claude 使用浏览器自动化工具、像人类用户一样做所有测试，它对功能的端到端验证就完成得相当好。

![Claude 通过 Puppeteer MCP 服务器在测试 claude.ai 克隆时截取的屏幕截图](../assets/从零开始的Agent学习/effective-harnesses/01.gif)

*Claude 通过 Puppeteer MCP 服务器测试 claude.ai 克隆时截取的截图。*

给 Claude 配备这类测试工具显著提升了表现——Agent 由此能识别并修复那些光看代码看不出来的 bug。

仍存在一些遗留问题，比如 Claude 视觉能力的局限、以及浏览器自动化工具的限制，使得它无法发现所有类型的 bug。例如，Claude 无法通过 Puppeteer MCP 看到浏览器原生的 alert 弹窗，依赖这类弹窗的功能往往也因此更容易出 bug。

## 进入状态

在上述一切就绪之后，每个编码 Agent 都会先被提示执行一系列"找回状态"的步骤，其中一些很基础但依然有用：

1.  _运行 `pwd` 看看你在哪个目录工作——你只能编辑该目录下的文件。_
2.  _阅读 git 日志和进度文件，了解最近做了什么。_
3.  _阅读功能清单文件，挑选优先级最高的未完成任务开始做。_

这种方法为 Claude 在每个会话中节省了一些 token，因为它不必再自己摸索如何测试代码。让初始化 Agent 编写一个能启动开发服务器的 `init.sh` 脚本，并要求编码 Agent 在实现新功能前先跑一遍基本的端到端测试，也很有帮助。

在 claude.ai 克隆这个案例中，这意味着 Agent 总是先启动本地开发服务器，再用 Puppeteer MCP 新建对话、发送消息、收到回复。这确保了 Agent 能快速发现应用是否被留在了坏掉的状态，并立即修复现存 bug——如果 Agent 一上来就去实现新功能，问题多半会变得更糟。

有了这一切，一次典型会话的开头通常是这样：

```
[Assistant] I'll start by getting my bearings and understanding the current state of the project.
[Tool Use] <bash - pwd>
[Tool Use] <read - claude-progress.txt>
[Tool Use] <read - feature_list.json>
[Assistant] Let me check the git log to see recent work.
[Tool Use] <bash - git log --oneline -20>
[Assistant] Now let me check if there's an init.sh script to restart the servers.
<Starts the development server>
[Assistant] Excellent! Now let me navigate to the application and verify that some fundamental features are still working.
<Tests basic functionality>
[Assistant] Based on my verification testing, I can see that the fundamental functionality is working well. The core chat features, theme switching, conversation loading, and error handling are all functioning correctly. Now let me review the tests.json file more comprehensively to understand what needs to be implemented next.
<Starts work on a new feature>
```

## Agent 失败模式与对策

| **问题** | **初始化 Agent 的行为** | **编码 Agent 的行为** |
| --- | --- | --- |
| Claude 过早宣布整个项目大功告成 | 建立功能清单文件：基于输入规格，建立结构化的 JSON 文件，列出端到端的功能描述 | 会话开始时读取功能清单文件，选择单个功能开始工作 |
| Claude 把环境留在带 bug 或未经记录的状态 | 写入初始 git 仓库和进度笔记文件 | 会话开始时读取进度笔记和 git 提交日志，对开发服务器跑一遍基本测试以捕捉未记录的 bug；会话结束时写 git 提交和进度更新 |
| Claude 过早把功能标记为完成 | 建立功能清单文件 | 自我验证所有功能，仔细测试后才把功能标记为 "passing" |
| Claude 不得不花时间琢磨应用怎么跑起来 | 编写能启动开发服务器的 `init.sh` 脚本 | 会话开始时读取 `init.sh` |

*长时运行 AI Agent 四种常见失败模式及对策总结。*

## 未来工作

这项研究展示了长时运行 Agent 框架的一种可行方案组合，使模型能够跨多个上下文窗口取得增量进展。但仍有开放问题。

最突出的是：单个通用编码 Agent 是否在所有情境下表现最佳，还是说多 Agent（multi-agent）架构能带来更好的表现，目前尚无定论。看起来有道理的是，像测试 Agent、质量保障 Agent、代码清理 Agent 这样的专门 Agent，或许能在软件开发生命周期的子任务上做得更好。

此外，这个 demo 是为全栈 Web 应用开发优化的。未来的方向是把这些经验推广到其他领域。其中部分乃至全部教训，很可能可以应用于例如科学研究或金融建模这类需要长时 agentic 任务的工作。

## 脚注

¹ 文中把它们称为不同的 Agent，仅仅是因为它们的最初用户提示词不同。系统提示词、工具集和整体 Agent 框架其实完全一致。

## 作者与致谢

### 致谢

本文由 Justin Young 撰写。特别感谢 David Hershey、Prithvi Rajasakeran、Jeremy Hadfield、Naia Bouscal、Michael Tingley、Jesse Mu、Jake Eaton、Marius Buleandara、Maggie Vo、Pedram Navid、Nadine Yasser 和 Alex Notov 的贡献。

这项工作凝聚了 Anthropic 多个团队的集体努力，正是他们让 Claude 能够安全地进行长时程自主软件工程。有兴趣参与贡献的候选人欢迎通过 [anthropic.com/careers](https://www.anthropic.com/careers) 投递简历。
