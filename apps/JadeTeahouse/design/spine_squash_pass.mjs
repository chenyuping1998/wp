// THE 2D-SPINE PASS (2026-11-23, user: 人物動態要做出 2D Spine 的那種效果). What makes a commercial Spine character
// read as soft and alive, rather than a cut-out turning on pins, is three things the cast's clips did not have:
//
//   squash & stretch   the torso (and everything on it: head, arms, sash) squashes as the body pushes off or lands
//                      and stretches as it rises — derived from the hip's own vertical motion in every clip, so a
//                      hop, a bow or a breath each gets its own, volume kept (scaleX = 1/sqrt(scaleY))
//   follow-through     the head trails the torso: its rotation gets the torso's turn added back a few frames late
//                      (overlap, slot-motion-recipes §1.2 "身體鏈錯時"), so a lean is a wave up the body
//   a bigger lean      the root's lean x1.2 and the head's turn x1.2 — the whole figure about the feet, never the
//                      arms (their budget in generate_monkey_spine.mjs is spent: past it the art breaks)
//
//   node design/spine_squash_pass.mjs            (after design/acting_library.mjs; idempotent)
//
// It reads the clips from a pristine copy (design/source/cast_prepass/<cast>.json, taken on the first run — rerun
// acting_library.mjs and delete that copy to take a new one), samples each clip at 30 fps through spine-core, and
// writes root/torso/head rotate and torso scale as 30 fps keys with Catmull-Rom Bezier curves. The legs, arms,
// sash, hem and ribbons are untouched (the rig's own physics follows). Checked by check_cast_flow + audit_rig.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

process.env.CAST_MOTION_LIB = '1';
const { core } = await import('./check_cast_motion.mjs');
const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const FPS = 30;
const ROOT_GAIN = 1.2, HEAD_GAIN = 1.2, OVERLAP = 0.45, OVERLAP_LAG = 3;   // frames
const r5 = (v) => Math.round(v * 1e5) / 1e5;
// what never gets the pass: the pour and the throw hold a prop on an authored line; the physics-only clips
const SKIP = new Set(['pour', 'throwit', 'setup', 'flutter']);
// the flinch already crouches hard in its own keys: its full squash on top crushed the trunk mesh to 46 % (check_cast_flow)
const SQUASH_GAIN = { flinch: 0.5 };

function bezierKeys(times, rows, fields, loop) {
	const n = times.length - 1;
	const at = (j, c) => (loop ? rows[((j % n) + n) % n][c] : rows[Math.max(0, Math.min(n, j))][c]);
	return rows.map((v, i) => {
		const key = { time: r5(times[i]) };
		fields.forEach((f, c) => (key[f] = r5(v[c])));
		if (i < n) {
			const h = times[i + 1] - times[i];
			const curve = [];
			fields.forEach((_, c) => {
				const m0 = (at(i + 1, c) - at(i - 1, c)) / 2, m1 = (at(i + 2, c) - at(i, c)) / 2;
				curve.push(r5(times[i] + h / 3), r5(v[c] + m0 / 3), r5(times[i + 1] - h / 3), r5(rows[i + 1][c] - m1 / 3));
			});
			key.curve = curve;
		}
		return key;
	});
}

