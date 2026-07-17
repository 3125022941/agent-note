# GitHub Trending 全流程自动化设计

日期：2026-06-11

## 目标

把当前分散的 GitHub Trending 日报、封面、小红书卡片、仓库截图、自动校验、发布文案流程收敛为一套可重复执行的一键流水线。

最终目标不是只生成单个文件，而是稳定生成一组可交付产物：

- `asset/trending_YYYY-MM-DD.md`
- `asset/cover_prompt_YYYY-MM-DD.json`
- `asset/cover_YYYY-MM-DD.png`
- `asset/publish_YYYY-MM-DD.json`
- `asset/run_status_YYYY-MM-DD.json`
- `social-card-github-trending-YYYY-MM-DD/` 目录，包含 GitHub 仓库截图、`index.html`、`render.cjs`、`output/*.png`

同时要求保留失败上下文：任何步骤失败时，已经成功生成的产物必须保留，状态文件必须标记成功/失败和原因。

## 现状

当前仓库已经具备部分自动化基础：

- `skills/trending.py`
  - 抓取 GitHub Trending
  - 调 DeepSeek 生成摘要
  - 生成日报 Markdown
  - 生成封面 prompt JSON
  - 生成基础封面 PNG
  - 生成运行状态 JSON
- `social-card-github-trending-2026-06-11/`
  - 已有一套可工作的 HTML 渲染方案
  - 已验证 GitHub 仓库截图、Playwright 截图、校验器、PNG 导出链路
- `tests/test_trending.py`
  - 已有基础单测，但覆盖范围较窄

当前缺口：

- 没有统一总控入口
- 小红书卡片生成仍是临时任务目录结果，没有脚本化
- GitHub 仓库截图还没有进入正式流水线
- 发布标题、正文、标签还没有自动输出
- 总状态文件没有覆盖“日报 + 卡片 + 文案”全链路

## 设计原则

### 1. 复用现有能力，不推倒重来

保留 `skills/trending.py` 作为“日报与封面生成器”，不要把所有逻辑再次塞回这个文件。新增脚本只负责补齐卡片与文案能力，并由总控脚本统一编排。

### 2. 状态优先

每一步必须显式记录：

- 是否成功
- 产物路径
- 失败原因
- 是否允许继续后续步骤

只要前置数据还足够，后续步骤应尽量继续。例如：

- DeepSeek 摘要失败，仍然可以生成 fallback 日报、cover prompt、部分卡片
- 封面图失败，不影响日报与小红书卡片
- 卡片校验告警不算失败，校验 FAIL 才写入失败状态

### 3. 任务目录稳定、命名固定

所有输出继续沿用日期命名，避免状态混淆。总控脚本不覆盖历史目录，只生成当天新目录。

### 4. 卡片生成流程模板化

把当前 2026-06-11 的小红书卡片结构抽象成脚本，不再依赖手工改 HTML。脚本负责根据 Top 5 仓库数据生成固定 8 页模板内容。

## 方案概览

采用 Python 总控方案，分成 4 层：

1. `skills/trending.py`
   - 负责日报、封面 prompt、封面图、基础状态
2. `scripts/build_social_cards.py`
   - 负责仓库截图、HTML、渲染、校验
3. `scripts/build_publish_copy.py`
   - 负责发布文案：标题、正文、标签
4. `scripts/run_daily_pipeline.py`
   - 负责统一编排、状态汇总、错误处理

这是当前仓库改动最小、维护成本最低的方案。

## 组件设计

## A. `scripts/run_daily_pipeline.py`

职责：

- 作为唯一的一键入口
- 调用 `skills/trending.py`
- 读取 `trending_raw_YYYY-MM-DD.json`、`trending_YYYY-MM-DD.md`
- 调用卡片构建脚本
- 调用发布文案脚本
- 汇总所有子步骤状态，写入统一状态文件

输入：

- 可选日期，默认当天
- 可选 `--skip-*` 参数，用于调试单步

输出：

- 标准输出打印完整 JSON 状态
- `asset/run_status_YYYY-MM-DD.json`

错误处理：

- 若 Trending 抓取失败，直接终止
- 若摘要失败但 raw list 存在，继续后续步骤
- 若卡片构建失败，仍生成发布文案和最终状态

## B. `scripts/build_social_cards.py`

职责：

- 读取 raw list 和日报
- 提取 Top 5 仓库
- 抓取这 5 个 GitHub 仓库首页首屏
- 生成任务目录和 `index.html`
- 生成 `render.cjs`
- 调 Playwright 渲染 8 张小红书 PNG
- 调校验器并写入结果

