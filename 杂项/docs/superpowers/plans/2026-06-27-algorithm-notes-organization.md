# Algorithm Notes Organization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the user's rough algorithm Markdown notes into a lightweight Obsidian-native learning-note system with reusable templates and topic summaries.

**Architecture:** Only modify the user's personal algorithm notes under `the way to the agent/阶段1：python+算法/算法`. Leave the third-party `Python-100-Days` reference folder untouched. Add templates, a top-level overview, an array-topic summary, and normalized note structure.

**Tech Stack:** Obsidian Markdown, YAML frontmatter, wiki-links, Dataview-compatible metadata, Python code fences.

## Global Constraints

- Use relative vault paths only in user-facing references.
- Do not modify `the way to the agent/阶段1：python+算法/Python-100-Days`.
- Preserve useful user explanations and code while improving layout and review value.
- Create a backup before overwriting existing notes.

---

### Task 1: Backup existing notes

**Files:**
- Create: `the way to the agent/阶段1：python+算法/算法/.整理备份/2026-06-27/`
- Copy existing Markdown notes from `算法/` and `算法/数组/`.

- [ ] Create backup directory.
- [ ] Copy the existing six Markdown notes into the backup directory.
- [ ] Verify backup files exist.

### Task 2: Create templates

**Files:**
- Create: `the way to the agent/阶段1：python+算法/算法/模板/算法题模板.md`
- Create: `the way to the agent/阶段1：python+算法/算法/模板/算法知识点模板.md`
- Create: `the way to the agent/阶段1：python+算法/算法/模板/解题套路模板.md`
- Create: `the way to the agent/阶段1：python+算法/算法/模板/题型汇总模板.md`

- [ ] Add YAML metadata fields suitable for Dataview.
- [ ] Add sections for thought process, code, edge cases, complexity, and review.

### Task 3: Rewrite current algorithm notes

**Files:**
- Modify: `the way to the agent/阶段1：python+算法/算法/python语法.md`
- Modify: `the way to the agent/阶段1：python+算法/算法/数组/二分查找.md`
- Modify: `the way to the agent/阶段1：python+算法/算法/数组/区间和.md`
- Modify: `the way to the agent/阶段1：python+算法/算法/数组/滑动窗口.md`
- Modify: `the way to the agent/阶段1：python+算法/算法/数组/移除元素.md`
- Modify: `the way to the agent/阶段1：python+算法/算法/数组/螺旋矩阵.md`

- [ ] Add frontmatter.
- [ ] Normalize headings.
- [ ] Turn rough notes into learning-note sections.
- [ ] Preserve working code snippets.

### Task 4: Create summary pages

**Files:**
- Create: `the way to the agent/阶段1：python+算法/算法/00-算法学习总览.md`
- Create: `the way to the agent/阶段1：python+算法/算法/数组/数组题型汇总.md`

- [ ] Link core topics and templates.
- [ ] Add recommended review workflow.
- [ ] Add Dataview-ready table structure where useful.

### Task 5: Verify

- [ ] Confirm all Markdown files read as UTF-8.
- [ ] Confirm created files exist.
- [ ] Confirm no `Python-100-Days` files were modified.
