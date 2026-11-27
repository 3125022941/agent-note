"""把 slides/ 下的多页 HTML 合成一个单文件，供 pptx_from_rendered.py 读取。
每页样式用 @scope (#pN) 限定，互不污染。
"""
import re, pathlib

SLIDES = sorted(pathlib.Path('slides').glob('[01]*.html'))
OUT = pathlib.Path('build/deck-all.html')

common = pathlib.Path('slides/common.css').read_text(encoding='utf-8')
# 全局部分：去掉页面尺寸锁定，把页面级观感搬到 .slide
common = common.replace("html,body{width:1920px;height:1080px;overflow:hidden}", "html,body{margin:0;padding:0}")
common = common.replace(
    "body{\n  background:var(--panel);color:var(--ink);font-family:var(--sans);\n  position:relative;\n}",
    ".slide{background:var(--panel);color:var(--ink);font-family:var(--sans)}"
)

parts, styles = [], []
for i, f in enumerate(SLIDES, start=1):
    s = f.read_text(encoding='utf-8')
    style = re.search(r'<style>(.*?)</style>', s, re.S)
    body = re.search(r'<body>(.*?)</body>', s, re.S)
    if not style or not body:
        raise SystemExit(f'解析失败: {f}')
    styles.append(f'<style>\n@scope (#p{i}) {{\n{style.group(1)}\n}}\n</style>')
    parts.append(body.group(1).strip())

RUNTIME_FIX = r"""
<script>
/* pptx_from_rendered 只读 borderTop*，会把单边线画成四边框。
   这里把每条可见边框拆成独立的纯色矩形，再把原元素边框清零。 */
(function(){
  var slides = Array.prototype.slice.call(document.querySelectorAll('.slide'));
  slides.forEach(function(slide){
    var sr = slide.getBoundingClientRect();
    var els = Array.prototype.slice.call(slide.querySelectorAll('*'));
    els.forEach(function(el){
      var cs = getComputedStyle(el);
      var r  = el.getBoundingClientRect();
      if (r.width < 0.5 || r.height < 0.5) return;
      var sides = [
        ['Top',    cs.borderTopWidth,    cs.borderTopColor,    cs.borderTopStyle],
        ['Right',  cs.borderRightWidth,  cs.borderRightColor,  cs.borderRightStyle],
        ['Bottom', cs.borderBottomWidth, cs.borderBottomColor, cs.borderBottomStyle],
        ['Left',   cs.borderLeftWidth,   cs.borderLeftColor,   cs.borderLeftStyle]
      ];
      var any = false;
      sides.forEach(function(s){
        var w = parseFloat(s[1]) || 0;
        if (w <= 0 || s[3] === 'none' || s[3] === 'hidden') return;
        any = true;
        var d = document.createElement('div');
        d.style.position = 'absolute';
        d.style.background = s[2];
        d.style.pointerEvents = 'none';
        var left = r.left - sr.left, top = r.top - sr.top;
        if (s[0] === 'Top' || s[0] === 'Bottom') {
          d.style.left = left + 'px';
          d.style.top  = (s[0] === 'Top' ? top : top + r.height - w) + 'px';
          d.style.width = r.width + 'px';
          d.style.height = w + 'px';
        } else {
          d.style.left = (s[0] === 'Left' ? left : left + r.width - w) + 'px';
          d.style.top  = top + 'px';
          d.style.width = w + 'px';
          d.style.height = r.height + 'px';
        }
        slide.appendChild(d);
      });
      if (any) el.style.border = 'none';
    });
  });

  /* inline 元素被合并成一段文字时会粘连：强制成独立盒子，各自成为形状 */
  document.querySelectorAll('.bx i, .tag, .badge, .shot .cap, .lv .en, .cell .k').forEach(function(el){
    var cs = getComputedStyle(el);
    el.style.display = 'inline-block';
    if (cs.borderTopWidth === '0px') { el.style.border = '1px solid #C6C3B8'; }
    if (cs.backgroundColor === 'rgba(0, 0, 0, 0)') { el.style.backgroundColor = '#E5E3DC'; }
    el.style.padding = '3px 8px';
    el.style.marginRight = '7px';
  });
})();
</script>
"""

html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>胡俊 · 面试展示（合并稿）</title>
<style>
{common}
</style>
{chr(10).join(styles)}
</head>
<body>
{chr(10).join(parts)}
{RUNTIME_FIX}
</body>
</html>
"""
OUT.parent.mkdir(exist_ok=True)
OUT.write_text(html.replace('src="img/','src="../slides/img/'), encoding='utf-8')
print(f'{OUT}  {len(parts)} 页  {len(html)//1024} KB')
