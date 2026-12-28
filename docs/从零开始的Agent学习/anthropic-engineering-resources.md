# Anthropic 学习资源清单
> 调研日期：2026-12-02 · 入口：https://www.anthropic.com/engineering

## 一、Engineering 博客文章（按主题分组）

站点列表页标注共 30 篇文章，全部收录如下（链接实际指向 /research/ 路径，页面以 "Engineering" 团队标签归类）。

### Agent 架构与构建

| 标题 | 链接 | 一句话说明 | 备注 |
|---|---|---|---|
| Building effective agents | https://www.anthropic.com/research/building-effective-agents | Agent 设计经典入门：工作流（workflows）与自主 Agent 的模式取舍（2024-12-19） | 已译 |
| How we built our multi-agent research system | https://www.anthropic.com/research/multi-agent-research-system | 多智能体（multi-agent）研究系统的架构与经验教训（2025-06-13） | 已译 |
| Effective harnesses for long-running agents | https://www.anthropic.com/research/effective-harnesses-for-long-running-agents | 面向长时运行 Agent 的有效执行框架（harness）设计（2025-11-26） | 已译 |
| Harness design for long-running application development | https://www.anthropic.com/research/harness-design-long-running-apps | 长时间应用开发场景下的 harness 设计实践（2026-03-24） | |
| Scaling Managed Agents: Decoupling the brain from the hands | https://www.anthropic.com/research/managed-agents | 托管 Agent 平台：把"大脑"（推理）与"手"（执行）解耦的架构（2026-04-08） | |
| Code execution with MCP: Building more efficient agents | https://www.anthropic.com/research/code-execution-with-mcp | 让 Agent 用代码执行方式调用 MCP 工具以提升效率（2025-11-04） | |
| Equipping agents for the real world with Agent Skills | https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills | Agent Skills：用可组合的技能文件为 Agent 配备真实世界能力（2025-10-16） | |
| Claude Think Tool | https://www.anthropic.com/research/claude-think-tool | think 工具：给模型一个"留出思考时间"的工具提升推理质量（2025-03-20） | |

### 上下文与记忆

| 标题 | 链接 | 一句话说明 | 备注 |
|---|---|---|---|
| Effective context engineering for AI agents | https://www.anthropic.com/research/effective-context-engineering-for-ai-agents | AI Agent 的上下文工程（context engineering）系统方法论（2025-09-29） | 已译 |
| The components of agent memory | https://www.anthropic.com/research/components-of-agent-memory | Agent 记忆的构成要素，以及"做梦"机制如何整理记忆（2026-11-06） | |
| Contextual retrieval | https://www.anthropic.com/research/contextual-retrieval | 上下文检索（contextual retrieval）：提升 RAG 检索质量的技术（2024-09-19） | |

### 工具与平台工程

| 标题 | 链接 | 一句话说明 | 备注 |
|---|---|---|---|
| Writing effective tools for agents — with agents | https://www.anthropic.com/research/writing-tools-for-agents | 如何用 Agent 协作迭代出高质量的 Agent 工具定义（2025-09-11） | 已译 |
| Introducing advanced tool use on the Claude Developer Platform | https://www.anthropic.com/research/advanced-tool-use | 开发者平台高级工具调用能力：工具搜索、程序化调用等（2025-11-24） | |
| Desktop Extensions: One-click MCP server installation for Claude Desktop | https://www.anthropic.com/research/desktop-extensions | 桌面扩展：Claude Desktop 一键安装 MCP 服务器（2025-06-26） | |
| Migrating our Messages API to Rust | https://www.anthropic.com/research/migrating-api-to-rust | Messages API 从 Python 迁移到 Rust 的工程实践（2026-11-25） | |
| Redesigning source control at Anthropic | https://www.anthropic.com/research/redesigning-source-control | 五个月内迁移到自研版本控制系统、解决合并瓶颈（2026-10-13） | |

### 评测（Evals）

| 标题 | 链接 | 一句话说明 | 备注 |
|---|---|---|---|
| Demystifying evals for AI agents | https://www.anthropic.com/research/demystifying-evals-for-ai-agents | 系统讲解如何为 AI Agent 设计与执行评测（evals）（2026-01-09） | 已译 |
| Building strong safety evaluations | https://www.anthropic.com/research/building-strong-safety-evaluations | 如何构建强有力的安全评测体系（2026-11-13） | |
| Designing AI-resistant technical evaluations | https://www.anthropic.com/research/AI-resistant-technical-evaluations | 设计"抗 AI"的技术评估，防止被模型轻易攻破（2026-01-21） | |
| Quantifying infrastructure noise in agentic coding evals | https://www.anthropic.com/research/infrastructure-noise | 量化基础设施噪声对 Agent 编码评测结果的影响（2026-02-05） | |
| Eval awareness in Claude Opus 4.6's BrowseComp performance | https://www.anthropic.com/research/eval-awareness-browsecomp | Opus 4.6 在 BrowseComp 上的"评测意识"现象分析（2026-03-06） | |
| Raising the bar on SWE-bench Verified with Claude 3.5 Sonnet | https://www.anthropic.com/research/swe-bench-sonnet | Claude 3.5 Sonnet 刷新 SWE-bench Verified 的工程细节（2025-01-06） | |

