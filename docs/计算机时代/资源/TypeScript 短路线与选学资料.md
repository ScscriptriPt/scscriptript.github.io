# TypeScript 短路线与选学资料

给有一些 Python 基础、会用 Agent Harness 的人。主线安排 **3 次练习，共 4–6 小时**。完成后，你应该能读懂一个 TypeScript 项目的入口和数据类型，改动一处行为，再用类型检查和运行结果验证改动。选学部分按眼下的项目需求挑一项即可。

TypeScript 在 JavaScript 上增加了静态类型检查。学习时可以分别问两个问题。**检查器根据代码能确定什么，程序运行时实际拿到了什么？** 前者能找出字段名拼错、遗漏空值等问题。后者要靠程序检查，尤其是 API 响应、工具参数和外部 JSON。你写过的 Python 类型标注可以帮助理解前半部分。 [TypeScript 官方入门](https://www.typescriptlang.org/docs/handbook/typescript-in-5-minutes.html) · [TypeScript Narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing.html)

## 三次练习

| 时间 | 学什么 | 做完的标志 |
| --- | --- | --- |
| 第 1 次 · 60–90 分钟 | 用 Playground 补用得到的 JavaScript。练 `const`、对象、数组、函数、`map` 和 `filter`，认得 `import`、`export` 和 `async/await` | 把一个熟悉的 Python 列表过滤函数改写成 TS。给它传错参数，能从编辑器提示定位预期类型。 [Playground](https://www.typescriptlang.org/play/) · [MDN JavaScript 指南](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide) |
| 第 2 次 · 90–120 分钟 | 学类型推断、对象类型、可选属性、联合类型和类型收窄。把外部输入先当成 `unknown`，检查后再用 | 跑通下面的笔记结果练习。正常数据能格式化，缺字段、字段类型错误或空 ID 会走错误分支。 [Everyday Types](https://www.typescriptlang.org/docs/handbook/2/everyday-types.html) · [Narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing.html) |
| 第 3 次 · 90–120 分钟 | 跑一个本地 TS 文件。认清 `package.json` 里的运行脚本、`tsconfig.json` 里的检查配置，以及 `tsc` 和 Node.js 的职责 | 开启严格检查。故意写一个类型错误，确认检查器能报出来。修好后运行一次，再新增一个「没有找到笔记」的状态和用例。 [TSConfig 指南](https://www.typescriptlang.org/docs/handbook/tsconfig-json.html) · [Node.js TypeScript 文档](https://nodejs.org/docs/latest-v24.x/api/typescript.html) |

**学到这里就可以开始做项目。** 能解释一条报错、改明白一个字段、验证一条失败路径，就够判断和修改小段业务代码了。`Promise<T>`、`Array<T>` 这样的泛型先练到认得。真正遇到类型复用时，再查泛型、`Pick` 或 `Partial`。类、装饰器和复杂类型运算可以等项目用到时再读。 [Generics](https://www.typescriptlang.org/docs/handbook/2/generics.html) · [Utility Types](https://www.typescriptlang.org/docs/handbook/utility-types.html)

## 最小练习 校验笔记工具的返回值

这段代码沿用 Python Agent 路线里的博客笔记助手。把它贴进 Playground，打开 `strict`，然后运行。把正常样例的 `noteId` 改为数字，观察运行时校验。再把函数里返回的 `noteId: raw.noteId` 临时改成 `noteId: 123`，观察静态检查。这两次改动分别展示了外部数据和程序代码出错时会发生什么。

```typescript
type LookupResult =
  | { status: "found"; noteId: string }
  | { status: "invalid"; reason: string };

function parseNoteResult(raw: unknown): LookupResult {
  if (
    typeof raw === "object" &&
    raw !== null &&
    "noteId" in raw &&
    typeof raw.noteId === "string" &&
    raw.noteId.trim() !== ""
  ) {
    return { status: "found", noteId: raw.noteId };
  }
  return { status: "invalid", reason: "缺少有效的笔记 ID" };
}

function formatResult(result: LookupResult): string {
  if (result.status === "found") {
    return "找到笔记 " + result.noteId;
  }
  return result.reason;
}

const raw: unknown = JSON.parse('{"noteId":"agent-loop"}');
console.log(formatResult(parseNoteResult(raw)));
console.log(formatResult(parseNoteResult({ noteId: 123 })));
```

第 3 次练习时，将代码保存为新练习目录里的 `first.ts`。在支持类型擦除的 Node.js（例如 Node 24）和 PowerShell 中，可以这样做。前三行安装本地检查器并检查这一个文件，最后一行执行代码。Node.js 的类型擦除模式会直接运行这段代码，类型检查由 `tsc` 完成。 [TSConfig 的 strict](https://www.typescriptlang.org/tsconfig/strict.html) · [Node.js TypeScript 文档](https://nodejs.org/docs/latest-v24.x/api/typescript.html)

```powershell
npm.cmd init -y
npm.cmd install -D typescript
npx.cmd tsc --noEmit --strict first.ts
node first.ts
```

用 Agent 帮忙改代码时，可以让它把每次改动压成一个小练习。例如「新增 `missing` 状态，更新格式化逻辑，给三种状态各跑一个样例」。自己看一遍 diff、类型检查和运行输出，确认新的分支对应了实际需求。

## 选学资料

| 想做什么 | 建议做一个小任务 | 资料 |
| --- | --- | --- |
| 找一本中文入门手册 | 查「基本用法」「对象」「函数」「any 类型」，遇到陌生语法再翻对应章节 | [网道 TypeScript 教程](https://wangdoc.com/typescript/) |
| 多练几道题 | 选对象、函数和联合类型的题，每类做一两道。喜欢视频讲解选前者，喜欢直接写代码选后者 | [Total TypeScript 免费入门](https://www.totaltypescript.com/tutorials/beginners-typescript) · [TypeScript Exercises 项目](https://github.com/typescript-exercises/typescript-exercises) |
| 写 Node.js 脚本 | 把练习拆成读取、校验两个模块，再加一个 `typecheck` 脚本 | [MDN JavaScript Modules](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Modules) · [npm Scripts](https://docs.npmjs.com/cli/using-npm/scripts/) |
| 接 API 或模型输出 | 先理解 Promise 的成功和失败分支，再用 Zod 的 `safeParse` 替换手写字段校验 | [MDN Using Promises](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Using_promises) · [Zod Basic Usage](https://zod.dev/basics) |
| 开发 Agent | 用 TypeScript 重写 Python 笔记助手的一个只读工具，先给工具入参和结果加类型，再接 SDK | [OpenAI Agents SDK 的工具文档](https://openai.github.io/openai-agents-js/guides/tools/) |
| 给现有 Harness 提供 MCP 工具 | 把同一个笔记查询工具注册为 MCP server 的工具，从开发宿主调用一次 | [MCP 官方 Build a Server](https://modelcontextprotocol.io/docs/develop/build-server) |
| 给 Python Agent 加网页 | 用 Vite 和 React 做一个结果页面，将加载、成功和失败表达成三个状态 | [Vite Getting Started](https://vite.dev/guide/) · [React Using TypeScript](https://react.dev/learn/typescript) |
| 把改动变成回归测试 | 给合法数据、缺字段和错误类型各写一个测试，之后再改校验逻辑 | [Vitest Getting Started](https://vitest.dev/guide/) |
| 已经能做项目，想查设计取舍 | 遇到 `any`、类型推断或类型建模问题时，按主题翻作者公开的文章和书籍目录 | [Dan Vanderkam 的 Effective TypeScript](https://effectivetypescript.com/) |

如果学习 TypeScript 主要是为了 Agent 开发，主线结束后就把 `read_note` 移植一次。保留 Python 版和已有的测试样例，看看两种实现的输入、输出与失败行为能否对上。
