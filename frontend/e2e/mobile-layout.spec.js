import { expect, test } from "@playwright/test";

for (const width of [360, 390]) {
  test(`dashboard and public creator page have no horizontal overflow at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/");
    await expect(page.getByRole("heading", { name: /Everything you do/i })).toBeVisible();
    await expect(page.getByRole("button", { name: "Create account" })).toBeVisible();

    const dashboardSize = await page.evaluate(() => ({
      clientWidth: document.documentElement.clientWidth,
      scrollWidth: document.documentElement.scrollWidth,
    }));
    expect(dashboardSize.scrollWidth).toBeLessThanOrEqual(dashboardSize.clientWidth);

    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page.getByRole("heading", { name: "Welcome back" })).toBeVisible();

    await page.route("**/api/v1/creators/mobile_demo", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          id: 101,
          username: "mobile_demo",
          display_name: "Mobile Creator",
          bio: "A creator profile used for responsive browser regression checks.",
          is_published: true,
          links: [{ id: 501, title: "Portfolio", url: "https://example.com", position: 0 }],
        }),
      }),
    );
    await page.route("**/api/v1/creators/mobile_demo/leads", (route) =>
      route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({ id: 601, status: "new" }),
      }),
    );

    await page.goto("/u/mobile_demo");
    await expect(page.getByRole("heading", { name: "Mobile Creator", exact: true })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Contact Mobile Creator" })).toBeVisible();

    const publicPageSize = await page.evaluate(() => ({
      clientWidth: document.documentElement.clientWidth,
      scrollWidth: document.documentElement.scrollWidth,
    }));
    expect(publicPageSize.scrollWidth).toBeLessThanOrEqual(publicPageSize.clientWidth);

    await page.getByLabel("Your name").fill("Aigerim");
    await page.getByLabel("Email address").fill("aigerim@example.com");
    await page.getByLabel("How can we collaborate?").fill("I would like to discuss a creator partnership.");
    await page.getByRole("button", { name: /Send collaboration request/i }).click();
    await expect(page.getByText("Message sent successfully.")).toBeVisible();
  });
}
