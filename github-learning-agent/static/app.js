// GitHub 学习 Agent - 前端逻辑

const state = {
  projectId: null,
  repoInfo: null,
  analysis: null,
  fileTree: [],
  openTabs: [],
  activeTab: null,
  fileContents: {},
  readFiles: new Set(),
};

// DOM 元素
const welcomePage = document.getElementById('welcome-page');
const learningApp = document.getElementById('learning-app');
const repoInput = document.getElementById('repo-input');
const analyzeBtn = document.getElementById('analyze-btn');
const loadingOverlay = document.getElementById('loading-overlay');
const loadingText = document.getElementById('loading-text');
const fileTreeEl = document.getElementById('file-tree');
const fileCountEl = document.getElementById('file-count');
const codeTabsEl = document.getElementById('code-tabs');
const codeContentEl = document.getElementById('code-code');
const codePathEl = document.getElementById('code-path');
const explainPanelEl = document.getElementById('explain-panel');
const explainBtn = document.getElementById('explain-btn');
const projectNameEl = document.getElementById('project-name');
const projectDescEl = document.getElementById('project-desc');
const progressTextEl = document.getElementById('progress-text');
const progressFillEl = document.getElementById('progress-fill');
const notesBtn = document.getElementById('notes-btn');
const notesModal = document.getElementById('notes-modal');
const notesBody = document.getElementById('notes-body');
const closeNotesBtn = document.getElementById('close-notes');
const notesOverlay = document.getElementById('notes-overlay');
const backBtn = document.getElementById('back-btn');
const nextFileBtn = document.getElementById('next-file-btn');

// 初始化
document.addEventListener('DOMContentLoaded', () => {
  analyzeBtn.addEventListener('click', startAnalysis);
  repoInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') startAnalysis();
  });

  document.querySelectorAll('.example-link').forEach(link => {
    link.addEventListener('click', (e) => {
      e.preventDefault();
      repoInput.value = link.dataset.repo;
      startAnalysis();
    });
  });

  explainBtn.addEventListener('click', explainCurrentCode);
  notesBtn.addEventListener('click', showNotes);
  closeNotesBtn.addEventListener('click', hideNotes);
  notesOverlay.addEventListener('click', hideNotes);
  backBtn.addEventListener('click', goBack);
  nextFileBtn.addEventListener('click', openNextFile);
});

// 开始分析
async function startAnalysis() {
  const repoUrl = repoInput.value.trim();
  if (!repoUrl) return;

  showLoading('正在分析项目...');

  try {
    const resp = await fetch('/api/projects/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ repo_url: repoUrl })
    });

    if (!resp.ok) {
      const err = await resp.json();
      throw new Error(err.detail || '分析失败');
    }

    const data = await resp.json();

    state.projectId = data.project_id;
    state.repoInfo = data.repo_info;
    state.analysis = data.analysis;
    state.fileTree = data.file_tree;

    updateUI();
    showLearningApp();
  } catch (e) {
    alert('分析失败: ' + e.message);
  } finally {
    hideLoading();
  }
}

// 更新UI
function updateUI() {
  // 项目信息
  projectNameEl.textContent = state.repoInfo?.full_name || state.projectId;
  projectDescEl.textContent = state.repoInfo?.description || '';

  // 文件树
  renderFileTree();

  // 文件数
  const files = state.fileTree.filter(f => f.type === 'file');
  fileCountEl.textContent = files.length + ' 个';

  // 进度
  updateProgress();
}

// 渲染文件树
function renderFileTree() {
  fileTreeEl.innerHTML = '';

  const tree = buildTreeStructure(state.fileTree);

  for (const key of Object.keys(tree.children || {}).sort()) {
    const node = tree.children[key];
    fileTreeEl.appendChild(createTreeNode(node, 0));
  }
}

// 构建树结构
function buildTreeStructure(items) {
  const root = { name: '.', type: 'dir', path: '', children: {} };

  for (const item of items) {
    const path = item.path.replace(/\/$/, '');
    const parts = path.split('/');

    let current = root;
    for (let i = 0; i < parts.length; i++) {
      const part = parts[i];
      const isLast = i === parts.length - 1;

      if (!current.children[part]) {
        current.children[part] = {
          name: part,
          type: isLast ? item.type : 'dir',
          path: parts.slice(0, i + 1).join('/'),
          children: {},
        };
      }
      current = current.children[part];
    }
  }

  return root;
}

