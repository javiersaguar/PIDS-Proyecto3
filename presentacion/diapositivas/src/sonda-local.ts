// Se envía la dirección desde la lámina para que también funcione al abrir el HTML como fichero.
self.onmessage = async ({ data }: MessageEvent<string>) => {
  try {
    await fetch(data, { mode: "no-cors", cache: "no-store" });
    self.postMessage(true);
  } catch {
    self.postMessage(false);
  }
};
