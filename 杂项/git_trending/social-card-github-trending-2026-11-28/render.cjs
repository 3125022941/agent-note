const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright");

const root = __dirname;
const htmlPath = path.join(root, "index.html");
const outputDir = path.join(root, "output");

const targets = [
  ["#xhs-01", "xhs-01-cover.png"],
  ["#xhs-02", "xhs-02-trend-map.png"],
  ["#xhs-03", "xhs-03-ranking.png"],
  ["#xhs-04", "xhs-04-project-01.png"],
  ["#xhs-05", "xhs-05-project-02.png"],
  ["#xhs-06", "xhs-06-project-03.png"],
  ["#xhs-07", "xhs-07-project-04-05.png"],
  ["#xhs-08", "xhs-08-summary.png"]
];

async function main() {
  const browser = await chromium.launch({
    args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
  });
  const page = await browser.newPage({
    viewport: { width: 1600, height: 1800 },
    deviceScaleFactor: 1
  });

  await page.goto(pathToFileURL(htmlPath).href, { waitUntil: "networkidle" });
  await page.evaluate(async () => {
    if (document.fonts?.ready) {
      await document.fonts.ready;
    }
  });
  await page.waitForTimeout(1200);

  for (const [selector, fileName] of targets) {
    await page.locator(selector).screenshot({
      path: path.join(outputDir, fileName),
      type: "png"
    });
  }

  await browser.close();
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
