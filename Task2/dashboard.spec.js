import { test, expect } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
const nav = [
  "Executive Overview",
  "Sales Analytics",
  "Profit Analytics",
  "Regional Performance",
  "Product Performance",
  "Customer Analytics",
  "Data Management",
  "Reports & Export",
  "Settings",
];
async function open(page, hash = "overview") {
  await page.goto("/#" + hash);
  await expect(page.locator(".page-content")).toBeVisible();
  await expect(page.locator(".page-content")).not.toHaveClass(/updating/);
}
test("all nine pages render working data visualizations and tables", async ({
  page,
}) => {
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await open(page);
  await expect(page.locator(".kpi-value").first()).toHaveText("$2,297,201");
  for (const title of nav) {
    await page
      .locator(".sidebar nav")
      .getByRole("button", { name: title, exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name: title, exact: true, level: 1 }),
    ).toBeVisible();
    if (
      title.includes("Analytics") ||
      title === "Regional Performance" ||
      title === "Product Performance"
    )
      await expect(page.locator(".recharts-wrapper").first()).toBeVisible();
    expect(
      await page.evaluate(() => document.body.scrollWidth <= window.innerWidth),
    ).toBeTruthy();
  }
  expect(errors).toEqual([]);
});
test("global filters, chart clicks, date presets and comparisons update analytics", async ({
  page,
  request,
}) => {
  await open(page);
  const expected = (await (await request.get("/api/kpis?region=West")).json())
    .kpis.sales;
  await page.getByLabel("All regions", { exact: true }).selectOption("West");
  await expect(page.locator(".kpi-value").first()).toHaveText(
    new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
      maximumFractionDigits: 0,
    }).format(expected),
  );
  await expect(page.locator(".active-filters")).toContainText("West");
  await page.getByLabel("Reset all filters", { exact: true }).click();
  await expect(page.locator(".kpi-value").first()).toHaveText("$2,297,201");
  await page
    .locator(".donut-legend")
    .getByRole("button", { name: /Technology/ })
    .click();
  await expect(page.getByLabel("All categories", { exact: true })).toHaveValue(
    "Technology",
  );
  await page.getByLabel("Reset all filters", { exact: true }).click();
  await page.getByLabel("Date period", { exact: true }).selectOption("custom");
  await page.getByLabel("Start date", { exact: true }).fill("2018-01-01");
  await page.getByLabel("End date", { exact: true }).fill("2018-12-30");
  await page
    .getByRole("button", { name: "Apply date range", exact: true })
    .click();
  await expect(page.locator(".kpi-bottom .positive").first()).toBeVisible();
  await page.getByLabel("Date period", { exact: true }).selectOption("today");
  await expect(page.locator(".no-period-banner")).toBeVisible();
  await expect(page.locator(".kpi-value").first()).toHaveText("$0");
  await page
    .getByRole("button", { name: "Show all data", exact: true })
    .click();
  await expect(page.locator(".kpi-value").first()).toHaveText("$2,297,201");
});
test("product and customer tables search, sort and paginate", async ({
  page,
}) => {
  await open(page, "products");
  const input = page.getByPlaceholder("Search products or categories…");
  await input.fill("Canon imageCLASS");
  await expect(page.locator("tbody tr")).toHaveCount(3);
  await expect(page.locator("tbody")).toContainText("Canon imageCLASS 2200");
  await input.fill("");
  await page.getByRole("button", { name: "Next page", exact: true }).click();
  await expect(page.locator(".table-footer")).toContainText("Page 2");
  await page
    .locator("th")
    .getByRole("button", { name: "Profit", exact: true })
    .click();
  await expect(page.locator(".table-footer")).toContainText("Page 1");
  await page
    .locator(".sidebar nav")
    .getByRole("button", { name: "Customer Analytics", exact: true })
    .click();
  await page
    .getByPlaceholder("Search customer name, ID or segment…")
    .fill("Claire Gute");
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await expect(page.locator("tbody")).toContainText("Claire Gute");
});
test("CSV, Excel and PDF buttons download real generated files", async ({
  page,
}) => {
  await open(page, "reports");
  for (const [button, extension] of [
    ["Export CSV", ".csv"],
    ["Export Excel", ".xlsx"],
    ["Generate PDF", ".pdf"],
  ]) {
    const event = page.waitForEvent("download");
    await page.getByRole("button", { name: button, exact: true }).click();
    const download = await event;
    expect(download.suggestedFilename()).toContain(extension);
    const location = await download.path();
    expect(fs.statSync(location).size).toBeGreaterThan(1000);
    await expect(
      page.getByRole("button", { name: button, exact: true }),
    ).toBeEnabled();
  }
});
test("CSV upload UI validates and activates, then restores original dataset", async ({
  page,
  request,
}) => {
  const ds = await (await request.get("/api/datasets")).json();
  const original = ds.find((d) => d.active).id;
  try {
    await open(page, "data");
    await page
      .locator("input[type=file]")
      .setInputFiles({
        name: "invalid.csv",
        mimeType: "text/csv",
        buffer: Buffer.from("Sales,Profit\n2,1"),
      });
    await expect(page.locator(".error-banner")).toContainText(
      "Required columns are missing",
    );
    const data = fs.readFileSync(path.resolve("../data/superstore_sales.csv"));
    await page
      .locator("input[type=file]")
      .setInputFiles({
        name: "SalesVision UI test.csv",
        mimeType: "text/csv",
        buffer: data,
      });
    await expect(page.locator(".validation-result")).toContainText(
      "9,994 valid records",
    );
    await page
      .getByRole("button", { name: "Import & activate dataset", exact: true })
      .click();
    await expect(page.locator(".dataset-row.selected")).toContainText(
      "SalesVision UI test.csv",
    );
    await expect(page.locator(".dataset-row.selected")).toContainText(
      "9,994 records",
    );
  } finally {
    await request.post(`/api/datasets/${original}/activate`);
  }
});
test("settings persist and command search navigates", async ({ page }) => {
  await open(page, "settings");
  await page.getByLabel("Display name", { exact: true }).fill("Demo Analyst");
  await page
    .getByRole("button", { name: "Save preferences", exact: true })
    .click();
  await expect(page.locator(".profile")).toContainText("Demo Analyst");
  await page.reload();
  await expect(page.locator(".profile")).toContainText("Demo Analyst");
  await page.locator(".global-search").click();
  await page.getByPlaceholder("Find a page or product…").fill("Regional");
  await page
    .locator(".command-results")
    .getByRole("button", { name: "Regional Performance", exact: true })
    .click();
  await expect(page.locator("h1")).toHaveText("Regional Performance");
});
test("mobile navigation and charts fit without horizontal page overflow", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await open(page);
  expect(await page.evaluate(() => document.body.scrollWidth)).toBe(390);
  await page.getByLabel("Toggle navigation", { exact: true }).click();
  await page
    .locator(".sidebar nav")
    .getByRole("button", { name: "Reports & Export", exact: true })
    .click();
  await expect(page.locator("h1")).toHaveText("Reports & Export");
  expect(await page.evaluate(() => document.body.scrollWidth)).toBe(390);
});
