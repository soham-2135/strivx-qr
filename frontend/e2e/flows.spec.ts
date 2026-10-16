import { test, expect } from "@playwright/test";
import { createHmac } from "node:crypto";
import { writeFileSync } from "node:fs";
function totp(secret: string): string {
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
  let bits = "";
  for (const char of secret)
    bits += alphabet.indexOf(char).toString(2).padStart(5, "0");
  const key = Buffer.from(
    (bits.match(/.{8}/g) ?? []).map((byte) => parseInt(byte, 2)),
  );
  const step = Buffer.alloc(8);
  step.writeBigUInt64BE(
    BigInt(Math.floor(Number(process.env.E2E_TOTP_TIME) / 30)),
  );
  const hash = createHmac("sha1", key).update(step).digest();
  const offset = hash[19] & 15;
  return ((hash.readUInt32BE(offset) & 0x7fffffff) % 1000000)
    .toString()
    .padStart(6, "0");
}
test("admin signs in with 2FA, creates and edits a business", async ({
  page,
}) => {
  await page.goto("/admin");
  await page.getByLabel("Email", { exact: true }).fill("e2e@example.test");
  await page
    .getByLabel("Password", { exact: true })
    .fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "Continue securely" }).click();
  await page
    .getByLabel("Six-digit authenticator code")
    .fill(totp(process.env.E2E_TOTP_SECRET!));
  await page.getByRole("button", { name: "Verify and sign in" }).click();
  await page.getByRole("link", { name: "Businesses", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Businesses", exact: true }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Add business +" }).click();
  await page
    .getByLabel("Business name", { exact: true })
    .fill("Browser acceptance business");
  await page
    .getByLabel("Google review URL", { exact: true })
    .fill("https://g.page/r/BrowserAcceptance/review");
  await page
    .getByRole("button", { name: "Save business", exact: true })
    .click();
  await expect(
    page.getByRole("heading", {
      name: "Browser acceptance business",
      exact: true,
    }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page
    .getByLabel("Business name", { exact: true })
    .fill("Edited in browser");
  await page
    .getByRole("button", { name: "Save business", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: "Edited in browser", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "QR Code", exact: true }).click();
  const downloaded = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download PNG", exact: true }).click();
  expect((await downloaded).suggestedFilename()).toMatch(/-qr\.png$/);
  await page
    .getByRole("button", { name: "Subscription & Payments", exact: true })
    .click();
  await page.getByLabel("Amount in paise (INR)", { exact: true }).fill("12000");
  await page
    .getByRole("button", { name: "Record pending payment", exact: true })
    .click();
  await expect(
    page.getByRole("cell", { name: "pending verification", exact: true }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Verify payment", exact: true })
    .click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(page.getByRole("button", { name: "Cancel", exact: true })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Verify payment", exact: true })).toBeFocused();
  await page.getByRole("button", { name: "Verify payment", exact: true }).click();
  await page
    .getByRole("button", { name: "Confirm verify payment", exact: true })
    .click();
  await expect(
    page.getByRole("cell", { name: "verified", exact: true }),
  ).toBeVisible();
});
test("suspended business shows unavailable without a Google destination", async ({
  page,
}) => {
  await page.goto("/r/suspend234");
  await expect(
    page.getByRole("heading", { name: "Currently unavailable." }),
  ).toBeVisible();
  await expect(page.getByRole("link", { name: /Google/ })).toHaveCount(0);
});
test("customer gets three drafts, edits and copies without persisting them", async ({
  page,
  context,
}) => {
  await page.setViewportSize({ width: 360, height: 800 });
  const cdp = await context.newCDPSession(page);
  await cdp.send("Network.enable");
  await cdp.send("Network.emulateNetworkConditions", {
    offline: false,
    latency: 150,
    downloadThroughput: 200000,
    uploadThroughput: 100000,
  });
  await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  const started = Date.now();
  await page.goto("/r/drafts2345");
  await expect(page.getByRole("radio", { name: "2 stars", exact: true })).toBeEnabled();
  const mobile = { environment: "local built Vite preview, isolated FakeProvider backend", viewport: "360x800", latency_ms: 150, download_bytes_per_second: 200000, cpu_throttle: 4, interactive_ms: Date.now() - started };
  writeFileSync("../reports/customer-mobile.json", JSON.stringify(mobile, null, 2) + "\n");
  console.log("MOBILE_INTERACTIVE " + JSON.stringify(mobile));
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.getByRole("radio", { name: "2 stars", exact: true }).check();
  await page
    .getByLabel(/Anything you’d like to mention/)
    .fill("A personal test experience.");
  await page
    .getByRole("button", { name: "Generate three drafts →", exact: true })
    .click();
  await expect(page.getByLabel("Edit draft 1", { exact: true })).toBeVisible();
  await expect(page.getByLabel("Edit draft 2", { exact: true })).toBeVisible();
  await expect(page.getByLabel("Edit draft 3", { exact: true })).toBeVisible();
  await page
    .getByLabel("Edit draft 1", { exact: true })
    .fill("My edited experience in my own words.");
  await page
    .getByRole("button", { name: "Copy selected draft", exact: true })
    .click();
  await expect(page.getByRole("status")).toContainText("Copied.");
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(
    "My edited experience in my own words.",
  );
  await page.evaluate(() => {
    Object.defineProperty(navigator.clipboard, "writeText", {
      value: () => Promise.reject(new DOMException("Denied", "NotAllowedError")),
    });
  });
  await page.getByRole("button", { name: "Copy selected draft", exact: true }).click();
  await page.getByRole("button", { name: "Select all text", exact: true }).click();
  await expect(page.getByLabel("Edit draft 1", { exact: true })).toBeFocused();
  expect(await page.getByLabel("Edit draft 1", { exact: true }).evaluate((element: HTMLTextAreaElement) => element.selectionEnd - element.selectionStart)).toBe("My edited experience in my own words.".length);
  await page.reload();
  await expect(
    page.getByRole("button", { name: "Generate three drafts →", exact: true }),
  ).toBeVisible();
  await expect(page.getByLabel("Edit draft 1", { exact: true })).toHaveCount(0);
});
