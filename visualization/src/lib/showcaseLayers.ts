export type ShowcaseLayer = "optical" | "electrical" | "components";

export function originalLayer(nodeName: string): ShowcaseLayer {
  const name = nodeName.toLowerCase().replace(/[_-]/g, " ");
  if (
    name.startsWith("photonic routing") ||
    name.startsWith("illustrative optical") ||
    name.startsWith("proposed processor accelerator optical") ||
    name.startsWith("other proposed routes")
  ) {
    return "optical";
  }
  if (name.startsWith("electrical ") || name.startsWith("power delivery ")) {
    return "electrical";
  }
  return "components";
}
