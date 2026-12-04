import { Part, RepeatedParts } from "./Parts";
import type { Vec3 } from "../types";
const chips: Vec3[] = Array.from({ length: 8 }, (_, i) => [
  1.7,
  16,
  -43 + i * 12,
]);
export function Memory() {
  return (
    <group>
      {[-12, -4, 4, 12].map((x) => (
        <group key={x} position={[x, 0, 0]}>
          <Part position={[0, 2, 0]} size={[4, 5, 114]} color="#b3b6a5" />
          <Part position={[0, 17, 0]} size={[1.3, 27, 108]} color="#28584a" />
          <RepeatedParts
            positions={chips}
            size={[2.2, 12, 9]}
            color="#262f34"
          />
          {[-57, 57].map((z) => (
            <Part
              key={z}
              position={[0, 5, z]}
              size={[5, 9, 3]}
              color="#bfc1ac"
            />
          ))}
        </group>
      ))}
    </group>
  );
}
