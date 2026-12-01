# 设计可靠的 AI Agent

中文导读 · [OpenAI 原文](https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/)

遇到需要多步操作的任务时，Agent 要先弄清缺少什么信息、该调用哪个工具，以及何时把决定交还给人。

以整理研究资料为例。用户说“帮我找出最近讨论最多的三个问题”，系统也许先搜索，再读取资料，发现两篇文章指向同一个来源，于是合并重复信息。这个过程中的每一步都可能改变下一步的选择。设计 Agent，就是为这种不完全确定的过程建立可观察的边界。

## 先确定是否需要 Agent

可以先看看任务的规则有多稳定。每天把固定格式的表格转换成另一种格式，如果输入稳定、规则明确，普通程序往往更容易验证。如果输入是格式各异的访谈记录，目标是识别争议、追问缺失背景，再形成带出处的摘要，就可能需要灵活解释内容和选择操作。

判断时先看输入是否经常变化。处理过程中是否存在难以穷举的分支？最终结果能否通过工具或人工检查？一个好的试点通常范围不大，也包含足够真实的例外。它能暴露系统的判断能力，也不会让一次错误扩散到整个业务。

## 把能力拆成可检查的部分

<figure markdown="span">
![OpenAI 展示 Agent 组成及处理路径的示意图](https://images.ctfassets.net/kftzwdyauwt9/3941VUJ6IaPCwqw02d3oV2/0c97a312713af04f99e90829f35325b6/BuildingAgents_Media.png)
<figcaption markdown="span">OpenAI 的 Agent 组成示意，[原图](https://images.ctfassets.net/kftzwdyauwt9/3941VUJ6IaPCwqw02d3oV2/0c97a312713af04f99e90829f35325b6/BuildingAgents_Media.png)。</figcaption>
</figure>

模型（model）负责解释上下文并提出下一步。工具（tools）让系统读取或改变外部世界。指令（instructions）描述目标、约束和应对例外的方式。这些部分共同影响结果。模型能力再强，如果工具返回的信息含糊，或者指令没有说明何时停止，最终行为仍可能难以预测。

例如，一个资料整理工具可以接受关键词和时间范围，返回标题、日期、链接和摘要。这些字段各有作用。日期有助于判断资料是否过期，链接使人能够核验，摘要则帮助模型决定是否需要深入阅读。工具也应明确说明失败情况。“没有找到资料”和“检索服务暂时不可用”需要不同的后续处理。

| 设计问题 | 可以观察的信号 |
| --- | --- |
| 任务边界是否清楚 | 能否说出什么结果算完成 |
| 工具是否容易区分 | 面对相似操作时是否反复选错 |
| 信息是否足够 | 回答是否带有可回查的依据 |
| 失败是否可恢复 | 出错后能否解释并停在安全状态 |

## 让一次运行有开始，也有结束

一次运行（run）通常会反复读取状态、选择行动和检查结果。在启动之前，就可以为这个循环设好完成条件、最大步骤数以及出错后的处理方式。若检索三次仍找不到可靠来源，系统可以报告已尝试的范围，并说明仍然缺少可靠依据。

指令也应写出缺失信息时怎么办。比如用户只说“整理上个月的反馈”，而系统无法判断所指产品，就先列出可能的产品并询问。若只有一个授权的数据集，则可以说明假设后继续。用户由此能看出系统用了哪些假设，以及哪些决定仍由自己来做。

## 从一个 Agent 开始，再决定是否分工

当一个 Agent 已经能完成主要流程时，新增工具通常比新增角色更容易理解和测试。如果指令中的分支越来越难维护，或多个工具名称相似、经常被混淆，才值得考虑拆分责任。拆分会增加交接、上下文传递和故障定位的成本，因此应当有明确收益。

<figure markdown="span">
![OpenAI 展示管理者协调多个专门 Agent 的图](https://images.ctfassets.net/kftzwdyauwt9/4sByKlZXqJTjObemg4joUK/0910907c98cda7b706d5bdbd5140cca1/Manager_Pattern_MEDIA.png)
<figcaption markdown="span">管理者模式，[OpenAI 原图](https://images.ctfassets.net/kftzwdyauwt9/4sByKlZXqJTjObemg4joUK/0910907c98cda7b706d5bdbd5140cca1/Manager_Pattern_MEDIA.png)。管理者接收任务、委派子任务并汇总结果。最终用户通常仍面对同一个入口。</figcaption>
</figure>

另一种方式是交接（handoff）。接待任务的 Agent 识别领域后，把控制权交给更适合处理该问题的 Agent。此时要想清楚传递哪些上下文、谁负责向用户解释，以及接收方无法处理时如何返回。交接需要传递必要的上下文，并明确责任边界。

<figure markdown="span">
![OpenAI 展示分散式任务转交的图](https://images.ctfassets.net/kftzwdyauwt9/6mzlrOJGKDNl3WxcOVLwKM/e938e3fa404298e7ff29b1e1dd14a838/Decentralized_Pattern.png)
<figcaption markdown="span">分散式路由，[OpenAI 原图](https://images.ctfassets.net/kftzwdyauwt9/6mzlrOJGKDNl3WxcOVLwKM/e938e3fa404298e7ff29b1e1dd14a838/Decentralized_Pattern.png)。</figcaption>
</figure>

## 在行动之前设置边界

护栏（guardrails）可以在输入、工具调用和输出等位置发挥作用。例如，资料搜索可以只授予读取权限。生成报告可以自动完成，向外发送报告则可以单独设置确认步骤。权限越贴近任务，错误的影响范围就越容易控制。

<figure markdown="span">
![OpenAI 展示多层护栏的图](https://images.ctfassets.net/kftzwdyauwt9/1PNt2OCSfrhHO0I0uDcjZu/02df2294de2830876a0e3d8a84009156/Guardrails_Media.png)
<figcaption markdown="span">多层检查和后续行动，[OpenAI 原图](https://images.ctfassets.net/kftzwdyauwt9/1PNt2OCSfrhHO0I0uDcjZu/02df2294de2830876a0e3d8a84009156/Guardrails_Media.png)。图中具体模型名称是原示意的一部分，具体选型请参考当前文档。</figcaption>
</figure>

用评测（evaluation）检验护栏和任务表现。准备一组正常任务、模糊任务和失败案例，记录结果是否正确、花费了多少步骤，以及用户能否理解系统为何停止。随后只改变一个因素，比如工具描述或模型，重新运行同一组案例。这样，设计讨论就能从“感觉更聪明”转向可比较的证据。

## 从一个小实验继续

可以先选一个每天都有人手动完成、但不涉及不可逆操作的小任务。收集资料、标记重复项、生成一份待审核摘要。先让系统展示依据和不确定之处，邀请使用者指出遗漏，再逐渐扩大任务范围。这个过程会不断揭示哪些判断适合交给模型，哪些边界需要软件明确执行。
