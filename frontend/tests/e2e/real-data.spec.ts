import { test, expect } from "@playwright/test";
const scope = "competition_id=43&season_id=106";
test("real archive, filters, profiles, match final and data lab", async ({
  page,
  request,
}) => {
  const overview = await request.get(`/api/v1/analytics/overview?${scope}`);
  expect(overview.ok()).toBeTruthy();
  expect((await overview.json()).data).toMatchObject({
    matches: 64,
    teams: 32,
    goals: 172,
  });
  await page.goto(`/?${scope}`);
  await expect(
    page.getByRole("heading", { name: "The Game, Decoded." }),
  ).toBeVisible();
  await expect(page.locator(".stat-strip")).toContainText("172");
  await expect(page.locator(".stat-strip")).toContainText("155.90");
  await page.getByLabel("Competition", { exact: true }).selectOption("43");
  await page.getByLabel("Season", { exact: true }).selectOption("106");
  await expect(page).toHaveURL(/season_id=106/);
  await page.goto(`/players?${scope}`);
  await expect(page.locator("tbody tr")).toHaveCount(20);
  await page.getByRole("button", { name: "Goals", exact: true }).click();
  await expect(page).toHaveURL(/sort_by=goals/);
  await expect(page.locator("tbody tr").first()).toContainText("Kylian");
  await page.getByRole("button", { name: "Next page" }).click();
  await expect(page).toHaveURL(/page=2/);
  await page.getByPlaceholder("Find a player…").fill("Messi");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page).not.toHaveURL(/page=2/);
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await page.getByLabel("Position", { exact: true }).selectOption("Goalkeeper");
  await expect(
    page.getByRole("heading", { name: "No matching records" }),
  ).toBeVisible();
  await page.getByLabel("Position", { exact: true }).selectOption("");
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await page.getByRole("link", { name: /Lionel Andrés/ }).click();
  await expect(page).toHaveURL(/players\/5503/);
  await expect(page.locator(".stat-strip").first()).toContainText("6.03");
  await page.goto(`/teams/779?${scope}`);
  await expect(
    page.getByRole("heading", { name: "Argentina", exact: true }),
  ).toBeVisible();
  await page.goto(`/matches?${scope}`);
  await page
    .getByRole("combobox", { name: "Stage", exact: true })
    .selectOption("Final");
  await expect(page.locator("tbody").first().locator("tr")).toHaveCount(1);
  await page.getByRole("link", { name: "3 – 3", exact: true }).click();
  await expect(page.locator(".score")).toHaveText("3 – 3");
  await expect(page.locator(".shootout")).toContainText("Argentina won");
  await page.goto(`/leaderboards?${scope}`);
  await page.getByLabel("Ranking metric").selectOption("xa");
  await page.getByLabel("Minimum minutes").selectOption("450");
  await page.getByLabel("Minimum passes").selectOption("200");
  await expect(page).toHaveURL(/min_minutes=450/);
  await expect(page.locator("tbody tr").first()).toBeVisible();
  await page.goto(`/data-lab?${scope}`);
  await expect(
    page.getByRole("heading", { name: "Behind the Beautiful Game." }),
  ).toBeVisible();
  await expect(page.locator("main")).toContainText("234,637");
  await expect(page.locator("main")).toContainText("32 verified team flags");
});
for (const width of [1440, 1024, 768, 390])
  test(`responsive ${width}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 1000 });
    for (const path of [
      "/",
      "/players",
      "/players/3009",
      "/teams",
      "/teams/779",
      "/matches",
      "/matches/3869685",
      "/leaderboards",
      "/data-lab",
    ]) {
      await page.goto(`${path}?${scope}`);
      await expect(page.locator("h1")).toBeVisible();
      await expect(page.getByRole("status")).toHaveCount(0);
      await expect(page.locator("main").getByRole("alert")).toHaveCount(0);
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= window.innerWidth,
        ),
      ).toBeTruthy();
      if (path === "/" || path === "/players/3009")
        await page.screenshot({
          path: `test-results/editorial-${width}-${path === "/" ? "overview" : "profile"}.png`,
          fullPage: true,
        });
    }
    if (width === 390) {
      await page.getByRole("button", { name: "Open navigation" }).click();
      await page
        .getByRole("navigation")
        .getByRole("link", { name: "Players", exact: true })
        .click();
      await expect(page).toHaveURL(/players\?/);
    }
  });
test("unavailable API, retry, empty state and keyboard navigation", async ({
  page,
}) => {
  const gate = Promise.withResolvers<void>();
  await page.route("**/api/v1/teams/779/stats?*", async (route) => {
    await gate.promise;
    await route.fulfill({ status: 503, body: "{}" });
  });
  await page.goto(`/teams/779?${scope}`);
  await expect(page.getByRole("status").first()).toBeVisible();
  gate.resolve();
  await expect(page.locator("main").getByRole("alert")).toBeVisible();
  await page.unroute("**/api/v1/teams/779/stats?*");
  await page.getByRole("button", { name: "Retry" }).click();
  await expect(
    page.getByRole("heading", { name: "Argentina", exact: true }),
  ).toBeVisible();
  await page.goto(`/players?${scope}&search=no-such-player-xyz`);
  await expect(
    page.getByRole("heading", { name: "No matching records" }),
  ).toBeVisible();
  await page.goto(`/?${scope}`);
  await page.getByLabel("Competition", { exact: true }).waitFor();
  await page.keyboard.press("Tab");
  await expect(
    page.getByRole("link", { name: "Skip to content" }),
  ).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("Competition", { exact: true })).toBeFocused();
});
test("image fallback and shareable filters", async ({ page }) => {
  await page.route("**/_next/image?*", (route) => route.abort());
  await page.goto(`/players/3009?${scope}`);
  await expect(
    page.getByLabel("Kylian Mbappé Lottin: image unavailable"),
  ).toBeVisible();
  await page.goto(`/players?${scope}&search=Messi&min_minutes=450&team_id=779`);
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await page.reload();
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await expect(page.locator("tbody")).toContainText("Lionel");
});
