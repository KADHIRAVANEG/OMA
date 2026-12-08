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
  await page.getByRole("button", { name: "Hide Blender 3D model" }).click();
  await expect(gallery.locator(".blender-model-viewer")).toHaveCount(0);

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
