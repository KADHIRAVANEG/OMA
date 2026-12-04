import { useState } from "react";
import { Html } from "@react-three/drei";
import { components } from "../data/components";
import { useArchitecture } from "../hooks/useArchitecture";
import { layerHeight } from "../data/architecture";
import { CPU } from "./CPU";
import { GPU } from "./GPU";
import { Memory } from "./Memory";
import { OpticalTransceiver } from "./OpticalTransceiver";
import { Part, RepeatedParts } from "./Parts";
import type { BoardComponent, Vec3 } from "../types";
const inductors: Vec3[] = Array.from({ length: 7 }, (_, i) => [
  0,
  4,
  -32 + i * 10.5,
]);
function Assembly({ item }: { item: BoardComponent }) {
  const [hovered, setHovered] = useState(false);
  const selected = useArchitecture((s) => s.selected === item.id);
  const select = useArchitecture((s) => s.select);
  const labels = useArchitecture((s) => s.labels);
  const labelPortal = document.getElementById("oma-scene");
  return (
    <group
      position={item.position}
      name={item.id}
      onClick={(e) => {
        e.stopPropagation();
        select(item.id);
      }}
      onPointerOver={(e) => {
        e.stopPropagation();
        setHovered(true);
        document.body.style.cursor = "pointer";
      }}
      onPointerOut={() => {
        setHovered(false);
        document.body.style.cursor = "auto";
      }}
    >
      {item.kind === "cpu" ? (
        <CPU />
      ) : item.kind === "gpu" ? (
        <GPU />
      ) : item.kind === "memory" ? (
        <Memory />
      ) : item.kind === "eoi" ? (
        <OpticalTransceiver />
      ) : item.kind === "power" ? (
        <>
          <Part size={item.size} color="#293d39" />
          <RepeatedParts
            positions={inductors}
            size={[13, 10, 7]}
            color="#707879"
          />
        </>
      ) : item.kind === "storage" ? (
        <>
          <Part size={item.size} color="#24483e" />
          {[-15, 0, 15].map((z) => (
            <Part
              key={z}
              position={[0, 4, z]}
              size={[14, 3, 10]}
              color="#293136"
            />
          ))}
        </>
      ) : item.kind === "connector" ? (
        <>
          <Part
            position={[0, item.size[1] / 2, 0]}
            size={item.size}
            color="#9ca6a8"
          />
          <Part
            position={[0, item.size[1], 0]}
            size={[item.size[0] - 3, 1, item.size[2] - 5]}
            color="#384247"
          />
        </>
      ) : (
        <>
          <Part size={item.size} color="#a7aaa0" />
          <Part position={[0, 5, 0]} size={[23, 5, 23]} color="#37444c" />
        </>
      )}
      {(selected || hovered) && (
        <mesh position={[0, 1, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <ringGeometry
            args={[
              Math.max(item.size[0], item.size[2]) * 0.56,
              Math.max(item.size[0], item.size[2]) * 0.56 + 0.65,
              64,
            ]}
          />
          <meshBasicMaterial
            color={selected ? "#81e1e5" : "#c6dddd"}
            transparent
            opacity={0.75}
            depthWrite={false}
          />
        </mesh>
      )}
      {labels && labelPortal && !item.id.startsWith("eoi-") && (
        <Html
          portal={{ current: labelPortal }}
          center
          position={[0, item.kind === "cpu" ? 34 : item.size[1] + 11, 0]}
          distanceFactor={420}
          style={{ pointerEvents: "none" }}
        >
          <span className={`scene-label ${selected ? "selected" : ""}`}>
            {item.shortName}
          </span>
        </Html>
      )}
    </group>
  );
}
export function ComponentAssembly() {
  const visible = useArchitecture((s) => s.visible.components);
  const explosion = useArchitecture((s) => s.explosion);
  if (!visible) return null;
  return (
    <group position={[0, layerHeight("components", explosion) + 2, 0]}>
      {components.map((item) => (
        <Assembly key={item.id} item={item} />
      ))}
    </group>
  );
}
