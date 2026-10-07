import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';

const outDir = path.dirname(fileURLToPath(import.meta.url));
const skillRoot = 'C:/Users/lenovo/.codex/plugins/cache/asu/asu-skills/0.4.0';
const existingResume = 'F:/obsidian_agent/agent/简历/胡俊的简历/胡俊简历8.16.pdf';
const python = 'C:/Users/lenovo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe';
const contact = JSON.parse(execFileSync(python, ['-X', 'utf8', '-c', `from pypdf import PdfReader
import json, re
text = '\\n'.join(page.extract_text() or '' for page in PdfReader(r'${existingResume}').pages)
header = text.split('教育背景')[0]
phone = re.search(r'(?<!\\d)1[3-9]\\d{9}(?!\\d)', header)
email = re.search(r'[\\w.+-]+@[\\w.-]+\\.[A-Za-z]+', header)
print(json.dumps({'phone': phone.group(0) if phone else '电话待补充', 'email': email.group(0) if email else '邮箱待补充'}, ensure_ascii=False))
`], { encoding: 'utf8' }));
const escapeHtml = value => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
const draft = '【待确认】';
const projects = {
  linux: {
    name: 'RK3506 智能设备 Linux 应用',
    tech: 'C++17 / Linux / BlueZ / OpenCV / HTTP / CMake',
    intro: '团队项目：基于状态机、事件队列与外设管理模块，组织设备工作、休眠和关机流程。',
    points: [
      ['状态与恢复', '参与设备状态编排及模块生命周期开发，将异步执行结果回流至应用层；普通模块采用降级、局部重启，关键 MCU 故障交由进程守护层恢复。', 'nuerobo/src/app/AppContext.cpp'],
      ['相机链路', '参与流式拍照与上传链路开发，处理 JPEG 帧边界、清晰度和曝光评估；分阶段报告采集与上传结果，支持上传重试及失败图片落盘。', 'nuerobo/src/managers/camera/CameraManagerWorkflow.cpp'],
      ['网络调度', '参与统一 HTTP 模块开发，采用双工作线程、三级优先级和最多 32 个等待请求的有界队列，处理队列满拒绝与异步结果回调。', 'nuerobo/src/managers/network/NetworkManager.cpp'],
      ['BLE 通信', '参与 BlueZ 广播、配对及 GATT 通信开发，将连接和绑定状态转换为设备事件，支持业务状态通知与 JPEG 图片分包传输。', 'nuerobo/src/managers/ble/BleManagerTransfer.cpp']
    ]
  },
  mcu: {
    name: 'PY32 外置 MCU 固件与主控协作',
    tech: 'C / PY32F002B / HAL / I²C / GPIO / Keil MDK-ARM',
    intro: '团队项目：裸机主循环配合定时中断，承担按键、电源时序、电量计及灯效控制，通过 I²C 与 Linux 主控协作。',
    points: [
      ['按键处理', '参与按键模块开发，采用定时中断置位和主循环扫描，实现 20ms 消抖、单击、双击、长按及组合键识别。', 'PV32/prj/Bsp/Keyscan.c'],
      ['主控通信', '参与 I²C 寄存器协议适配，以 GPIO 通知按键和充电事件；先读系统状态、再读事件快照，处理事件读后清除及通知释放。', 'nuerobo/src/managers/mcu/McuProtocol.cpp'],
      ['电源管理', '参与开关机时序、电量计校准及显示控制，在不同电源状态切换 I²C 主从角色，并在关机请求后按固定延时控制主控断电。', 'PV32/prj/Src/app.c']
    ]
  },
  ai: {
    name: 'IMU 动作分类与 ncnn 端侧推理',
    tech: 'Python / PyTorch / SciPy / ONNX / ncnn / C++11',
    intro: '团队项目：六通道 IMU 数据输入，固定窗口五类动作分类；包含模型训练、格式导出与独立 C++ 推理程序。',
    points: [
      ['输入处理', '参与 IMU 数据处理，完成低通滤波、200Hz 至 50Hz 重采样和标准化，将 1.5 秒窗口转换为 75×6 模型输入，并导出标准化参数。', 'IMU_Neurobo_NN/ToDevice/main_device.cpp'],
      ['模型推理', '参与 PyTorch MLP → ONNX → ncnn 转换与 C++ 推理链路开发，通过 Unix socket 接收样本，处理滑动窗口与多次推理结果的一致性判断。', 'IMU_Neurobo_NN/export_ncnn.py'],
      ['训练评估', '参与分层五折交叉验证、权重保存与评估结果整理；团队历史各折最佳验证准确率均值为 89.73%，个人训练与评估贡献待确认。', 'IMU_Neurobo_NN/output/results_20260307_201255.json']
    ]
  }
};

