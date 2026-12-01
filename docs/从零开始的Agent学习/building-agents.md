# 给 Agent 接上工具

中文导读 · [OpenAI 原文](https://developers.openai.com/tracks/building-agents)

要让模型参与一项真实工作，应用需要把模型推理、工具调用和任务状态连起来。这些连接决定了系统能看到什么、能做什么，也决定了开发者如何发现问题。

假设有人请活动助手根据报名情况准备一份场地需求清单。系统需要读取报名数据，区分已确认和候补人数，检查场地容量，再把结果整理成便于人工核对的草稿。每一步都可能有新的问题。数据是否过期？人数是否包含工作人员？场地规则是否允许临时增加座位？

## 先画出信息流

<figure markdown="span">
![OpenAI Building agents 学习页配图](https://cdn.openai.com/devhub/tracks/agents-card.png)
<figcaption markdown="span">[OpenAI 开发者学习页配图](https://cdn.openai.com/devhub/tracks/agents-card.png)</figcaption>
</figure>

画流程图时，先标出报名数据从哪里来、谁决定下一步、哪些结果要写回系统，以及谁能确认最终行动。

模型（model）负责根据已有上下文生成下一步建议。工具（tool）提供查询或行动的接口。状态（state）保存本次任务已经知道的内容。编排（orchestration）决定多个步骤如何衔接。状态需要保留与当前任务有关的信息，并说明信息的来源和更新时间。

## 理解函数调用的往返

<figure markdown="span">
![OpenAI 函数调用流程图](https://cdn.openai.com/devhub/tracks/fc-diagram.png)
<figcaption markdown="span">函数调用流程，[OpenAI 原图](https://cdn.openai.com/devhub/tracks/fc-diagram.png)。</figcaption>
</figure>

函数调用（function calling）可以理解为模型提出一个结构化请求，由应用程序检查并执行，再把结果送回模型。对于活动助手，模型可能请求 `get_registration_summary`。程序验证活动编号和调用权限后查询数据库，返回人数与统计时间。模型再根据结果决定继续查询场地，还是说明当前信息不足。

这里用一段伪代码表示应用怎样接收并处理工具请求。

```text
request = model.next_step(context, available_tools)
if request.kind == "tool_call":
    validate_name_and_arguments(request)
    result = execute_authorized_tool(request)
    context.append(result)
else:
    show_answer(request)
```

检查参数和执行工具都由应用负责。参数可能缺失，用户也可能没有权限读取某个活动的数据。错误结果应该被明确传回，让系统解释限制，必要时停止。

如果应用自己控制任务状态和调用循环，可以直接从 Responses API 开始。若工作流需要多角色交接和运行追踪，可以评估 Agents SDK 的封装。用同一项活动任务比较两种实现时，重点检查工具权限和失败后的恢复方式。

## 为工具选择合适的接口

读取网页、搜索文件、执行代码和操作界面解决的是不同问题。对活动报名表做统计，可以使用结构化查询。对一组会议纪要找出场地限制，可以使用文件检索。计算多种座位方案时，代码执行有助于复现计算步骤。具体工具的能力和接口会变化，实际实现应查阅当前官方文档。

界面操作（computer use）适用于必须通过图形界面完成的工作。它通常需要一个观察与行动的循环，先查看界面，再提出点击或输入，执行后继续观察结果。界面可能改变，按钮也可能暂时不可用，所以每一步都需要检查实际状态。涉及提交或对外通知时，应把确认点放在行动之前。

<figure markdown="span">
![OpenAI 计算机操作循环示意图](https://cdn.openai.com/devhub/tracks/cua-diagram.png)
<figcaption markdown="span">计算机操作的观察与反馈，[OpenAI 原图](https://cdn.openai.com/devhub/tracks/cua-diagram.png)。</figcaption>
</figure>

## 在模型速度、质量和成本之间取证

先挑一组有代表性的任务来比较模型，例如统计人数、追问模糊的场地需求、处理缺失字段，以及向用户解释任务为何停下。建立可接受的结果标准，再比较不同配置的质量、耗时和费用。

有些步骤可能只需快速提取字段，有些则要综合多份材料。把整条流程拆开测量，才能知道时间花在哪里。与此同时，应当记录失败类型。是资料没检索到、工具返回错误，还是模型对正确数据作出了错误推断？不同原因需要不同修复方式。

## 编排与协作

<figure markdown="span">
![OpenAI Agent 工作流示意图](https://cdn.openai.com/devhub/tracks/diagram-19.png)
<figcaption markdown="span">Agent 工作流，[OpenAI 原图](https://cdn.openai.com/devhub/tracks/diagram-19.png)。</figcaption>
</figure>

编排（orchestration）把多次模型调用和工具执行连接起来。简单任务可以由一个 Agent 按需调用工具。当资料收集、规则核验和输出审阅具有清晰的独立职责时，也可以尝试多个 Agent 协作。拆分之前先定义每个部分的输入、输出和失败处理，确保每个部分都有明确责任。

例如，资料整理部分返回带时间戳的报名统计。场地核验部分返回容量和限制的出处。汇总部分把二者组合成清单，并标出未确认事项。如果核验部分没有找到最新规则，汇总部分应该保留这个缺口，并继续等待可靠依据。

## 从调试记录走向评测

追踪（tracing）记录一次运行经过的步骤，包括调用的工具、执行结果，以及等待或失败的环节。它能帮助开发者重建过程，但记录本身也应遵守数据访问规则，只保存排查所需的信息。

评测（evals）则让团队判断修改是否真的改善了结果。可以同时检查最终清单是否完整、人数计算是否正确、每个限制是否有来源，以及是否在资料不足时明确说明。对于不同类型的失败，保留具体例子。下一次修改后再运行这些案例，就能看到改进是否伴随新的退化。

## 留下人能够接手的位置

把场地预订交给负责人确认。Agent 先生成一份能检查的清单，列出数据时间、预计人数、场地约束和待确认问题。负责人可以修改它，再决定是否进入预订流程。这样，Agent 提供的是可审阅的工作成果，人仍然能够理解并控制最终行动。
