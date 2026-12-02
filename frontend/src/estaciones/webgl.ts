let disponible: boolean | undefined;

export function admiteMapa() {
  if (disponible === undefined) {
    try {
      const gl = document.createElement("canvas").getContext("webgl2");
      disponible = gl !== null;
      gl?.getExtension("WEBGL_lose_context")?.loseContext();
    } catch {
      disponible = false;
    }
  }
  return disponible;
}
