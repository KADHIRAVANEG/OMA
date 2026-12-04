import { useEffect, useRef, type ComponentRef } from "react";
import { OrbitControls } from "@react-three/drei";
import { useThree } from "@react-three/fiber";
import { useArchitecture } from "../hooks/useArchitecture";
import { PerspectiveCamera } from "three";
import { fitBoardCamera } from "../lib/cameraFraming";
import type { Vec3 } from "../types";
export function CameraControls() {
  const ref = useRef<ComponentRef<typeof OrbitControls>>(null);
  const camera = useThree((s) => s.camera);
  const size = useThree((s) => s.size);
  const board = useArchitecture((s) => s.board);
  const preset = useArchitecture((s) => s.cameraPreset),
    revision = useArchitecture((s) => s.cameraRevision);
  const explosion = useArchitecture((s) => s.explosion);
  const set = useArchitecture((s) => s.set);
  useEffect(() => {
    const state = useArchitecture.getState();
    const positions: Record<string, Vec3> = {
      isometric: [350, 330, 400],
      reset: [350, 330, 400],
      top: [0, 570, 0.01],
      side: [490, 60, 0],
    };
    if (preset === "saved" && state.savedCamera) {
      camera.position.set(...state.savedCamera.position);
      ref.current?.target.set(...state.savedCamera.target);
      ref.current?.update();
      return;
    }
    if (!(camera instanceof PerspectiveCamera)) return;
    const currentTarget = ref.current?.target;
    const direction: Vec3 =
      preset === "fit" && currentTarget
        ? [
            camera.position.x - currentTarget.x,
            camera.position.y - currentTarget.y,
            camera.position.z - currentTarget.z,
          ]
        : (positions[preset] ?? positions.isometric!);
    const framing = fitBoardCamera(
      board,
      explosion,
      camera.fov,
      size.width / Math.max(1, size.height),
      direction,
    );
    camera.position.set(...framing.position);
    ref.current?.target.set(...framing.target);
    ref.current?.update();
  }, [preset, revision, camera, size.width, size.height, board, explosion]);
  useEffect(() => {
    const save = () => {
      const position: Vec3 = [
        camera.position.x,
        camera.position.y,
        camera.position.z,
      ];
      const t = ref.current?.target;
      if (t) set({ savedCamera: { position, target: [t.x, t.y, t.z] } });
    };
    window.addEventListener("oma-save-camera", save);
    return () => window.removeEventListener("oma-save-camera", save);
  }, [camera, set]);
  return (
    <OrbitControls
      ref={ref}
      makeDefault
      enableDamping
      dampingFactor={0.08}
      minDistance={120}
      maxDistance={2400}
      maxPolarAngle={Math.PI * 0.93}
    />
  );
}
