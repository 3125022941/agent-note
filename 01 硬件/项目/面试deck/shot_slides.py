import sys, pathlib, glob
from playwright.sync_api import sync_playwright

def main(pattern, outdir):
    outdir = pathlib.Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    files = sorted(glob.glob(pattern))
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        for f in files:
            url = pathlib.Path(f).resolve().as_uri()
            pg.goto(url)
            pg.wait_for_timeout(500)
            out = outdir / (pathlib.Path(f).stem + ".png")
            pg.screenshot(path=str(out))
            print(out)
        b.close()

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
