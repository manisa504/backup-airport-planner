import { defineConfig } from "@playwright/test";
const serve = (port, folder) => ({ command: `python3 -m http.server ${port} --bind 127.0.0.1 --directory ${folder}`, url: `http://127.0.0.1:${port}`, reuseExistingServer: false });
export default defineConfig({
  testDir: "tests/browser", timeout: 90000, use: { channel: process.env.CI ? undefined : "chrome" }, webServer: [serve(8795, "web"), serve(8797, "site")],
});