for (const cast of ['sushiMaster', 'sushiApprentice']) {
	const live = path.join(appRoot, 'static/assets/spines', cast, 'monkey.json');
	const base = path.join(appRoot, 'design/source/cast_prepass', `${cast}.json`);
	if (!fs.existsSync(base)) { fs.mkdirSync(path.dirname(base), { recursive: true }); fs.copyFileSync(live, base); }
	const raw = fs.readFileSync(base, 'utf8');
	const json = JSON.parse(raw);
	// spine-core needs an atlas only for attachments; a skeleton with a fake loader is enough to sample bones
	const atlasLoader = { newRegionAttachment: (s, n) => new core.RegionAttachment(n, n), newMeshAttachment: (s, n) => new core.MeshAttachment(n, n),
		newBoundingBoxAttachment: (s, n) => new core.BoundingBoxAttachment(n), newPathAttachment: (s, n) => new core.PathAttachment(n),
		newPointAttachment: (s, n) => new core.PointAttachment(n), newClippingAttachment: (s, n) => new core.ClippingAttachment(n) };
	const data = new core.SkeletonJson(atlasLoader).readSkeletonData(json);
	const hasLoop = (name) => ['idle', 'anticipation', 'dance'].includes(name);
	let done = 0;
	for (const anim of data.animations) {
		// only the body's own clips: flutter (track 1, the costume's loop) must never key the body, or it overrides
		// every move on track 0
		if (SKIP.has(anim.name) || anim.duration < 0.2 || !json.animations[anim.name]?.bones?.hip) continue;
		const loop = hasLoop(anim.name);
		const n = Math.max(2, Math.round(anim.duration * FPS));
		const sk = new core.Skeleton(data);
		const rootB = sk.findBone('root'), hipB = sk.findBone('hip'), torsoB = sk.findBone('torso'), headB = sk.findBone('head');
		const sam = [];
		for (let i = 0; i <= n; i++) {
			const t = (i / n) * anim.duration;
			sk.setToSetupPose();
			anim.apply(sk, 0, t, loop, [], 1, core.MixBlend.setup, core.MixDirection.mixIn);
			sam.push({ hipY0: hipB.data.y, root: rootB.rotation, hipY: hipB.y, torso: torsoB.rotation, head: headB.rotation, tsx: torsoB.scaleX, tsy: torsoB.scaleY });
		}
		const idx = (j) => (loop ? ((j % n) + n) % n : Math.max(0, Math.min(n, j)));
		const dt = 1 / FPS;
		const times = sam.map((_, i) => (i / n) * anim.duration);
		const rows = sam.map((s, i) => {
			// the hip's vertical speed and acceleration (px/s, px/s^2), smoothed over a frame either side
			const y = (j) => sam[idx(j)].hipY;
			const v = (y(i + 1) - y(i - 1)) / (2 * dt);
			const a = (y(i + 2) - 2 * y(i) + y(i - 2)) / (4 * dt * dt);
			// stretch with speed (either way), squash under an upward push (the crouch before a hop, the landing)
			let sy = 1 + Math.min(0.07, Math.abs(v) * 0.00045) - Math.min(0.08, Math.max(0, a) * 0.000022) + Math.min(0.03, Math.max(0, -a) * 0.000006);
			// where the body is, not only how it moves: risen = a little taller, sunk = a little squatter
			sy += Math.max(-0.035, Math.min(0.035, (s.hipY - sam[0].hipY0) * 0.0012));
			// a fast turn of the body draws it out (the smear a Spine animator keys by hand)
			const spin = Math.abs((sam[idx(i + 1)].root + sam[idx(i + 1)].torso) - (sam[idx(i - 1)].root + sam[idx(i - 1)].torso)) / (2 * dt);
			sy += Math.min(0.03, spin * 0.0006);
			// the breath: the idle's chest rises and falls (PP: 1.04 over the loop), the held lean breathes faster
			if (anim.name === 'idle') sy += 0.022 * Math.sin((2 * Math.PI * times[i]) / anim.duration);
			if (anim.name === 'anticipation') sy += 0.014 * Math.sin((4 * Math.PI * times[i]) / anim.duration);
			sy = 1 + (sy - 1) * (SQUASH_GAIN[anim.name] ?? 1);
			sy = Math.max(0.9, Math.min(1.08, sy));
			const sx = 1 / Math.sqrt(sy);
			// the head trails the torso's turn
			const torsoTurn = sam[idx(i - OVERLAP_LAG)].torso - sam[idx(i - OVERLAP_LAG - 1)].torso;
			const lagRoot = sam[idx(i - OVERLAP_LAG)].root - s.root;
			const head = s.head * HEAD_GAIN + OVERLAP * (lagRoot * 0.6) - torsoTurn * 2;
			return [s.root * ROOT_GAIN, s.torso, head, s.tsx * sx, s.tsy * sy];
		});
		// keep the first and last pose exact for one-shots (they hand over to the idle)
		if (!loop) for (const k of [0, n]) { const s = sam[k]; rows[k] = [s.root, s.torso, s.head, s.tsx, s.tsy]; }
		const out = json.animations[anim.name];
		out.bones ??= {};
		const put = (bone, kind, fields, cols) => {
			out.bones[bone] ??= {};
			out.bones[bone][kind] = bezierKeys(times, rows.map((r) => cols.map((c) => r[c])), fields, loop);
		};
		put('root', 'rotate', ['value'], [0]);
		put('torso', 'rotate', ['value'], [1]);
		put('head', 'rotate', ['value'], [2]);
		put('torso', 'scale', ['x', 'y'], [3, 4]);
		done++;
	}
	fs.writeFileSync(live, JSON.stringify(json, null, 2) + (raw.endsWith('\n') ? '\n' : ''));
	console.log(cast, '2D-spine pass:', done, 'clips');
}
