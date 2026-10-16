import { test, expect } from "@playwright/test";
import { createHmac } from "node:crypto";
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
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/r/drafts2345");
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
  await page.reload();
  await expect(
    page.getByRole("button", { name: "Generate three drafts →", exact: true }),
  ).toBeVisible();
  await expect(page.getByLabel("Edit draft 1", { exact: true })).toHaveCount(0);
});
