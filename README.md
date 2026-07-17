# Agent Note

这是我的 Obsidian 笔记仓库，用于在多台设备之间同步个人学习笔记、算法刷题记录、AI Agent 学习资料和项目文档。

## 如何在新设备上使用

```bash
git clone git@github.com:3125022941/agent-note.git
```

克隆完成后，用 Obsidian 打开克隆下来的文件夹即可。

## 日常同步流程

开始写笔记前先拉取最新内容：

```bash
git pull
```

写完后提交并推送：

```bash
git add .
git commit -m "update notes"
git push
```

## 仓库内容

主要包括：

- `the way to the agent/`：AI Agent 学习路线、Python、算法和项目笔记
- `RedNote/`：小红书收藏与素材整理
- `attachments/`：Obsidian 附件资源
- `00模板/`：常用笔记模板
- `杂项/`：临时资料、工具笔记和其他主题

## 注意事项

- 不要同时用 Git 和其他同步工具强行同步同一个 vault，容易产生冲突。
- 在另一台设备写笔记前，先执行 `git pull`。
- `.env`、虚拟环境、缓存目录和嵌套 Git 元数据备份已通过 `.gitignore` 忽略。
- 如果发生冲突，先不要随便覆盖文件，优先手动合并 Markdown 内容。
