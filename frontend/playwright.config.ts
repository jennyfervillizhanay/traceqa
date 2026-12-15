import { defineConfig } from "@playwright/test";
// Prevent automatic AI error snapshots from recording password input values.
process.env["PLAYWRIGHT_NO_COPY_PROMPT"] = "1";
export default defineConfig({
  testDir: "./tests",
  fullyParallel: false,
  workers: 1,
  // Keep the full assertions while accommodating a locally shared Docker host.
  timeout: 300000,
  expect: { timeout: 90000 },
  use: {
    baseURL: process.env["TRACEQA_E2E_URL"] || "http://localhost:5195",
    browserName: "chromium",
    viewport: { width: 1440, height: 1000 },
    trace: "off",
    screenshot: "off",
    video: "off",
  },
  reporter: [
    ["./tests/redact-secrets.ts"],
    ["list"],
    ["html", { open: "never" }],
  ],
  outputDir: "test-results",
});
