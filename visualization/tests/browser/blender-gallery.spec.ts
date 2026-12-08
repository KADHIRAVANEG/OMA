import { expect, test } from "@playwright/test";

test("shows the two conceptual Blender figures in Overview", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByText("Blender research figures", { exact: true }).click();
  await expect(
    page.getByText("Neither is a measurement", { exact: false }),
  ).toBeVisible();
  const gallery = page.locator(".blender-gallery");
  const downloadedModel = page.waitForResponse((response) =>
    response.url().endsWith("/figures/oma-exploded.glb"),
  );
  await page.getByRole("button", { name: "Open Blender 3D model" }).click();
  await expect(gallery.locator(".blender-model-viewer canvas")).toBeVisible();
  const model = await downloadedModel;
  expect(model.ok()).toBe(true);
  expect((await model.body()).subarray(0, 4).toString()).toBe("glTF");
  const layers = page.getByRole("group", { name: "Original model layers" });
  const optical = layers.getByRole("button", { name: "Optical", exact: true });
  await optical.click();
  await expect(optical).toHaveAttribute("aria-pressed", "true");
  const all = layers.getByRole("button", { name: "All layers" });
  await all.click();
  await expect(all).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: "Hide Blender 3D model" }).click();
  await expect(gallery.locator(".blender-model-viewer")).toHaveCount(0);

  const carrierRequest = page.waitForResponse((response) =>
    response.url().endsWith("/figures/oma-cm5-carrier.glb"),
  );
  await page.getByRole("button", { name: "Open Raspberry Pi carrier" }).click();
  await expect(
    gallery.getByText("Raspberry Pi Compute Module 5 carrier proposal.", {
      exact: false,
    }),
  ).toBeVisible();
  await expect(gallery.locator(".blender-model-viewer canvas")).toBeVisible();
  const carrier = await carrierRequest;
  expect(carrier.ok()).toBe(true);
  expect((await carrier.body()).subarray(0, 4).toString()).toBe("glTF");
  await page.getByRole("button", { name: "Hide Raspberry Pi carrier" }).click();

  const images = gallery.getByRole("img");
  await expect(images).toHaveCount(2);
  for (const image of await images.all()) {
    await image.scrollIntoViewIfNeeded();
    await expect
      .poll(() =>
        image.evaluate((element) => (element as HTMLImageElement).naturalWidth),
      )
      .toBe(1600);
  }
});
