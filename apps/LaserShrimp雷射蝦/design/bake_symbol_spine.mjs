import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { parseSkeleton, sampleAnimation, writeAnimation } from '../../../../spine-generator/src/spineJson.ts';
import { symbols } from '../../../../math-sdk/games/LaserShrimp雷射蝦/game/round.js';
import { symbolClips } from './symbol-motion.mjs';

const source = new URL('./source/motion/spine/', import.meta.url);
const drafts = new URL('../.svelte-kit/symbol-drafts/', import.meta.url);
const target = new URL('../src/game/symbol-hit.generated.json', import.meta.url);
const footprint = 232;
const round = (value) => Number(value.toFixed(5));

function seedRig(art) {
  const texture = `symbol-${art}`;
  const rig = {
    skeleton: { spine: '4.3.13', width: footprint, height: footprint, fps: 60, images: './images/' },
    bones: [{ name: 'root' }, { name: 'symbol', parent: 'root', length: 30 }],
    slots: [{ name: 'symbol', bone: 'symbol', attachment: texture }],
    skins: [{
      name: 'default',
      attachments: { symbol: { [texture]: { y: footprint * .14, width: footprint, height: footprint } } },
    }],
  };
  return rig;
}

function authorClip(rig, name, { poses, apex, landing, contact, seat }) {
  const channels = [
    ['translatex', (pose) => pose[1] * footprint / 100],
    ['translatey', (pose) => -pose[2] * footprint / 100],
    ['rotate', (pose) => -pose[5]],
    ['scalex', (pose) => pose[3]],
    ['scaley', (pose) => pose[4]],
  ];
  const tracks = channels.map(([timeline, valueAt]) => ({
    bone: 'symbol',
    timeline,
    keys: poses.map((pose, index) => {
      const key = { time: round(pose[0] / 1000), value: round(valueAt(pose)) };
      const next = poses[index + 1];
      const controls = pose[6];
      if (next && controls) {
        const span = (next[0] - pose[0]) / 1000;
        const delta = valueAt(next) - valueAt(pose);
        key.curve = controls.map((control, i) => round(
          i % 2 === 0 ? key.time + span * control : key.value + delta * control
        ));
      }
      return key;
    }),
  }));
  const cues = name === 'hit' ? [
    { name: 'multiplier_reveal', time: apex / 1000 },
    { name: 'surface_contact', time: landing / 1000 },
  ] : [];
  if (contact !== undefined) cues.push({ name: name === 'convert' ? 'wild_contact' : 'reel_contact', time: contact / 1000 });
  if (seat !== undefined) cues.push({ name: 'reel_seat', time: seat / 1000 });
  writeAnimation(rig, name, tracks, cues);
}

function bakeClip(data, name) {
  const clip = data.findAnimation(name);
  if (!clip || !(clip.duration > 0)) throw new Error(`Expected a positive-duration ${name} animation`);
  const sample = sampleAnimation(data, name, { rate: 64 / clip.duration, loop: false });
  const bone = sample.bones.get('symbol');
  if (!bone) throw new Error('Expected a symbol bone');
  return {
    duration: Math.round(clip.duration * 1000),
    frames: sample.times.map((_, index) => [
      round(bone.x[index] / footprint * 100), round(-bone.y[index] / footprint * 100),
      round(bone.sx[index]), round(bone.sy[index]), round(-bone.localRot[index]),
    ]),
  };
}

mkdirSync(source, { recursive: true });
const writeDrafts = process.argv.includes('--draft');
const authorSettle = process.argv.includes('--author-settle');
const authorSignal = process.argv.includes('--author-signal');
const authorConvert = process.argv.includes('--author-convert');
if (writeDrafts) mkdirSync(drafts, { recursive: true });
const baked = {};
for (const { art } of symbols) {
  const file = new URL(`symbol-${art}.json`, source);
  const seed = process.argv.includes('--seed');
  const rig = seed ? seedRig(art) : JSON.parse(readFileSync(file, 'utf8'));
  if (seed || writeDrafts) {
    for (const [name, clip] of Object.entries(symbolClips(art))) authorClip(rig, name, clip);
    const destination = writeDrafts ? new URL(`symbol-${art}.json`, drafts) : file;
    writeFileSync(destination, JSON.stringify(rig, null, 2) + '\n', seed ? { flag: 'wx' } : undefined);
  } else if (authorSettle || authorSignal || (authorConvert && art === 'wild')) {
    const clips = symbolClips(art);
    if (authorSettle) authorClip(rig, 'settle', clips.settle);
    if (authorSignal) authorClip(rig, 'signal', clips.signal);
    if (authorConvert && clips.convert) authorClip(rig, 'convert', clips.convert);
    writeFileSync(file, JSON.stringify(rig, null, 2) + '\n');
  }
  const data = parseSkeleton(rig);
  const hit = bakeClip(data, 'hit');
  const events = rig.animations.hit.events ?? [];
  hit.apex = round((events.find((event) => event.name === 'multiplier_reveal')?.time ?? 0) * 1000 / hit.duration);
  hit.landing = round((events.find((event) => event.name === 'surface_contact')?.time ?? 0) * 1000 / hit.duration);
  if (hit.apex <= 0 || hit.landing <= hit.apex || hit.landing >= 1) throw new Error(`${art}: expected reveal and landing in order`);
  baked[art] = hit;
  hit.settle = bakeClip(data, 'settle');
  for (const cue of ['contact', 'seat']) {
    const event = rig.animations.settle.events?.find(({ name }) => name === `reel_${cue}`);
    if (event) hit.settle[cue] = Math.round(event.time * 1000);
  }
  hit.signal = bakeClip(data, 'signal');
  if (data.findAnimation('convert')) {
    hit.convert = bakeClip(data, 'convert');
    const contact = rig.animations.convert.events?.find(({ name }) => name === 'wild_contact');
    if (contact) hit.convert.contact = Math.round(contact.time * 1000);
  }
}
if (writeDrafts) {
  console.log(`Drafted ${symbols.length} clips for the Claude Spine editor.`);
} else {
  writeFileSync(target, JSON.stringify(baked) + '\n');
  console.log(`Baked ${Object.keys(baked).length} symbol rigs through the Spine 4.3 runtime.`);
}
