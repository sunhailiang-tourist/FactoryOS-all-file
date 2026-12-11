/**
 * Playwright E2E（P1）：拉起 API + Web，验证 IT 壳与目标系统链路。
 */
import { defineConfig, devices } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const apiDir = path.resolve(__dirname, "../后端-api");

export default defineConfig({
  testDir: "./e2e",
  timeout: 120_000,
  fullyParallel: false,
  retries: 0,
  use: {
    baseURL: "http://127.0.0.1:5177",
    trace: "on-first-retry",
  },
  // 优先本机 Chrome，避免 CI/沙箱下载浏览器卡住；无 Chrome 时再回退 chromium
  projects: [
    {
      name: "chrome",
      use: { ...devices["Desktop Chrome"], channel: "chrome" },
    },
  ],
  webServer: [
    {
      command: `bash -lc 'source .venv/bin/activate && PYTHONPATH=. uvicorn app.main:app --host 127.0.0.1 --port 8787'`,
      cwd: apiDir,
      url: "http://127.0.0.1:8787/health",
      reuseExistingServer: true,
      timeout: 120_000,
    },
    {
      command: "npm run dev -- --host 127.0.0.1 --port 5177",
      cwd: __dirname,
      url: "http://127.0.0.1:5177",
      reuseExistingServer: true,
      timeout: 120_000,
    },
  ],
});
