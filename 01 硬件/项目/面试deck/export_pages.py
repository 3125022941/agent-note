"""把每页单独转成一个 .pptx，方便逐页处理。"""
import re, pathlib, subprocess, sys

HD = pathlib.Path(r"C:\Users\lenovo\.workbuddy\skills\huashu-design")
BASE = pathlib.Path(r"F:\obsidian_agent\agent\01 硬件\项目\面试deck")
SLIDES = BASE / "slides"
OUT = BASE / "pages"
OUT.mkdir(exist_ok=True)

common = (SLIDES / "common.css").read_text(encoding="utf-8")
common = common.replace("html,body{width:1920px;height:1080px;overflow:hidden}", "html,body{margin:0;padding:0}")
common = common.replace(
    "body{\n  background:var(--panel);color:var(--ink);font-family:var(--sans);\n  position:relative;\n}",
    ".slide{background:var(--panel);color:var(--ink);font-family:var(--sans)}"
)

FIX = """<script>
(function(){
  var slides = Array.prototype.slice.call(document.querySelectorAll('.slide'));
  slides.forEach(function(slide){
    var sr = slide.getBoundingClientRect();
    Array.prototype.slice.call(slide.querySelectorAll('*')).forEach(function(el){
      var cs = getComputedStyle(el), r = el.getBoundingClientRect();
      if (r.width < 0.5 || r.height < 0.5) return;
      var any = false;
      [['Top',cs.borderTopWidth,cs.borderTopColor,cs.borderTopStyle],
       ['Right',cs.borderRightWidth,cs.borderRightColor,cs.borderRightStyle],
       ['Bottom',cs.borderBottomWidth,cs.borderBottomColor,cs.borderBottomStyle],
       ['Left',cs.borderLeftWidth,cs.borderLeftColor,cs.borderLeftStyle]].forEach(function(s){
        var w = parseFloat(s[1]) || 0;
        if (w <= 0 || s[3] === 'none' || s[3] === 'hidden') return;
        any = true;
        var d = document.createElement('div');
        d.style.position='absolute'; d.style.background=s[2]; d.style.pointerEvents='none';
        var left = r.left - sr.left, top = r.top - sr.top;
        if (s[0]==='Top'||s[0]==='Bottom'){
          d.style.left=left+'px'; d.style.top=(s[0]==='Top'?top:top+r.height-w)+'px';
          d.style.width=r.width+'px'; d.style.height=w+'px';
        } else {
          d.style.left=(s[0]==='Left'?left:left+r.width-w)+'px'; d.style.top=top+'px';
          d.style.width=w+'px'; d.style.height=r.height+'px';
        }
        slide.appendChild(d);
      });
      if (any) el.style.border='none';
    });
  });
})();
</script>"""

files = sorted(SLIDES.glob("[01]*.html"))
for n, f in enumerate(files, start=1):
    s = f.read_text(encoding="utf-8")
    style = re.search(r"<style>(.*?)</style>", s, re.S).group(1)
    body = re.search(r"<body>(.*?)</body>", s, re.S).group(1).strip()
    tmp = BASE / "build" / f"_one-{n:02d}.html"
    tmp.write_text(
        f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<style>
{common}
</style>
<style>
@scope (#p{n}) {{
{style}
}}
</style>
</head><body>
{body.replace(chr(34)+'img/', chr(34)+'../slides/img/')}
{FIX}
</body></html>""",
        encoding="utf-8",
    )
    out = OUT / f"{f.stem}.pptx"
    r = subprocess.run(
        [sys.executable, str(HD / "scripts" / "pptx_from_rendered.py"), str(tmp),
         "-o", str(out), "--selector", ".slide", "--font-ea", "微软雅黑", "--bg", "E5E3DC"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    tail = [l for l in r.stdout.strip().splitlines() if "✅" in l or "⚠️" in l or "丢字" in l]
    print(f"[{n:02d}] {f.stem}  -> {out.name}  {' | '.join(tail[-2:]) if tail else r.stdout.strip()[-120:]}")
    tmp.unlink(missing_ok=True)

print("done")
