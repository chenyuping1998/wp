// Add the spin crouch to the game rigs: 'ready' (loops while the reels run) and 'ready_up' (stands up once they
// have stopped). 2026-12-14, review "Poor animations ×2" on front v29; Stone 「轉輪時人物也要有蓄力動態像相撲猴」.
//
//   node design/cast_v2/ready/add_ready.mjs            # both figures, in place (static/assets/castSpine43/<who>/cast.json)
//   node design/cast_v2/ready/add_ready.mjs --check    # exit 1 unless both rigs carry exactly what this would write
//
// The method is Sumo Monkey's (SumoMonkey/design/sumo_add_ready.py, the kit's jump crouch): the root drops by DEPTH,
// the upper body leans toward the board from the pelvis, the chest shortens a little along its bone, the head nods,
// the hands ride the torso, the feet stay planted. Built on idle's first frame (its bones and its drawings: the
// setup pose has other hands). Never leaves the ground (house-rules: a reaction on every spin keeps the feet down);
// every elbow keeps its painted bend. Accepted at 1:1 on light and dark (12-14): tilting the chest against the hip
// bares the trousers' hidden top and the host's belt end, an uneven chest scale shears the arms, a fist pull opens
// the DJ's inner elbow, and a drop past ~16 swings the near-straight legs' knees out into a lunge.
//
// The feet: these rigs stand on straight legs that do NOT reach their IK targets (the ankle sits ~50 units above its
// target), so Sumo's "targets up by the root's drop" would leave the legs straight and sink the feet. Instead the
// targets are SOLVED per frame with the real Spine 4.3 runtime (the game's vendored spine-core) so that each ankle stays on
// its rest position: the knees bend by the drop. build_game_cast.py runs this after packing, so a re-pack keeps it.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const APP = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..');
// the game's own runtime (src/vendor/spine-core-4.3.13, what CastSpine43 plays): the feet are solved on what plays
const core = path.join(APP, 'src/vendor/spine-core-4.3.13/index.js');
const S = await import(pathToFileURL(core).href);

const FPS = 60; // keys every 1/60 s: linear segments read as the smooth curve
const LOOP = 0.8; // one gathering pulse per loop while crouched
const UP = 0.42; // the stand-up
const CFG = {
	// rig units; both figures are ~1400 units tall. Sumo's ratio: the drop is ~4x the idle bob (Sumo 42 vs +-11; these
	// bob ~+-4). Deeper reads as a lunge here: the legs are nearly straight at rest, so the knees swing forward fast
	// (depth 36 moved the DJ's front knee 89 units and opened the knee seam at 1:1; 16 moves it ~60, seam closed).
	// squash: the chest shortens along its bone (it points up), so the head drops more than the root. Along only and
	// small: the arms, the belt and the hem inherit the chest's scale, and an uneven one shears them (12-14: 3.5 %
	// along + 3.5 % across opened the DJ's elbow and pushed the host's belt end past her hip at 1:1)
	// lean: the whole upper body from the pelvis (the hip bone, which idle already turns), never the chest against the
	// hip: that tilts the shirt hem / the host's belt off the trousers and bares their hidden top (12-14, 1:1). hands:
	// a gesture on top of riding the torso; [0, 0] keeps every elbow in its painted bend (a pull of [-12, -10] opened
	// the DJ's inner elbow at 1:1).
	// The weight also moves toward the board with the drop (as gaze's lunge does, hip -39 x at 0.5 s), by exactly what
	// keeps the FRONT thigh at its rest angle against the pelvis (solved per frame, see solvePose): that thigh is drawn over the pelvis
	// and its top carries the trousers' waist and the lower half of the host's belt, so any turn of it splits the
	// buckle, bares the DJ's squared trouser corner and the host's belt end (12-14, 1:1, light and dark). The knees
	// still bend: the front shin and the back leg (drawn behind the pelvis) take the drop.
	dj: { depth: 16, pulse: 4, lift: 0.015, lean: 4, head: 4, squash: 0.02, hands: { 'ik-fist-front': [0, 0], 'ik-fist-back': [0, 0] } },
	host: { depth: 16, pulse: 4, lift: 0.015, lean: 4, head: 4, squash: 0.02, hands: { 'ik-fist-front': [0, 0], 'ik-fist-back': [0, 0] } },
};
const FEET = [['ik-foot-front', 'footF'], ['ik-foot-back', 'footB']];
const HANDS = ['ik-fist-front', 'ik-fist-back'];

