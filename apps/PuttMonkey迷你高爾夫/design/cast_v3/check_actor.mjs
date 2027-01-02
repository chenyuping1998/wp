// Cuts every move at every moment and lets the next one take over; nothing may jump.
//   node check_actor.mjs <rig folder> <who>
// Measured per 1/60 s: the farthest any drawn vertex goes, against the farthest it goes in the uncut clips; and the
// putter's head on its own (the fault of 2026-12-04: ~200 units in one frame).
import fs from 'fs';
import path from 'path';
import { core, parse } from './runtime.mjs';
import { createCastActor } from '../../src/game/castActor.ts';
import { GOLFER, CADDIE } from '../../src/game/castFigures.ts';

const dir = process.argv[2], figure = process.argv[3] === 'fg' ? CADDIE : GOLFER, json = fs.readFileSync(path.join(dir, 'monkey.json'), 'utf8');
const data = parse(json, fs.readFileSync(path.join(dir, 'monkey.atlas'), 'utf8'));
const names = data.animations.map((a) => a.name), DT = 1 / 60;
let seed = 7; const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const WATCH = ['handL', 'handR', 'fingersR', 'head', 'hip', 'footL', 'footR', 'foreArmL', 'foreArmR', 'towel3', 'flag2', 'clubs', 'tail5', 'cap', 'chest'];
const fresh = () => {
	const sk = new core.Skeleton(data), actor = createCastActor(sk, figure, { random });
	const pts = WATCH.map((n) => sk.findBone(n)).filter(Boolean), club = sk.findBone('club'), len = club ? club.data.length * 2 : 0;
	const at = () => { sk.updateWorldTransform(core.Physics.none); return [...pts.map((b) => [b.data.name, b.worldX, b.worldY]), ...(club ? [['putter', club.worldX + club.a * len, club.worldY + club.c * len]] : [])]; };
	return { sk, actor, at };
};
const top = (o, k, v, where) => { if (!o[k] || v > o[k].v) o[k] = { v, where }; };
// What spine-pixi draws: it prepares pieces per slot when told to (or when their order changed) and fails on one it
// has not prepared. `unseen` counts the frames it would have failed on without actor.step's answer.
let unseen = 0, missing = 0;
const drawn = (w) => {
	const told = w.actor.step(DT), hold = w.sk.slots.map((s) => s.getAttachment()), list = hold.filter(Boolean);
	const same = w.list && list.length === w.list.length && list.every((a, i) => a === w.list[i]), had = (a, i) => !a || w.ready.has(i + a.name);
	if (w.ready && same && !hold.every(had)) unseen++;
	if (told || !same) { w.ready ??= new Set(); hold.forEach((a, i) => a && w.ready.add(i + a.name)); }
	else if (!hold.every(had)) missing++;
	w.list = list;
};
const tried = (w, move) => { const was = w.sk.slots.map((s) => s.getAttachment()); w.actor.play(move); if (w.sk.slots.some((s, i) => s.getAttachment() !== was[i])) missing++; };
const run = (o, w, s, frames, where, last) => { for (let i = 0; i < frames; i++) { drawn(w); const p = w.at(); if (last) p.forEach((q, j) => { const v = Math.hypot(q[1] - last[j][1], q[2] - last[j][2]); if (!Number.isFinite(v)) throw new Error('not a number: ' + where); top(o, q[0], v, `${where} +${(i * DT).toFixed(2)}`); }); last = p; } return last; };
const plain = {}, cut = {};
for (const a of names) { const w = fresh(); let last = run(plain, w, 0, 30, 'idle', null); tried(w, a); run(plain, w, 0, Math.ceil(data.findAnimation(a).duration / DT) + 20, a, last); }
const into = ['idle', 'cheer', 'chestbeat', 'hopHop', 'flinch', 'nod', 'anticipation', 'dance', 'signal'].filter((n) => names.includes(n));
const STEP = process.argv.includes('--step') ? Number(process.argv[process.argv.indexOf('--step') + 1]) : 0.1;
let cuts = 0;
for (const a of names) {
	const T = data.findAnimation(a).duration;
	for (let t = 0.05, i = 0; t < T; t += STEP, i++) for (const b of [into[i % into.length], into[(i * 3 + 1) % into.length]]) {
		const w = fresh(); w.actor.step(DT); w.actor.play(a);
		let last = null; for (let s = 0; s < t; s += DT) drawn(w); last = w.at();
		tried(w, b); cuts++;
		run(cut, w, 0, 30, `${a}@${t.toFixed(2)}->${b}`, last);
	}
}
console.log(`${names.length} moves, ${cuts} cuts. Farthest in one 1/60 s (units; 1 unit = about half a pixel at 1422x800)`);
let bad = 0;
for (const k of Object.keys(cut)) {
	const p = plain[k], c = cut[k], limit = Math.max(26, p.v * 1.6);
	if (c.v > limit) bad++;
	console.log(`  ${c.v > limit ? 'x' : ' '} ${k.padEnd(9)} uncut ${p.v.toFixed(1).padStart(6)} (${p.where})   cut ${c.v.toFixed(1).padStart(6)} (${c.where})`);
}
console.log(`pieces: ${unseen} frames changed a slot without changing the order; ${missing} left unprepared`);
if (missing) console.log('FAIL: a piece would not be drawn');
console.log(bad ? `FAIL: ${bad} jump` : 'OK: no jump');
process.exit(bad || missing ? 1 : 0);
