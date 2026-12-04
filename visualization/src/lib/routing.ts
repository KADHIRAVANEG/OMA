import { CurvePath, LineCurve3, QuadraticBezierCurve3, Vector3 } from "three";
import type { Vec3 } from "../types";

/** Rounded polyline with tangent quadratic bends. Radius is a requested trim
 * distance, clamped to 45% of adjacent segments. It is not an optical bend-loss solver. */
export function roundedRoute(
  points: Vec3[],
  radius: number,
): CurvePath<Vector3> {
  if (points.length < 2 || !Number.isFinite(radius) || radius <= 0)
    throw new Error("Route needs two points and a positive bend radius");
  if (points.some((p) => p.some((v) => !Number.isFinite(v))))
    throw new Error("Route coordinates must be finite");
  const vectors = points.map((p) => new Vector3(...p));
  const curve = new CurvePath<Vector3>();
  let previous = vectors[0]!;
  for (let i = 1; i < vectors.length - 1; i++) {
    const center = vectors[i]!;
    const incoming = vectors[i - 1]!.clone().sub(center);
    const outgoing = vectors[i + 1]!.clone().sub(center);
    if (incoming.length() === 0 || outgoing.length() === 0)
      throw new Error("Duplicate route point");
    const trim = Math.min(
      radius,
      incoming.length() * 0.45,
      outgoing.length() * 0.45,
    );
    const entry = center.clone().add(incoming.normalize().multiplyScalar(trim));
    const exit = center.clone().add(outgoing.normalize().multiplyScalar(trim));
    curve.add(new LineCurve3(previous, entry));
    curve.add(new QuadraticBezierCurve3(entry, center, exit));
    previous = exit;
  }
  const end = vectors.at(-1)!;
  if (end.equals(previous)) throw new Error("Duplicate route endpoint");
  curve.add(new LineCurve3(previous, end));
  return curve;
}

export function pulsePosition(
  curve: CurvePath<Vector3>,
  phase: number,
  reverse = false,
): Vector3 {
  const t = ((phase % 1) + 1) % 1;
  return curve.getPointAt(reverse ? 1 - t : t);
}
