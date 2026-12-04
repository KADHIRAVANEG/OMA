import { Part } from "./Parts";
export function OpticalTransceiver() {
  return (
    <group>
      <Part size={[14, 2, 18]} color="#244b44" />
      <Part position={[0, 3, 0]} size={[12, 4, 14]} color="#a0a9ac" />
      <Part position={[0, 5.2, 0]} size={[8, 0.7, 10]} color="#536970" />
      {[-3, 3].map((z) => (
        <mesh key={z} rotation={[0, 0, Math.PI / 2]} position={[7, 2, z]}>
          <cylinderGeometry args={[1.2, 1.2, 4, 12]} />
          <meshStandardMaterial
            color="#57c7cb"
            metalness={0.5}
            roughness={0.25}
          />
        </mesh>
      ))}
      <Part position={[-6, 2, 0]} size={[2, 1, 12]} color="#bfa370" />
    </group>
  );
}
