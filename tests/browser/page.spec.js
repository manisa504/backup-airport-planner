import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
const APP = process.env.DEMO_URL ?? "http://127.0.0.1:8795/";
for (const [name, width, height] of [["computer", 1280, 850], ["phone", 390, 844]]) {
  test(`replay works on a ${name}`, async ({ page }) => {
    const errors = []; page.on("console", (m) => m.type() === "error" && errors.push(m.text())); page.on("pageerror", (e) => errors.push(String(e)));
    await page.setViewportSize({ width, height }); await page.goto(APP);
    const flagged = page.locator(".carry"); await expect(flagged.first()).toContainText("chance of weather below the limit");
    await page.getByLabel("Flights that may carry backup fuel").fill("1"); const few = await flagged.count();
    await page.getByLabel("Flights that may carry backup fuel").fill("10"); expect(await flagged.count()).toBeGreaterThan(few);
    await expect(page.locator(".truth")).toHaveCount(0); await page.screenshot({ path: `test-results/${name}.png` });
    await page.getByRole("button", { name: "Show what happened" }).click(); await expect(page.locator(".truth").first()).toBeVisible();
    await page.locator("summary").first().click(); await expect(page.locator("details li").first()).toContainText("planned");
    await page.getByLabel("Day").selectOption("2026-01-01"); await expect(page).toHaveURL(/2026-01-01/); await expect(page.locator(".truth")).toHaveCount(0);
    for (const scheme of ["light", "dark"]) for (const view of ["#/", "#/record", "#/method"]) {
      await page.emulateMedia({ colorScheme: scheme }); await page.goto(APP + view); await page.waitForTimeout(600);
      if (view === "#/") await page.getByRole("button", { name: /what happened/ }).click();
      expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
      const result = await new AxeBuilder({ page }).analyze(); expect(result.violations.map((v) => `${scheme} ${view} ${v.id}: ${v.nodes[0].target}`)).toEqual([]);
      if (scheme === "light") await page.screenshot({ path: `test-results/${name}-${view.slice(2) || "truth"}.png`, fullPage: view !== "#/" });
    }
    expect(errors).toEqual([]);
  });
}
for (const [name, width, height] of [["computer", 1280, 850], ["phone", 390, 844]]) {
  test(`story page works on a ${name}`, async ({ page }) => {
    const errors = []; page.on("pageerror", (e) => errors.push(String(e))); page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
    await page.setViewportSize({ width, height }); await page.emulateMedia({ reducedMotion: "reduce" }); await page.goto("http://127.0.0.1:8797/");
    await expect(page.locator("html")).toHaveAttribute("data-ready", "yes");
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
    const length = await page.locator("#movie").evaluate((v) => new Promise((ok, no) => { v.onloadedmetadata = () => ok(v.duration); v.onerror = no; v.preload = "metadata"; v.load(); }));
    expect(Math.round(length)).toBe(85);
    await page.locator("#share").fill("1"); await expect(page.locator("#dots-text")).toContainText("about 65 met");
    await page.getByRole("tab", { name: "Failure" }).click();
    await expect(page.locator("#p-failure")).toBeVisible(); await expect(page.locator("#p-system")).toBeHidden();
    await page.locator("#p-failure button").click(); await expect(page.locator("dialog")).toBeVisible(); await page.keyboard.press("Escape");
    const result = await new AxeBuilder({ page }).analyze(); expect(result.violations.map((v) => `${v.id}: ${v.nodes[0].target}`)).toEqual([]); expect(errors).toEqual([]);
  });
}
