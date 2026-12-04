import { useMemo } from "react";
import { Part } from "./Parts";
import { DoubleSide, Path, Shape } from "three";
import { useArchitecture } from "../hooks/useArchitecture";
import { layers, layerHeight } from "../data/architecture";
export function MotherboardPCB() {
  const widthMm = 244,
    depthMm = 305;
  const visible = useArchitecture((s) => s.visible);
  const explosion = useArchitecture((s) => s.explosion);
  const shape = useMemo(() => {
    const s = new Shape();
    const w = widthMm / 2,
      d = depthMm / 2,
      r = 3;
    s.moveTo(-w + r, -d);
    s.lineTo(w - r, -d);
    s.quadraticCurveTo(w, -d, w, -d + r);
    s.lineTo(w, d - r);
    s.quadraticCurveTo(w, d, w - r, d);
    s.lineTo(-w + r, d);
    s.quadraticCurveTo(-w, d, -w, d - r);
    s.lineTo(-w, -d + r);
    s.quadraticCurveTo(-w, -d, -w + r, -d);
    for (const x of [-w + 8, w - 8])
      for (const z of [-d + 8, 0, d - 8]) {
        const hole = new Path();
        hole.absarc(x, z, 2, 0, Math.PI * 2, true);
        s.holes.push(hole);
      }
    return s;
  }, [widthMm, depthMm]);
  return (
    <group>
      {layers
        .filter((l) => visible[l.id])
        .map((l) => (
          <group
            key={l.id}
            position={[0, layerHeight(l.id, explosion), 0]}
            name={`layer-${l.id}`}
          >
            <mesh rotation={[-Math.PI / 2, 0, 0]}>
              <extrudeGeometry
                args={[
                  shape,
                  { depth: 0.32, bevelEnabled: false, curveSegments: 8 },
                ]}
              />
              <meshStandardMaterial
                color={
                  l.id === "components"
                    ? "#205449"
                    : l.id === "ground"
                      ? "#697778"
                      : l.id === "power"
                        ? "#98774a"
                        : "#1b493f"
                }
                metalness={l.id === "ground" ? 0.6 : 0.25}
                roughness={0.72}
                side={DoubleSide}
                transparent={l.id !== "bottom"}
                opacity={
                  l.id === "bottom"
                    ? 1
                    : l.id === "components"
                      ? explosion > 0.05
                        ? 0.16
                        : 0.32
                      : 0.1
                }
                depthWrite={l.id === "bottom"}
              />
            </mesh>
            {[-1, 1].map((sign) => (
              <group key={sign}>
                <Part
                  position={[0, 0.1, sign * (depthMm / 2 - 0.5)]}
                  size={[widthMm - 6, 0.35, 0.65]}
                  color="#568b7b"
                />
                <Part
                  position={[sign * (widthMm / 2 - 0.5), 0.1, 0]}
                  size={[0.65, 0.35, depthMm - 6]}
                  color="#568b7b"
                />
              </group>
            ))}
            {[-widthMm / 2 + 8, widthMm / 2 - 8].flatMap((x) =>
              [-depthMm / 2 + 8, 0, depthMm / 2 - 8].map((z) => (
                <mesh
                  key={`${x}-${z}`}
                  position={[x, 0.4, z]}
                  rotation={[-Math.PI / 2, 0, 0]}
                >
                  <ringGeometry args={[2, 3.4, 20]} />
                  <meshStandardMaterial
                    color="#bfaf75"
                    metalness={0.75}
                    roughness={0.5}
                  />
                </mesh>
              )),
            )}
          </group>
        ))}
    </group>
  );
}
