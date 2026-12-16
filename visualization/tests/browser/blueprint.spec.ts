import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";

test("dedicated blue 2D blueprint section preserves original PDF", async ({
  page,
}) => {
  await page.goto("/");
  const canvas = await page.locator("canvas").elementHandle();
  await page.getByRole("button", { name: "Blueprint", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Raspberry Pi + OMA blueprint" }),
  ).toBeVisible();
  const drawing = page.getByRole("img", { name: /Blue 2D blueprint/ });
  await expect(drawing).toBeVisible();
  await expect(drawing).toHaveAttribute("src", /oma-pi-board-top.svg$/);
  expect(
    await drawing.evaluate(
      (img) =>
        img instanceof HTMLImageElement && img.complete && img.naturalWidth > 0,
    ),
  ).toBe(true);
  expect(
    await page
      .locator(".blueprint-paper")
      .evaluate((el) => getComputedStyle(el).backgroundColor),
  ).toBe("rgb(16, 63, 119)");
  await expect(page.locator("main.viewport-column")).toBeHidden();
  await page
    .getByRole("button", { name: "Zoom in blueprint", exact: true })
    .click();
  await expect(page.locator(".blueprint-zoom output")).toHaveText("125%");
  await page.getByRole("button", { name: "Fit sheet", exact: true }).click();
  await page.getByLabel("Drawing sheet", { exact: true }).selectOption("5");
  await expect(drawing).toHaveAttribute("src", /sheet-2.svg$/);
  await expect(
    page.getByText("Sheet 5 / 5 · Dimensions & mounting holes", {
      exact: true,
    }),
  ).toBeVisible();
  await page.getByLabel("Drawing sheet", { exact: true }).selectOption("2");
  await expect(drawing).toHaveAttribute("src", /oma-pi-board-isometric.svg$/);
  await expect(drawing).toBeVisible();
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download original PDF" }).click();
  const download = await downloadPromise;
  const actual = await readFile((await download.path())!);
  const original = await readFile(
    "../docs/mechanical/OMA-CM5-R2-PRINT-BLUEPRINT.pdf",
  );
  expect(actual.equals(original)).toBe(true);
  await page.getByRole("button", { name: "Overview", exact: true }).click();
  expect(
    await canvas!.evaluate((node) => node === document.querySelector("canvas")),
  ).toBe(true);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("button", { name: "Blueprint", exact: true }).click();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await expect(drawing).toBeVisible();
});

test("blueprint review desk fits on desktop and pans on mobile", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 960 });
  await page.goto("/");
  await page.getByRole("button", { name: "Blueprint", exact: true }).click();
  const drawing = page.getByRole("img", { name: /Blue 2D blueprint/ });
  await drawing.evaluate((image) => (image as HTMLImageElement).decode());
  await expect(
    page.getByRole("heading", { name: "Connection key", exact: true }),
  ).toBeVisible();
  await expect(page.locator(".blueprint-notes li")).toHaveCount(5);
  await expect
    .poll(async () =>
      page.locator(".blueprint-canvas").evaluate((element) => {
        const paper = element
          .querySelector(".blueprint-paper")!
          .getBoundingClientRect();
        const stage = element.getBoundingClientRect();
        return (
          paper.top >= stage.top &&
          paper.bottom <= stage.bottom + 1 &&
          paper.left >= stage.left &&
          paper.right <= stage.right + 1
        );
      }),
    )
    .toBe(true);
  const downloaded = page.waitForEvent("download");
  await page
    .getByRole("link", { name: "Download current SVG", exact: true })
    .click();
  const download = await downloaded;
  expect(
    (await readFile((await download.path())!)).equals(
      await readFile("public/blueprints/oma-pi-board-top.svg"),
    ),
  ).toBe(true);
  await page.setViewportSize({ width: 390, height: 844 });
  await expect
    .poll(async () =>
      page
        .locator(".blueprint-canvas")
        .evaluate((element) => element.scrollWidth > element.clientWidth),
    )
    .toBe(true);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page
    .getByRole("heading", { name: "Connection key", exact: true })
    .scrollIntoViewIfNeeded();
  await expect(
    page.getByRole("heading", { name: "Connection key", exact: true }),
  ).toBeVisible();
});

test("failed blueprint loads can recover without losing the workspace", async ({
  page,
}) => {
  await page.route("**/blueprints/oma-pi-board-top.svg", (route) =>
    route.abort(),
  );
  await page.goto("/");
  await page.getByRole("button", { name: "Blueprint", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("could not be loaded");
  await page.unroute("**/blueprints/oma-pi-board-top.svg");
  await page
    .getByRole("button", { name: "Retry drawing", exact: true })
    .click();
  await expect(
    page.getByRole("img", { name: /Blue 2D blueprint/ }),
  ).toBeVisible();
  await expect(page.getByRole("alert")).toHaveCount(0);
});

test("mobile recovery fits and sheet changes reset panning", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.route("**/blueprints/oma-pi-board-top.svg", (route) =>
    route.abort(),
  );
  await page.goto("/");
  await page.getByRole("button", { name: "Blueprint", exact: true }).click();
  const alert = page.getByRole("alert");
  await expect(alert).toBeVisible();
  const bounds = await alert.boundingBox();
  expect(bounds!.x).toBeGreaterThanOrEqual(0);
  expect(bounds!.x + bounds!.width).toBeLessThanOrEqual(390);
  await page.unroute("**/blueprints/oma-pi-board-top.svg");
  await page
    .getByRole("button", { name: "Retry drawing", exact: true })
    .click();
  await expect(
    page.getByRole("img", { name: /Blue 2D blueprint/ }),
  ).toBeVisible();
  await page.locator(".blueprint-canvas").evaluate((element) => {
    element.scrollLeft = 250;
  });
  await page.getByLabel("Drawing sheet", { exact: true }).selectOption("2");
  await expect
    .poll(() =>
      page
        .locator(".blueprint-canvas")
        .evaluate((element) => element.scrollLeft),
    )
    .toBe(0);
});