// 创建树节点
function createTreeNode(node, depth) {
  const el = document.createElement('div');
  el.className = 'tree-node';

  const itemEl = document.createElement('div');
  itemEl.className = 'file-tree-item';
  itemEl.style.paddingLeft = (12 + depth * 16) + 'px';

  const icon = document.createElement('span');
  icon.className = 'file-icon';

  if (node.type === 'dir') {
    icon.textContent = '📁';
    itemEl.classList.add('dir');
  } else {
    icon.textContent = getFileIcon(node.name);
  }

  const name = document.createElement('span');
  name.className = 'file-name';
  name.textContent = node.name;

  itemEl.appendChild(icon);
  itemEl.appendChild(name);

  if (node.type === 'dir') {
    itemEl.addEventListener('click', () => toggleDir(el));
  } else {
    itemEl.addEventListener('click', () => openFile(node.path, node.name));
  }

  el.appendChild(itemEl);

  if (node.type === 'dir' && Object.keys(node.children).length > 0) {
    const childrenEl = document.createElement('div');
    childrenEl.className = 'file-tree-children';
    childrenEl.dataset.path = node.path;

    const sortedKeys = Object.keys(node.children).sort((a, b) => {
      const aDir = node.children[a].type === 'dir';
      const bDir = node.children[b].type === 'dir';
      if (aDir !== bDir) return aDir ? -1 : 1;
      return a.localeCompare(b);
    });

    for (const key of sortedKeys) {
      childrenEl.appendChild(createTreeNode(node.children[key], depth + 1));
    }

    el.appendChild(childrenEl);

    if (depth < 1) {
      childrenEl.classList.add('visible');
      itemEl.classList.add('expanded');
    }
  }

  return el;
}

// 获取文件图标
function getFileIcon(filename) {
  const ext = filename.split('.').pop()?.toLowerCase();
  const icons = {
    py: '🐍', js: '📜', ts: '📘', jsx: '⚛️', tsx: '⚛️',
    html: '🌐', css: '🎨', json: '📋', yml: '⚙️', yaml: '⚙️',
    md: '📝', txt: '📄', java: '☕', go: '🐹', rs: '🦀',
    sh: '💻', pyc: '🔒', env: '🔑',
  };
  return icons[ext] || '📄';
}

// 切换目录展开
function toggleDir(el) {
  const childrenEl = el.querySelector('.file-tree-children');
  const itemEl = el.querySelector('.file-tree-item');
  if (childrenEl) {
    childrenEl.classList.toggle('visible');
    itemEl.classList.toggle('expanded');
  }
}

// 打开文件
async function openFile(filePath, fileName) {
  // 检查是否已打开
  const existingTab = state.openTabs.find(t => t.path === filePath);
  if (existingTab) {
    activateTab(filePath);
    return;
  }

  // 加载文件内容
  if (!state.fileContents[filePath]) {
    try {
      const resp = await fetch(`/api/projects/${encodeURIComponent(state.projectId)}/file?path=${encodeURIComponent(filePath)}`);
      if (!resp.ok) throw new Error('加载失败');
      const data = await resp.json();
      state.fileContents[filePath] = data;
    } catch (e) {
      state.fileContents[filePath] = { content: '加载失败', language: 'text' };
    }
  }

  state.openTabs.push({
    path: filePath,
    name: fileName,
  });

  activateTab(filePath);
  renderTabs();

  // 记录已读文件
  state.readFiles.add(filePath);
  updateProgress();
}

// 激活标签页
function activateTab(filePath) {
  state.activeTab = filePath;

  const content = state.fileContents[filePath];
  if (content) {
    codeContentEl.textContent = content.content;
    codePathEl.textContent = filePath;
  }

  renderTabs();
  highlightActiveFile();
}

// 渲染标签页
function renderTabs() {
  codeTabsEl.innerHTML = '';

  for (const tab of state.openTabs) {
    const tabEl = document.createElement('div');
    tabEl.className = 'code-tab';
    if (tab.path === state.activeTab) tabEl.classList.add('active');

    const nameEl = document.createElement('span');
    nameEl.className = 'code-tab-name';
    nameEl.textContent = tab.name;
    nameEl.title = tab.path;
    nameEl.addEventListener('click', () => activateTab(tab.path));

    const closeEl = document.createElement('span');
    closeEl.className = 'code-tab-close';
    closeEl.textContent = '×';
    closeEl.addEventListener('click', (e) => {
      e.stopPropagation();
      closeTab(tab.path);
    });

    tabEl.appendChild(nameEl);
    tabEl.appendChild(closeEl);
    codeTabsEl.appendChild(tabEl);
  }
}

// 关闭标签页
function closeTab(filePath) {
  const idx = state.openTabs.findIndex(t => t.path === filePath);
  if (idx === -1) return;

  state.openTabs.splice(idx, 1);
  delete state.fileContents[filePath];

  if (state.activeTab === filePath) {
    if (state.openTabs.length > 0) {
      const newIdx = Math.min(idx, state.openTabs.length - 1);
      activateTab(state.openTabs[newIdx].path);
    } else {
      state.activeTab = null;
      codeContentEl.textContent = '选择左侧文件开始学习';
      codePathEl.textContent = '--';
    }
  }

  renderTabs();
}

