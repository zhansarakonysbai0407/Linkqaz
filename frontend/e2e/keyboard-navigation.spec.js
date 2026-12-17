import { expect, test } from "@playwright/test";

test("account flow can be operated with keyboard only", async ({ page }) => {
  await page.goto("/");

  const createAccount = page.getByRole("button", { name: "Create account" });
  const signIn = page.getByRole("button", { name: "Sign in" });

  await createAccount.focus();
  await expect(createAccount).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(signIn).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "Welcome back" })).toBeVisible();

  await page.getByLabel("Email").focus();
  await page.keyboard.type("keyboard@example.com");
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("Password")).toBeFocused();
  await page.keyboard.type("wrong-password");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("button", { name: "Sign in ↗", exact: true })).toBeFocused();
});

test("public contact form fields and submit action are keyboard reachable", async ({ page }) => {
  await page.route("**/api/v1/creators/keyboard_demo", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: 901,
        username: "keyboard_demo",
        display_name: "Keyboard Creator",
        bio: "Keyboard navigation test profile.",
        is_published: true,
        links: [],
      }),
    }),
  );
  await page.route("**/api/v1/creators/keyboard_demo/leads", (route) =>
    route.fulfill({ status: 201, contentType: "application/json", body: JSON.stringify({ id: 902, status: "new" }) }),
  );

  await page.goto("/u/keyboard_demo");
  await page.getByLabel("Your name").focus();
  await expect(page.getByLabel("Your name")).toBeFocused();
  await page.keyboard.type("Keyboard Visitor");
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("Email address")).toBeFocused();
  await page.keyboard.type("visitor@example.com");
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("How can we collaborate?")).toBeFocused();
  await page.keyboard.type("I would like to discuss a project.");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("button", { name: /Send collaboration request/ })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("status")).toContainText("Message sent successfully.");
});
