import * as PIXI from "pixi.js";
const options = { releaseUploadedImages: false, maxResolution: Number.POSITIVE_INFINITY };
const setTextureMemory = (next) => Object.assign(options, next);
const textureMemoryOptions = () => options;
const IMAGE_URL = /\.(png|webp|jpe?g|avif)(?:[?#].*)?$/i;
let standIn = null;
const placeholder = () => {
  if (!standIn) {
    standIn = document.createElement("canvas");
    standIn.width = standIn.height = 1;
  }
  return standIn;
};
const released = /* @__PURE__ */ new Map();
const checked = /* @__PURE__ */ new WeakSet();
const sighted = /* @__PURE__ */ new WeakMap();
const holdUntil = /* @__PURE__ */ new WeakMap();
const inflight = /* @__PURE__ */ new Map();
let frame = 0;
const isReleased = (source) => released.has(source);
const releasedStats = () => {
  let pixels = 0;
  for (const source of released.keys()) pixels += source.pixelWidth * source.pixelHeight;
  return { count: released.size, megabytes: Math.round(pixels * 4 / 1e6) };
};
const isBitmap = (resource) => typeof ImageBitmap !== "undefined" && resource instanceof ImageBitmap;
function consider(source) {
  if (checked.has(source) || source.destroyed) return;
  const resource = source.resource;
  const url = source.label;
  if (!isBitmap(resource) || !url || url.startsWith("data:") || !IMAGE_URL.test(url)) {
    checked.add(source);
    return;
  }
  if ((holdUntil.get(source) ?? 0) > frame) return;
  const seen = sighted.get(source);
  if (seen === void 0 || seen >= frame) {
    if (seen === void 0) sighted.set(source, frame);
    return;
  }
  checked.add(source);
  source.autoGarbageCollect = false;
  released.set(source, url);
  source.resource = placeholder();
  resource.close();
}
function rehydrate(source, { upload = false, holdFrames = 30 } = {}) {
  const url = released.get(source);
  if (!url) return Promise.resolve(!source.destroyed);
  const running = inflight.get(source);
  if (running) return running;
  const job = (async () => {
    try {
      const response = await fetch(url);
      if (!response.ok) throw new Error(`${response.status} ${url}`);
      const blob = await response.blob();
      const bitmap = source.alphaMode === "premultiplied-alpha" ? await createImageBitmap(blob, { premultiplyAlpha: "none" }) : await createImageBitmap(blob);
      if (source.destroyed || released.get(source) !== url) {
        bitmap.close();
        return false;
      }
      released.delete(source);
      checked.delete(source);
      sighted.delete(source);
      holdUntil.set(source, frame + holdFrames);
      source.resource = bitmap;
      if (upload) source.emit("update", source);
      return true;
    } catch (error) {
      console.error("[textureMemory] could not decode a released image again", url, error);
      return false;
    } finally {
      inflight.delete(source);
    }
  })();
  inflight.set(source, job);
  return job;
}
function startTextureMemory(app) {
  if (!options.releaseUploadedImages) return;
  const renderer = app.renderer;
  const textureSystem = renderer.texture;
  renderer.runners.postrender.add({
    postrender: () => {
      frame += 1;
      const list = textureSystem.managedTextures;
      for (let i = 0; i < list.length; i++) consider(list[i]);
    }
  });
  renderer.runners.contextChange.add({
    contextChange: () => {
      const all = [...released.keys()];
      Promise.all(all.map((source) => rehydrate(source, { upload: true }))).then((done) => {
        if (done.some((ok) => !ok)) location.reload();
      });
    }
  });
  globalThis.__TEXTURE_MEMORY__ = { releasedStats, options };
}
export {
  isReleased,
  rehydrate,
  releasedStats,
  setTextureMemory,
  startTextureMemory,
  textureMemoryOptions
};
