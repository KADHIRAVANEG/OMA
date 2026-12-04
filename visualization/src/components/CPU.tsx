import { Part, RepeatedParts } from "./Parts";
import type { Vec3 } from "../types";
const fins: Vec3[] = Array.from({ length: 17 }, (_, i) => [
  -20 + i * 2.5,
  18,
  0,
]);
export function CPU() {
  return (
    <group>
      <Part size={[54, 3, 54]} color="#b5b8ad" />
      <Part position={[0, 3, 0]} size={[47, 3, 47]} color="#24423b" />
      <Part position={[0, 6, 0]} size={[37, 3, 37]} color="#a9b1b3" />
      <Part position={[0, 9, 0]} size={[44, 3, 44]} color="#66747c" />
      <RepeatedParts positions={fins} size={[1.1, 17, 43]} color="#8a969c" />
      {[-23, 23].flatMap((x) =>
        [-23, 23].map((z) => (
          <mesh key={`${x}-${z}`} position={[x, 2, z]}>
            <cylinderGeometry args={[1.6, 1.6, 2, 12]} />
            <meshStandardMaterial
              color="#b5bab6"
              metalness={0.8}
              roughness={0.3}
            />
          </mesh>
        )),
      )}
    </group>
  );
}
