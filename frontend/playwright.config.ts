import { defineConfig, devices } from "@playwright/test";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const frontendDirectory = path.dirname(fileURLToPath(import.meta.url));
const projectDirectory = path.resolve(frontendDirectory, "..");
const windows = process.platform === "win32";
const pythonRelative = windows ? path.join("Scripts", "python.exe") : path.join("bin", "python");
const candidates = ["backend/.venv", ".venv", ".venv_py313"].map(
  (directory) => path.join(projectDirectory, directory, pythonRelative),
);
const python =
  process.env.CAMPUS_AI_PYTHON ??
  candidates.find((candidate) => existsSync(candidate)) ??
  (windows ? "python" : "python3");

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  timeout: 120_000,
  outputDir: "./test-results",
  reporter: [["line"]],
  use: {
    baseURL: "http://127.0.0.1:5173",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
    { name: "firefox", use: { ...devices["Desktop Firefox"] } },
  ],
  webServer: [
    {
      command: `"${python}" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000`,
      cwd: projectDirectory,
      url: "http://127.0.0.1:8000/api/v1/health",
      reuseExistingServer: true,
      timeout: 120_000,
    },
    {
      command: "npm run dev",
      cwd: frontendDirectory,
      url: "http://127.0.0.1:5173",
      reuseExistingServer: true,
      timeout: 120_000,
    },
  ],
});
