import { expect, test } from "@playwright/test";

test("creator can register, sign in, publish a page, track a click, and receive a lead", async ({ page }) => {
  const suffix = Date.now().toString();
  const username = `e2e_${suffix}`;
  const email = `creator+${suffix}@example.com`;
  const password = "StrongPass123!";
  const displayName = "E2E Creator";

  await page.goto("/");
  await page.getByLabel("Display name").fill(displayName);
  await page.getByLabel("Username").fill(username);
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  const registrationResponsePromise = page.waitForResponse((response) =>
    response.url().endsWith("/api/v1/auth/register") && response.request().method() === "POST",
  );
  const currentCreatorResponsePromise = page.waitForResponse((response) =>
    response.url().endsWith("/api/v1/auth/me") && response.request().method() === "GET",
  );
  await page.getByRole("button", { name: /Create my page/i }).click();
  const registrationResponse = await registrationResponsePromise;
  expect(registrationResponse.status(), await registrationResponse.text()).toBe(201);

  const currentCreatorResponse = await currentCreatorResponsePromise;
  expect(currentCreatorResponse.status(), await currentCreatorResponse.text()).toBe(200);
  await expect(page.locator(".dashboard-heading h1")).toContainText("Hey,");
  await expect(page.locator(".dashboard-heading h1")).toContainText("E2E");

  // Verify that a newly registered creator can sign out and sign in again.
  await page.getByRole("button", { name: "Sign out" }).click();
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill("WrongPassword123!");
  await page.locator(".auth-card button.cta.full").click();
  await expect(page.getByRole("alert")).toContainText("Incorrect email or password");
  await page.getByLabel("Password").fill(password);
  await page.locator(".auth-card button.cta.full").click();
  await expect(page.getByRole("heading", { name: /Hey, E2E/i })).toBeVisible();

  // Add and publish a link from the actual creator dashboard.
  await page.getByLabel("Link title").fill("Portfolio");
  await page.getByLabel("Destination URL").fill("https://example.com/portfolio");
  await page.getByRole("button", { name: /Add link/i }).click();
  await expect(page.locator(".managed-link strong").filter({ hasText: "Portfolio" })).toBeVisible();
  await page.getByRole("button", { name: /Publish page/i }).click();
  await expect(page.getByText("Your creator page is now public.")).toBeVisible();

  // Verify the public page and tracked outbound redirect in a real browser.
  await page.context().route("https://example.com/portfolio", (route) =>
    route.fulfill({
      status: 200,
      contentType: "text/html",
      body: "<!doctype html><title>Portfolio destination</title><h1>Portfolio destination</h1>",
    }),
  );
  await page.goto(`/u/${username}`);
  await expect(page.getByRole("heading", { name: displayName, exact: true })).toBeVisible();
  const [destinationPage] = await Promise.all([
    page.context().waitForEvent("page"),
    page.getByRole("link", { name: /Portfolio/ }).click(),
  ]);
  await expect(destinationPage).toHaveURL("https://example.com/portfolio");
  await destinationPage.close();

  const accessToken = await page.evaluate(() => localStorage.getItem("linkqaz_token"));
  const analyticsResponse = await page.request.get("http://localhost:8000/api/v1/analytics", {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  expect(analyticsResponse.ok()).toBeTruthy();
  expect((await analyticsResponse.json()).total_clicks).toBe(1);

  // Submit a visitor request and verify that it appears in the creator inbox.
  await page.getByLabel("Your name").fill("Aigerim");
  await page.getByLabel("Email address").fill("aigerim@example.com");
  await page.getByLabel("How can we collaborate?").fill("I would like to discuss a creator partnership.");
  await page.getByRole("button", { name: /Send collaboration request/i }).click();
  await expect(page.getByText("Message sent successfully.")).toBeVisible();

  await page.goto("/");
  await expect(page.getByText("Aigerim", { exact: true })).toBeVisible();

  await page.getByRole("button", { name: "Generate QR code" }).click();
  const qrImage = page.getByRole("img", { name: "QR code for your public creator page" });
  await expect(qrImage).toBeVisible();
  await expect(qrImage).toHaveAttribute("src", /^data:image\/png;base64,/);
  const qrDownload = page.getByRole("link", { name: "Download QR code" });
  await expect(qrDownload).toHaveAttribute("download", `linkqaz-${username}-qr.png`);

  await page.getByLabel("Private note for Aigerim").fill("Follow up next Tuesday about campaign scope.");
  await page.getByRole("button", { name: "Save note" }).click();
  await expect(page.getByText("Private note saved.")).toBeVisible();

  await page.getByLabel("Filter leads by status").selectOption("qualified");
  await expect(page.getByText("No requests match these filters.")).toBeVisible();
  await page.getByLabel("Filter leads by status").selectOption("all");
  await expect(page.getByLabel("Private note for Aigerim")).toHaveValue("Follow up next Tuesday about campaign scope.");

  await page.getByLabel("Leads from date").fill("2099-01-01");
  await expect(page.getByText("No requests match these filters.")).toBeVisible();
  await page.getByLabel("Leads from date").fill("");
  await expect(page.getByLabel("Private note for Aigerim")).toBeVisible();

  await page.getByLabel("Status for request from Aigerim").selectOption("contacted");
  await expect(page.getByText("Lead status updated.")).toBeVisible();

  await page.getByLabel("Analytics from date").fill("2099-01-01");
  await page.getByRole("button", { name: "Apply dates" }).click();
  await expect(page.locator(".analytics-total strong")).toHaveText("0");
  await page.getByLabel("Analytics from date").fill("");
  await page.getByRole("button", { name: "Apply dates" }).click();
  await expect(page.locator(".analytics-total strong")).toHaveText("1");
});
