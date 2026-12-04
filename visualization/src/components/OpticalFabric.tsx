import { opticalLinks } from "../data/opticalLinks";
import { useArchitecture } from "../hooks/useArchitecture";
import { OpticalWaveguide } from "./OpticalWaveguide";
import { layerHeight } from "../data/architecture";
export function OpticalFabric() {
  const visible = useArchitecture((s) => s.visible);
  const mode = useArchitecture((s) => s.mode);
  const explosion = useArchitecture((s) => s.explosion);
  if (mode !== "oma") return null;
  return (
    <group name="OCF-PRL">
      {opticalLinks
        .filter((l) => visible[l.layer])
        .map((link) => (
          <OpticalWaveguide key={link.id} link={link} />
        ))}
      {/* Endpoints on separate layers use illustrative vertical coupling columns. */}
      {opticalLinks
        .filter((l) => visible[l.layer] && visible.components)
        .flatMap((link) =>
          [link.points[0], link.points.at(-1)].map((p, i) => {
            if (!p) return null;
            const bottom = layerHeight(link.layer, explosion) + 1;
            const top = layerHeight("components", explosion) + 3;
            return (
              <mesh
                name="conceptual-vertical-coupler"
                key={`${link.id}-${i}`}
                position={[p[0], (top + bottom) / 2, p[2]]}
              >
                <cylinderGeometry
                  args={[0.7, 0.7, Math.max(0.1, top - bottom), 8]}
                />
                <meshStandardMaterial
                  color="#5d9fa1"
                  transparent
                  opacity={0.5}
                />
              </mesh>
            );
          }),
        )}
    </group>
  );
}
