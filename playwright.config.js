import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "tests/browser", timeout: 90000, use: { channel: process.env.CI ? undefined : "chrome" },
  webServer: [{ command: "python3 -m http.server 8795 --bind 127.0.0.1 --directory web", url: "http://127.0.0.1:8795", reuseExistingServer: false }],
});
