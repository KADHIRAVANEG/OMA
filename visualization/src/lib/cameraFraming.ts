import { Vector3 } from "three";
import type { BoardConfig, Vec3 } from "../types";

/** Fit a sphere enclosing the board, separated layers and tallest component.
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
  const distance = (radius / Math.sin(Math.min(vertical, horizontal))) * 1.12;
  const offset = new Vector3(...direction);
  if (offset.lengthSq() < 0.001) offset.set(350, 330, 400);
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
