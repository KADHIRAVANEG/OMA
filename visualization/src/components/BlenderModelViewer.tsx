import { Component, Suspense, type ReactNode } from "react";
import { Bounds, OrbitControls, useGLTF } from "@react-three/drei";
import { Canvas } from "@react-three/fiber";

const modelUrl = import.meta.env.BASE_URL + "figures/oma-exploded.glb";

function Unavailable() {
  return (
    <p>
      3D preview unavailable. The illustrations and model download are still
      available.
    </p>
  );
}

class ModelBoundary extends Component<
  { children: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? <Unavailable /> : this.props.children;
  }
}

function ExplodedModel() {
  const { scene } = useGLTF(modelUrl, false, false);
  return <primitive object={scene} dispose={null} />;
}

export default function BlenderModelViewer() {
  return (
    <div
      className="blender-model-viewer"
      aria-label="Interactive Blender model"
    >
      <ModelBoundary>
        <Canvas
          dpr={[1, 1.5]}
          camera={{ position: [4, 3, 5], fov: 40 }}
          fallback={<Unavailable />}
        >
          <color attach="background" args={["#122132"]} />
          <ambientLight intensity={1.6} />
          <directionalLight intensity={2.8} position={[4, 8, 5]} />
          <hemisphereLight args={["#e1f6ff", "#4b4749", 1.5]} />
          <OrbitControls makeDefault enablePan={false} />
          <Suspense fallback={null}>
            <Bounds fit clip observe margin={1.2}>
              <ExplodedModel />
            </Bounds>
          </Suspense>
        </Canvas>
      </ModelBoundary>
    </div>
  );
}
