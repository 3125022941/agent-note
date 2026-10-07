from pathlib import Path
import json
import subprocess
from pypdf import PdfReader

root = Path(__file__).resolve().parent
qa_dir = root / 'qa'
qa_dir.mkdir(exist_ok=True)
poppler = Path('C:/Users/lenovo/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe')
report = []
for key in ['Linux-Cpp', 'MCU', 'Edge-AI']:
    stem = f'简历-{key}-内部草稿'
    pdf = root / f'{stem}.pdf'
    reader = PdfReader(pdf)
    assert len(reader.pages) == 1, (key, len(reader.pages))
    page = reader.pages[0]
    width, height = float(page.mediabox.width), float(page.mediabox.height)
    assert abs(width - 595.28) < 1 and abs(height - 841.89) < 1, (width, height)
    text = page.extract_text() or ''
    for required in ['胡俊', '上海大学', '上海电机学院', '电子信息', '智能制造工程', '内部草稿', '待确认', '89.73%']:
        assert required in text, (key, required)
    for excluded in ['QA_TEMP', '保存 HTML', '导出 PDF', '清华大学（虚构示例）', 'OpenAI（虚构示例）', '自动保存已开启']:
        assert excluded not in text, (key, excluded)
    subprocess.run([str(poppler), '-png', '-r', '140', '-singlefile', str(pdf), str(qa_dir / stem)], check=True, capture_output=True)
    report.append({'version': key, 'pages': len(reader.pages), 'page_pt': [round(width, 2), round(height, 2)], 'text_selectable': True, 'draft_labels_preserved': True, 'toolbar_absent': True, 'rendered': str(qa_dir / f'{stem}.png')})
(root / 'pdf-qa.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=2))