// 高亮文件树中的活动文件
function highlightActiveFile() {
  document.querySelectorAll('.file-tree-item.active').forEach(el => {
    el.classList.remove('active');
  });

  if (!state.activeTab) return;

  const items = document.querySelectorAll('.file-tree-item');
  items.forEach(item => {
    const path = item.querySelector('.file-name')?.textContent;
  });

  // 递归查找
  const treeItems = document.querySelectorAll('.file-tree-item');
  for (const item of treeItems) {
    const nameEl = item.querySelector('.file-name');
    if (nameEl && nameEl.textContent) {
      // 简化匹配
      if (state.activeTab.endsWith('/' + nameEl.textContent) || state.activeTab === nameEl.textContent) {
        item.classList.add('active');
        item.scrollIntoView({ block: 'nearest' });
      }
    }
  }
}

// AI 讲解
async function explainCurrentCode() {
  if (!state.activeTab) {
    alert('请先打开一个文件');
    return;
  }

  const content = state.fileContents[state.activeTab];
  if (!content) return;

  explainBtn.disabled = true;
  explainPanelEl.innerHTML = '<div class="loading-inline">AI 正在讲解，请稍候...</div>';

  try {
    const resp = await fetch('/api/explain', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        code: content.content,
        language: content.language,
        context: `文件路径: ${state.activeTab}，项目: ${state.projectId}`,
      })
    });

    if (!resp.ok) throw new Error('讲解失败');

    const data = await resp.json();
    explainPanelEl.innerHTML = `<div class="explain-content">${markdownToHtml(data.explanation)}</div>`;
  } catch (e) {
    explainPanelEl.innerHTML = `<div class="loading-inline" style="color: var(--error)">讲解失败: ${e.message}</div>`;
  } finally {
    explainBtn.disabled = false;
  }
}

// 简易 Markdown 转 HTML
function markdownToHtml(md) {
  let html = md
    .replace(/^### (.*$)/gm, '<h3>$1</h3>')
    .replace(/^## (.*$)/gm, '<h2>$1</h2>')
    .replace(/^# (.*$)/gm, '<h1>$1</h1>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/```(\w+)?\n([\s\S]*?)```/g, (m, lang, code) => {
      return `<pre><code>${escapeHtml(code)}</code></pre>`;
    })
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/^\s*-\s+(.*$)/gm, '<li>$1</li>')
    .replace(/^\s*\d+\.\s+(.*$)/gm, '<li>$1</li>')
    .replace(/\n\n/g, '</p><p>')
    .replace(/^<\/?p>/g, '');

  // 处理列表
  html = html.replace(/(<li>.*<\/li>\n?)+/g, (m) => {
    const items = m.match(/<li>.*?<\/li>/g)?.join('') || '';
    return `<ul>${items}</ul>`;
  });

  return `<p>${html}</p>`;
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// 进度
function updateProgress() {
  const totalFiles = state.fileTree.filter(f => f.type === 'file').length;
  const readCount = state.readFiles.size;
  const percent = totalFiles > 0 ? Math.round((readCount / totalFiles) * 100) : 0;

  progressTextEl.textContent = `${readCount} / ${totalFiles} 个文件`;
  progressFillEl.style.width = percent + '%';
}

// 下一个文件
function openNextFile() {
  const files = state.fileTree.filter(f => f.type === 'file');
  for (const file of files) {
    if (!state.readFiles.has(file.path)) {
      const name = file.path.split('/').pop();
      openFile(file.path, name);
      return;
    }
  }
  alert('🎉 所有文件都已浏览完毕！');
}

// 学习笔记
async function showNotes() {
  if (!state.projectId) return;

  notesModal.style.display = 'flex';
  notesBody.innerHTML = '<div class="loading-inline">正在生成学习笔记...</div>';

  try {
    const resp = await fetch(`/api/projects/${encodeURIComponent(state.projectId)}/notes`);
    if (!resp.ok) throw new Error('生成失败');
    const data = await resp.json();
    notesBody.innerHTML = markdownToHtml(data.notes);
  } catch (e) {
    notesBody.innerHTML = `<div class="loading-inline" style="color: var(--error)">生成失败: ${e.message}</div>`;
  }
}

function hideNotes() {
  notesModal.style.display = 'none';
}

// 显示/隐藏学习界面
function showLearningApp() {
  welcomePage.style.display = 'none';
  learningApp.style.display = 'flex';
}

function goBack() {
  learningApp.style.display = 'none';
  welcomePage.style.display = 'flex';
}

// Loading
function showLoading(text) {
  loadingText.textContent = text;
  loadingOverlay.style.display = 'flex';
}

function hideLoading() {
  loadingOverlay.style.display = 'none';
}
