# 10 AN-claude-code-sandboxing

> 原文：[Beyond permission prompts: making Claude Code more secure and autonomous](https://www.anthropic.com/research/claude-code-sandboxing)

![超越权限提示：让 Claude Code 更安全、更自主](../assets/从零开始的Agent学习/claude-code-sandboxing/01.jpg)

在 [Claude Code](https://www.claude.com/product/claude-code) 中，Claude 与你并肩编写、测试和调试代码：浏览代码库、编辑多个文件、运行命令来验证自己的工作。给 Claude 如此大的代码库与文件访问权可能带来风险，尤其在提示注入（prompt injection）的场景下。

为应对这一问题，我们基于沙箱（sandboxing）在 Claude Code 中引入了两项新功能。两者都旨在为开发者提供更安全的工作环境，同时让 Claude 以更少的权限提示（permission prompt）实现更高的自主性。在我们的内部使用中，沙箱把权限提示安全地减少了 84%。通过定义 Claude 可以自由工作的边界，我们同时提升了安全性与自主性。

## 保障 Claude Code 用户的安全

Claude Code 运行在基于权限（permission-based）的模式上：默认只读，也就是说在做修改或运行任何命令之前都会征求许可。有一些例外：`echo`、`cat` 这类安全命令会被自动放行，但大多数操作仍需明确批准。

不停地点击"批准"会拖慢开发节奏，还可能造成"审批疲劳（approval fatigue）"——用户不再仔细审视自己批准的内容，反而让开发变得更不安全。

为了解决这个问题，我们推出了 Claude Code 的沙箱功能。

## 沙箱：更安全也更自主的方案

沙箱预定义了 Claude 可以在其中自由工作的边界，而不必为每个动作逐一请求许可。启用沙箱后，你将大幅减少权限提示，同时获得更高的安全性。

我们的沙箱方案构建于操作系统级特性之上，实现两道边界：

1.  **文件系统隔离（filesystem isolation）**：确保 Claude 只能访问或修改特定目录。这对防止被提示注入的 Claude 篡改敏感系统文件尤为重要。
2.  **网络隔离（network isolation）**：确保 Claude 只能连接被批准的服务器。这可以防止被提示注入的 Claude 泄露敏感信息或下载恶意软件。

值得注意的是，有效的沙箱需要*同时*具备文件系统隔离和网络隔离。没有网络隔离，一个被攻陷的 Agent 可能外泄 SSH 密钥等敏感文件；没有文件系统隔离，被攻陷的 Agent 可能轻易逃出沙箱、重新获得网络访问。正是两种技术并用，我们才能为 Claude Code 用户提供更安全、更快速的 agentic 体验。

### Claude Code 中的两项沙箱新功能

#### 沙箱化 bash 工具：无需权限提示的安全 bash 执行

我们推出一个[新的沙箱运行时（sandbox runtime）](https://docs.claude.com/en/docs/claude-code/sandboxing)（beta 阶段的研究预览），让你精确定义 Agent 可以访问哪些目录和哪些网络主机，而且无需搭建和管理容器的开销。它可以用来沙箱化任意进程、Agent 和 MCP 服务器，并且以[开源研究预览](https://github.com/anthropic-experimental/sandbox-runtime)的形式提供。

在 Claude Code 中，我们用这个运行时对 bash 工具做沙箱化处理，让 Claude 在你设定的边界内运行命令。在安全的沙箱内，Claude 可以更自主地工作，并安全地执行命令而无须权限提示。如果 Claude 试图访问沙箱*之外*的内容，你会立即收到通知，并自行决定是否放行。

我们基于 [Linux bubblewrap](https://github.com/containers/bubblewrap)、macOS seatbelt 这类操作系统原语构建，在 OS 层面强制执行这些限制。约束范围不仅覆盖 Claude Code 的直接操作，也包括命令派生出的所有脚本、程序和子进程。如前所述，这个沙箱同时强制：

1.  **文件系统隔离**：允许对当前工作目录的读写，但阻止修改目录之外的任何文件。
2.  **网络隔离**：互联网访问只能通过一个 unix 域套接字（unix domain socket）连接到运行在沙箱外的代理服务器（proxy server）。该代理对进程可连接的域名实施限制，并处理对新域名的用户确认。如果你想要更高的安全性，还支持自定义这个代理，对出站流量施加任意规则。

两个组件都可配置：你可以轻松选择允许或禁止特定的文件路径或域名。

![Claude Code 沙箱工作原理示意](../assets/从零开始的Agent学习/claude-code-sandboxing/02.png)

*Claude Code 的沙箱架构用文件系统与网络控制隔离代码执行：自动放行安全操作、拦截恶意操作，只在必要时请求许可。*

沙箱确保即便提示注入成功，其影响也被完全隔离，无法危及用户整体安全。换言之，一个被攻陷的 Claude Code 偷不走你的 SSH 密钥，也无法向攻击者的服务器回传信息（phone home）。

要使用此功能，在 Claude Code 中运行 `/sandbox`，并可查阅关于我们安全模型的[更多技术细节](https://docs.claude.com/en/docs/claude-code/sandboxing)。

为了帮助其他团队构建更安全的 Agent，我们已[开源](https://github.com/anthropic-experimental/sandbox-runtime)了这一功能。我们相信，其他开发者也应考虑在自己的 Agent 中采用这项技术，以提升其 Agent 的安全态势。

#### Claude Code on the web：在云端安全运行 Claude Code

今天，我们还发布了 [Claude Code on the web](https://docs.claude.com/en/docs/claude-code/claude-code-on-the-web)，让用户在云端的隔离沙箱中运行 Claude Code。Claude Code on the web 在隔离沙箱中执行每一次 Claude Code 会话——沙箱内，Claude 以安全的方式对其服务器拥有完全访问权。我们设计这个沙箱时确保敏感凭据（如 git 凭据或签名密钥）绝不与 Claude Code 同处沙箱之内。这样，即使沙箱内运行的代码被攻陷，用户也不会进一步受损。

Claude Code on the web 使用一个自定义代理服务透明地处理所有 git 交互。沙箱内的 git 客户端通过一种自研的作用域受限凭据（scoped credential）向该服务认证。代理验证这个凭据以及 git 交互的内容（例如确保只推送到配置的分支），然后在把请求发往 GitHub 之前附上正确的认证 token。

![Claude Code on the web 通过自定义代理处理所有 git 交互的示意](../assets/从零开始的Agent学习/claude-code-sandboxing/03.png)

*Claude Code 的 Git 集成经由安全代理转发命令，代理会验证认证 token、分支名和目标仓库——既支持安全的版本控制工作流，又防止未经授权的推送。*

## 开始使用

新的沙箱化 bash 工具和 Claude Code on the web，为使用 Claude 做工程开发的开发者在安全性和生产力上都带来了显著提升。

开始使用这些工具：

1.  在 Claude 中运行 `/sandbox`，并查阅[配置沙箱的文档](https://docs.claude.com/en/docs/claude-code/sandboxing)。
2.  访问 [claude.com/code](https://claude.com/code) 试用 Claude Code on the web。

或者，如果你在自己的 Agent 项目中，欢迎查看我们[开源的沙箱代码](https://github.com/anthropic-experimental/sandbox-runtime)并考虑集成到你的工作中。我们期待看到你构建的成果。

想进一步了解 Claude Code on the web，请阅读我们的[发布博客](https://www.anthropic.com/news/claude-code-on-the-web)。

## 作者与致谢

### 贡献者

本文由 David Dworken 和 Oliver Weller-Davies 撰写，Meaghan Choi、Catherine Wu、Molly Vorwerck、Alex Isken、Kier Bradwell 和 Kevin Garcia 参与贡献。
