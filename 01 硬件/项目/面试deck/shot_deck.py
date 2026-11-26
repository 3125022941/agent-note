import sys, os, pathlib
from playwright.sync_api import sync_playwright

def shot_deck(html_path, outdir, width=1920, height=1080):
    outdir = pathlib.Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    url = pathlib.Path(html_path).resolve().as_uri()
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        pg.goto(url)
        pg.wait_for_timeout(1200)
        total = pg.evaluate("() => document.querySelectorAll('deck-stage section').length")
        print(f"pages={total}")
        for i in range(total):
            pg.evaluate(f"() => {{ location.hash = '#slide-{i+1}'; }}")
            pg.wait_for_timeout(700)
            out = outdir / f"p{i+1}.png"
            pg.screenshot(path=str(out))
            print(out)
        b.close()

if __name__ == "__main__":
    shot_deck(sys.argv[1], sys.argv[2])
