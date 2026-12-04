import { Component, Suspense, useEffect, useRef, type ReactNode } from "react";
import { Canvas, useThree } from "@react-three/fiber";
import { AdaptiveDpr, Grid } from "@react-three/drei";
import { type Group } from "three";
import { useArchitecture } from "../hooks/useArchitecture";
import { MotherboardPCB } from "./MotherboardPCB";
import { ComponentAssembly } from "./ComponentAssembly";
import { OpticalFabric } from "./OpticalFabric";
import { ElectricalTraces } from "./ElectricalTraces";
import { CameraControls } from "./CameraControls";
import { capture, exportGLB } from "../lib/exports";

class SceneBoundary extends Component<
  { children: ReactNode },
  { error: boolean }
> {
  state = { error: false };
  static getDerivedStateFromError() {
    return { error: true };
  }
  render() {
    return this.state.error ? (
      <div className="canvas-fallback">
        <h2>3D view unavailable</h2>
        <p>
          WebGL could not initialize. Enable hardware acceleration or try a
          WebGL2-capable browser. Component details and JSON imports remain
          available.
        </p>
        <button onClick={() => window.location.reload()}>Retry view</button>
      </div>
    ) : (
      this.props.children
    );
  }
}
function SceneContent({ onStatus }: { onStatus: (message: string) => void }) {
  const model = useRef<Group>(null);
  const { gl, scene, camera } = useThree();
  const board = useArchitecture((s) => s.board);
  const quality = useArchitecture((s) => s.quality);
  useEffect(() => {
    const exportListener = (event: Event) => {
      const command = (event as CustomEvent<string>).detail;
      if (command === "glb" && !model.current) return;
      const operation =
        command === "glb"
          ? exportGLB(model.current!)
          : capture(gl, scene, camera, command === "png-hd");
      void operation
        .then(() => onStatus("Export saved to downloads."))
        .catch((error: unknown) =>
          onStatus(error instanceof Error ? error.message : "Export failed."),
        );
    };
    const lost = (event: Event) => {
      event.preventDefault();
      onStatus("WebGL context lost. Reload the view to recover.");
    };
    window.addEventListener("oma-export", exportListener);
    gl.domElement.addEventListener("webglcontextlost", lost);
    return () => {
      window.removeEventListener("oma-export", exportListener);
      gl.domElement.removeEventListener("webglcontextlost", lost);
    };
  }, [gl, scene, camera, onStatus]);
  return (
    <>
      <color attach="background" args={["#171e24"]} />
      <ambientLight intensity={1.2} />
      <hemisphereLight args={["#dceaf0", "#24352f", 1.6]} />
      <directionalLight position={[80, 280, 90]} intensity={3} />
      <directionalLight
        position={[-200, 100, -180]}
        intensity={1.7}
        color="#b0c7d7"
      />
      <group
        ref={model}
        name="OMA-conceptual-architecture"
        scale={[board.widthMm / 244, 1, board.depthMm / 305]}
      >
        {/* PCB receives default dimensions here; group scales components and routes together. */}
        <MotherboardPCB />
        <ComponentAssembly />
        <OpticalFabric />
        <ElectricalTraces />
      </group>
      <Grid
        position={[0, -67, 0]}
        args={[900, 900]}
        cellSize={25}
        sectionSize={100}
        cellColor="#2d3942"
        sectionColor="#3c4c57"
        fadeDistance={1050}
        infiniteGrid
      />
      <CameraControls />
      {quality === "adaptive" && <AdaptiveDpr pixelated />}
    </>
  );
}
export function MotherboardScene({
  onStatus,
}: {
  onStatus: (message: string) => void;
}) {
  const quality = useArchitecture((s) => s.quality);
  return (
    <SceneBoundary>
      <Canvas
        camera={{ position: [350, 330, 400], fov: 40, near: 1, far: 3000 }}
        dpr={quality === "low" ? 1 : quality === "high" ? 2 : [1, 1.7]}
        gl={{ antialias: quality !== "low", preserveDrawingBuffer: false }}
        fallback={
          <div className="canvas-fallback">
            WebGL is unavailable. Component inspection is still available.
          </div>
        }
        onPointerMissed={() => useArchitecture.getState().select(null)}
      >
        <Suspense fallback={null}>
          <SceneContent onStatus={onStatus} />
        </Suspense>
      </Canvas>
    </SceneBoundary>
  );
}
