import {
  type Camera,
  type Object3D,
  type Scene,
  type WebGLRenderer,
  WebGLRenderTarget,
  Vector2,
  SRGBColorSpace,
} from "three";
import { useArchitecture } from "../hooks/useArchitecture";
import { components } from "../data/components";
import { opticalLinks } from "../data/opticalLinks";
import { layers } from "../data/architecture";
export function download(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export function exportConfiguration() {
  const s = useArchitecture.getState();
  download(
    new Blob(
      [
        JSON.stringify(
          {
            schema_version: 1,
            status: "conceptual_unvalidated",
            units: "mm",
            copyright: "© 2026 Kadhiravan EG. All Rights Reserved.",
            board: s.board,
            layers,
            visible: s.visible,
            explosion: s.explosion,
            mode: s.mode,
            flow: s.flow,
            wavelength: s.wavelength,
            activeLinks: s.activeLinks,
            components,
            opticalLinks,
            camera: s.savedCamera,
          },
          null,
          2,
        ),
      ],
      { type: "application/json" },
    ),
    "oma-architecture.json",
  );
}
export async function exportGLB(model: Object3D): Promise<void> {
  const { GLTFExporter } =
    await import("three/examples/jsm/exporters/GLTFExporter.js");
  model.updateWorldMatrix(true, true);
  const result = await new GLTFExporter().parseAsync(model, {
    binary: true,
    onlyVisible: true,
    trs: false,
  });
  if (!(result instanceof ArrayBuffer))
    throw new Error("GLB export did not produce a binary model");
  download(
    new Blob([result], { type: "model/gltf-binary" }),
    "oma-conceptual-architecture.glb",
  );
}
export function capture(
  renderer: WebGLRenderer,
  scene: Scene,
  camera: Camera,
  highRes: boolean,
): Promise<void> {
  // Offscreen render target avoids resizing the visible canvas or changing camera aspect.
  const size = renderer.getDrawingBufferSize(new Vector2());
  const scale = highRes ? Math.min(2, 4096 / Math.max(size.x, size.y)) : 1;
  const width = Math.max(1, Math.round(size.x * scale)),
    height = Math.max(1, Math.round(size.y * scale));
  const previous = renderer.getRenderTarget();
  const target = new WebGLRenderTarget(width, height);
  target.texture.colorSpace = SRGBColorSpace;
  try {
    renderer.setRenderTarget(target);
    renderer.render(scene, camera);
    const pixels = new Uint8Array(width * height * 4);
    renderer.readRenderTargetPixels(target, 0, 0, width, height, pixels);
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const context = canvas.getContext("2d");
    if (!context) throw new Error("PNG export requires Canvas 2D support");
    const flipped = new Uint8ClampedArray(pixels.length);
    for (let y = 0; y < height; y++)
      flipped.set(
        pixels.subarray(y * width * 4, (y + 1) * width * 4),
        (height - y - 1) * width * 4,
      );
    context.putImageData(new ImageData(flipped, width, height), 0, 0);
    return new Promise((resolve, reject) =>
      canvas.toBlob((blob) => {
        if (blob) {
          download(
            blob,
            highRes ? "oma-architecture-high-res.png" : "oma-architecture.png",
          );
          resolve();
        } else reject(new Error("PNG encoding failed"));
      }, "image/png"),
    );
  } finally {
    renderer.setRenderTarget(previous);
    target.dispose();
  }
}
