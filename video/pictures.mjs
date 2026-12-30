// Makes the moving pictures of the README in docs/readme. Needs web/data and site/data.js. Run: node video/pictures.mjs
import { chromium } from "@playwright/test";
import { execFileSync, spawn } from "node:child_process";
import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
const root = new URL("..", import.meta.url).pathname, out = join(root, "video/out/readme");
const server = spawn("python3", ["-m", "http.server", "8799", "--bind", "127.0.0.1", "--directory", root], { stdio: "ignore" });
await new Promise((r) => setTimeout(r, 900));
const browser = await chromium.launch({ channel: "chrome" }), page = await browser.newPage();
const folder = (name) => { const f = join(out, name); rmSync(f, { recursive: true, force: true }); mkdirSync(f, { recursive: true }); return f; };
await page.goto("http://127.0.0.1:8799/video/pictures.html"); await page.waitForFunction(() => window.ready);
for (const [name, frames] of [["hero", 110], ["evening", 80], ["dots", 72]]) {
  const f = folder(name);
  for (let i = 0; i <= frames; i++) writeFileSync(join(f, `${String(i).padStart(4, "0")}.png`), Buffer.from(await page.evaluate(([a, b]) => window.scene(a, b), [name, i / frames]), "base64"));
}
const f = folder("app"), app = await browser.newPage({ viewport: { width: 1100, height: 700 }, colorScheme: "light" }); let k = 0;
const snap = async (times = 1) => { const b = await app.screenshot(); for (let i = 0; i < times; i++) writeFileSync(join(f, `${String(k++).padStart(4, "0")}.png`), b); };
await app.goto("http://127.0.0.1:8799/web/#/day/2025-10-30"); await app.waitForTimeout(1000); await app.getByLabel("Decision time").selectOption("5");
const top = await app.locator(".share").evaluate((e) => e.getBoundingClientRect().top + scrollY - 20); await app.evaluate((y) => scrollTo(0, y), top); await snap(5);
const share = (v) => app.locator("#share").evaluate((e, x) => { e.value = x; e.dispatchEvent(new Event("input")); }, v);
for (const v of [4, 3, 2, 3, 4, 5]) { await share(v); await snap(4); }
await snap(6); await app.getByRole("button", { name: "Show what happened" }).evaluate((e) => e.click()); await app.waitForTimeout(200); await snap(6);
for (let i = 1; i <= 14; i++) { await app.evaluate((y) => scrollTo({ top: y, behavior: "instant" }), top + 230 * (i / 14) ** 2 * (3 - 2 * i / 14)); await snap(); }
await snap(10); await browser.close(); server.kill();
execFileSync("python3", [join(root, "video/readme_pack.py")], { stdio: "inherit" });
