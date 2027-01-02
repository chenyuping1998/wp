// The two figures beside the board, played live on their skeletons (2026-12-26).
//
// Until now the golfer was a set of baked 12 fps drawings (2026-12-04), because
// Stake had seen "the main character breaking mid-animations": a fast live mix
// cut a two-handed putt half way and threw the putter head ~200 px in one frame.
// Here a change of move is never a mix of two poses. Whatever he was doing —
// where every joint is AND how fast it is going — is kept as an offset from the
// new move and dies away like a damped weight, so nothing can jump, at any
// moment, into any move. design/cast_v3/check_actor.mjs interrupts every move
// at every moment and measures it.
//
// On top of the authored clips (design/cast_v3/acts_*.mjs), and never stopping:
// breath, blinks, eyes and head following the board, a small nod as a reel lands.
// Then two contacts are put right: the putter's sole stays where the move says
// it stands, and the right hand stays on the grip. Last, what hangs from him
// (bag, towel, flag, tail) swings after what he does.
//
// Pure: no pixi, no svelte, no clock of its own. step(dt) is all there is.

type Bone = {
	x: number; y: number; rotation: number; scaleX: number; scaleY: number;
	worldX: number; worldY: number; a: number; b: number; c: number; d: number;
	data: { name: string; x: number; y: number; rotation: number; scaleX: number; scaleY: number };
};
type Attachment = { name: string } | null;
type Slot = { getAttachment(): Attachment; setAttachment(a: Attachment): void; color: { a: number } };
type Animation = {
	duration: number;
	apply(skeleton: unknown, last: number, time: number, loop: boolean, events: unknown[], alpha: number, blend: number, direction: number): void;
};
export type ActorSkeleton = {
	bones: Bone[];
	findBone(name: string): Bone | null;
	findSlot(name: string): Slot | null;
	setToSetupPose(): void;
	updateWorldTransform(physics: number): void;
	data: { findAnimation(name: string): Animation | null };
};
export type PlayOptions = {
	/** seconds from now at which the move's hit should land; the run-up is stretched a little to meet it */
	hitIn?: number;
	/** start this far into the move (s): a loop joining music that is already running */
	at?: number;
};

/** something that hangs from him and swings on its own (angles in degrees) */
export type Hanging = {
	bone: string;
	/** its own pace (1/s) and damping ratio */
	w: number; z: number;
	/** how much of what it hangs from it does not turn with (1: always plumb) */
	plumb: number;
	/** how much it is left behind when that turns */
	carry: number;
	/** degrees it trails for every unit a second its place travels sideways */
	drag: number;
	/** the same for travel up and down */
	lift?: number;
	cap: number;
	/** a slow stir of its own: degrees, seconds a round, how far behind its neighbour */
	air?: number; every?: number; late?: number;
};
export type Figure = {
	/** how far the face may turn and the eyes may go: [left, right, down, up] */
	face: [number, number, number, number];
	gaze: [number, number, number, number];
	/** where in a move its hit is (s) */
	accents: Record<string, number>;
	hang: Hanging[];
	/** the tempo the loops ('dance') were made for */
	bpm: number;
};

const LOOPS = new Set(['idle', 'anticipation', 'dance']);
/** how quickly what he was doing lets go (1/s): a hit takes over at once, standing again takes its time */
const GRIP: Record<string, number> = {
	idle: 9, anticipation: 10, dance: 12,
	signal: 20, flinch: 24, alert: 20, hopHop: 17, yes: 17, taDa: 16, chestbeat: 15, wiggle: 15, nod: 15,
	stretch: 9, nodOff: 9, whistle: 10, weightShift: 9, lookout: 11, sigh: 10,
};
/** how much he may look about on his own while the move runs: a putt is watched, not glanced away from */
const LOOK: Record<string, number> = { idle: 1, cheer: 0, tapIn: 0, puttMiss: 0, signal: 0, throwit: 0.3, anticipation: 0.35, dance: 0.5, nodOff: 0, chestbeat: 0.2, stretch: 0.2, readLine: 0.1, toss: 0, wipe: 0, tapShoe: 0, pendulum: 0.1 };
/** a one-shot hands on this much before its end, so the next move starts while this one settles */
const EARLY = 0.16;
const PROPS = ['ball', 'cup', 'pin'];
const PROP_SLOTS: Record<string, string[]> = { ball: ['ball'], cup: ['cup', 'lip'], pin: ['pin'] };
const FACE_FADE = 0.09;
const LEAVE = 0.16;