const versions = [
  { key: 'Linux-Cpp', title: '嵌入式 Linux / C++ 开发', order: ['linux', 'mcu', 'ai'], skills: [
    ['语言与工程', 'C / C++、Linux、CMake、Git、交叉编译'],
    ['应用技术', '状态机、异步线程、HTTP 调度、BlueZ GATT、JPEG 处理'],
    ['软硬件协作', 'I²C / GPIO、MCU 电源协作、IMU 输入及端侧推理']
  ] },
  { key: 'MCU', title: 'MCU / 单片机固件开发', order: ['mcu', 'linux', 'ai'], skills: [
    ['固件基础', 'C、PY32F002B、HAL、Keil、定时中断与裸机主循环'],
    ['外设与协议', 'I²C 主从角色切换、GPIO 事件通知、按键消抖、电量计'],
    ['系统协作', 'Linux 主控通信、电源时序、寄存器协议、固件调试']
  ] },
  { key: 'Edge-AI', title: '端侧 AI / 智能硬件开发', order: ['ai', 'linux', 'mcu'], skills: [
    ['模型与数据', 'Python、PyTorch、SciPy、MLP、分层交叉验证'],
    ['部署链路', 'ONNX、ncnn、C++、交叉编译、标准化参数导出'],
    ['设备工程', 'IMU 滤波与重采样、Unix socket、Linux / MCU 协作']
  ] }
];

const style = `
  body { font-family: "Microsoft YaHei", "SimSun", sans-serif; font-size: 10.5pt; line-height: 1.34; }
  .header-grid { grid-template-columns: minmax(0, 1fr); gap: 0; }
  .meta-row { white-space: normal; flex-wrap: wrap; font-size: 10.5pt; overflow-wrap: anywhere; }
  .section-title { font-size: 15pt; line-height: 1.18; }
  .section { margin-top: 8px; }
  .company { border-radius: 0; min-height: 27px; padding: 4px 7px; }
  .company-name { font-size: 10.8pt; }
  .company-meta { font-size: 9.3pt; }
  .intro { margin: 3px 0; }
  .tech { font-size: 9.3pt; margin: 3px 0; color: #596273; }
  .draft-note { margin: 6px 0 0; color: #2458b8; font-size: 9.2pt; }
  .pending { color: #596273; font-size: 9.2pt; }
  .project { margin: 0; }
  .project li { margin: 2px 0; }
  .footer-note { font-size: 9pt; color: #596273; margin-top: 9px; border-top: 1px solid #d7dce5; padding-top: 5px; }
  @media print { .resume-toolbar { display: none !important; } [contenteditable]:focus { outline: none; } }
`;

function projectHtml(key) {
  const p = projects[key];
  return `<section class="section" data-project="${key}">
    <div class="company"><div class="company-name">${escapeHtml(p.name)}</div><div class="company-meta">时间待补充</div></div>
    <article class="project">
      <p class="tech">${escapeHtml(p.tech)}</p>
      <p class="intro">${escapeHtml(p.intro)}</p>
      <ul>${p.points.map(([label, wording], i) => `<li data-claim="claim-${key}-${i + 1}"><strong>${escapeHtml(label)}：</strong><span class="pending">${draft}</span>${escapeHtml(wording)}</li>`).join('\n')}</ul>
    </article>
  </section>`;
}

for (const version of versions) {
  const filename = `简历-${version.key}-内部草稿`;
  const shell = `<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <base href="../">
  <title>${escapeHtml(version.title)} - 简历内部草稿</title>
  <link rel="stylesheet" href="frame/asu/base.css">
  <style>${style}</style>
</head>
<body data-page-mode="paged">
  <!-- @ASU_TOOLBAR -->
  <main class="sheet" contenteditable="true">
    <header class="header-grid"><div>
      <h1>胡俊</h1>
      <div class="meta-row"><strong>求职意向：${escapeHtml(version.title)}</strong></div>
      <div class="meta-row">${escapeHtml(contact.phone)}<span class="separator">|</span>${escapeHtml(contact.email)}<span class="separator">|</span>城市 / 到岗时间待补充</div>
      <p class="draft-note">内部草稿 · 项目时间及个人贡献待补充 · 以下候选个人要点需核实</p>
    </div></header>
    <section class="section">
      <h2 class="section-title">教育经历</h2>
      <div class="company"><div class="company-name education-name">上海大学<span class="education-major">· 电子信息 · 硕士在读</span></div><div class="company-meta">2026.09 - 2028.06（预计）</div></div>
      <div class="company"><div class="company-name education-name">上海电机学院<span class="education-major">· 智能制造工程 · 本科</span></div><div class="company-meta">2021.09 - 2025.06</div></div>
    </section>
    <section class="section">
      <h2 class="section-title">项目实践</h2>
      <p class="intro"><strong>已确认实践：</strong>团队工程的部分模块编译、调试或修改（具体范围与验证待补）。</p>
    </section>
    ${version.order.map(projectHtml).join('\n')}
    <section class="section">
      <h2 class="section-title">相关技术 <span class="pending">（掌握程度待确认）</span></h2>
      ${version.skills.map(([label, value]) => `<div><strong>${escapeHtml(label)}：</strong>${escapeHtml(value)}</div>`).join('\n')}
    </section>
    <p class="footer-note">项目边界：团队代码；独立 IMU 分类器接入新应用、整机验收及板端性能尚未确认。89.73% 为历史离线验证指标。</p>
  </main>
  <!-- @ASU_EDITOR -->
</body>
</html>
`;
  const shellPath = path.join(outDir, `${filename}.source.html`);
  const htmlPath = path.join(outDir, `${filename}.html`);
  fs.writeFileSync(shellPath, shell, 'utf8');
  execFileSync(process.execPath, [path.join(skillRoot, 'scripts/build-asu-resume.mjs'), shellPath, htmlPath], { cwd: skillRoot, stdio: 'inherit' });
}

