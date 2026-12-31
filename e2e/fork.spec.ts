import { test, expect, _electron as electron } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

test("free fork starts offline with independent profile and local settings", async ({}, testInfo) => {
  const profile = testInfo.outputPath("profile");
  fs.mkdirSync(profile, { recursive: true });
  const app = await electron.launch({
    args: [path.resolve("scripts/electron-test-main.cjs")],
    env: { ...process.env, ADO_TEST_PROFILE: profile },
  });
  try {
    const page = await app.firstWindow();
    const errors: string[] = [];
    page.on("pageerror", error => errors.push(error.message));
    await expect(page).toHaveTitle("Ado Reader");
    await expect(page.locator(".icon-setting")).toBeVisible();
    await page.evaluate(() => {
      localStorage.setItem("readerConfig", JSON.stringify({
        lang: "en", fontSize: "23", fullTranslationService: "official-ai-trans-plugin",
        textOcrEngine: "official-ai-ocr", textOcrLang: "accurate",
        voiceEngine: "official-ai-voice-plugin", voiceName: "legacy", isEnableKoodoSync: "yes",
      }));
    });
    await page.reload();
    await expect(page.locator(".icon-setting")).toBeVisible();
    const preferences = await page.evaluate(() => JSON.parse(localStorage.getItem("readerConfig") || "{}"));
    expect(preferences).toMatchObject({ fontSize: "23", fullTranslationService: "", textOcrEngine: "", textOcrLang: "", voiceEngine: "", voiceName: "", isEnableKoodoSync: "no" });
    await page.locator(".icon-setting").click();
    const sidebar = page.locator(".setting-dialog-sidebar-item");
    await expect(sidebar.first()).toBeVisible();
    expect((await sidebar.allTextContents()).join(" ")).not.toMatch(/Account|账号/);
    // UI labels use the machine language; visit each settings item by position.
    const count = await sidebar.count();
    for (let index = 0; index < count; index++) {
      await sidebar.nth(index).click();
      const text = await page.locator("body").innerText();
      expect(text).not.toMatch(/Renew Pro|Please upgrade to Pro|注册.*登录|续费专业版/);
    }
    const userData = await app.evaluate(({ app }) => app.getPath("userData"));
    expect(userData).toBe(path.join(profile, "ado-reader"));
    const source = await app.evaluate(() => (globalThis as any).adoTestPrepareBackup());
    await sidebar.filter({ hasText: "Sync and backup" }).click();
    await page.locator(".setting-dialog-new-title").filter({ hasText: "Restore library" }).locator("select").selectOption("local");
    await expect.poll(async () => page.evaluate(() => JSON.parse(localStorage.getItem("readerConfig") || "{}").fontSize)).toBe("24");
    await expect.poll(() => app.evaluate(() => (globalThis as any).adoTestReadMigration())).toEqual({ book: { name: "Migration fixture" }, note: { notes: "Preserved note" } });
    const restored = await page.evaluate(() => ({ location: localStorage.getItem("storageLocation"), config: JSON.parse(localStorage.getItem("readerConfig") || "{}") }));
    expect(restored.location).not.toBe(source);
    expect(restored.config.storageLocation).toBeUndefined();
    expect(restored.config.isEnableKoodoSync).toBe("no");
    expect(await page.evaluate(() => localStorage.getItem("allowScriptBooks") || "")).not.toContain("migration");
    expect(fs.readFileSync(path.join(source, "book", "migration.txt"), "utf8")).toBe("Migration fixture book.");
    expect(fs.readFileSync(path.join(userData, "uploads", "data", "book", "migration.txt"), "utf8")).toBe("Migration fixture book.");
    const requests = await app.evaluate(() => (globalThis as any).adoTestRequests);
    expect(requests).toEqual([]);
    expect(errors).toEqual([]);
    await page.screenshot({ path: testInfo.outputPath("settings.png") });
  } finally {
    await app.close();
  }
});