const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));
const norm = (d: number) => { let r = d % 360; if (r > 180) r -= 360; if (r < -180) r += 360; return r; };
const ease = (u: number) => { const k = clamp(u, 0, 1); return k * k * (3 - 2 * k); };
const soft = (v: number, cap: number) => cap * Math.tanh(v / cap);
const DEG = Math.PI / 180;

/** a value on a damped spring */
const spring = (w: number, z: number) => {
	let x = 0, v = 0;
	return {
		get x() { return x; },
		push(dv: number) { v += dv; },
		step(target: number, dt: number) {
			// small fixed steps: the same at 30 and at 144 frames a second
			for (let left = dt; left > 1e-6; left -= 1 / 240) {
				const h = Math.min(left, 1 / 240);
				v += (w * w * (target - x) - 2 * z * w * v) * h;
				x += v * h;
			}
			return x;
		},
	};
};

const BREATH: [number, number][] = [[0, 0], [0.11, 0.3], [0.32, 1], [0.41, 0.95], [0.73, 0.42], [0.95, 0], [1, 0]];
const breathAt = (phase: number) => {
	for (let i = 1; i < BREATH.length; i++) {
		const [t1, v1] = BREATH[i], [t0, v0] = BREATH[i - 1];
		if (phase <= t1) return v0 + (v1 - v0) * ease((phase - t0) / (t1 - t0));
	}
	return 0;
};