const claims = [{
  id: 'claim-personal-practice',
  source_fact: '用户确认已编译、调试或修改部分模块，但未指明模块和动作。',
  candidate_wording: '在团队工程中进行过部分模块的编译、调试或修改；具体模块、操作和验证记录待补充。',
  sources: [{ type: 'user_message', location: '本聊天用户答复：已编译、调试或修改部分模块（请注明）', public: false }],
  responsibility_level: '参与', verification_status: '已确认',
  allowed_uses: ['内部简历草稿'],
  interview_details: { decisions: [], difficulties: [], verification: [], result: '用户确认有部分模块实践，尚无模块级证据。' },
  boundary: '只能确认部分模块实践，不能推导为全部模块开发、独立完成或项目负责人。',
  risk_notes: ['编译、调试、修改是用户选择的合并选项，不能分别断言三项均完成。'],
  last_verified: '2026-10-07'
}];
for (const [key, p] of Object.entries(projects)) {
  for (const [index, [label, wording, location]] of p.points.entries()) {
    claims.push({
      id: `claim-${key}-${index + 1}`,
      source_fact: `团队工程具备${label}相关实现；源码只能支撑机制，尚不能证明该项为用户个人贡献。`,
      candidate_wording: `【待补：确认本人在${label}中的具体动作和验证】${wording}`,
      sources: [
        { type: 'local_source', location: `../../项目/${location}`, public: false, note: '记录源码定位，不复制内部实现。' },
        { type: 'user_message', location: '本聊天用户说明：团队代码；已有部分模块编译、调试或修改。', public: false }
      ],
      responsibility_level: '参与', verification_status: '待确认', allowed_uses: ['内部简历草稿'],
      interview_details: { decisions: [], difficulties: [], verification: [`待补：${label}实际调试或修改记录`], result: null },
      boundary: '团队已有能力与本人贡献分开；正式简历只保留本人能举证的动作。',
      risk_notes: key === 'ai' ? ['89.73% 为 2026-03-07 历史各折最佳验证准确率均值，不是板端准确率。', '独立分类器接入新应用及实机耗时尚未确认。'] : ['个人改动、项目时间和上板验收尚未确认。'],
      last_verified: null
    });
  }
}
claims.unshift({
  id: 'claim-education', source_fact: '用户确认姓名胡俊，上海大学电子信息研究生，上海电机学院智能制造工程本科；现有简历载明教育时间。',
  candidate_wording: '胡俊；上海大学电子信息硕士在读，2026.09 - 2028.06（预计）；上海电机学院智能制造工程本科，2021.09 - 2025.06。',
  sources: [{ type: 'user_message', location: '本聊天用户提供姓名和教育背景', public: false }, { type: 'document', location: '../../../简历/胡俊的简历/胡俊简历8.16.pdf', public: false }],
  responsibility_level: '参与', verification_status: '已确认', allowed_uses: versions.map(v => v.title + '简历'),
  interview_details: { decisions: [], difficulties: [], verification: ['用户最新答复与已有简历教育经历一致。'], result: '姓名、学校、专业、学历已确认，毕业时间按预计标注。' },
  boundary: '只沿用姓名、教育背景及联系方式；不引入既有简历中的其他项目、任职和指标。', risk_notes: ['联系方式与教育时间沿用既有简历，投递前应核对。'], last_verified: '2026-10-07'
});
const ledger = { schema_version: 1, profile: { candidate_id: 'hu-jun-embedded', target_roles: versions.map(v => v.title), updated_at: '2026-10-07' }, claims };
fs.writeFileSync(path.join(outDir, 'career-claim-ledger.json'), JSON.stringify(ledger, null, 2), 'utf8');
fs.writeFileSync(path.join(outDir, 'resume-variants.json'), JSON.stringify({ status: '内部草稿', template: 'ASu 单栏', date: '2026-10-07', versions, missing_fields: ['城市与到岗时间', '项目时间', '个人模块与改动', '验证结果'], source_profile: '已有胡俊简历及用户最新答复' }, null, 2), 'utf8');
console.log(`Created ${versions.length} editable drafts and ${claims.length} claim records.`);
