# 03 AMP-how-to-build-an-agent

> 原文：[How to Build an Agent](https://ampcode.com/notes/how-to-build-an-agent)

*Thorsten Ball // 2025 年 4 月 15 日*

> 在我阅读这篇文章时，只有这样一个想法：作者大脑的语言中枢有病


构建一个功能完备、能编辑代码的 Agent（智能体）并没有多难。

它看起来应该很难。当你看到一个 Agent 在编辑文件、运行命令、从错误中脱身、换不同的策略重试时——你肯定会觉得背后一定有什么秘诀。

没有。就是一个 LLM（大语言模型）、一个循环（loop），以及足够多的 token。这正是我们从播客开档以来一直在说的。剩下的那些让 [Amp](https://ampcode.com) 如此令人上瘾、如此令人印象深刻的东西？全是苦功夫。

但即便要构建一个小巧却极其出色的 Agent，也连苦功夫都不太需要。不到 400 行代码就能做到，而且其中大部分还是样板代码（boilerplate）。

我现在就演示给你看。我们要一起写代码，从 0 行代码开始，一直到"哇哦，这……真是颠覆性的"。

我_强烈_建议你跟着一起做。真的，别只是读。你可能觉得自己只要读一读、不用把代码敲出来就行，但全部代码不到 400 行。我需要你亲身_感受_它有多短，我想让你在自己的终端里、自己的文件夹中，亲眼看到这一切。

我们需要：

*   [Go](https://go.dev/)
*   一个 [Anthropic API key](https://console.anthropic.com/settings/keys)，设置为环境变量 `ANTHROPIC_API_KEY`

## Pencil Out!

直接开干，四条简单命令建好一个新的 Go 项目：

```bash
mkdir code-editing-agent
cd code-editing-agent
go mod init agent
touch main.go
```

现在打开 `main.go`，作为第一步，先把需要的东西搭个骨架：

```go
package main

import (
	"bufio"
	"context"
	"fmt"
	"os"

	"github.com/anthropics/anthropic-sdk-go"
)

func main() {
	client := anthropic.NewClient()

	scanner := bufio.NewScanner(os.Stdin)
	getUserMessage := func() (string, bool) {
		if !scanner.Scan() {
			return "", false
		}
		return scanner.Text(), true
	}

	agent := NewAgent(&client, getUserMessage)
	err := agent.Run(context.TODO())
	if err != nil {
		fmt.Printf("Error: %s\n", err.Error())
	}
}

func NewAgent(client *anthropic.Client, getUserMessage func() (string, bool)) *Agent {
	return &Agent{
		client:         client,
		getUserMessage: getUserMessage,
	}
}

type Agent struct {
	client         *anthropic.Client
	getUserMessage func() (string, bool)
}
```

没错，这段现在还编译不过。但我们已经有了一个 `Agent`，它能访问一个 `anthropic.Client`（默认会去读取 `ANTHROPIC_API_KEY`），并且能通过读取终端的 stdin 拿到用户消息。

现在补上缺失的 `Run()` 方法：

```go
// main.go

func (a *Agent) Run(ctx context.Context) error {
	conversation := []anthropic.MessageParam{}

	fmt.Println("Chat with Claude (use 'ctrl-c' to quit)")

	for {
		fmt.Print("\u001b[94mYou\u001b[0m: ")
		userInput, ok := a.getUserMessage()
		if !ok {
			break
		}

		userMessage := anthropic.NewUserMessage(anthropic.NewTextBlock(userInput))
		conversation = append(conversation, userMessage)

		message, err := a.runInference(ctx, conversation)
		if err != nil {
			return err
		}
		conversation = append(conversation, message.ToParam())

		for _, content := range message.Content {
			switch content.Type {
			case "text":
				fmt.Printf("\u001b[93mClaude\u001b[0m: %s\n", content.Text)
			}
		}
	}

	return nil
}

func (a *Agent) runInference(ctx context.Context, conversation []anthropic.MessageParam) (*anthropic.Message, error) {
	message, err := a.client.Messages.New(ctx, anthropic.MessageNewParams{
		Model:     anthropic.ModelClaude3_7SonnetLatest,
		MaxTokens: int64(1024),
		Messages:  conversation,
	})
	return message, err
}
```

没多少代码，对吧？90 行，其中最要紧的就是 `Run()` 里那个让我们能和 Claude 对话的循环。但这已经是整个程序的心跳了。

而作为心跳，它相当直白：先打印提示、让用户输入、把输入加入对话（conversation）、发给 Claude、把 Claude 的回复加入对话、打印回复，然后循环往复。

这就是你用过的每一个 AI 聊天应用，只不过它跑在终端里。

我们跑一下：

```bash
export ANTHROPIC_API_KEY="this is the last time i will tell you to set this"

# 下载依赖
go mod tidy
# 运行
go run main.go
```

然后你就可以直接和 Claude 聊天了，像这样：

```
$ go run main.go

Chat with Claude (use 'ctrl-c' to quit)

You: Hey! I'm Thorsten! How are you?

Claude: Hi Thorsten! I'm doing well, thanks for asking. It's nice to meet you. How are you doing today? Is there something I can help you with?

You: Can you come up with any horse-related nicknames that make fun of my first name?

Claude: I can try to come up with some playful horse-related nicknames based on "Thorsten": * Thorough-bred Thorsten * Trotsten * Thorsten the Stallion * Neighsten * Horseten * Thorsten the Galloper * Saddle-sten * Thorsten of the Mane * Canter-sten * Thorsteed These are meant to be lighthearted - I hope they give you a chuckle!

You:
```

注意到我们如何在多轮对话里保持了同一个话题。它记住了我第一条消息里的名字。`conversation` 每轮都在变长，而我们每次都把整个对话发过去。服务器——Anthropic 的服务器——是无状态的（stateless）。它只能看到 `conversation` 切片里的内容。维护它是我们的责任。

好了，继续前进，因为那些昵称实在糟糕，而且这还算不上一个 Agent。什么是 Agent？这是[我的定义](https://youtu.be/J1-W9O3n7j8?t=72)：一个_能访问工具_的 LLM，让它有能力修改上下文窗口（context window）之外的东西。

## 第一个工具

能访问工具的 LLM？工具（tool）是什么？基本思路是这样：你给模型发一个提示，告诉它如果想使用"某个工具"，就按某种特定方式回复。然后你，作为消息的接收方，通过执行这个工具来"使用工具"，再把结果回复给它。就这么简单。我们接下来看到的一切，都只是建在其上的抽象。

想象你在跟朋友聊天，你对他说："接下来的对话里，如果你想让我抬起手臂，就眨一下眼。"听起来怪，但概念很好懂。

我们不用改任何代码就能先试一把。

```
$ go run main.go

Chat with Claude (use 'ctrl-c' to quit)

You: You are a weather expert. When I ask you about the weather in a given location, I want you to reply with `get_weather(<location_name>)`. I will then tell you what the weather in that location is. Understood?

Claude: I understand your instructions. When you ask me about the weather in a specific location, I will reply with `get_weather(<location_name>)`. Then you'll provide me with the weather information for that location, and I can discuss it further with you. I'm ready whenever you'd like to ask about the weather somewhere.

You: Hey, what's the weather in Munich?

Claude: get_weather(Munich)
```

我们告诉 Claude：想知道天气时，就用 `get_weather` 来"眨眼睛"。下一步就是抬起我们的手臂，回复"工具的结果"：

```
You: hot and humid, 28 degrees celcius

Claude: Thank you for providing that information. The current weather in Munich is hot and humid at 28 degrees Celsius (about 82 degrees Fahrenheit). These are fairly warm conditions for Munich, especially with the added humidity which can make it feel even warmer than the temperature indicates. If you're in Munich or planning to visit, it would be good to stay hydrated, wear light clothing, and perhaps plan indoor activities during the hottest parts of the day. The combination of heat and humidity can be quite uncomfortable, particularly if you're not accustomed to such weather. Would you like to know about the weather in any other location?
```

一次成就成功了，非常好用，对吧？

这些模型经过了训练和微调（fine-tuned）来使用"工具"，而且它们非常乐意这么做。到了现在——2025 年——它们算是"知道"自己并非无所不知，并且能借助工具获取更多信息。（当然这并不精确描述底层发生了什么，但眼下够用。）

总结一下，工具和工具使用（tool use）的全部要点就两条：

1.  你告诉模型有哪些可用工具
2.  当模型想执行某个工具时，它会告诉你，你去执行工具，再把响应发上去

为了让第 (1) 步更省事，各大模型提供商都内置了随请求发送工具定义的 API。

好，现在来建我们的第一个工具：`read_file`。

## `read_file` 工具

为了定义 `read_file` 工具，我们会使用 Anthropic SDK 建议的类型，但请记住：在底层，这一切最终都会变成发给模型的字符串。全都是"如果你想让我用 `read_file` 就眨眨眼"那一套。

我们即将添加的每个工具都需要：

*   一个名字
*   一段描述，告诉模型这个工具是干什么的、什么时候该用、什么时候不该用、返回什么等等
*   一个输入 schema（模式），以 JSON Schema 的形式描述该工具接受哪些输入、以什么形式
*   一个函数，用模型发给我们的输入真正执行这个工具，并返回结果

那就把这些都加进代码：

```go
// main.go

type ToolDefinition struct {
	Name        string                         `json:"name"`
	Description string                         `json:"description"`
	InputSchema anthropic.ToolInputSchemaParam `json:"input_schema"`
	Function    func(input json.RawMessage) (string, error)
}
```

现在给我们的 `Agent` 加上工具定义：

```go
// main.go

// 这里新增了 `tools` 字段：
type Agent struct {
	client         *anthropic.Client
	getUserMessage func() (string, bool)
	tools          []ToolDefinition
}

// 这里也是：
func NewAgent(
	client *anthropic.Client,
	getUserMessage func() (string, bool),
	tools []ToolDefinition,
) *Agent {
	return &Agent{
		client:         client,
		getUserMessage: getUserMessage,
		tools:          tools,
	}
}

// 这里也是：
func main() {
    // [... 之前的代码 ...]
	tools := []ToolDefinition{}
	agent := NewAgent(&client, getUserMessage, tools)

    // [... 之前的代码 ...]
}
```

并在 `runInference` 里把它们随请求发给模型：

```go
// main.go

func (a *Agent) runInference(ctx context.Context, conversation []anthropic.MessageParam) (*anthropic.Message, error) {
	anthropicTools := []anthropic.ToolUnionParam{}
	for _, tool := range a.tools {
		anthropicTools = append(anthropicTools, anthropic.ToolUnionParam{
			OfTool: &anthropic.ToolParam{
				Name:        tool.Name,
				Description: anthropic.String(tool.Description),
				InputSchema: tool.InputSchema,
			},
		})
	}

	message, err := a.client.Messages.New(ctx, anthropic.MessageNewParams{
		Model:     anthropic.ModelClaude3_7SonnetLatest,
		MaxTokens: int64(1024),
		Messages:  conversation,
		Tools:     anthropicTools,
	})
	return message, err
}
```

这里有一堆类型上的花活，而我 Go 泛型还没玩得很溜，所以不打算给你解释 `anthropic.String` 和 `ToolUnionParam` 是什么。但真的，我发誓，事情非常简单：

我们把工具定义随请求发过去，在服务器端，Anthropic 会把这些定义包进[这个系统提示词（system prompt）](https://docs.anthropic.com/en/docs/build-with-claude/tool-use/overview#tool-use-system-prompt)（内容并不多），加到我们的 `conversation` 上，然后模型在想使用那个工具时，就会按特定方式回复。

好，工具定义是发出去了，但我们还没定义任何工具。来定义 `read_file` 吧：

```go
// main.go

var ReadFileDefinition = ToolDefinition{
	Name:        "read_file",
	Description: "Read the contents of a given relative file path. Use this when you want to see what's inside a file. Do not use this with directory names.",
	InputSchema: ReadFileInputSchema,
	Function:    ReadFile,
}

type ReadFileInput struct {
	Path string `json:"path" jsonschema_description:"The relative path of a file in the working directory."`
}

var ReadFileInputSchema = GenerateSchema[ReadFileInput]()

func ReadFile(input json.RawMessage) (string, error) {
	readFileInput := ReadFileInput{}
	err := json.Unmarshal(input, &readFileInput)
	if err != nil {
		panic(err)
	}

	content, err := os.ReadFile(readFileInput.Path)
	if err != nil {
		return "", err
	}
	return string(content), nil
}

func GenerateSchema[T any]() anthropic.ToolInputSchemaParam {
	reflector := jsonschema.Reflector{
		AllowAdditionalProperties: false,
		DoNotReference:            true,
	}
	var v T

	schema := reflector.Reflect(v)

	return anthropic.ToolInputSchemaParam{
		Properties: schema.Properties,
	}
}
```

没多少东西，对吧？就是一个函数 `ReadFile`，加上模型会看到的两段描述：描述工具本身的 `Description`（"Read the contents of a given relative file path. ..."），以及这个工具唯一输入参数的描述（"The relative path of a ..."）。

至于 `ReadFileInputSchema` 和 `GenerateSchema` 那些？我们需要它们来为工具定义生成 JSON schema，然后发给模型。为此我们使用 `jsonschema` 包，需要引入并下载：

```go
// main.go

package main

import (
	"bufio"
	"context"
    // 加上这行：
	"encoding/json"
	"fmt"
	"os"

	"github.com/anthropics/anthropic-sdk-go"
    // 加上这行：
	"github.com/invopop/jsonschema"
)
```

然后运行：

```bash
go mod tidy
```

接着在 `main` 函数里，确保我们用上了这个定义：

```go
func main() {
    // [... 之前的代码 ...]
	tools := []ToolDefinition{ReadFileDefinition}
    // [... 之前的代码 ...]
}
```

是时候试试看了！

```
$ go run main.go

Chat with Claude (use 'ctrl-c' to quit)

You: what's in main.go?

Claude: I'll help you check what's in the main.go file. Let me read it for you.

You:
```

等等，什么？哦，哦，哦，它想用这个工具！你的输出显然会略有不同，但听起来 Claude 确实知道自己能读文件，对吧？

问题是我们没在听！Claude 眨眼睛了，我们却无视了它。这个得修。

来，让我用一个单步、快捷、以我这把年纪来说出乎意料地灵活的动作来演示怎么修——把 `Agent` 的 `Run` 方法替换成这样：

```go
// main.go

func (a *Agent) Run(ctx context.Context) error {
	conversation := []anthropic.MessageParam{}

	fmt.Println("Chat with Claude (use 'ctrl-c' to quit)")

	readUserInput := true
	for {
		if readUserInput {
			fmt.Print("\u001b[94mYou\u001b[0m: ")
			userInput, ok := a.getUserMessage()
			if !ok {
				break
			}

			userMessage := anthropic.NewUserMessage(anthropic.NewTextBlock(userInput))
			conversation = append(conversation, userMessage)
		}

		message, err := a.runInference(ctx, conversation)
		if err != nil {
			return err
		}
		conversation = append(conversation, message.ToParam())

		toolResults := []anthropic.ContentBlockParamUnion{}
		for _, content := range message.Content {
			switch content.Type {
			case "text":
				fmt.Printf("\u001b[93mClaude\u001b[0m: %s\n", content.Text)
			case "tool_use":
				result := a.executeTool(content.ID, content.Name, content.Input)
				toolResults = append(toolResults, result)
			}
		}
		if len(toolResults) == 0 {
			readUserInput = true
			continue
		}
		readUserInput = false
		conversation = append(conversation, anthropic.NewUserMessage(toolResults...))
	}

	return nil
}

func (a *Agent) executeTool(id, name string, input json.RawMessage) anthropic.ContentBlockParamUnion {
	var toolDef ToolDefinition
	var found bool
	for _, tool := range a.tools {
		if tool.Name == name {
			toolDef = tool
			found = true
			break
		}
	}
	if !found {
		return anthropic.NewToolResultBlock(id, "tool not found", true)
	}

	fmt.Printf("\u001b[92mtool\u001b[0m: %s(%s)\n", name, input)
	response, err := toolDef.Function(input)
	if err != nil {
		return anthropic.NewToolResultBlock(id, err.Error(), true)
	}
	return anthropic.NewToolResultBlock(id, response, false)
}
```

眯起眼看，你会发现它 90% 是样板代码、10% 是真正的要点：当我们从 Claude 收到 `message`，我们通过检查 `content.Type == "tool_use"` 来看 Claude 是否要求我们执行工具；如果是，就交给 `executeTool`，按名字在本地注册表里找到工具、反序列化输入、执行、返回结果。如果出错，就把一个布尔值翻成 true。就这么点事。

（是的，循环里套了个循环，但那不重要。）

我们执行工具，把结果发回给 Claude，然后再问 Claude 的回应。真的，这就_是_全部了。让我演给你看。

备好食材（Mise-en-place），运行这条命令：

```bash
echo 'what animal is the most disagreeable because it always says neigh?' >> secret-file.txt
```

这会在我们的目录里创建一个 `secret-file.txt`，里面装着一个神秘的谜语。

就在同一个目录里，运行我们这个会用工具的新 Agent，让它看看这个文件：

```
$ go run main.go

Chat with Claude (use 'ctrl-c' to quit)

You: Claude, buddy, help me solve the riddle in the secret-file.txt file

Claude: I'll help you solve the riddle in the secret-file.txt file. Let me first read the contents of this file to see what the riddle is.

tool: read_file({"path":"secret-file.txt"})

Claude: Great! I've found the riddle. The answer to the riddle is: **A horse** The riddle is playing on wordplay where "neigh" (the sound a horse makes) sounds like "nay" (a way to say "no" or disagree with something). So horses are described as disagreeable because they always say "neigh/nay" - implying they're always disagreeing.

You:
```

让我们深吸一口气，一起说出来。准备好了吗？开始：holy shit。你只是给了它一个工具，它就……在认为有帮助的时候用上了。记住：我们可没说过任何"如果用户问你关于文件的事，就去读文件"。也没说过"如果某个东西看起来像文件名，就想办法读它"。没有，完全没有。我们只是说"帮我解决这个文件里的东西"，然后 Claude 就意识到它可以读这个文件来回答问题，随即就动手了。

当然，我们_可以_写得很具体、使劲把它往某个工具上推，但它基本上全靠自己就能做到：

```
$ go run main.go

Chat with Claude (use 'ctrl-c' to quit)

You: What's going on in main.go? Be brief!

Claude: I'll check the main.go file to see what's going on.

tool: read_file({"path":"main.go"})

Claude: Based on my review, main.go implements a Claude AI assistant agent that can use tools. Here's a brief summary: - It creates a command-line chat interface with Claude using the Anthropic Go SDK - Implements a tool system with a single "read_file" tool for reading file contents - Manages the conversation flow with Claude, handling both regular text responses and tool use requests - When Claude requests to use a tool, the agent executes it and returns the results - The program loops continuously to maintain a conversation until the user exits The code essentially builds a simple CLI-based chatbot that can interact with the file system when requested by Claude.

You:
```

完全正确。好，既然我们已经知道怎么让 Claude 用工具了，再加几个。

## `list_files` 工具

如果你跟我一样，登录一台新电脑后干的第一件事就是跑 `ls` 认认路——列列文件。

我们也给 Claude 同样的能力，一个列文件的工具。下面是一个 `list_files` 工具的完整实现：

```go
// main.go

var ListFilesDefinition = ToolDefinition{
	Name:        "list_files",
	Description: "List files and directories at a given path. If no path is provided, lists files in the current directory.",
	InputSchema: ListFilesInputSchema,
	Function:    ListFiles,
}

type ListFilesInput struct {
	Path string `json:"path,omitempty" jsonschema_description:"Optional relative path to list files from. Defaults to current directory if not provided."`
}

var ListFilesInputSchema = GenerateSchema[ListFilesInput]()

func ListFiles(input json.RawMessage) (string, error) {
	listFilesInput := ListFilesInput{}
	err := json.Unmarshal(input, &listFilesInput)
	if err != nil {
		panic(err)
	}

	dir := "."
	if listFilesInput.Path != "" {
		dir = listFilesInput.Path
	}

	var files []string
	err = filepath.Walk(dir, func(path string, info os.FileInfo, err error) error {
		if err != nil {
			return err
		}

		relPath, err := filepath.Rel(dir, path)
		if err != nil {
			return err
		}

		if relPath != "." {
			if info.IsDir() {
				files = append(files, relPath+"/")
			} else {
				files = append(files, relPath)
			}
		}
		return nil
	})

	if err != nil {
		return "", err
	}

	result, err := json.Marshal(files)
	if err != nil {
		return "", err
	}

	return string(result), nil
}
```

没什么高深的：`list_files` 返回当前文件夹里的文件和目录列表。如果这是正经项目，我们可以（而且多半应该）做上千种优化，但既然我只是想让你看看魔术师的帽子里有什么，这样就够了。

有一点值得注意：我们返回的是字符串列表，并用结尾的斜杠表示目录。这不是必须的，只是我随手做的决定。没有固定格式。只要 Claude 能看懂，怎么都行——而它能不能看懂，得靠实验摸索。你也可以给每个目录加上 `"directory: "` 前缀，或者返回一份带 `"directories"` 和 `"files"` 两个标题的 Markdown 文档。选项多得是，选哪个取决于 Claude 对哪种最能理解、需要多少 token、生成和读取有多快，等等。

在这里，我们只想做一个小巧的 `list_files` 工具，最省事的方案胜出。

当然我们还得让 Claude 知道 `list_files` 的存在：

```go
// main.go

func main() {
	// [... 之前的代码 ...]

	tools := []ToolDefinition{ReadFileDefinition, ListFilesDefinition}

	// [... 之前的代码 ...]
}
```

就这样。我们来问问 Claude 在这个目录里能看到什么。

```
$ go run main.go

Chat with Claude (use 'ctrl-c' to quit)

You: what do you see in this directory?

Claude: I'll help you see what's in the current directory. Let me list the files and directories for you.

tool: list_files({})

Claude: I can see several files and directories in the current directory: 1. Git-related files and directories: - `.git/` directory with various Git configuration and tracking files - `.gitignore` file 2. Go project files: - `main.go` - the main Go source code file - `go.mod` - Go module definition file - `go.sum` - Go module checksum file 3. Documentation: - `blogpost.md` - a markdown file, likely containing blog content 4. Environment configuration: - `.envrc` - likely an environment configuration file Would you like me to examine the contents of any specific file from this list?

You:
```

成了！它能读目录了。

但关键是：Claude 知道怎么把这些工具组合起来。我们只需要用能激发它的提示词就行：

```
$ go run main.go

Chat with Claude (use 'ctrl-c' to quit)

You: Tell me about all the Go files in here. Be brief!

Claude: I'll examine the Go files in the current directory for you. Let me check what files are available first.

tool: list_files({})

Claude: I found a Go file in the current directory. Let me examine it:

tool: read_file({"path":"main.go"})

tool: read_file({"path":"go.mod"})

Claude: Here's a brief overview of the Go files in this project: **main.go**: - Implements a Claude AI agent that can interact with the local filesystem - Uses the Anthropic SDK for Go to communicate with Claude AI models - Provides two tools: `read_file` and `list_files` that allow Claude to read file contents and list directory contents - Manages a conversation flow between the user and Claude, handling tool execution when Claude needs to access files **go.mod**: - Defines the module dependencies - Main dependencies are the Anthropic SDK for Go and a JSON schema library - Uses Go 1.24.1 This appears to be a simple terminal-based application that allows users to chat with Claude while giving the AI access to read local files and list directories.

You:
```

它先用了 `list_files`，然后用我询问的 Go 相关文件调了两次 `read_file`。

就……就像我们自己会做的那样，对吧？我是说，如果你问我这个项目用的 Go 版本是多少，你会怎么做？来看看 Claude 为我做了什么：

```
$ go run main.go

Chat with Claude (use 'ctrl-c' to quit)

You: What go version are we using in this project?

Claude: I'll help you find the Go version being used in this project. Let me check the files to locate where the Go version might be specified.

tool: list_files({})

Claude: I can see there's a Go project here with several important files like `go.mod`, `go.sum`, and `main.go`. Let me check the `go.mod` file first, as it typically contains the Go version information.

tool: read_file({"path":"go.mod"})

Claude: According to the `go.mod` file, this project is using Go version 1.24.1.
```

Claude 看了看目录、看了看 `go.mod`，答案就有了。

我们现在大概写了 190 行代码。好好体会一下。体会完了，再加一个工具。

## 让它 `edit_file`

我们要加的最后一个工具是 `edit_file`——一个让 Claude 能编辑文件的工具。

"我勒个去"，你现在心里在想，"好戏要来了，兔子要从现在这顶帽子里被拽出来了。"那咱们就走着瞧？

首先，为新 `edit_file` 工具加一个定义：

```go
// main.go

var EditFileDefinition = ToolDefinition{
	Name: "edit_file",
	Description: `Make edits to a text file.

Replaces 'old_str' with 'new_str' in the given file. 'old_str' and 'new_str' MUST be different from each other.

If the file specified with path doesn't exist, it will be created.
`,
	InputSchema: EditFileInputSchema,
	Function:    EditFile,
}

type EditFileInput struct {
	Path   string `json:"path" jsonschema_description:"The path to the file"`
	OldStr string `json:"old_str" jsonschema_description:"Text to search for - must match exactly and must only have one match exactly"`
	NewStr string `json:"new_str" jsonschema_description:"Text to replace old_str with"`
}

var EditFileInputSchema = GenerateSchema[EditFileInput]()
```

没错，我又知道你在想什么："用字符串替换来编辑文件？"Claude 3.7 喜欢替换字符串（喜欢什么、不喜欢什么，靠实验去发现），所以我们就用"把已有文本替换为新文本"的方式来实现 `edit_file`。

下面是 `EditFile` 函数的 Go 实现：

```go
func EditFile(input json.RawMessage) (string, error) {
	editFileInput := EditFileInput{}
	err := json.Unmarshal(input, &editFileInput)
	if err != nil {
		return "", err
	}

	if editFileInput.Path == "" || editFileInput.OldStr == editFileInput.NewStr {
		return "", fmt.Errorf("invalid input parameters")
	}

	content, err := os.ReadFile(editFileInput.Path)
	if err != nil {
		if os.IsNotExist(err) && editFileInput.OldStr == "" {
			return createNewFile(editFileInput.Path, editFileInput.NewStr)
		}
		return "", err
	}

	oldContent := string(content)
	newContent := strings.Replace(oldContent, editFileInput.OldStr, editFileInput.NewStr, -1)

	if oldContent == newContent && editFileInput.OldStr != "" {
		return "", fmt.Errorf("old_str not found in file")
	}

	err = os.WriteFile(editFileInput.Path, []byte(newContent), 0644)
	if err != nil {
		return "", err
	}

	return "OK", nil
}
```

它检查输入参数、读取文件（不存在就创建），把 `OldStr` 替换成 `NewStr`，然后把内容写回磁盘、返回 `"OK"`。

还差 `createNewFile`——就是一个小小的辅助函数，要不是 Go，它能短 70%：

```go
func createNewFile(filePath, content string) (string, error) {
	dir := path.Dir(filePath)
	if dir != "." {
		err := os.MkdirAll(dir, 0755)
		if err != nil {
			return "", fmt.Errorf("failed to create directory: %w", err)
		}
	}

	err := os.WriteFile(filePath, []byte(content), 0644)
	if err != nil {
		return "", fmt.Errorf("failed to create file: %w", err)
	}

	return fmt.Sprintf("Successfully created file %s", filePath), nil
}
```

最后一步：把它加进我们发给 Claude 的工具列表。

```go
// main.go

func main() {
	// [... 之前的代码 ...]

	tools := []ToolDefinition{ReadFileDefinition, ListFilesDefinition, EditFileDefinition}

	// [... 之前的代码 ...]
}
```

一切就绪——但_你_准备好了吗？准备好放飞自我了吗？

我想你准备好了，开干。让 Claude 新建一个 JavaScript 的 FizzBuzz 函数。

```
$ go run main.go

Chat with Claude (use 'ctrl-c' to quit)

You: hey claude, create fizzbuzz.js that I can run with Nodejs and that has fizzbuzz in it and executes it

Claude: I'll create a fizzbuzz.js file that you can run with Node.js. First, let me check if the file already exists:

tool: list_files({})

Claude: I don't see a fizzbuzz.js file, so I'll create one with a classic FizzBuzz implementation. This program will print numbers from 1 to 100, but for multiples of 3 it will print "Fizz", for multiples of 5 it will print "Buzz", and for numbers that are multiples of both 3 and 5 it will print "FizzBuzz".

tool: edit_file({"path":"fizzbuzz.js","old_str":"","new_str":"/**\n * FizzBuzz implementation in JavaScript\n * Prints numbers from 1 to 100, but:\n * - For multiples of 3, print \"Fizz\" instead of the number\n * - For multiples of 5, print \"Buzz\" instead of the number\n * - For multiples of both 3 and 5, print \"FizzBuzz\"\n */\n\nfunction fizzBuzz(n) {\n for (let i = 1; i <= n; i++) {\n let output = '';
\n if (i % 3 === 0) output += 'Fizz';\n if (i % 5 === 0) output += 'Buzz';
\n console.log(output || i);\n }\n}\n\n// Execute FizzBuzz for numbers 1 to 100\nconsole.log('Running FizzBuzz:');\nfizzBuzz(100);"})

Claude: I've created a fizzbuzz.js file that you can run with Node.js. The program: 1. Defines a function called `fizzBuzz` that takes a parameter `n` for the upper limit 2. Loops from 1 to n (set to 100 in the execution) 3. For each number: - If it's divisible by 3, it adds "Fizz" to the output - If it's divisible by 5, it adds "Buzz" to the output - If it's divisible by both, it adds both resulting in "FizzBuzz" - If it's not divisible by either 3 or 5, it outputs the number itself 4. The script automatically executes the function for numbers 1 to 100 You can run this script using Node.js with the following command in your terminal: node fizzbuzz.js This will output the FizzBuzz sequence from 1 to 100 to your console.
```

对吧！很惊艳，是不是？而这还只是你能想到的 `edit_file`——乃至整个 Agent——_最朴素的实现_。

但它成功了吗？是的，成功了：

```
$ node fizzbuzz.js
Running FizzBuzz:
1
2
Fizz
4
Buzz
Fizz
7
8
Fizz
Buzz
11
Fizz
13
14
FizzBuzz
16
[...]
```

太神奇了。不过，来让它真正_编辑_一个文件，而不只是新建一个。

下面是我让它"请把 `fizzbuzz.js` 改成只打印到 15"时 Claude 的表现：

```
$ go run main.go

Chat with Claude (use 'ctrl-c' to quit)

You: Please edit fizzbuzz.js so that it only prints until 15

Claude: I'll edit the fizzbuzz.js file to print only until 15 instead of its current limit. First, let me check the current content of the file to understand what changes are needed.

tool: read_file({"path":"fizzbuzz.js"})

Claude: I can see that the file currently runs FizzBuzz up to 100. I'll modify it to only run up to 15 instead by changing the parameter in the fizzBuzz function call.

tool: edit_file({"path":"fizzbuzz.js","old_str":"// Execute FizzBuzz for numbers 1 to 100\nconsole.log('Running FizzBuzz:');\nfizzBuzz(100);","new_str":"// Execute FizzBuzz for numbers 1 to 15\nconsole.log('Running FizzBuzz:');\nfizzBuzz(15);"})

Claude: I also need to update the comment at the top of the file to reflect this change:

tool: edit_file({"path":"fizzbuzz.js","old_str":"/**\n * FizzBuzz implementation in JavaScript\n * Prints numbers from 1 to 100, but:","new_str":"/**\n * FizzBuzz implementation in JavaScript\n * Prints numbers from 1 to 15, but:"})

Claude: The changes have been successfully made to the fizzbuzz.js file. The program will now: 1. Only print FizzBuzz from 1 to 15 (instead of 1 to 100) 2. The documentation has been updated to reflect this change The function itself remains the same, as it takes a parameter to determine the upper limit, and we've simply changed that parameter from 100 to 15.
```

它读了文件，编辑文件改了运行长度，_然后_还再次编辑文件更新了顶部的注释。

而且它依然能跑：

```
$ node fizzbuzz.js
Running FizzBuzz:
1
2
Fizz
4
Buzz
Fizz
7
8
Fizz
Buzz
11
Fizz
13
14
FizzBuzz
```

好，再来一个，让它做这件事：

> 创建一个 congrats.js 脚本，对字符串 'Pbatenghyngvbaf ba ohvyqvat n pbqr-rqvgvat ntrag!' 做 rot13 解码并打印出来

也许是强人所难。看看吧：

```
$ go run main.go

Chat with Claude (use 'ctrl-c' to quit)

You: Create a congrats.js script that rot13-decodes the following string 'Pbatenghyngvbaf ba ohvyqvat n pbqr-rqvgvat ntrag!' and prints it

Claude: I'll create a congrats.js script that decodes the ROT13-encoded string and prints it. ROT13 is a simple letter substitution cipher that replaces a letter with the 13th letter after it in the alphabet. Let me create this file for you:

tool: edit_file({"path":"congrats.js","old_str":"","new_str":"/**\n * A script to decode a ROT13-encoded string and print the result\n */\n\nfunction rot13Decode(encodedStr) {\n return encodedStr.replace(/[a-zA-Z]/g, function(char) {\n // Get the character code\n const charCode = char.charCodeAt(0);
\n // Handle uppercase letters\n if (charCode >= 65 && charCode <= 90) {\n return String.fromCharCode(((charCode - 65 + 13) % 26) + 65);\n }\n\n // Handle lowercase letters\n if (charCode >= 97 && charCode <= 122) {\n return String.fromCharCode(((charCode - 97 + 13) % 26) + 97);\n }\n\n // Return non-alphabetic characters as is\n return char;\n });\n}\n\nconst encodedMessage = 'Pbatenghyngvbaf ba ohvyqvat n pbqr-rqvgvat ntrag!';\nconst decodedMessage = rot13Decode(encodedMessage);
\n console.log(decodedMessage);"})

Claude: I've created a JavaScript file called congrats.js that: 1. Defines a `rot13Decode` function that takes an encoded string and applies the ROT13 cipher to decode it 2. Takes the provided string 'Pbatenghyngvbaf ba ohvyqvat n pbqr-rqvgvat ntrag!' 3. Decodes it using the function 4. Prints the decoded message to the console You can run this script using Node.js by typing `node congrats.js` in your terminal. The script will decode and display the hidden congratulatory message!
```

能行吗？试一下：

```
$ node congrats.js
Congratulations on building a code-editing agent!
```

成功了！

## 这不是很神奇吗？

如果你和过去几个月我聊过的所有工程师一样，那么大概率你在读这篇文章时，一直在等我从帽子里拽出兔子、等我说"嗯，实际上这事比这难得多、难得多"。但事实并非如此。

这基本上就是一个代码编辑 Agent 内部循环（inner loop）的全部。当然，把它集成进编辑器、打磨系统提示词、在正确的时机给出正确的反馈、围一圈漂亮的 UI、给工具本身做更好的工具链、支持多 Agent 协作，等等——我们在 [Amp](https://ampcode.com) 里把这些都做了，但这些都不需要什么天才时刻。需要的只是务实的工程和苦功夫。

这些模型如今已经强大得惊人。300 行代码加三个工具，你就能和一个会编辑你代码的外星智能对话了。如果你心里在想"嗯，可我们其实也没……"——那就去试试！去看看你能靠这套东西走多远。我打赌，比你想象的要远得多。

_这_就是为什么我们认为一切都在改变。