export function createCastActor(sk: ActorSkeleton, figure: Figure, options: {
	start?: (move: string) => void;
	complete?: (move: string) => void;
	random?: () => number;
} = {}) {
	const random = options.random ?? Math.random;
	const bones = sk.bones, n = bones.length;
	const B = (name: string) => sk.findBone(name);
	const isProp = bones.map((b) => PROPS.includes(b.data.name));
	const CH = 5;
	const now = new Float64Array(n * CH), before = new Float64Array(n * CH);
	const off = new Float64Array(n * CH), vel = new Float64Array(n * CH);
	let known = false;
	let lastDt = 1 / 60;

	let move = 'idle', clip = sk.data.findAnimation('idle')!, t = 0, since = 99, grip = 9;
	let warpEnd = 0, warp = 1, told = false;

	const read = (into: Float64Array) => {
		for (let i = 0; i < n; i++) {
			const b = bones[i], k = i * CH;
			into[k] = b.rotation; into[k + 1] = b.x; into[k + 2] = b.y; into[k + 3] = b.scaleX; into[k + 4] = b.scaleY;
		}
	};
	const applyClip = (at: number) => {
		sk.setToSetupPose();
		clip.apply(sk, -1, at, false, [], 1, 0, 0);
	};

	// ── faces: the drawing that goes fades out over the one that comes ──
	const faces = ['eyes', 'mouth'].map((name) => ({
		slot: sk.findSlot(name), was: sk.findSlot(`${name}Was`), shown: undefined as Attachment | undefined, old: null as Attachment, left: 0,
	}));
	// a move that opens on his everyday face and pulls another a moment later does
	// not flash the everyday one in between: the face he has waits for it
	let faceWait = 0;
	const faceOf = (at: number) => { applyClip(at); return faces.map((f) => f.slot?.getAttachment()); };
	const waits = new Map<Animation, number>();
	const firstFace = () => {
		let w = waits.get(clip);
		if (w === undefined) {
			const a = faceOf(0);
			w = 0;
			for (let q = 1 / 60; q < 0.5 && !w; q += 1 / 60) if (faceOf(q).some((x, i) => x !== a[i])) w = q;
			waits.set(clip, w);
		}
		return w;
	};
	const doFaces = (dt: number) => {
		for (const f of faces) {
			if (!f.slot) continue;
			if (f.shown !== undefined && t < faceWait && since < faceWait * 1.3) f.slot.setAttachment(f.shown);
			const want = f.slot.getAttachment();
			if (f.shown !== undefined && want !== f.shown) { f.old = f.shown; f.left = FACE_FADE; }
			f.shown = want;
			if (f.left > 0) f.left -= dt;
			const u = clamp(f.left / FACE_FADE, 0, 1);
			f.slot.color.a = f.old ? 1 : 1 - u;
			if (f.was) { f.was.setAttachment(u > 0 ? f.old : null); f.was.color.a = u; }
		}
	};

	// ── what lies on the ground when a move is left: it stays there and is gone in a moment ──
	const leaving: Record<string, { left: number; pose: number[]; art: Attachment[] }> = {};
	const visible = (p: string) => !!sk.findSlot(PROP_SLOTS[p][0])?.getAttachment();
	const leaveProps = () => {
		for (const p of PROPS) {
			const b = B(p);
			if (!b || !visible(p) || leaving[p]) continue;
			leaving[p] = { left: LEAVE, pose: [b.rotation, b.x, b.y, b.scaleX, b.scaleY], art: PROP_SLOTS[p].map((s) => sk.findSlot(s)?.getAttachment() ?? null) };
		}
	};
	const doProps = (dt: number) => {
		for (const p of Object.keys(leaving)) {
			const l = leaving[p], b = B(p)!;
			l.left -= dt;
			if (l.left <= 0 || visible(p)) { delete leaving[p]; continue; }
			const s = ease(l.left / LEAVE);
			b.rotation = l.pose[0]; b.x = l.pose[1]; b.y = l.pose[2]; b.scaleX = l.pose[3] * s; b.scaleY = l.pose[4] * s;
			PROP_SLOTS[p].forEach((name, i) => sk.findSlot(name)?.setAttachment(l.art[i]));
		}
	};

	// ── live layers ──
	let clock = random() * 4;
	let blinkIn = 1.5 + random() * 2, blink = -1;
	const calm = spring(5, 1), lookX = spring(9, 0.95), lookY = spring(9, 0.95), headX = spring(6, 0.9), headY = spring(6, 0.9), nod = spring(15, 0.45);
	let lookTo = { x: 0, y: 0 };

	const add = (b: Bone | null, r: number, x = 0, y = 0) => { if (b) { b.rotation += r; b.x += x; b.y += y; } };
	const layers = (dt: number) => {
		clock += dt;
		const w = calm.step(LOOPS.has(move) && move !== 'dance' ? 1 : 0.55, dt);
		const br = breathAt((clock / 4.6) % 1) * w;
		const chest = B('chest'), long = 1 + 0.03 * br, wide = 1 + 0.024 * br;
		if (chest) {
			chest.scaleX *= long; chest.scaleY *= wide; chest.rotation -= 0.8 * br;
			// what hangs on the chest rides on it, it does not swell with it
			for (const name of ['neck']) { const b = B(name); if (b) { b.scaleX /= long; b.scaleY /= wide; } }
			for (const name of ['clavL', 'clavR']) { const b = B(name); if (b) { b.scaleX /= (long + wide) / 2; b.scaleY /= (long + wide) / 2; } }
		}
		add(B('neck'), 0.4 * br); add(B('head'), 0.5 * br);
		add(B('upperArmR'), 0.9 * br); add(B('upperArmL'), 0.4 * br);

		const free = LOOK[move] ?? 0.45, x = lookTo.x * free, y = lookTo.y * free;
		const ex = lookX.step(x, dt), ey = lookY.step(y, dt), hx = headX.step(x, dt), hy = headY.step(y, dt);
		const bump = nod.step(0, dt);
		const face = B('face'), gaze = B('gaze');
		if (face) { face.x = clamp(face.x + hx * 12, figure.face[0], figure.face[1]); face.y = clamp(face.y + hy * 9 - bump * 3, figure.face[2], figure.face[3]); }
		if (gaze) { gaze.x = clamp(gaze.x + ex * 8, figure.gaze[0], figure.gaze[1]); gaze.y = clamp(gaze.y + ey * 6, figure.gaze[2], figure.gaze[3]); }
		add(B('head'), -hx * 2.6 + bump * 1.6); add(B('neck'), -hx * 1.4 + bump * 0.8);
		add(B('hip'), 0, 0, -bump * 2.2);

		// blinks, when the clip has him with his own eyes open
		const lids = B('blink'), eyes = faces[0].slot?.getAttachment();
		if (blink < 0) { blinkIn -= dt; if (blinkIn <= 0) { blink = 0; blinkIn = 2.2 + random() * 3.6; } }
		if (blink >= 0) {
			blink += dt;
			const shut = blink < 0.06 ? ease(blink / 0.06) : blink < 0.1 ? 1 : 1 - ease((blink - 0.1) / 0.12);
			if (blink > 0.22) blink = -1;
			else if (lids && !eyes) lids.y = Math.min(lids.y, lids.y + (-100 - lids.y) * shut);
		}
	};

	// ── the two contacts ──
	const tip = B('tip'), hold = B('hold'), club = B('club'), handL = B('handL'), handR = B('handR'), clavR = B('clavR'), gripBone = B('gripR'), chestB = B('chest');
	// the sole's place in the putter, from the setup pose where `tip` stands on it
	let soleX = 0, soleY = 0;
	if (tip && club) {
		sk.setToSetupPose(); sk.updateWorldTransform(0);
		const det = club.a * club.d - club.b * club.c, dx = tip.worldX - club.worldX, dy = tip.worldY - club.worldY;
		soleX = (dx * club.d - dy * club.b) / det; soleY = (dy * club.a - dx * club.c) / det;
	}
	/** where the right hand sits on the grip, from the clip itself (before the live layers move the shoulders) */
	let handOnGrip: [number, number] | null = null;
	const inGrip = (): [number, number] => {
		const g = gripBone!, det = g.a * g.d - g.b * g.c, dx = handR!.worldX - g.worldX, dy = handR!.worldY - g.worldY;
		return [(dx * g.d - dy * g.b) / det, (dy * g.a - dx * g.c) / det];
	};
	const contacts = () => {
		if (!tip || !club || !handL) return;
		sk.updateWorldTransform(0);
		const sx = club.worldX + club.a * soleX + club.b * soleY, sy = club.worldY + club.c * soleX + club.d * soleY;
		const ax = sx - handL.worldX, ay = sy - handL.worldY, bx = tip.worldX - handL.worldX, by = tip.worldY - handL.worldY;
		const turn = soft(norm((Math.atan2(by, bx) - Math.atan2(ay, ax)) / DEG), 14);
		const give = soft(Math.hypot(bx, by) - Math.hypot(ax, ay), 16);
		handL.rotation += turn;
		// along the shaft, in the hand
		const r = club.rotation * DEG, len = Math.hypot(soleX, soleY);
		const lx = (Math.cos(r) * soleX - Math.sin(r) * soleY) / len, ly = (Math.sin(r) * soleX + Math.cos(r) * soleY) / len;
		club.x += lx * give; club.y += ly * give;
		const h = hold ? clamp((hold.x - hold.data.x - 60) / 40, 0, 1) : 0;
		if (h > 0 && handR && clavR && gripBone && chestB && handOnGrip) {
			sk.updateWorldTransform(0);
			const g = gripBone, [gx, gy] = handOnGrip;
			const wx = (g.worldX + g.a * gx + g.b * gy - handR.worldX), wy = (g.worldY + g.c * gx + g.d * gy - handR.worldY);
			const far = Math.hypot(wx, wy), k = far > 1e-6 ? (soft(far, 16) / far) * h : 0;
			const p = chestB, det = p.a * p.d - p.b * p.c;
			clavR.x += (wx * k * p.d - wy * k * p.b) / det; clavR.y += (wy * k * p.a - wx * k * p.c) / det;
		}
	};

	// ── what hangs from him swings on its own ──
	// Every one is a pendulum on the place it hangs from as it really moves, hand-overs and
	// live layers included, so cloth and bag always come after him and settle after him.
	const hanging = figure.hang.flatMap((h) => {
		const b = B(h.bone);
		return b ? [{ ...h, b, from: (b as Bone & { parent?: Bone }).parent ?? null, x: 0, v: 0, turn: 0, px: 0, py: 0, seen: false, rest: 0 }] : [];
	});
	const angleOf = (b: Bone) => Math.atan2(b.c, b.a) / DEG;
	{
		sk.setToSetupPose(); sk.updateWorldTransform(0);
		for (const h of hanging) h.rest = h.from ? angleOf(h.from) : 0;
	}
	const swing = (dt: number) => {
		if (!hanging.length) return;
		sk.updateWorldTransform(0);
		const added: Record<string, number> = {};
		for (const h of hanging) {
			// the ones before it in the chain have been turned since the skeleton was last worked out
			let up = 0;
			for (let q: Bone | null | undefined = h.from; q; q = (q as Bone & { parent?: Bone }).parent) up += added[q.data.name] ?? 0;
			const turn = (h.from ? norm(angleOf(h.from) - h.rest) : 0) + up;
			if (dt > 0) {
				let vx = 0, vy = 0;
				if (h.seen) {
					h.x -= clamp(norm(turn - h.turn), -12, 12) * h.carry;
					vx = (h.b.worldX - h.px) / dt; vy = (h.b.worldY - h.py) / dt;
				}
				const air = h.air ? h.air * Math.sin(((clock - (h.late ?? 0)) / (h.every ?? 4)) * 2 * Math.PI) : 0;
				const to = clamp(-h.plumb * turn - h.drag * clamp(vx, -400, 400) - (h.lift ?? 0) * clamp(vy, -500, 500) + air, -h.cap, h.cap);
				for (let left = dt; left > 1e-6; left -= 1 / 240) {
					const k = Math.min(left, 1 / 240);
					h.v += (h.w * h.w * (to - h.x) - 2 * h.z * h.w * h.v) * k;
					h.x += h.v * k;
				}
				h.turn = turn; h.px = h.b.worldX; h.py = h.b.worldY; h.seen = true;
			}
			const x = soft(h.x, h.cap * 1.5);
			h.b.rotation += x;
			added[h.bone] = x;
		}
	};

	// the places that have the farthest to go when a move is cut: hands, fingers, and the end of what he holds
	const REACH = [tip, handL, handR, B('fingersR')].filter((b): b is Bone => !!b);
	const poleEnd = (): [number, number] => {
		const len = club ? ((club.data as { length?: number }).length ?? 0) * 2 : 0;
		return club ? [club.worldX + club.a * len, club.worldY + club.c * len] : [0, 0];
	};
	const places = () => [...REACH.map((b): [number, number] => [b.worldX, b.worldY]), poleEnd()];
	const play = (name: string, how: PlayOptions = {}) => {
		const next = sk.data.findAnimation(name);
		if (!next) return false;
		leaveProps();
		move = name; clip = next; t = clamp(how.at ?? 0, 0, next.duration * 0.999); since = 0; told = false;
		grip = GRIP[name] ?? 13;
		faceWait = firstFace();
		const hit = figure.accents[name] ?? 0;
		// up to a fifth faster or slower, over the run-up only
		warp = hit > 0 && how.hitIn && how.hitIn > 0 ? clamp(hit / how.hitIn, 0.8, 1.25) : 1;
		warpEnd = warp === 1 ? 0 : hit;
		if (known) {
			const here = places();
			applyClip(t);
			sk.updateWorldTransform(0);
			// hands (and putter) far from where the new move has them get the time to travel
			const far = places().reduce((d, [x, y], i) => Math.max(d, Math.hypot(x - here[i][0], y - here[i][1])), 0);
			grip = Math.max(7.5, Math.min(grip, 3000 / Math.max(far, 1)));
			const h = Math.max(lastDt, 1 / 240);
			// how the new move itself sets off (a loop does not start from rest)
			const a = new Float64Array(n * CH), b = new Float64Array(n * CH);
			read(a); applyClip(t + 1 / 120); read(b);
			for (let i = 0; i < n * CH; i++) {
				const turn = i % CH === 0;
				off[i] = isProp[(i / CH) | 0] ? 0 : turn ? norm(now[i] - a[i]) : now[i] - a[i];
				const going = (turn ? norm(now[i] - before[i]) : now[i] - before[i]) / h, will = (turn ? norm(b[i] - a[i]) : b[i] - a[i]) * 120;
				vel[i] = isProp[(i / CH) | 0] ? 0 : going - will;
			}
		}
		options.start?.(name);
		return true;
	};

	const step = (raw: number) => {
		const dt = clamp(raw, 0, 0.1);
		since += dt;
		const loop = LOOPS.has(move);
		if (warpEnd > 0 && t < warpEnd) {
			const d = dt * warp;
			t = t + d > warpEnd ? warpEnd + (t + d - warpEnd) / warp : t + d;
		} else t += dt;
		if (loop) { while (t >= clip.duration) t -= clip.duration; }
		applyClip(loop ? t : Math.min(t, clip.duration));

		// what is left of the last move
		const e = Math.exp(-grip * since);
		if (e > 1e-4) {
			for (let i = 0; i < n; i++) {
				if (isProp[i]) continue;
				const b = bones[i], k = i * CH;
				const at = (j: number) => (off[k + j] + (vel[k + j] + grip * off[k + j]) * since) * e;
				b.rotation += at(0); b.x += at(1); b.y += at(2); b.scaleX += at(3); b.scaleY += at(4);
			}
		}
		if (dt > 0) { before.set(now); lastDt = dt; read(now); if (!known) { before.set(now); known = true; } }
		doProps(dt);
		doFaces(dt);
		if (hold && gripBone && handR && hold.x - hold.data.x > 55) { sk.updateWorldTransform(0); handOnGrip = inGrip(); } else handOnGrip = null;
		layers(dt);
		contacts();
		swing(dt);
		if (!loop && !told && t >= clip.duration - EARLY) { told = true; options.complete?.(move); }
	};

	// The drawing side (spine-pixi's pipe) builds its batch from the pieces the slots hold, and only looks again when
	// their ORDER changed: a face moving on to the fading slot under it, or a move tried out between two frames, leaves
	// it with a piece it never prepared, and that frame is not drawn at all. So: a new move leaves the slots as they
	// are shown, and every step says whether a slot holds something else than at the last one.
	const slots = (sk as unknown as { slots: Slot[] }).slots;
	const held: Attachment[] = [];
	const playKeeping = (...args: Parameters<typeof play>) => {
		const kept = slots.map((s) => [s.getAttachment(), s.color.a] as const);
		const done = play(...args);
		slots.forEach((s, i) => { if (s.getAttachment() !== kept[i][0]) s.setAttachment(kept[i][0]); s.color.a = kept[i][1]; });
		return done;
	};
	/** true when a slot changed what it holds: the caller has the batch built again */
	const stepTelling = (raw: number) => {
		step(raw);
		let changed = false;
		slots.forEach((s, i) => { const a = s.getAttachment(); if (a !== held[i]) { held[i] = a; changed = true; } });
		return changed;
	};

	return {
		play: playKeeping, step: stepTelling,
		/** where to look: x -1 (the board) .. 1, y -1 (down) .. 1 */
		look: (x: number, y: number) => { lookTo = { x: clamp(x, -1, 1), y: clamp(y, -1, 1) }; },
		/** a small dip of head and hips, as something lands */
		bump: (k = 1) => nod.push(14 * k),
		get move() { return move; },
		get time() { return t; },
		has: (name: string) => !!sk.data.findAnimation(name),
	};
}
export type CastActor = ReturnType<typeof createCastActor>;