输入：

- 日期
- `asset/trending_raw_YYYY-MM-DD.json`
- `asset/trending_YYYY-MM-DD.md`

输出目录：

- `social-card-github-trending-YYYY-MM-DD/`
  - `assets/gh-*.png`
  - `index.html`
  - `render.cjs`
  - `output/*.png`
  - `validation.json`

页面结构固定为 8 页：

1. 封面页
2. 趋势总览
3. Top 5 榜单
4. 项目 1
5. 项目 2
6. 项目 3
7. 项目 4 + 5
8. 总结页

截图策略：

- 使用 GitHub 仓库首页首屏
- 尺寸与页面嵌入样式固定
- 网络失败时保留 HTML 和其他文本页，但截图页记失败原因

校验策略：

- 调 `validate-social-deck.mjs`
- `WARN` 记录为告警
- `FAIL` 记录为失败

## C. `scripts/build_publish_copy.py`

职责：

- 根据日报与 Top 5 生成平台发布文案

输出：

- `asset/publish_YYYY-MM-DD.json`

结构：

- `titles`: 3-5 个推荐标题
- `recommended_title`: 推荐标题
- `body`: 推荐正文
- `tags`: 推荐标签数组

文案策略：

- 固定聚焦“今日热榜 + Top 5 + 趋势判断”
- 优先生成可直接复制发布的中文文案
- 不依赖 LLM，避免额外 API 失败点

## D. 对 `skills/trending.py` 的调整

仅做必要改造，不重写：

- 提供更稳定的脚本入口调用方式
- 保留现有 fallback 行为
- 尽量不改变当前产物命名

可选增强：

- 把部分工具函数抽出来供其他脚本复用
- 修正现有文件中的编码异常字符串，统一成 UTF-8 中文

## 数据流

1. `run_daily_pipeline.py` 启动
2. 调 `skills/trending.py`
3. 生成：
   - raw list
   - markdown
   - cover prompt
   - cover image
4. `build_social_cards.py` 读取 raw list + markdown
5. 生成仓库截图、HTML、PNG、校验结果
6. `build_publish_copy.py` 读取 markdown + raw list
7. 生成标题、正文、标签 JSON
8. 总控汇总状态，输出最终 JSON

## 接口与状态文件

统一状态文件结构：

```json
{
  "date": "YYYY-MM-DD",
  "steps": {
    "trending": {},
    "social_cards": {},
    "publish_copy": {}
  },
  "outputs": {},
  "warnings": [],
  "errors": []
}
```

约束：

- 每个子模块返回自己的 `steps`、`outputs`、`warnings`、`errors`
- 总控脚本只汇总，不再猜测状态

## 测试设计

先补最小但有价值的测试：

1. Top 5 提取测试
   - 输入 repo 列表
   - 输出前 5 个仓库名

2. 发布文案生成测试
   - 标题数量和推荐标题存在
   - 正文包含前 3-5 个重点仓库中的关键名称
   - 标签数组非空

3. 路径与命名测试
   - 日期命名符合 `YYYY-MM-DD`
   - 输出文件名符合规范

4. 状态汇总测试
   - 子模块失败时，最终状态文件仍保留已有输出

不做的测试：

- 不在单测里访问 GitHub
- 不在单测里真的调 DeepSeek
- 不在单测里跑真实 Playwright 截图

这些通过模块边界隔离，集成时再真实执行。

## 风险与应对

### 1. GitHub 截图依赖网络

风险：

- 沙箱或运行环境禁网时截图会失败

应对：

- 将截图步骤错误写入状态
- 保留文本卡片产物
- 不让整条流水线直接崩掉

### 2. 现有 `skills/trending.py` 存在编码异常

风险：

- 文案和封面 prompt 内容不稳定

应对：

- 在本轮实现中顺手统一关键中文字符串编码

### 3. 视觉模板复杂度上升

风险：

- HTML 模板进一步手工维护会变脆

应对：

- 用脚本生成固定结构 HTML
- 保持模板变量少、页面结构固定

## 成功标准

运行一次总入口后，系统应能在理想情况下自动产出：

- 日报 Markdown
- 封面 prompt JSON
- 封面图 PNG
- 小红书 8 页 PNG
- 发布文案 JSON
- 最终运行状态 JSON

在部分失败情况下，应仍能：

- 保留已生成产物
- 明确说明失败步骤与原因

## 实施边界

本轮只做本地自动化，不做：

- 定时任务注册
- 自动发布到小红书/公众号
- 邮件发送恢复
- 多平台模板扩展

这些可以等本地一键流水线稳定后再加。
