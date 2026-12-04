import { expect, it } from "vitest";
import { PerspectiveCamera, Vector3 } from "three";
import { defaultBoard } from "../src/data/architecture";
import { fitBoardCamera } from "../src/lib/cameraFraming";

it("keeps the full board and exploded stack inside wide, short and mobile viewports", () => {
  for (const aspect of [0.6, 1, 2.8, 4])
    for (const explosion of [0, 1])
      for (const direction of [
        [350, 330, 400],
        [0, 570, 0.01],
        [490, 60, 0],
      ] as [number, number, number][]) {
        const fit = fitBoardCamera(
          defaultBoard,
          explosion,
          40,
          aspect,
          direction,
        );
        const camera = new PerspectiveCamera(40, aspect, 1, 3000);
        camera.position.set(...fit.position);
        camera.lookAt(...fit.target);
        camera.updateMatrixWorld();
        for (const x of [-122, 122])
          for (const z of [-152.5, 152.5])
            for (const y of [-3 - 39 * explosion, 48 + 39 * explosion]) {
              const projected = new Vector3(x, y, z).project(camera);
              expect(Math.abs(projected.x)).toBeLessThan(0.9);
              expect(Math.abs(projected.y)).toBeLessThan(0.9);
            }
      }
});
it("backs away for narrow viewports and larger boards", () => {
  const wide = fitBoardCamera(defaultBoard, 0, 40, 2, [1, 1, 1]);
  expect(
    fitBoardCamera(defaultBoard, 0, 40, 0.6, [1, 1, 1]).distance,
  ).toBeGreaterThan(wide.distance);
  expect(
    fitBoardCamera(
      { ...defaultBoard, widthMm: 280, depthMm: 340 },
      1,
      40,
      2,
      [1, 1, 1],
    ).distance,
  ).toBeGreaterThan(wide.distance);
});
