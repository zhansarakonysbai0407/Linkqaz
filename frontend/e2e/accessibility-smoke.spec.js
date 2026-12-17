import { expect, test } from "@playwright/test";

const creator = {
  id: 801,
  username: "a11y_demo",
  display_name: "Accessible Creator",
  bio: "A profile used to check accessible page structure.",
  is_published: true,
  links: [{ id: 802, title: "Portfolio", url: "https://example.com/portfolio", position: 0 }],
};

test("account page exposes a document language, main landmark, heading, and labelled form controls", async ({ page }) => {
  await page.goto("/");

  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await expect(page.getByRole("main")).toBeVisible();
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(page.getByRole("button", { name: "Create account" })).toBeVisible();
  await expect(page.getByLabel("Display name")).toBeVisible();
  await expect(page.getByLabel("Username")).toBeVisible();
  await expect(page.getByLabel("Email")).toBeVisible();
  await expect(page.getByLabel("Password")).toBeVisible();
});

test("public creator page exposes named links, headings, and labelled contact fields", async ({ page }) => {
  await page.route("**/api/v1/creators/a11y_demo", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(creator) }),
  );

  await page.goto("/u/a11y_demo");

  await expect(page.getByRole("main")).toBeVisible();
  await expect(page.getByRole("heading", { level: 1, name: "Accessible Creator" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Portfolio" })).toBeVisible();
  await expect(page.getByRole("heading", { level: 2, name: "Contact Accessible Creator" })).toBeVisible();
  await expect(page.getByLabel("Your name")).toBeVisible();
  await expect(page.getByLabel("Email address")).toBeVisible();
  await expect(page.getByLabel("How can we collaborate?")).toBeVisible();
  await expect(page.getByRole("button", { name: /Send collaboration request/ })).toBeVisible();
});

test("unavailable public profile provides a heading and a clear recovery link", async ({ page }) => {
  await page.route("**/api/v1/creators/no_such_creator", (route) =>
    route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ detail: "Creator not found" }) }),
  );

  await page.goto("/u/no_such_creator");

  await expect(page.getByRole("heading", { level: 1, name: "Page unavailable." })).toBeVisible();
  await expect(page.getByRole("link", { name: /Create your own page/ })).toHaveAttribute("href", "/");
});
