import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { spawn } from 'node:child_process';
import { createServer } from 'node:net';
import { pathToFileURL, fileURLToPath } from 'node:url';

const outDir = path.dirname(fileURLToPath(import.meta.url));
const browserPath = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
const port = await new Promise(resolve => {
  const server = createServer();
  server.listen(0, '127.0.0.1', () => { const p = server.address().port; server.close(() => resolve(p)); });
});
const tempRoot = path.resolve(os.tmpdir());
const profileDir = fs.mkdtempSync(path.join(tempRoot, 'embedded-resume-qa-'));
const browser = spawn(browserPath, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', `--remote-debugging-port=${port}`, `--user-data-dir=${profileDir}`, 'about:blank'], { stdio: 'ignore', windowsHide: true });
let socket;
try {
  let tab;
  for (let i = 0; i < 80; i++) {
    try { tab = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'); if (tab) break; } catch {}
    await delay(150);
  }
  if (!tab) throw new Error('Headless browser did not become ready.');
  socket = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { socket.addEventListener('open', resolve, { once: true }); socket.addEventListener('error', reject, { once: true }); });
  const pending = new Map(); let serial = 0;
  socket.addEventListener('message', event => {
    const result = JSON.parse(event.data);
    if (pending.has(result.id)) { const p = pending.get(result.id); pending.delete(result.id); clearTimeout(p.timeout); result.error ? p.reject(new Error(JSON.stringify(result.error))) : p.resolve(result.result); }
  });
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++serial;
    const timeout = setTimeout(() => { pending.delete(id); reject(new Error(`Timed out: ${method}`)); }, 25000);
    pending.set(id, { resolve, reject, timeout }); socket.send(JSON.stringify({ id, method, params }));
  });
  const evaluate = async expression => {
    const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
    return r.result.value;
  };
  await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1100, height: 1400, deviceScaleFactor: 1, mobile: false });
  const reports = [];
  for (const key of ['Linux-Cpp', 'MCU', 'Edge-AI']) {
    const stem = `简历-${key}-内部草稿`;
    await send('Emulation.setEmulatedMedia', { media: 'screen' });
    await send('Page.navigate', { url: pathToFileURL(path.join(outDir, stem + '.html')).href });
    for (let i = 0; i < 60; i++) { if (await evaluate(`document.readyState === 'complete' && Boolean(document.querySelector('main.sheet'))`)) break; await delay(100); }
    await evaluate('document.fonts.ready.then(() => true)');
    const screen = await evaluate(`(() => {
      const s = document.querySelector('main.sheet'); const r = s.getBoundingClientRect(); const st = getComputedStyle(s);
      const top = r.top + parseFloat(st.paddingTop); const bottom = r.bottom - parseFloat(st.paddingBottom);
      const last = s.lastElementChild.getBoundingClientRect().bottom;
      return { fill: +(100 * (last - top) / (bottom - top)).toFixed(1), overflowPx: Math.max(0, s.scrollHeight - s.clientHeight), width: r.width, height: r.height, fontPt: +(parseFloat(getComputedStyle(s).fontSize) * .75).toFixed(2), brokenImages: [...document.images].filter(i => !i.complete || !i.naturalWidth).length, editable: s.isContentEditable, buttons: [...document.querySelectorAll('.resume-toolbar [data-action]')].map(e => e.dataset.action) };
    })()`);
    const editor = await evaluate(`(() => {
      const btn = document.querySelector('[data-action="edit"]'); const s = document.querySelector('main.sheet');
      btn.click(); const disabled = !s.isContentEditable; btn.click(); const enabled = s.isContentEditable;
      const h = s.querySelector('h1'); const original = h.textContent; h.textContent = 'QA_TEMP'; h.dispatchEvent(new Event('input', {bubbles: true}));
      return new Promise(resolve => setTimeout(() => {
        const keys = Object.keys(localStorage).filter(k => k.startsWith('asu-resume-content-v3'));
        const persisted = keys.some(k => localStorage.getItem(k).includes('QA_TEMP'));
        h.textContent = original; h.dispatchEvent(new Event('input', {bubbles: true}));
        resolve({editToggle: disabled && enabled, localSave: persisted});
      }, 500));
    })()`);
    await delay(500);
    await send('Emulation.setEmulatedMedia', { media: 'print' });
    await send('Emulation.setDeviceMetricsOverride', { width: 718, height: 1066, deviceScaleFactor: 1, mobile: false });
    const print = await evaluate(`(() => {
      const s = document.querySelector('main.sheet'); const r = s.getBoundingClientRect();
      const last = s.lastElementChild.getBoundingClientRect().bottom;
      return { usedHeight: +(last - r.top).toFixed(2), fill: +(100 * (last - r.top) / ((297 - 7 - 8) * 96 / 25.4)).toFixed(1), toolbarHidden: getComputedStyle(document.querySelector('.resume-toolbar')).display === 'none', horizontalOverflow: [...s.querySelectorAll('*')].filter(e => { const a = e.getBoundingClientRect(); return a.width > 0 && (a.right > r.right + 1 || a.left < r.left - 1); }).map(e => e.tagName), fontPt: +(parseFloat(getComputedStyle(s).fontSize) * .75).toFixed(2) };
    })()`);
    const pdf = await send('Page.printToPDF', { preferCSSPageSize: true, printBackground: true, displayHeaderFooter: false, marginTop: 0, marginBottom: 0, marginLeft: 0, marginRight: 0, paperWidth: 8.2677165, paperHeight: 11.6929134 });
    fs.writeFileSync(path.join(outDir, stem + '.pdf'), Buffer.from(pdf.data, 'base64'));
    reports.push({ key, screen, editor, print });
    console.log(JSON.stringify(reports.at(-1)));
    await send('Emulation.setDeviceMetricsOverride', { width: 1100, height: 1400, deviceScaleFactor: 1, mobile: false });
  }
  fs.writeFileSync(path.join(outDir, 'print-qa.json'), JSON.stringify(reports, null, 2));
} finally {
  socket?.close(); browser.kill(); await delay(600);
  const resolved = path.resolve(profileDir);
  if (resolved.startsWith(tempRoot + path.sep) && path.basename(resolved).startsWith('embedded-resume-qa-')) {
    try { fs.rmSync(resolved, {recursive: true, force: true, maxRetries: 3, retryDelay: 200}); } catch {}
  }
}
