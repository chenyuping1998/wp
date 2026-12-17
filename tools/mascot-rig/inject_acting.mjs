#!/usr/bin/env node
// Adds lib/acting.ts's moves to a template character that is ALREADY installed in a game, without rebuilding or
// touching what the game's own pipeline did to it afterwards (face tracks, cloth bones, re-baked clips, textures).
//
//   node tools/mascot-rig/inject_acting.mjs --delivery <dir with layers + joints.json> --skeleton <installed .json>
//        [--out <work dir>] [--replace idle,...] [--skip name,...]
//
// How: the delivery is built again through mascot.ts with the acting library attached (same rig, same bones, same
// scale), into a work folder. Only the animations are taken from that build and merged into the installed skeleton.
// A move that already exists in the game is left alone unless named in --replace.
// Refuses to merge if any bone the moves use differs between the two skeletons. Verifies on spine-core 4.2.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import { core42 } from './lib/kit.ts';

const here = path.dirname(fileURLToPath(import.meta.url)), wp = path.resolve(here, '../..');
const argv = process.argv.slice(2), opt = (n) => { const i = argv.indexOf(n); return i >= 0 ? argv[i + 1] : undefined; };
const delivery = path.resolve(opt('--delivery') ?? ''), installed = path.resolve(opt('--skeleton') ?? '');
if (!opt('--delivery') || !opt('--skeleton')) { console.log(fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').slice(1, 11).join('\n')); process.exit(1); }
const out = path.resolve(opt('--out') ?? path.join(path.dirname(delivery), 'acting_built'));
const replace = new Set((opt('--replace') ?? '').split(',').filter(Boolean)), skip = new Set((opt('--skip') ?? '').split(',').filter(Boolean));

// ---- 1. build the delivery with the acting library
let source = fs.readFileSync(path.join(here, 'mascot.ts'), 'utf8');
source = source.replace("import { jointLabel, runChecks }", "import { extendActing } from './lib/acting.ts'; import { jointLabel, runChecks }");
const anchor = 'const motions = mascotMotions(rig.measure, { reels });';
if (!source.includes(anchor) || !source.includes('extendActing')) throw new Error('mascot.ts changed: the build entry or imports moved');
source = source.replace(anchor, anchor + '\n  extendActing(motions, rig.measure, { reels }, LABELS, CUES);');
const runner = path.join(here, '_acting_runner.ts'); fs.writeFileSync(runner, source);
const cfg = fs.existsSync(path.join(delivery, 'mascot.json')) ? JSON.parse(fs.readFileSync(path.join(delivery, 'mascot.json'), 'utf8')) : {};
const built = spawnSync(process.execPath, [runner, 'build', delivery, '-o', out, '--spine', '4.2', '--no-gif'], { cwd: wp, stdio: 'inherit' });
fs.unlinkSync(runner);
if (built.status) process.exit(built.status);
const name = cfg.name ?? 'mascot';
const fresh = JSON.parse(fs.readFileSync(path.join(out, 'game', `${name}.json`), 'utf8')), game = JSON.parse(fs.readFileSync(installed, 'utf8'));

// ---- 2. same rig? every bone a merged move drives must sit where the game's does
const { ACTING_LABELS, GAME_ONLY = {} } = await import('./lib/acting.ts');
// a move written for one character (GAME_ONLY) goes only into that mascot
const wanted = Object.keys(ACTING_LABELS).filter((n) => !skip.has(n) && fresh.animations[n] && (!game.animations[n] || replace.has(n)) && (!GAME_ONLY[n] || GAME_ONLY[n] === name));
const bonesOf = (j) => new Map(j.bones.map((b) => [b.name, b]));
const A = bonesOf(fresh), B = bonesOf(game), used = new Set(wanted.flatMap((n) => Object.keys(fresh.animations[n].bones ?? {})));
const near = (x = 0, y = 0, eps) => Math.abs(x - y) <= eps;
for (const bone of used) {
  const a = A.get(bone), b = B.get(bone);
  if (!b) throw new Error(`the installed skeleton has no bone "${bone}"`);
  if (!near(a.x, b.x, .6) || !near(a.y, b.y, .6) || !near(a.rotation, b.rotation, .3) || !near(a.length, b.length, .6) || a.parent !== b.parent) throw new Error(`bone "${bone}" differs between the rebuilt rig and the installed one: ${JSON.stringify(a)} vs ${JSON.stringify(b)}`);
}
const constraints = new Set([...(game.ik ?? []), ...(game.transform ?? [])].map((c) => c.name));
for (const n of wanted) for (const c of Object.keys(fresh.animations[n].ik ?? {})) if (!constraints.has(c)) throw new Error(`${n}: the installed skeleton has no IK "${c}"`);

// ---- 3. merge
game.events ??= {};
for (const n of wanted) {
  game.animations[n] = fresh.animations[n];
  for (const e of fresh.animations[n].events ?? []) game.events[e.name] ??= {};
}
fs.writeFileSync(installed, JSON.stringify(game));

// ---- 4. replay on the game's runtime
const c = await core42();
const atlasFile = installed.replace(/\.json$/, '.atlas');
const loader = fs.existsSync(atlasFile) ? new c.AtlasAttachmentLoader(new c.TextureAtlas(fs.readFileSync(atlasFile, 'utf8'))) : { newRegionAttachment: () => null, newMeshAttachment: () => null, newBoundingBoxAttachment: () => null, newPathAttachment: () => null, newPointAttachment: () => null, newClippingAttachment: () => null };
const data = new c.SkeletonJson(loader).readSkeletonData(JSON.parse(fs.readFileSync(installed, 'utf8')));
const LOOPS = new Set(['idle', 'dance2', 'anticipate', 'pointLoop', 'waltz']);
let frames = 0;
for (const n of wanted) {
  const anim = data.findAnimation(n), sk = new c.Skeleton(data);
  for (let t = 0; t <= anim.duration; t += 1 / 60) {
    sk.setToSetupPose(); anim.apply(sk, 0, t, false, [], 1, c.MixBlend.setup, c.MixDirection.mixIn); sk.updateWorldTransform(c.Physics.update);
    for (const b of sk.bones) if (!Number.isFinite(b.worldX + b.worldY + b.a + b.d)) throw new Error(`${n}@${t.toFixed(2)}: non-finite bone ${b.data.name}`);
    frames++;
  }
  if (!LOOPS.has(n)) {   // a one-shot hands back to idle on the drawn pose
    sk.setToSetupPose(); anim.apply(sk, 0, anim.duration, false, [], 1, c.MixBlend.setup, c.MixDirection.mixIn);
    for (const b of sk.bones) if (Math.abs(b.rotation - b.data.rotation) > .3 || Math.abs(b.x - b.data.x) > .5 || Math.abs(b.y - b.data.y) > .5) throw new Error(`${n}: bone ${b.data.name} does not return to rest`);
  }
}
const report = { added: wanted, keptFromGame: Object.keys(ACTING_LABELS).filter((n) => game.animations[n] && !wanted.includes(n)), durationsMs: Object.fromEntries(wanted.map((n) => [n, Math.round(data.findAnimation(n).duration * 1000)])), events: Object.keys(game.events).sort(), frames, bytes: fs.statSync(installed).size, work: out };
fs.writeFileSync(path.join(out, 'acting_inject.json'), JSON.stringify(report, null, 2));
console.log(JSON.stringify(report));
