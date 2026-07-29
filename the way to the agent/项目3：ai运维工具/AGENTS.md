<!-- code-review-graph MCP tools -->
## MCP Tools: code-review-graph

**IMPORTANT: This project has a knowledge graph. ALWAYS use the
code-review-graph MCP tools BEFORE using Grep/Glob/Read to explore
the codebase.** The graph is faster, cheaper (fewer tokens), and gives
you structural context (callers, dependents, test coverage) that file
scanning cannot.

### When to use graph tools FIRST

- **Exploring code**: `semantic_search_nodes_tool` or `query_graph_tool` instead of Grep
- **Understanding impact**: `get_impact_radius_tool` instead of manually tracing imports
- **Code review**: `detect_changes_tool` + `get_review_context_tool` instead of reading entire files
- **Finding relationships**: `query_graph_tool` with callers_of/callees_of/imports_of/tests_for
- **Architecture questions**: `get_architecture_overview_tool` + `list_communities_tool`

Fall back to Grep/Glob/Read **only** when the graph doesn't cover what you need.

### Key Tools

| Tool | Use when |
| ------ | ---------- |
| `detect_changes_tool` | Reviewing code changes — gives risk-scored analysis |
| `get_review_context_tool` | Need source snippets for review — token-efficient |
| `get_impact_radius_tool` | Understanding blast radius of a change |
| `get_affected_flows_tool` | Finding which execution paths are impacted |
| `query_graph_tool` | Tracing callers, callees, imports, tests, dependencies |
| `semantic_search_nodes_tool` | Finding functions/classes by name or keyword |
| `get_architecture_overview_tool` | Understanding high-level codebase structure |
| `refactor_tool` | Planning renames, finding dead code |

### Workflow

1. The graph auto-updates on file changes (via hooks).
2. Use `detect_changes_tool` for code review.
3. Use `get_affected_flows_tool` to understand impact.
4. Use `query_graph_tool` pattern="tests_for" to check coverage.

## 代码输出规则

- 给用户代码时，优先提供可直接复制使用的完整代码块。
- 如果代码太长，不适合整段贴出，必须明确说明：修改哪个文件、找到哪一段、在哪里插入/替换，以及插入或替换的代码片段。

## 复刻学习规则

- 后续带用户复刻 `ai-ops-mini` 时，必须以原项目为参照，不要凭空设计。
- 原项目位置：`the way to the agent/项目3：ai运维工具/walissh - AI 运维工具`。
- 每一阶段新增功能前，先对照原项目中相近的模块、类、接口或执行链路，再提炼成适合从 0 学习的最小版本。
- 复刻时不是完整照抄原项目，而是遵循原项目的核心设计思想：先做最小闭环，再逐步补 Controller、Service、工具调用、安全检查、SSH、Agent 等能力。
- 讲解时要明确说明：`ai-ops-mini` 当前代码对应原项目里的哪个模块或思想。
