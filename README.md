# ScscriptriPt Blog

个人web - 使用 MkDocs Material 建站，不限于 Blog。

San 值在这个时代是稀缺品，而我恰好没有，以下是网站结构简介（给人看）：

- `Blog` ：个人经历，对于科技、人际关系、社会等的思考，如果痛击了线下朋友，我很抱歉😂
- `EE-Arc`：电子信息工程与硬件学习路线、资料整理与笔记
- `AGI时代`：AI-Agent 知识、要闻、厂商/模型的意外事故、更多有趣的內容
- `计算机时代`：Computer Science 资源、笔记，非专业人士阅读后果自负
- `缺德时代` ：言论发癫、San值匮乏、引人不适，专业人士阅读也后果自负
- `从零开始的Agent学习`：Agent 学习路线与厂商一手工程文章精读（OpenAI、Anthropic、Manus、Cognition 等），从原理到工具接入、上下文工程、评测与工程落地


# 维护

>Agent 会糟蹋网站 —— 个人web重要的是文档內容不是代码，代码可以要求跑通就行，但文档也AI生成，未免太失去灵魂了

AI 文本有浓烈「 AI臭味」，文档给人看，必须经过人工审核、修改

- AI 生成文档
- AI 分类文档

和「 AI Slop」斗争让人非常头疼，但随模型逐渐进步，复核难度也逐渐降低了，Gemini 等模型生成文档质量都很高

## 01-结构限制

### 01-单Tab嵌套目录限制

受 material 框架限制，导航结构最多只能嵌套三层，多层嵌套会导致渲染出错

```text
Tab
└─ 一级集合（文件夹 + index.md）
   └─ 二级文件（.md）
```

结构说明：

- 一级集合容纳多篇内容，一般为文件夹，但material的结构稍有不同，一级集合的本身也可以写入一部分內容，在index.md内
- 二级文件必须是 `.md` ，再嵌套就会渲染出错。分类不够只能升级为一级集合，或新开 tab
- 图片集中在 `docs/assets/`，按来源保留目录，不散在文章目录

当前 Tab 顺序如下：

```text
 About Me | Blog | EE-Arc | AGI时代 | 缺德时代 | 计算机时代 | 从零开始的Agent学习
```

### 02-资源定位约定

| Tab             | 源文件目录                                     |
| --------------- | ----------------------------------------- |
| Blog            | `docs/blog/posts/`                        |
| EE-Arc          | `docs/EE-Arc/`                            |
| 关于              | `docs/About-Me.md`                        |
| 计算机时代           | `docs/计算机时代/`                             |
| AGI时代           | `docs/AGI时代/`                             |
| 缺德时代            | `docs/缺德时代/`，警告页为 `docs/缺德时代/正文前介绍和警告.md` |
| 从零开始的Agent学习    | `docs/从零开始的Agent学习/`                       |

### 03-图片资源

图片根目录固定为：

```text
docs/assets/
├─ avatar.jpg
├─ AGI时代/
│  ├─ 未来已来/
│  ├─ 未来别来！/
│  └─ 原来是劣等模型/
└─ 从零开始的Agent学习/
   └─ <各文章对应图片目录>/
```

- 新图片先按所属栏目放进 `docs/assets/` 对应目录，再.md引用。

## 02-Tab

### 01-About-Me

`About-Me` 始终首位，个人介绍

```tex
About-Me
```

### 02-Blog 

```text
Blog
├─ 反过来走走
├─ 无法抵达的潮流
├─ 同一次跌倒
├─ 大地巡礼
├─ 计算机哲思
├─ 流水账
└─ Flag
```

blog 文章使用 Material blog 插件 frontmatter管理

| 分类      | 內容                    |
| ------- | --------------------- |
| 反过来走走   | 社会、教育、就业、人际、政策和现实生活观察 |
| 无法抵达的潮流 | 开发、工具、AI              |
| 同一次跌倒   | 项目复盘、翻车记录、事后分析        |
| 大地巡礼    | 个人感想、情绪、生活体验和零散思考     |
| 流水账     | 日常记录、周记与生活碎片          |
| 计算机哲思   | 计算机、软件与工程的思考          |
| Flag    | 年度目标、阶段性 Flag 与清单     |

### 03-EE-Arc

```text
EE-Arc
└─ EE-硬件部分
```

### 04-AGI时代

```Text
AGI时代
├─ 未来已来
├─ 未来别来！
├─ 原来是劣等模型
├─ 厂商行为艺术
└─ AI 与大模型
```

### 05-缺德时代

```text
缺德时代
├─ Intro & Warning
├─ 地狱笑话
├─ 脑袋落地
└─ 梗图收容
```

缺德时代是独立的低 SAN 区，不放进 Blog，纯粹发疯用。

| Colum           | Content            |
| --------------- | ------------------ |
| Intro & Warning | 免责声明和内容警告          |
| 地狱笑话            | 黑色幽默、低 SAN 短文和抽象段子 |
| 脑袋落地            | 对政策和公共事件的讽刺、吐槽和评论  |

### 06-计算机时代

Computer Science

```Text
计算机时代
├─ C
├─ Python
├─ Linux
├─ 计算机系统
├─ 操作系统
├─ 数据结构
├─ 计算机网络
├─ 软件工程
└─ 材料
```



### 07-从零开始的Agent学习

```text
从零开始的Agent学习
├─ 00 Agent 开发与应用开发学习路线（文件夹 + index.md）
├─ 01 OA-practical-guide-to-building-agents
├─ 02 AN-building-effective-agents
├─ 03 AMP-how-to-build-an-agent
├─ 04 OA-codex-agent-loop
├─ 05 AN-writing-tools-for-agents
├─ 06 AN-effective-context-engineering
├─ 07 MA-manus-context-engineering
├─ 08 AN-effective-harnesses
├─ 09 AN-demystifying-evals
├─ 10 AN-claude-code-sandboxing
├─ 11 CG-dont-build-multi-agents
├─ 12 AN-multi-agent-research-system
└─ Anthropic 学习资源清单
```




## 03-MkDocs 实施要求

- `mkdocs.yml` 的 `nav` 按顺序排列：`About Me | Blog | EE-Arc | AGI时代 | 缺德时代 | 计算机时代 | 从零开始的Agent学习`
- `navigation.indexes` 已开启，每个一级集合都需要 `index.md`
- Blog 分类使用 blog 插件管理，不手工创建深层分类目录
- 一级集合是文件夹；文件夹内直接放章节或文章 `.md` 文件
- 不使用三级目录组织内容；更深的内容用页面内 H2/H3。
- 不创建长期为空的目录，先写内容，再补导航
- 单.md一级标题只能有一个，剩下需要子标题，否则渲染错误
