// Takes the pictures of the app for the story page and the README. Needs web/data. Run: node video/shots.mjs
import { chromium } from "@playwright/test";
import { execFileSync, spawn } from "node:child_process";
import { mkdirSync } from "node:fs";
const root = new URL("..", import.meta.url).pathname, out = `${root}video/out/shots`;
mkdirSync(out, { recursive: true });
const server = spawn("python3", ["-m", "http.server", "8796", "--bind", "127.0.0.1", "--directory", `${root}web`], { stdio: "ignore" });
await new Promise((r) => setTimeout(r, 900));
const browser = await chromium.launch({ channel: "chrome" });
const shot = async (name, hash, width, height, { slot, to, truth = false } = {}) => {
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 2, colorScheme: "light" });
  await page.goto(`http://127.0.0.1:8796/#${hash}`); await page.waitForTimeout(1000);
  if (slot) await page.getByLabel("Decision time").selectOption(slot);
  if (truth) await page.getByRole("button", { name: "Show what happened" }).click();
  await page.evaluate((text) => { document.activeElement.blur(); const e = text && [...document.querySelectorAll("li, .share")].find((x) => x.textContent.includes(text)); scrollTo(0, e ? e.getBoundingClientRect().top + scrollY - 14 : 0); }, to); await page.waitForTimeout(300);
  await page.screenshot({ path: `${out}/${name}.png` }); await page.close();
};
await shot("app", "/day/2025-10-30", 1200, 800, { slot: "5", to: "Flights that may carry backup fuel" });
await shot("phone", "/day/2025-10-30", 390, 800, { slot: "5", to: "San Diego (SAN)", truth: true });
await shot("record", "/record", 1200, 800);
await browser.close(); server.kill();
execFileSync("python3", ["-c", `
from PIL import Image
for n, w in (("app", 1200), ("phone", 390), ("record", 1200)):
    i = Image.open("${out}/" + n + ".png").convert("RGB"); i.resize((w, i.height * w // i.width)).save("${root}site/media/" + n + ".webp", quality=88, method=6)`]);
