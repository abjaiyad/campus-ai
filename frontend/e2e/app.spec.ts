import { expect, test } from "@playwright/test";
import type { Page } from "@playwright/test";
import { mkdirSync } from "node:fs";
import path from "node:path";

const artifactDirectory = path.join(process.cwd(), "testing-artifacts");

test.beforeAll(() => {
  mkdirSync(artifactDirectory, { recursive: true });
});

async function expectNoHorizontalOverflow(page: Page) {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow).toBeLessThanOrEqual(1);
}

test("desktop layout and viewport matrix", async ({ page }) => {
  const browserErrors: string[] = [];
  const failedRequests: string[] = [];
  const externalRequests: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error") {
      browserErrors.push(message.text());
    }
  });
  page.on("pageerror", (error) => {
    browserErrors.push(error.message);
  });
  page.on("requestfailed", (request) => {
    failedRequests.push(request.url());
  });
  page.on("request", (request) => {
    const url = request.url();
    if (
      /^https?:/.test(url) &&
      !url.startsWith("http://127.0.0.1:")
    ) {
      externalRequests.push(url);
    }
  });

  const viewports = [
    { width: 1920, height: 1080 },
    { width: 1440, height: 900 },
    { width: 1366, height: 768 },
    { width: 1280, height: 720 },
    { width: 768, height: 1024 },
    { width: 390, height: 844 },
    { width: 360, height: 800 },
  ];

  for (const viewport of viewports) {
    await page.setViewportSize(viewport);
    await page.goto("/");
    await expect(
      page.getByRole("heading", { name: "How can I help you?" }),
    ).toBeVisible();
    await expect(page.locator(".app-header")).toBeVisible();
    await expect(page.locator(".composer")).toBeVisible();
    await expectNoHorizontalOverflow(page);

    const header = await page.locator(".app-header").boundingBox();
    const content = await page.locator(".content-scroll").boundingBox();
    const composer = await page.locator(".composer").boundingBox();
    expect(header).not.toBeNull();
    expect(content).not.toBeNull();
    expect(composer).not.toBeNull();
    if (header && content && composer) {
      expect(header.y + header.height).toBeLessThanOrEqual(content.y + 1);
      expect(content.y + content.height).toBeLessThanOrEqual(
        composer.y + 1,
      );
    }
  }

  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");
  await page.screenshot({
    path: path.join(artifactDirectory, "desktop-welcome.png"),
    fullPage: true,
  });
  expect(browserErrors).toEqual([]);
  expect(failedRequests).toEqual([]);
  expect(externalRequests).toEqual([]);
});

test("desktop conversation, long conversation and layout", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");
  await page.locator(".quick-action-card").first().click();
  await expect(
    page.locator(".chat-message.assistant").last(),
  ).toContainText("Demo information");

  await expect(page.locator(".app-header")).toBeVisible();
  await expect(page.locator(".composer")).toBeVisible();
  await expectNoHorizontalOverflow(page);
  await page.screenshot({
    path: path.join(artifactDirectory, "desktop-conversation.png"),
    fullPage: true,
  });

  const textarea = page.locator('textarea[aria-label="Ask Campus AI"]');
  for (let index = 0; index < 8; index += 1) {
    await textarea.fill("What are the course fees?");
    await textarea.press("Enter");
    await expect(page.locator(".chat-message.assistant")).toHaveCount(
      index + 2,
    );
  }
  await expectNoHorizontalOverflow(page);
  await page.screenshot({
    path: path.join(artifactDirectory, "long-conversation.png"),
    fullPage: true,
  });
});

test("mobile drawer, conversation and screenshots", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.screenshot({
    path: path.join(artifactDirectory, "mobile-welcome.png"),
    fullPage: true,
  });

  await page.getByRole("button", { name: "Open navigation" }).click();
  await expect(page.locator(".sidebar")).toHaveClass(/is-open/);
  const sidebarBox = await page.locator(".sidebar").boundingBox();
  expect(sidebarBox).not.toBeNull();
  expect(sidebarBox?.width ?? 0).toBeGreaterThanOrEqual(240);
  await page.screenshot({
    path: path.join(artifactDirectory, "mobile-sidebar.png"),
    fullPage: true,
  });
  await page.getByRole("button", { name: "Close sidebar" }).click();
  await expect(page.locator(".sidebar")).not.toHaveClass(/is-open/);

  await page.locator(".quick-action-card").first().click();
  await expect(
    page.locator(".chat-message.assistant").last(),
  ).toContainText("Demo information");
  await expectNoHorizontalOverflow(page);
  await page.screenshot({
    path: path.join(artifactDirectory, "mobile-conversation.png"),
    fullPage: true,
  });
});

test("history, theme, backend recovery and offline state", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");
  await page.locator(".quick-action-card").first().click();
  await expect(
    page.locator(".chat-message.assistant").last(),
  ).toContainText("Demo information");

  await page.reload();
  await expect(page.locator(".conversation-open").first()).toBeVisible();
  await page.locator(".conversation-open").first().click();
  await expect(
    page.locator(".chat-message.assistant").last(),
  ).toContainText("Demo information");

  await page.getByRole("button", { name: "Open settings" }).click();
  await page
    .getByRole("button", { name: "Light", exact: true })
    .click();
  await expect(page.locator("html")).toHaveAttribute(
    "data-theme",
    "light",
  );
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute(
    "data-theme",
    "light",
  );
  await page.screenshot({
    path: path.join(artifactDirectory, "light-theme.png"),
    fullPage: true,
  });

  await page.route("**/api/v1/**", (route) => route.abort());
  await page.reload();
  await expect(page.getByText(/could not connect/i)).toBeVisible();
  await page.screenshot({
    path: path.join(artifactDirectory, "backend-offline.png"),
    fullPage: true,
  });
  await page.unroute("**/api/v1/**");
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "How can I help you?" }),
  ).toBeVisible();
});

test("CSS zoom simulation remains usable", async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 768 });
  await page.goto("/");
  for (const zoom of ["80%", "100%", "125%", "150%"]) {
    await page.evaluate((value) => {
      document.documentElement.style.zoom = value;
    }, zoom);
    await expect(
      page.getByRole("heading", { name: "How can I help you?" }),
    ).toBeVisible();
    await expectNoHorizontalOverflow(page);
  }
});
