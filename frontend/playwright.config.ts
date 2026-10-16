import { defineConfig } from "@playwright/test";
import { randomBytes } from "node:crypto";
process.env.E2E_TOTP_TIME = "1800000000";
process.env.E2E_PASSWORD ??= randomBytes(24).toString("hex");
process.env.E2E_TOTP_SECRET ??= Array.from(
  randomBytes(32),
  (value) => "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"[value % 32],
).join("");
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  fullyParallel: false,
  use: { baseURL: "http://127.0.0.1:5174", headless: true },
  webServer: {
    command: "node e2e/servers.mjs",
    url: "http://127.0.0.1:5174",
    reuseExistingServer: false,
    timeout: 60000,
  },
  reporter: "list",
});
