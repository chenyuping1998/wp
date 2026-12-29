/**
 * Verify the shipped audio (12-09 recorded circus set, design/audio-1209) without a DAW or network.
 *
 *   node design/check_audio.mjs        (pnpm build runs it)
 *
 * - static/assets/audio holds one folder only: circus1209 (the Medusa Gaze set was retired 12-09:
 *   57 files were byte-identical to Medusa Gaze, 14 were synthesized).
 * - audioManifest.ts lists every runtime file exactly once; every cue Sound.svelte asks for exists.
 * - WAV PCM 16-bit 32 kHz; stereo only where design/audio-1209 made it stereo; loops are whole 10 ms.
 * - no file name says medusa; design/audio-1209/sources.json has no synthesized layers.
 * - total ≤ 15 MB (13.9 MB at delivery; house-rules G10 phone memory is measured separately).
 */
import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const audioRoot = path.join(app, "static/assets/audio");
const runtime = path.join(audioRoot, "circus1209");
const MAX_BYTES = 15_000_000;
const RATE = 32000;

assert.deepEqual(
  fs.readdirSync(audioRoot).filter((n) => !n.startsWith(".")).sort(),
  ["circus1209"],
  "static/assets/audio must hold only circus1209 (old sets ship otherwise)",
);

const manifestSource = fs.readFileSync(path.join(app, "src/game/audioManifest.ts"), "utf8");
const manifest = Object.fromEntries(
  [...manifestSource.matchAll(/["']?([a-z0-9_]+)["']?\s*:\s*["']([^"']+\.(?:wav|ogg|mp3|m4a))["']/g)].map(
    (m) => [m[1], m[2]],
  ),
);
const files = fs.readdirSync(runtime).filter((f) => /\.(?:wav|ogg|mp3|m4a)$/i.test(f)).sort();
assert.deepEqual(files, Object.values(manifest).sort(), "Manifest must list every runtime file exactly once");
for (const f of files) assert.ok(!/medusa/i.test(f), `${f}: no medusa names`);

// every cue Sound.svelte can request
const sound = fs.readFileSync(path.join(app, "src/components/Sound.svelte"), "utf8");
const asked = new Set([
  ...[...sound.matchAll(/\bcue:\s*"([a-z0-9_]+)"/g)].map((m) => m[1]),
  ...[...sound.matchAll(/playCue\(\s*"([a-z0-9_]+)"/g)].map((m) => m[1]),
]);
// mapped but never fired (12-09 audit): MedusaBuyBonusButton is not mounted; 'peek' and 'plateBeam' are never broadcast
const DEAD = new Set(["sfx_buybonus_hover", "sfx_glasses_slide", "sfx_total_to_win"]);
const missing = [...asked].filter((c) => !manifest[c] && !DEAD.has(c));
assert.deepEqual(missing, [], `Sound.svelte asks for cues with no file: ${missing.join(", ")}`);

const sources = JSON.parse(fs.readFileSync(path.join(app, "design/audio-1209/sources.json"), "utf8"));
assert.deepEqual(sources.synthesized_layers ?? [], [], "sources.json: synthesized_layers must be empty");
const stereo = new Set((sources.stereo_files ?? []).map((f) => path.basename(f).replace(/\.wav$/, "") + ".wav"));

function wav(buffer, name) {
  assert.equal(buffer.toString("ascii", 0, 4), "RIFF", name);
  assert.equal(buffer.toString("ascii", 8, 12), "WAVE", name);
  let format;
  let data;
  for (let o = 12; o + 8 <= buffer.length; ) {
    const id = buffer.toString("ascii", o, o + 4);
    const size = buffer.readUInt32LE(o + 4);
    if (id === "fmt ")
      format = {
        tag: buffer.readUInt16LE(o + 8),
        channels: buffer.readUInt16LE(o + 10),
        rate: buffer.readUInt32LE(o + 12),
        bits: buffer.readUInt16LE(o + 22),
      };
    if (id === "data") data = size;
    o += 8 + size + (size % 2);
  }
  assert.ok(format && data, `${name}: fmt and data chunks`);
  return { ...format, frames: data / (format.channels * (format.bits / 8)) };
}

let total = 0;
for (const f of files) {
  const buf = fs.readFileSync(path.join(runtime, f));
  total += buf.length;
  const w = wav(buf, f);
  assert.equal(w.tag, 1, `${f}: PCM`);
  assert.equal(w.bits, 16, `${f}: 16-bit`);
  assert.equal(w.rate, RATE, `${f}: ${RATE} Hz`);
  assert.equal(w.channels, stereo.has(f) ? 2 : 1, `${f}: channels`);
  if (/^(bgm_|amb_)|_loop\.wav$|^sfx_mult_count/.test(f))
    assert.equal(w.frames % (RATE / 100), 0, `${f}: loop length must be whole 10 ms`);
}
assert.ok(total <= MAX_BYTES, `audio ${total} bytes > ${MAX_BYTES}`);
console.log(`check_audio: ${files.length} files, ${(total / 1e6).toFixed(2)} MB, ${asked.size} cues asked — OK`);
