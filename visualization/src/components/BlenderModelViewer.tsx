import {
  Component,
  Suspense,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { Bounds, OrbitControls, useGLTF } from "@react-three/drei";
import { Canvas } from "@react-three/fiber";
import { originalLayer, type ShowcaseLayer } from "../lib/showcaseLayers";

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

type Layer = ShowcaseLayer | "all";

function ShowcaseModel({
  modelUrl,
  layer,
}: {
  modelUrl: string;
  layer: Layer;
}) {
  const { scene } = useGLTF(modelUrl, false, false);
  const model = useMemo(() => scene.clone(true), [scene]);
  useEffect(() => {
    for (const part of model.children) {
      part.visible = layer === "all" || originalLayer(part.name) === layer;
    }
  }, [layer, model]);
  return <primitive object={model} dispose={null} />;
}

const layers = [
  ["all", "All layers"],
  ["optical", "Optical"],
  ["electrical", "Electrical"],
  ["components", "Components"],
] as const;

export default function BlenderModelViewer({
  modelUrl,
  layerControls,
}: {
  modelUrl: string;
  layerControls: boolean;
}) {
  const [layer, setLayer] = useState<Layer>("all");
  return (
    <div>
      {layerControls && (
        <div
          className="blender-gallery-actions"
          role="group"
          aria-label="Original model layers"
        >
          {layers.map(([id, label]) => (
            <button
              key={id}
              type="button"
              aria-pressed={layer === id}
              onClick={() => setLayer(id)}
            >
              {label}
            </button>
          ))}
        </div>
      )}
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
                <ShowcaseModel modelUrl={modelUrl} layer={layer} />
              </Bounds>
            </Suspense>
          </Canvas>
        </ModelBoundary>
      </div>
    </div>
  );
}