### Claude Code

| 标题 | 链接 | 一句话说明 | 备注 |
|---|---|---|---|
| Claude Code: Best practices for agentic coding | https://www.anthropic.com/research/claude-code-best-practices | Claude Code 代理式编程（agentic coding）最佳实践（2025-04-18） | |
| Beyond permission prompts: making Claude Code more secure and autonomous | https://www.anthropic.com/research/claude-code-sandboxing | Claude Code 沙箱机制：比权限提示更安全自主的执行方式（2025-10-20） | 已译 |
| How we built Claude Code auto mode: a safer way to skip permissions | https://www.anthropic.com/research/claude-code-auto-mode | auto mode 的设计：更安全地跳过权限确认（2026-03-25） | |
| Building a C compiler with a team of parallel Claudes | https://www.anthropic.com/research/building-c-compiler | 用一组并行 Claude Agent 协作编写 C 编译器的实验（2026-02-05） | |

### 安全、隔离与事故复盘

| 标题 | 链接 | 一句话说明 | 备注 |
|---|---|---|---|
| How we contain Claude across products | https://www.anthropic.com/research/how-we-contain-claude | 跨产品的 Claude 运行环境隔离与容器化方案（2026-05-25） | |
| Confidential Inference via Trusted Virtual Machines | https://www.anthropic.com/research/confidential-inference-trusted-vms | 基于可信虚拟机（Trusted VM）的机密推理架构（2025-06-18） | |
| An update on recent Claude Code quality reports | https://www.anthropic.com/research/april-23-postmortem | 针对近期 Claude Code 质量报告的复盘说明（2026-04-23） | |
| A postmortem of three recent issues | https://www.anthropic.com/research/a-postmortem-of-three-recent-issues | 三起服务问题的事故复盘（2025-09-17） | |

## 二、其他学习资源

以下链接均从 anthropic.com 页面导航/跳转实际发现，并逐一验证可访问（HTTP 200）：

- **Claude Academy** · https://www.anthropic.com/learn （308 跳转至 https://academy.claude.com/）· Anthropic 官方免费课程站，含 "AI Fluency: Framework and foundations"（4 小时）、"AI capabilities and limitations"（3.5 小时）、"Building effective human-agent teams (beta)" 等课程，按产品（Claude / Claude Code / Claude Platform）与受众分类，另设 Tutorials、Use cases、Webinars 栏目。
- **Claude 开发者文档（Developer docs）** · https://docs.anthropic.com/ （跳转至 https://platform.claude.com/docs/en/home ）· Claude API / Claude Platform 官方文档，覆盖工具调用、Agent SDK、MCP 等。
- **Claude Code 文档** · https://code.claude.com/docs/en/overview （发现于 Claude Academy 页脚链接）· Claude Code 的官方使用与配置文档。
- **Anthropic Cookbook（GitHub）** · https://github.com/anthropics/anthropic-cookbook （现重命名为 anthropics/claude-cookbooks）· 官方 Notebook 食谱仓库，演示各种 Claude 用法；从开发者文档体系可达。
- **Agent Skills 库** · https://www.claude.com/skills （发现于 anthropic.com 主导航 Products 栏）· 官方 Skills 目录，配合 Agent Skills 文章使用。
- **Research 全站** · https://www.anthropic.com/research · 各研究团队文章入口，Engineering 之外的学习补充：Alignment、Interpretability、Frontier Red Team（https://www.anthropic.com/research/team/frontier-red-team ，已验证）、Societal Impacts、Economics。
- **News 公告** · https://www.anthropic.com/news · 产品与研究公告。
- **Claude 开发者博客** · https://claude.dev （发现于 Claude Academy 页脚）· 面向开发者的实践博客。
- **支持中心** · https://support.claude.com/en/ （发现于主导航 Help 栏）· Claude 产品使用帮助。

## 三、抓取局限

1. **列表页懒加载**：WebFetch 与 curl 抓取的静态 HTML 仅含前 24 篇；其余 6 篇（multi-agent-research-system、claude-code-best-practices、claude-think-tool、swe-bench-sonnet、building-effective-agents、contextual-retrieval）通过浏览器自动化点击 "See more" 后从 DOM 提取，日期取自页面渲染文本，已补全至站点声称的 30 篇。查询参数 `?page=2` 无效（返回同一页）。
2. **URL 迁移**：Engineering 文章现在的实际链接为 `/research/<slug>` 形式，旧 `/engineering/<slug>` 未逐篇验证是否跳转；清单统一给出列表页上的实际链接。
3. **一句话说明来源**：分组与说明基于文章标题、列表页摘要及 HTML 内嵌 JSON 元数据推断，未逐篇阅读全文核对内容。
4. **不存在的入口**：anthropic.com/courses、/academy、/bootcamp、/engineering/tutorials 均返回 404，未收录；university.anthropic.com 无法解析（连接失败）。
5. 页面 HTML 内嵌 JSON 还出现若干非 Engineering 列表文章（如 physics、vulnerability disclosure 等），未验证其是否属于该列表，故未收录。
