import { expect, test } from "@playwright/test";

const creator = {
  id: 701,
  username: "route_demo",
  display_name: "Route Demo",
  bio: "A creator profile for route smoke tests.",
  is_published: true,
  theme: "ocean",
  links: [
    { id: 702, title: "Portfolio", url: "https://example.com/portfolio", category: "Work", position: 0 },
    { id: 703, title: "LinkedIn", url: "https://linkedin.com/in/example", category: "Social", position: 1 },
    { id: 704, title: "Personal site", url: "https://example.com", category: null, position: 2 },
  ],
};

test("registration and sign-in modes render on the account route", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByRole("button", { name: "Create account" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Join LinkQaz" })).toBeVisible();
  await expect(page.getByLabel("Display name")).toBeVisible();
  await expect(page.getByLabel("Username")).toBeVisible();

  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Welcome back" })).toBeVisible();
  await expect(page.getByLabel("Email")).toBeVisible();
  await expect(page.getByLabel("Password")).toBeVisible();
  await expect(page.getByLabel("Display name")).toHaveCount(0);

  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { name: "Join LinkQaz" })).toBeVisible();
});

test("authenticated dashboard and public creator route render without blank pages", async ({ page }) => {


  await page.route(/\/api\/v1\/auth\/me$/, (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(creator) }),
  );
  await page.route(/\/api\/v1\/analytics$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ total_clicks: 0, links: [] }),
    }),
  );
  await page.route(/\/api\/v1\/leads$/, (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: "[]" }),
  );
  await page.route(/\/api\/v1\/creators\/route_demo\/telegram$/, (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ chat_id: "" }) }),
  );
  await page.route(/\/api\/v1\/creators\/route_demo$/, (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(creator) }),
  );

  await page.goto("/");
  await page.evaluate(() => localStorage.setItem("linkqaz_token", "route-smoke-token"));
  const currentCreatorResponsePromise = page.waitForResponse((response) =>
    response.url().endsWith("/api/v1/auth/me") && response.request().method() === "GET",
  );
  await page.reload();
  await expect.poll(() => page.evaluate(() => localStorage.getItem("linkqaz_token"))).toBe("route-smoke-token");
  const currentCreatorResponse = await currentCreatorResponsePromise;
  expect(currentCreatorResponse.status()).toBe(200);
  await expect(page.getByRole("heading", { name: /Hey, Route/ })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Your page" })).toBeVisible();
  await expect(page.getByRole("link", { name: /View your public page/ })).toHaveAttribute("href", "/u/route_demo");

  await page.goto("/u/route_demo");
  await expect(page.locator("main.public-page")).toHaveClass(/theme-ocean/);
  await expect(page.getByRole("heading", { name: "Route Demo", exact: true })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Work" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Social" })).toBeVisible();
  await expect(page.getByRole("link", { name: /Portfolio/ })).toBeVisible();
  await expect(page.getByRole("link", { name: /LinkedIn/ })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Other links" })).toBeVisible();
  await expect(page.getByRole("link", { name: /Personal site/ })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Contact Route Demo" })).toBeVisible();

  await page.getByRole("link", { name: /linkqaz/i }).first().click();
  await expect(page).toHaveURL("/");
  await expect(page.getByRole("heading", { name: /Hey, Route/ })).toBeVisible();
});

test("unknown creator pages show a useful unavailable state instead of a blank screen", async ({ page }) => {
  await page.route("**/api/v1/creators/missing_creator", (route) =>
    route.fulfill({
      status: 404,
      contentType: "application/json",
      body: JSON.stringify({ detail: "Creator not found" }),
    }),
  );

  await page.goto("/u/missing_creator");
  await expect(page.getByRole("heading", { name: "Page unavailable." })).toBeVisible();
  await expect(page.getByRole("link", { name: /Create your own page/ })).toHaveAttribute("href", "/");
});


test("published creators can generate and download a QR code for their canonical public URL", async ({ page }) => {
  await page.route("**/api/v1/auth/me", route =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(creator) }),
  );
  await page.route("**/api/v1/analytics", route =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ total_clicks: 0, links: [] }) }),
  );
  await page.route("**/api/v1/leads", route =>
    route.fulfill({ status: 200, contentType: "application/json", body: "[]" }),
  );
  await page.route("**/api/v1/creators/route_demo/telegram", route =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ chat_id: "" }) }),
  );

  await page.goto("/");
  await page.evaluate(() => localStorage.setItem("linkqaz_token", "qr-test-token"));
  await page.reload();
  await page.getByRole("button", { name: "Generate QR code" }).click();
  const qrImage = page.getByRole("img", { name: "QR code for your public creator page" });
  await expect(qrImage).toBeVisible();
  await expect(qrImage).toHaveAttribute("src", /data:image/);
  const downloadLink = page.getByRole("link", { name: "Download QR code" });
  await expect(downloadLink).toHaveAttribute("download", "linkqaz-route_demo-qr.png");
});
