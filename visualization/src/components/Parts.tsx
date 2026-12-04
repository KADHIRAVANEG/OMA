import { useLayoutEffect, useRef } from "react";
import {
  BoxGeometry,
  MeshStandardMaterial,
  Object3D,
  type InstancedMesh,
} from "three";
import type { Vec3 } from "../types";
const unitBox = new BoxGeometry(1, 1, 1);
const materialCache = new Map<string, MeshStandardMaterial>();
function materialFor(color: string, metalness: number, roughness: number) {
  const key = `${color}/${metalness}/${roughness}`;
  let material = materialCache.get(key);
  if (!material) {
    material = new MeshStandardMaterial({ color, metalness, roughness });
    materialCache.set(key, material);
  }
  return material;
}
export function Part({
  position = [0, 0, 0],
  size,
  color = "#394448",
  metalness = 0.45,
  roughness = 0.6,
}: {
  position?: Vec3;
  size: Vec3;
  color?: string;
  metalness?: number;
  roughness?: number;
}) {
  return (
    <mesh
      position={position}
      scale={size}
      geometry={unitBox}
      material={materialFor(color, metalness, roughness)}
      dispose={null}
    />
  );
}
export function RepeatedParts({
  positions,
  size,
  color,
}: {
  positions: Vec3[];
  size: Vec3;
  color: string;
}) {
  const ref = useRef<InstancedMesh>(null);
  useLayoutEffect(() => {
    if (!ref.current) return;
    const dummy = new Object3D();
    positions.forEach((position, index) => {
      dummy.position.set(...position);
      dummy.scale.set(...size);
      dummy.updateMatrix();
      ref.current!.setMatrixAt(index, dummy.matrix);
    });
    ref.current.instanceMatrix.needsUpdate = true;
    ref.current.computeBoundingSphere();
  }, [positions, size]);
  return (
    <instancedMesh
      ref={ref}
      args={[unitBox, materialFor(color, 0.65, 0.45), positions.length]}
      dispose={null}
    />
  );
}
