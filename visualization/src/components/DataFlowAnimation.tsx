import { useRef } from "react";
import { useFrame } from "@react-three/fiber";
import { type CurvePath, type Vector3, type Mesh } from "three";
import { useArchitecture } from "../hooks/useArchitecture";
import { pulsePosition } from "../lib/routing";
export function DataFlowAnimation({
  curve,
  color,
  reverse = false,
}: {
  curve: CurvePath<Vector3>;
  color: string;
  reverse?: boolean;
}) {
  const refs = useRef<(Mesh | null)[]>([]);
  const phase = useRef(0);
  const playing = useArchitecture((s) => s.playing);
  const speed = useArchitecture((s) => s.speed);
  const reduced = useArchitecture((s) => s.reducedMotion);
  useFrame((_, delta) => {
    if (playing && !reduced)
      phase.current += Math.min(delta, 0.1) * speed * 0.18;
    refs.current.forEach((mesh, i) => {
      if (mesh)
        mesh.position.copy(
          pulsePosition(curve, phase.current + i / 3, reverse),
        );
    });
  });
  return (
    <group name="logical-pulses">
      {[0, 1, 2].map((i) => (
        <mesh
          key={i}
          ref={(el) => {
            refs.current[i] = el;
          }}
          position={pulsePosition(curve, i / 3, reverse)}
        >
          <sphereGeometry args={[1.1, 10, 8]} />
          <meshBasicMaterial color={color} />
        </mesh>
      ))}
    </group>
  );
}
