import { useMemo } from "react";
import { opticalLinks } from "../data/opticalLinks";
import { colors, layerHeight } from "../data/architecture";
import { useArchitecture } from "../hooks/useArchitecture";
import { roundedRoute } from "../lib/routing";
import type { Vec3 } from "../types";
function Trace({
  points,
  color,
  radius = 0.35,
}: {
  points: Vec3[];
  color: string;
  radius?: number;
}) {
  const curve = useMemo(() => roundedRoute(points, 3), [points]);
  return (
    <mesh>
      <tubeGeometry args={[curve, 40, radius, 4, false]} />
      <meshStandardMaterial color={color} roughness={0.6} metalness={0.5} />
    </mesh>
  );
}
const powers: Vec3[][] = [
  [
    [111, 0, -78],
    [95, 0, -78],
    [95, 0, -126],
    [-87, 0, -126],
    [-87, 0, -65],
  ],
  [
    [-87, 0, -65],
    [-65, 0, -65],
    [-65, 0, -62],
    [-28, 0, -62],
  ],
  [
    [-87, 0, -65],
    [-64, 0, -65],
    [-64, 0, 50],
    [-28, 0, 50],
  ],
  [
    [95, 0, -78],
    [95, 0, -54],
    [69, 0, -54],
  ],
  [
    [95, 0, -78],
    [95, 0, 116],
    [38, 0, 116],
  ],
];
const controls: Vec3[][] = [
  [
    [56, 0, 51],
    [95, 0, 51],
    [95, 0, -117],
    [-28, 0, -117],
    [-28, 0, -62],
  ],
  [
    [56, 0, 51],
    [56, 0, 74],
    [38, 0, 74],
    [38, 0, 116],
  ],
  [
    [56, 0, 51],
    [56, 0, 100],
    [-28, 0, 100],
    [-28, 0, 50],
  ],
];
export function ElectricalTraces() {
  const visible = useArchitecture((s) => s.visible);
  const explosion = useArchitecture((s) => s.explosion);
  const mode = useArchitecture((s) => s.mode);
  return (
    <group>
      {visible.power && (
        <group
          position={[0, layerHeight("power", explosion) + 0.8, 0]}
          name="electrical-power"
        >
          {powers.map((p, i) => (
            <Trace key={i} points={p} color={colors.power} radius={1.1} />
          ))}
        </group>
      )}
      {visible.signals && (
        <group
          position={[0, layerHeight("signals", explosion) + 0.8, 0]}
          name="electrical-control"
        >
          {controls.map((p, i) => (
            <Trace key={i} points={p} color={colors.control} />
          ))}
          {mode === "conventional" &&
            opticalLinks.flatMap((link) =>
              [-1, 1].map((offset) => (
                <Trace
                  key={`${link.id}-${offset}`}
                  points={link.points.map((p) => [
                    p[0] + offset * 0.7,
                    p[1],
                    p[2],
                  ])}
                  color="#c39971"
                  radius={0.45}
                />
              )),
            )}
        </group>
      )}
    </group>
  );
}
