# 06 用skills定制工作流

Skills 最早由 Claude Code 推出，把重复的工作流写成一个 Markdown 文件（SKILL\.md），AI 按需加载，一个 `/` 命令就能触发。因为确实好用，现在几乎所有主流 AI 编程工具都跟进了，包括 Codex、Cursor、GitHub Copilot 等，基本成了标配。

# Skill

### SKILL\.md：Skill 的核心

SKILL\.md 分两部分：

YAML 头部（两行 `\-\-\-` 之间）声明元信息：Skill 叫什么名字、什么时候该被触发、需要哪些权限。

Markdown 正文（`\-\-\-` 下方）是给 Claude 看的具体指令，告诉它拿到这个 Skill 之后该怎么做。可以理解为一个操作手册。

YAML 头部各字段的含义后面会展开讲，这里先关注整体结构：头部定义「我是谁」，正文定义「怎么做」。

### 固定的流程用脚本

代码脚本主要用来封装固定的流程，比如这个例子里 SKILL\.md 引用了 `scripts/optimize\.py` 这个代码文件，用 Pillow 库做图片缩放、压缩和格式转换。

### 如何使用 Skill

文件保存好就行，不需要重启 Claude Code，它会自动检测到新的 Skill。

Skill\.md 的 `description` 字段内容会加载到上下文，每次会话都会携带这些信息，所以直接跟 Claude Code 说「帮我把 screenshots 下的图片都压缩一下」，Claude Code 会自动加载合适 Skill 并按照文档的要求执行。

但是以我的实际经验来看，如果你的 description 写的太模糊宽泛、Skill 比较多、或者存在多个功能相近的 Skill 时，Claude Code 可能不会自动加载，甚至加载错误的 Skill。

所以我一般都是直接使用 `/\&lt;skill\-name\&gt;` 明确指定 Skill 名称来触发，例如这样

```Plain Text
帮我按照 /xxx skill 的要求，执行 xxx 任务。
```

# skill的渐进式加载机制

你可能会想：Skill 越写越多，启动时全加载进来，上下文窗口不会撑爆吗？

实际上不会。Skill 用的是三级渐进式加载，不是一股脑把所有内容塞进上下文，而是按需分层：只在需要的时候，才加载需要的那部分。

### Level 1：元数据（启动时加载）

Claude Code 启动时，只读取每个 Skill 的 `name` 和 `description`，放进上下文。

每个 Skill 大约几十到一百 token（取决于 description 长度），十几二十个 Skill 在上下文窗口里基本可以忽略。

不过所有 Skill 的描述共享一个总预算（约为上下文窗口的 1%），如果你定义了特别多 Skill 或者每个 description 都写得很长，排在后面的可能被截断。

所以每个 Skill 的 description 要简明扼要，把最关键的信息放前面。

这些描述信息相当于一份目录。Claude 知道有哪些 Skill 可用、每个大概做什么，但 SKILL\.md 的正文一个字都没加载。

### [¶](https://labuladong.online/zh/ai-coding/claude-code/skills/#level-2%E6%8C%87%E4%BB%A4%E6%AD%A3%E6%96%87%E8%A7%A6%E5%8F%91%E6%97%B6%E5%8A%A0%E8%BD%BD)Level 2：指令正文（触发时加载）

你发了一条指令，Claude Code 能判断是否需要加载某个 Skill 来完成任务。

如果匹配上了（或者你直接输入 `/skill\-name` 明确指定了某个 Skill），Claude 才从文件系统读取 SKILL\.md 的内容追加到上下文。

读取 SKILL\.md 后，Claude Code 会根据 SKILL\.md 的正文内容判断是否需要加载附属资源（脚本、模板、参考文档）。

官方建议 SKILL\.md 仅作为「操作手册」，内容控制在 500 行以内，具体的执行细节放在脚本、参考文档中作为附属资源。

### Level 3\+：附属资源（按需加载）

Skill 目录里的脚本、模板、参考文档，只在执行过程中需要时才读取。

关键在于，Claude 并不需要「读懂」一个脚本才能用它。SKILL\.md 的正文就是操作手册，里面写清楚了这个脚本干什么、接受哪些参数、怎么调用。Claude 照着手册执行就行，脚本源码本身不需要加载到上下文里。

比如前面 img\-optimize 的 SKILL\.md 里写了 `uv run $\{CLAUDE\_SKILL\_DIR\}/scripts/optimize\.py \&lt;图片路径\&gt;`，Claude 只需要知道这行命令和参数含义，不需要读 `optimize\.py` 的 Python 代码。执行后也只有脚本的输出结果进入上下文，源码始终不占位置。

# skill\.md的关键细节

### allowed\-tools 和 `$\{CLAUDE\_SKILL\_DIR\}`

Claude Code 在执行 bash 命令等操作前，默认会暂停等你确认。`allowed\-tools` 可以让指定的操作跳过确认，直接执行。格式是 `工具名\(匹配模式\)`，其中 `Bash` 是 Claude Code 内置的命令行工具，括号里用 `\*` 做通配符。比如 `Bash\(uv run \*\)` 允许所有 `uv run` 开头的命令，`Bash\(git \*\)` 允许所有 git 命令。

`$\{CLAUDE\_SKILL\_DIR\}` 是 Claude Code 加载 Skill 时自动展开的内置变量，指向 SKILL\.md 所在的目录。它不是系统环境变量，只在 SKILL\.md 里有效。

### disable\-model\-invocation 和 $ARGUMENTS

`disable\-model\-invocation: true` 禁止 Claude Code 自动触发这个 Skill，只能手动用 `/name` 调用。从加载角度看，设了这个标记后 Level 1 直接跳过它，description 不进上下文，Claude 完全不知道这个 Skill 的存在。部署、发布这类有副作用的操作适合这么设。

`$ARGUMENTS` 是正文里的占位符，接收用户传入的参数。比如 `/fix\-issue 42` 会把 `$ARGUMENTS` 展开为 `42`。

根据我的实践，这个 `$ARGUMENTS` 变量用的不多，因为编写 Skill 不需要像 shell 脚本那样精确，毕竟 LLM 的理解力是很强的。

直接用 `/\&lt;skill\-name\&gt;` 的方式指定 Skill，然后用自然语言描述清楚想用 Skill 做什么，Claude Code 就能准确的理解并调用。

# 用 skill\-creator 自动生成 Skill

```Plain Text
git clone https://github.com/anthropics/skills.git /tmp/anthropic-skills
cp -r /tmp/anthropic-skills/skills/skill-creator ~/.claude/skills/
```

装好后，在 Claude Code 里输入 `/skill\-creator`，然后描述你的需求就行：

```Plain Text
使用 /skill-creator 帮我创建一个 Skill，能帮我 xxx
```