const easeInOut = (u) => 3 * u * u - 2 * u ** 3;
// crouched, one gathering pulse per loop (a cosine: seamless in position and speed)
const depthLoop = (c) => (t) => c.depth - (c.pulse * (1 - Math.cos((2 * Math.PI * t) / LOOP))) / 2;
// back up to the rest height in the first 70 % of the stand-up. Not past it: these legs are already straight at
// rest (their ankles stop short of the IK targets), so any rise above rest lifts the feet off the floor. The
// release is the chest instead: it stretches by `lift` and settles (stretchUp).
const depthUp = (c) => (t) => c.depth * (1 - easeInOut(Math.min(1, t / (UP * 0.7))));
const stretchUp = (c) => (t) => (t < UP * 0.35 ? 0 : c.lift * Math.sin((Math.PI * (t - UP * 0.35)) / (UP * 0.65)));

const loader = {
	newRegionAttachment: (_s, _p, name, p, seq) => {
		const r = new S.TextureRegion();
		r.u2 = r.v2 = 1;
		r.width = r.height = r.originalWidth = r.originalHeight = 1;
		seq.regions.fill(r);
		const a = new S.RegionAttachment(name, seq);
		a.path = p || name;
		return a;
	},
	newMeshAttachment: () => null,
	newPathAttachment: () => null,
	newClippingAttachment: () => null,
	newBoundingBoxAttachment: () => null,
	newPointAttachment: () => null,
};

// idle's first frame, as timeline values (translate/rotate are offsets from setup, scale multiplies it; a key
// with no time sits at 0, and Spine holds the first key's value before it). The crouch is built on this pose so the
// idle -> ready mix moves only what the crouch moves, and ready_up lands back on it.
function idleStart(json) {
	const idle = json.animations.idle;
	const bones = {};
	for (const [b, tl] of Object.entries(idle.bones || {})) {
		bones[b] = {};
		for (const [k, keys] of Object.entries(tl)) bones[b][k] = keys[0].value ?? (k.startsWith('scale') ? 1 : 0);
	}
	// the drawings idle shows at 0 (the setup pose has other hands: the DJ's pinch, the host's empty hand, no mic)
	const slots = {};
	for (const [s, tl] of Object.entries(idle.slots || {})) if (tl.attachment) slots[s] = { attachment: [{ name: tl.attachment[0].name }] };
	return { bones, slots };
}

