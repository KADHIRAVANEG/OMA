import { useMemo, useState } from "react";
import { Quaternion, Vector3 } from "three";
import { useArchitecture } from "../hooks/useArchitecture";
import { roundedRoute } from "../lib/routing";
import { layerHeight } from "../data/architecture";
import { DataFlowAnimation } from "./DataFlowAnimation";
import type { OpticalLink } from "../types";
export function OpticalWaveguide({ link }: { link: OpticalLink }) {
  const [hovered, setHovered] = useState(false);
  const radius = useArchitecture((s) => s.board.bendRadiusMm);
  const clearance = useArchitecture((s) => s.board.clearanceMm);
  const explosion = useArchitecture((s) => s.explosion);
  const flow = useArchitecture((s) => s.flow);
  const color = useArchitecture((s) => s.wavelength);
  const selected = useArchitecture((s) => s.selected === link.id);
  const select = useArchitecture((s) => s.select);
  const active = useArchitecture((s) => s.activeLinks.includes(link.id));
  const curve = useMemo(
    () => roundedRoute(link.points, radius),
    [link.points, radius],
  );
  const lit = active && link.flowModes.includes(flow);
  const direction = useMemo(
    () =>
      new Quaternion().setFromUnitVectors(
        new Vector3(0, 1, 0),
        curve.getTangentAt(0.78),
      ),
    [curve],
  );
  return (
    <group
      position={[0, layerHeight(link.layer, explosion) + 1.8, 0]}
      name={`waveguide-${link.id}`}
    >
      <mesh
        onClick={(e) => {
          e.stopPropagation();
          select(link.id);
        }}
        onPointerOver={(e) => {
          e.stopPropagation();
          setHovered(true);
        }}
        onPointerOut={() => setHovered(false)}
      >
        <tubeGeometry
          args={[curve, 80, selected || hovered ? 1.05 : 0.8, 6, false]}
        />
        <meshStandardMaterial
          color={lit ? color : "#42787c"}
          emissive={lit ? color : "#000000"}
          emissiveIntensity={lit ? 0.65 : 0.1}
          roughness={0.35}
          metalness={0.35}
        />
      </mesh>
      {selected && (
        <mesh>
          <tubeGeometry args={[curve, 80, clearance, 5, false]} />
          <meshBasicMaterial
            color="#5fd2de"
            wireframe
            transparent
            opacity={0.15}
          />
        </mesh>
      )}
      {lit && <DataFlowAnimation curve={curve} color={color} />}
      {[link.points[0], link.points.at(-1)].map(
        (p, i) =>
          p && (
            <mesh key={i} position={p}>
              <cylinderGeometry args={[1.6, 1.6, 1.2, 12]} />
              <meshStandardMaterial
                color="#a7d8d7"
                metalness={0.6}
                roughness={0.3}
              />
            </mesh>
          ),
      )}
      {/* Tangent marker points in the configured source-to-destination direction. */}
      <mesh position={curve.getPointAt(0.78)} quaternion={direction}>
        <coneGeometry args={[1.6, 4, 8]} />
        <meshBasicMaterial color={lit ? color : "#699296"} />
      </mesh>
    </group>
  );
}
