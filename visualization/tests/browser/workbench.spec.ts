import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";

test("3D workbench, controls, imports and mesh exports", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/");
  await expect(page.locator("canvas")).toBeVisible();
  await expect(
    page.locator(".scene-label").filter({ hasText: /^CPU$/ }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Components", exact: true }).click();
  await page.getByLabel("Component", { exact: true }).selectOption("cpu");
  await expect(
    page.getByRole("heading", { name: "Processor package", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Layers", exact: true }).click();
  await page.getByRole("button", { name: "Exploded", exact: true }).click();
  await expect(page.locator("#explosion")).toHaveValue("1");
  await page.getByLabel("Show Optical fabric · L1").uncheck();
  await expect(page.getByLabel("Show Optical fabric · L1")).not.toBeChecked();
  await page.getByLabel("Show Optical fabric · L1").check();
  await page.getByRole("button", { name: "Fit board", exact: true }).click();
  for (const name of ["Top", "Side", "Isometric"])
    await page.getByRole("button", { name, exact: true }).click();
  await page.getByRole("button", { name: "Save view", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "Restore", exact: true }),
  ).toBeEnabled();
  await page.getByRole("button", { name: "Conventional", exact: true }).click();
  await expect(
    page.getByText("Selected copper routes", { exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "OMA optical", exact: true }).click();
  await page.getByRole("button", { name: "Components", exact: true }).click();
  await page.getByLabel("Component", { exact: true }).selectOption("memory");
  await expect(
    page.getByRole("heading", { name: "Memory subsystem", exact: true }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Processor → memory bridge", exact: true })
    .click();
  await expect(
    page.getByText("No matching data", { exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Simulation", exact: true }).click();
  const file = await readFile("../results/short-optical.json");
  await page.locator("input[type=file]").setInputFiles({
    name: "result.json",
    mimeType: "application/json",
    buffer: file,
  });
  await expect(
    page.getByRole("status", { name: "Workbench status" }),
  ).toContainText("Loaded 1 simulated link");
  await page.getByRole("button", { name: "Components", exact: true }).click();
  await page.getByLabel("Component", { exact: true }).selectOption("cpu");
  await page
    .getByRole("button", { name: "Processor → accelerator", exact: true })
    .click();
  await expect(page.getByText("Model output", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Export", exact: true }).click();
  const glbDownload = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "3D model · GLB", exact: true })
    .click();
  const glb = await glbDownload;
  const path = await glb.path();
  expect(path).toBeTruthy();
  const data = await readFile(path!);
  expect(data.toString("utf8", 0, 4)).toBe("glTF");
  expect(data.byteLength).toBeGreaterThan(10000);
  const meshJson = JSON.parse(
    data.toString("utf8", 20, 20 + data.readUInt32LE(12)),
  );
  expect(meshJson.meshes.length).toBeGreaterThan(20);
  expect(
    meshJson.nodes.some(
      (n: { name?: string }) => n.name === "waveguide-cpu-gpu",
    ),
  ).toBe(true);
  expect(
    meshJson.meshes.some(
      (m: { primitives: { attributes: { POSITION?: number } }[] }) =>
        m.primitives[0]?.attributes.POSITION !== undefined,
    ),
  ).toBe(true);
  await page.getByRole("button", { name: "Export", exact: true }).click();
  const pngDownload = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "PNG screenshot", exact: true })
    .click();
  const png = await pngDownload;
  const pngData = await readFile((await png.path())!);
  expect(pngData.subarray(1, 4).toString()).toBe("PNG");
  expect(pngData.readUInt32BE(16)).toBeGreaterThan(300);
  await page.getByRole("button", { name: "Export", exact: true }).click();
  const hdDownload = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "High-resolution PNG", exact: true })
    .click();
  const hdData = await readFile((await (await hdDownload).path())!);
  expect(hdData.readUInt32BE(16)).toBeGreaterThan(pngData.readUInt32BE(16));
  await page.getByRole("button", { name: "Export", exact: true }).click();
  const configDownload = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "Architecture JSON", exact: true })
    .click();
  const config = JSON.parse(
    await readFile((await (await configDownload).path())!, "utf8"),
  );
  expect(config.status).toBe("conceptual_unvalidated");
  expect(config.opticalLinks).toHaveLength(4);
  expect(errors).toEqual([]);
});

test("mobile layout and keyboard inspection remain usable", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.locator("canvas")).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.getByRole("button", { name: "Components", exact: true }).click();
  await page.getByLabel("Component", { exact: true }).selectOption("storage");
  await expect(
    page.getByRole("heading", { name: "Storage endpoint", exact: true }),
  ).toBeVisible();
});

test("canvas picking, route animation, reduced motion and malformed imports", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Top", exact: true }).click();
  const label = page
    .locator(".scene-label")
    .filter({ hasText: /^Accelerator$/ });
  await expect(label).toBeVisible();
  await page.waitForTimeout(250);
  await label.scrollIntoViewIfNeeded();
  const box = await label.boundingBox();
  expect(box).toBeTruthy();
  await page.mouse.click(box!.x + box!.width / 2, box!.y + box!.height / 2);
  await expect(
    page.getByRole("heading", { name: "Accelerator module", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Data flow", exact: true }).click();
  await page.getByLabel("Logical data flow").selectOption("multi");
  await page.getByLabel("Reduced motion", { exact: true }).check();
  await expect(
    page.getByRole("button", { name: "Play", exact: true }),
  ).toBeDisabled();
  await page.getByLabel("Reduced motion", { exact: true }).uncheck();
  const before = await page.locator("canvas").screenshot();
  await page.getByRole("button", { name: "Play", exact: true }).click();
  await page.waitForTimeout(500);
  const after = await page.locator("canvas").screenshot();
  expect(before.equals(after)).toBe(false);
  await page.getByRole("button", { name: "Pause", exact: true }).click();
  await page.getByRole("button", { name: "Simulation", exact: true }).click();
  await page.locator("input[type=file]").setInputFiles({
    name: "bad.json",
    mimeType: "application/json",
    buffer: Buffer.from('{"schema_version":1,"links":[]}'),
  });
  await expect(
    page.getByRole("status", { name: "Workbench status" }),
  ).toContainText("Invalid simulation JSON");
  await expect(
    page.getByText("No results loaded", { exact: true }),
  ).toBeVisible();
});

test("WebGL failure preserves the inspector and controls", async ({ page }) => {
  await page.addInitScript(
    `const originalContext = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function(type, ...args) { return type === 'webgl2' ? null : originalContext.call(this, type, ...args); };`,
  );
  await page.goto("/");
  await expect(
    page.getByText(/3D view unavailable|WebGL is unavailable/),
  ).toBeVisible();
  await page.getByRole("button", { name: "Components", exact: true }).click();
  await page.getByLabel("Component", { exact: true }).selectOption("cpu");
  await expect(
    page.getByRole("heading", { name: "Processor package", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Components", exact: true }).click();
  await page.getByLabel("Component", { exact: true }).selectOption("memory");
  await expect(
    page.getByRole("heading", { name: "Memory subsystem", exact: true }),
  ).toBeVisible();
});

test("sections reveal only relevant controls and preserve the scene state", async ({
  page,
}) => {
  await page.goto("/");
  const nav = page.getByRole("navigation", { name: "Workbench sections" });
  await expect(
    nav.getByRole("button", { name: "Overview", exact: true }),
  ).toHaveAttribute("aria-current", "page");
  await expect(
    page.getByRole("heading", {
      name: "Explore the architecture",
      exact: true,
    }),
  ).toBeVisible();
  await expect(page.getByLabel("Logical data flow")).toHaveCount(0);
  await expect(
    page.getByRole("heading", { name: "Simulation data", exact: true }),
  ).toHaveCount(0);
  const canvas = await page.locator("canvas").elementHandle();
  await nav.getByRole("button", { name: "Layers", exact: true }).click();
  await page.getByRole("button", { name: "Exploded", exact: true }).click();
  await page.getByLabel("Show Optical fabric · L1").uncheck();
  await nav.getByRole("button", { name: "Data flow", exact: true }).click();
  await page.getByLabel("Logical data flow").selectOption("multi");
  await expect(page.getByLabel("Show Optical fabric · L1")).toHaveCount(0);
  await nav.getByRole("button", { name: "Layers", exact: true }).click();
  await expect(page.locator("#explosion")).toHaveValue("1");
  await expect(page.getByLabel("Show Optical fabric · L1")).not.toBeChecked();
  await nav.getByRole("button", { name: "Data flow", exact: true }).click();
  await expect(page.getByLabel("Logical data flow")).toHaveValue("multi");
  expect(
    await canvas!.evaluate((node) => node === document.querySelector("canvas")),
  ).toBe(true);
  await nav.getByRole("button", { name: "Settings", exact: true }).click();
  await expect(page.getByLabel("Board width (mm)")).toBeVisible();
  await expect(page.getByLabel("Logical data flow")).toHaveCount(0);
});