function build(json, c) {
	const base = structuredClone(json);
	delete base.animations.ready;
	delete base.animations.ready_up;
	const start = idleStart(base);
	const at = (b, k) => start.bones[b]?.[k] ?? (k.startsWith('scale') ? 1 : 0);
	const data = new S.SkeletonJson(loader).readSkeletonData(base);
	const sk = new S.Skeleton(data);
	const world = (name) => sk.findBone(name).appliedPose;
	// the pose: idle's first frame plus the crouch's offsets (all in timeline values)
	const apply = (v) => {
		sk.setupPose();
		for (const [b, tl] of Object.entries(v)) {
			const bone = sk.findBone(b);
			const d = bone.data.setupPose ?? bone.data;
			const p = bone.pose;
			for (const [k, val] of Object.entries(tl)) {
				if (k === 'rotate') p.rotation = d.rotation + val;
				else if (k === 'translatex') p.x = d.x + val;
				else if (k === 'translatey') p.y = d.y + val;
				else if (k === 'scalex') p.scaleX = d.scaleX * val;
				else if (k === 'scaley') p.scaleY = d.scaleY * val;
				else throw new Error(`idle keys ${b}.${k}: add it to apply()`);
			}
		}
		sk.updateWorldTransform(S.Physics.none);
	};
	const idleValues = () => structuredClone(start.bones);
	apply(idleValues());
	// rest: ankles and the chest's pivot at idle's first frame
	const rest = {};
	for (const [, foot] of FEET) rest[foot] = [world(foot).worldX, world(foot).worldY];
	const pivot = [world('chest').worldX, world('chest').worldY];
	const hipPivot = [world('hip').worldX, world('hip').worldY];
	// the chest's axis at rest (world): scale x runs along it (up the torso), scale y across it
	const axis = Math.atan2(world('chest').c, world('chest').a);
	const ux = [Math.cos(axis), Math.sin(axis)], vy = [-Math.sin(axis), Math.cos(axis)];
	const handAt = {};
	for (const n of HANDS) {
		const d = sk.findBone(n).data.setupPose ?? sk.findBone(n).data;
		handAt[n] = [d.x + at(n, 'translatex'), d.y + at(n, 'translatey')]; // root space (the targets are root's children)
	}

	// one pose of the clip as timeline values: the root down by d, the chest leans and squashes (shorter along its
	// bone, wider across), the hands ride the torso (the same squash and lean about the chest's pivot) plus the
	// gesture; the feet are solved after
	const pose = (d, stretch = 0) => {
		const k = Math.max(0, Math.min(1, d / c.depth));
		const lean = c.lean * k;
		const rad = (lean * Math.PI) / 180;
		const v = idleValues();
		const set = (b, key, val) => ((v[b] ??= {})[key] = val);
		set('root', 'translatey', at('root', 'translatey') - d);
		set('root', 'translatex', at('root', 'translatex') - 2.4 * d); // a first guess; solvePose sets it
		set('hip', 'rotate', at('hip', 'rotate') + lean);
		const along = 1 - c.squash * k + stretch, across = 1;
		set('chest', 'scalex', at('chest', 'scalex') * along);
		set('chest', 'scaley', at('chest', 'scaley') * across);
		set('head', 'rotate', at('head', 'rotate') + c.head * k);
		for (const n of HANDS) {
			const [sx, sy] = handAt[n];
			// root drops the targets with everything else; then the chest's squash about its pivot, then the lean about
			// the pelvis (the chest is the hip's child)
			const ox = sx - pivot[0], oy = sy - pivot[1];
			const a = (ox * ux[0] + oy * ux[1]) * along, b = (ox * vy[0] + oy * vy[1]) * across;
			const qx = pivot[0] + a * ux[0] + b * vy[0] - hipPivot[0], qy = pivot[1] + a * ux[1] + b * vy[1] - hipPivot[1];
			const rx = hipPivot[0] + qx * Math.cos(rad) - qy * Math.sin(rad);
			const ry = hipPivot[1] + qx * Math.sin(rad) + qy * Math.cos(rad);
			const [gx, gy] = c.hands[n];
			set(n, 'translatex', at(n, 'translatex') + rx - sx + gx * k);
			set(n, 'translatey', at(n, 'translatey') + ry - sy + gy * k);
		}
		return v;
	};

	// the foot targets that keep each ankle on its rest position at this pose (fixed-point on the real runtime IK)
	const solveFeet = (v) => {
		for (const [t] of FEET) {
			set2(v, t, 'translatex', at(t, 'translatex') - (v.root.translatex - at('root', 'translatex')));
			set2(v, t, 'translatey', at(t, 'translatey') - (v.root.translatey - at('root', 'translatey'))); // Sumo's start: up by the drop
		}
		for (let it = 0; it < 60; it++) {
			apply(v);
			let err = 0;
			for (const [t, foot] of FEET) {
				const ex = rest[foot][0] - world(foot).worldX, ey = rest[foot][1] - world(foot).worldY;
				err = Math.max(err, Math.hypot(ex, ey));
				v[t].translatex += ex;
				v[t].translatey += ey;
			}
			if (err < 0.05) return err;
		}
		return Infinity;
	};
	const set2 = (v, b, key, val) => ((v[b] ??= {})[key] = val);
	// the front thigh's angle against the pelvis at rest (the pelvis leans, so the world angle is not it); solvePose
	// finds the root's x that holds it (secant on the real IK), with the feet solved at every try
	const angle = (n) => Math.atan2(world(n).c, world(n).a);
	const thigh = () => angle('thighF') - angle('hip');
	const restThigh = (apply(idleValues()), thigh());
	const solvePose = (v) => {
		const f = (x) => {
			v.root.translatex = x;
			const err = solveFeet(v);
			return { turn: thigh() - restThigh, err };
		};
		let x0 = v.root.translatex, f0 = f(x0);
		if (Math.abs(f0.turn) < 1e-6) return f0;
		let x1 = x0 - 5, f1 = f(x1);
		for (let it = 0; it < 30 && Math.abs(f1.turn) > 1e-6; it++) {
			const x2 = x1 - (f1.turn * (x1 - x0)) / (f1.turn - f0.turn);
			[x0, f0, x1] = [x1, f1, x2];
			f1 = f(x1);
		}
		if (Math.abs(f1.turn) > 1e-4) throw new Error(`front thigh turns ${((f1.turn * 180) / Math.PI).toFixed(3)} deg`);
		return f1;
	};

	const clip = (depthAt, length, stretchAt = () => 0) => {
		const times = [];
		for (let i = 0; i <= Math.round(length * FPS); i++) times.push(Math.min(length, +(i / FPS).toFixed(5)));
		const r4 = (v) => Math.round(v * 1e4) / 1e4;
		const bones = {};
		let worst = 0;
		for (const t of times) {
			const v = pose(depthAt(t), stretchAt(t));
			worst = Math.max(worst, solvePose(v).err);
			for (const [b, tl] of Object.entries(v))
				for (const [k, val] of Object.entries(tl)) ((bones[b] ??= {})[k] ??= []).push(t ? { time: t, value: r4(val) } : { value: r4(val) });
		}
		if (!(worst < 0.05)) throw new Error(`feet would slide (${worst.toFixed(2)} units): the crouch is deeper than the legs can bend`);
		// a timeline that never changes (idle's hip, the hat) needs one key
		for (const tl of Object.values(bones)) for (const [k, keys] of Object.entries(tl)) if (keys.every((x) => x.value === keys[0].value)) tl[k] = [{ value: keys[0].value }];
		return { bones, slots: structuredClone(start.slots) };
	};
	return { ready: clip(depthLoop(c), LOOP), ready_up: clip(depthUp(c), UP, stretchUp(c)) };
}

const check = process.argv.includes('--check');
let bad = 0;
for (const who of Object.keys(CFG)) {
	const file = path.join(APP, 'static/assets/castSpine43', who, 'cast.json');
	const text = fs.readFileSync(file, 'utf8');
	const json = JSON.parse(text);
	const want = build(json, CFG[who]);
	if (check) {
		const same = ['ready', 'ready_up'].every((n) => JSON.stringify(json.animations[n]) === JSON.stringify(want[n]));
		console.log(`${who}: ${same ? 'OK' : 'MISSING or STALE'} ready / ready_up`);
		if (!same) bad++;
		continue;
	}
	json.animations.ready = want.ready;
	json.animations.ready_up = want.ready_up;
	fs.writeFileSync(file, JSON.stringify(json));
	console.log(`${who}: wrote ready (${want.ready.bones.root.translatey.length} keys) + ready_up (${want.ready_up.bones.root.translatey.length} keys)`);
}
if (bad) {
	console.log('spin crouch missing — run node design/cast_v2/ready/add_ready.mjs (or build_game_cast.py)');
	process.exit(1);
}
