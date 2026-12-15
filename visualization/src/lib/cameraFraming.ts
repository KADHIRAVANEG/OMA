import { Vector3 } from "three";
import type { BoardConfig, Vec3 } from "../types";

/** Fit the projected board envelope, separated layers and tallest component.
 * Both horizontal and vertical fields of view constrain framing. */
export function fitBoardCamera(
  board: BoardConfig,
  explosion: number,
  fovDegrees: number,
  aspect: number,
  direction: Vec3,
) {
  const bottom = -3 - 39 * explosion;
  const top = 48 + 39 * explosion;
  const target: Vec3 = [0, (bottom + top) / 2, 0];
  const radius = Math.hypot(
    board.widthMm / 2 + 5,
    board.depthMm / 2 + 5,
    (top - bottom) / 2,
  );
  const vertical = (fovDegrees * Math.PI) / 360;
  const horizontal = Math.atan(Math.tan(vertical) * Math.max(0.1, aspect));
  const offset = new Vector3(...direction);
  if (offset.lengthSq() < 0.001) offset.set(350, 330, 400);
  offset.normalize();
  const right = new Vector3()
    .crossVectors(new Vector3(0, 1, 0), offset)
    .normalize();
  if (right.lengthSq() < 0.001) right.set(1, 0, 0);
  const up = new Vector3().crossVectors(offset, right).normalize();
  // Fit the actual projected envelope, rather than an oversized enclosing sphere.
  // Reserve 18% of each half-viewport for annotations and safe orbit framing.
  let distance = 0;
  for (const x of [-board.widthMm / 2 - 5, board.widthMm / 2 + 5])
    for (const z of [-board.depthMm / 2 - 5, board.depthMm / 2 + 5])
      for (const y of [bottom, top]) {
        const corner = new Vector3(x, y - target[1], z);
        const depth = corner.dot(offset);
        distance = Math.max(
          distance,
          depth + Math.abs(corner.dot(right)) / (Math.tan(horizontal) * 0.82),
          depth + Math.abs(corner.dot(up)) / (Math.tan(vertical) * 0.82),
        );
      }
  const position = offset
    .normalize()
    .multiplyScalar(distance)
    .add(new Vector3(...target));
  return {
    position: [position.x, position.y, position.z] as Vec3,
    target,
    distance,
    radius,
  };
}
