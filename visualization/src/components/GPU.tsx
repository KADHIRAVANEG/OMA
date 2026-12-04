import { Part, RepeatedParts } from "./Parts";
import type { Vec3 } from "../types";
const fins: Vec3[] = Array.from({ length: 23 }, (_, i) => [
  -41 + i * 3.7,
  13,
  0,
]);
export function GPU() {
  return (
    <group>
      <Part size={[96, 2, 53]} color="#25493f" />
      <Part position={[0, 3, 0]} size={[36, 3, 34]} color="#8d999b" />
      <Part position={[0, 5, 0]} size={[89, 2, 45]} color="#53616b" />
      <RepeatedParts positions={fins} size={[1.2, 14, 42]} color="#66757e" />
      <Part position={[-43, 4, 0]} size={[3, 5, 48]} color="#323b40" />
      <Part position={[43, 4, 0]} size={[3, 5, 48]} color="#323b40" />
      <RepeatedParts
        positions={Array.from({ length: 12 }, (_, i) => [-40 + i * 7, 0, 25])}
        size={[3, 1, 2]}
        color="#c2a36a"
      />
    </group>
  );
}
