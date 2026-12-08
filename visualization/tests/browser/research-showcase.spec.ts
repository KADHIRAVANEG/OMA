import { expect, test } from "@playwright/test";

test("research homepage guides readers into each 3D path", async ({ page }) => {
  await page.goto("/");
  await expect(
    page.getByRole("heading", {
      name: "What belongs on an optical motherboard?",
    }),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: /Read the benchmark method/ }),
  ).toHaveAttribute("href", /docs\/research\/matched-link\.md$/);
  await page.getByRole("button", { name: "Open Pi carrier view" }).click();
  await expect(
    page.getByText(/Raspberry Pi Compute Module 5 carrier proposal/),
  ).toBeVisible();
  await expect(page.locator(".blender-gallery")).toHaveJSProperty("open", true);
  await expect(
    page.getByRole("link", { name: "Download GLB" }),
  ).toHaveAttribute("href", /oma-cm5-carrier\.glb$/);
  await page.getByRole("button", { name: "Open original OMA view" }).click();
  await expect(
    page.getByRole("group", { name: "Original model layers" }),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Download GLB" }),
  ).toHaveAttribute("href", /oma-exploded\.glb$/);
});

test("mobile research page fits the screen and opens the workbench", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "The Raspberry Pi carrier" }),
  ).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.getByRole("button", { name: "Open the 3D workbench" }).click();
  await expect(page.locator("#research-workbench")).toBeFocused();
  await expect(
    page.getByRole("navigation", { name: "Workbench sections" }),
  ).toBeInViewport();
});
