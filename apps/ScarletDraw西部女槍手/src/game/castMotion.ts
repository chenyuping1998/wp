// What keeps the two gunslingers one moving body instead of a row of clips. The clips (design/scarlet/build_cast.py) say
// where she goes; everything that must not stop at a clip's edge is added here, every frame:
//   - a clip change carries the speed she had: the gap between where she is and where the new clip wants her closes along
//     a curve that starts at her own speed and ends still, so nothing stops, restarts or cuts across;
//   - breath and weight (the clip `sway`) run on one clock for good, only louder or quieter;
//   - she stands on the same boards as everything else: a stamp or a plaque coming down goes through her from the hips up
//     (`blows`), and while there is music she keeps its time (`beats`): a sway every two bars, a small nod on the beat;
//   - shots are added on top of the aim (`kick`), one over the other, instead of starting a clip again;
//   - hair, braid, fringe, ribbons, holsters and charms are springs driven by where the body really goes, and by a gust
//     down the street now and then that runs through them one after the other (numbers: castSprings.ts);
//   - nothing is ever swapped: each arm is one picture, her face is one picture whose features move (castFaces.ts),
//     and Delilah's rifle turns about its own length, showing its other side once it has passed edge-on (`r3`.scaleY < 0).
// Hooks: state.apply (start from the rest pose), beforeUpdateWorldTransforms (the pose), updateWorldTransform (springs last,
// so that they also feel HostessVoice's nods).
import type { getContextSpine } from 'pixi-svelte';
import { FaceMotion, type FaceState, type Talk } from './castFaces';
import { CAST_SPRINGS } from './castSprings';
import type { HostessId } from './hostessPlay.svelte';

type Spine = ReturnType<typeof getContextSpine>;
type Skeleton = Spine['skeleton'];
type Bone = Skeleton['bones'][number];
type Animation = Skeleton['data']['animations'][number];
// spine-core's enums by value: the app itself does not depend on the runtime
const SETUP = 0, MIX_IN = 0, NO_PHYSICS = 0;

const CH = 5; // rotation, x, y, scaleX, scaleY
/** how much of the breathing shows while a clip is on */
const SWAY: Record<string, number> = { idle: 1, nod: 0.7, ease: 0.7, glance: 0.75, toss: 0.6, watch: 0.4, cheer: 0.35, flirt: 0.65, blow: 0.6, draw: 0.25, aim: 0.3, holster: 0.5, duel: 0.3, hold: 0.3, bigwin: 0.2 };
const DEG = 180 / Math.PI;
/** beats one turn of the clip `sway` (6 s long) takes when there is music */
const SWAY_BEATS = 8;
/** a blow through her: 0..1, hardest after `peak` s, then a little back up past where she stood */
const jar = (t: number, peak = 0.07) => (t <= 0 || t > 1.1 ? 0 : (t / peak) * Math.exp(1 - t / peak) - 0.34 * ((t / 0.24) ** 2) * Math.exp(2 - 2 * t / 0.24));
/** the wind: 0..1, a gust of some two seconds every seven to eleven */
const gust = (t: number) => Math.max(0, Math.sin(0.71 * t - 0.6) * 0.62 + Math.sin(1.13 * t + 1.9) * 0.48) ** 3;
const wrap = (d: number) => ((((d + 180) % 360) + 360) % 360) - 180;

type Spring = { bone: Bone; parent: Bone; drive: Bone; lx: number; ly: number; f: number; z: number; g: number; gr: number; gravity: number; wind: number; ph: number; max: number; dx: number; dy: number; length: number; rest: number;
	x: number; v: number; ax: number; ay: number; vx: number; vy: number; angle: number; turn: number; seen: boolean };
type SpringRow = { bone: string; tip: readonly number[]; from?: string; f: number; z: number; g: number; gr: number; gravity: number; wind: number; ph: number; max: number };
type Carry = { who: HostessId; at: number; pose: Float64Array; speed: Float64Array; face: FaceState; phase: number; swayAt: number; weight: number; springs: { x: number; v: number }[] };

/** her pose as last seen on any screen: the free-spins entry picks her up from beside the board in mid-move */
let carried: Carry | null = null;

export class CastMotion {
	private readonly bones: Bone[];
	private readonly n: number;
	private readonly scratch: Skeleton;
	private readonly swayClip: Animation | null;
	private readonly still: Float64Array; // the pose the sway is a difference from
	private readonly recoil: Float64Array[] = []; // the clip `fire` minus its first frame, 240 a second
	private readonly raw: Float64Array;
	private readonly pose: Float64Array; // what the clips and the carried gap make, before breath and shots
	private readonly speed: Float64Array;
	private readonly add: Float64Array;
	private readonly gap: Float64Array;
	private readonly gapSpeed: Float64Array;
	private readonly springs: Spring[];
	/** how her mouth stands while she speaks (HostessVoice.svelte writes it) */
	talk: Talk = { open: 0, wide: 0 };
	private readonly face: FaceMotion;
	/** the two sides of Delilah's rifle */
	private readonly coin: { bone: Bone; front: Spine['skeleton']['slots']; back: Spine['skeleton']['slots'] } | null;
	private entry: unknown = null;
	private age = 9; // s since the last clip change
	private length = 0.3; // s the gap takes to close
	private phase = 0;
	private weight = 1;
	private last = -1;
	private started = false;
	private readonly kicks: number[] = [];
	private readonly undo: () => void;
	/** what came down on the stage lately (recoil.svelte.ts) */
	blows?: () => readonly { at: number; power: number; down: number }[];
	/** beats into the music right now, null without any */
	beats?: () => number | null;
	/** 0..1.5: how far the music has got into her */
	groove = 0.6;
	private swayAt = 0; // s into the clip `sway`
	private time = 0; // 0..1: how much of her time the music keeps
	private readonly spots: Record<string, number>;

	constructor(private readonly spine: Spine, private readonly who: HostessId, private readonly mix: () => number, private readonly clock: () => number = () => performance.now()) {
		const { skeleton, state } = spine;
		this.face = new FaceMotion(skeleton as never, who); // first: it measures the rest pose
		this.bones = skeleton.bones;
		this.n = this.bones.length * CH;
		const make = () => new Float64Array(this.n);
		[this.raw, this.pose, this.speed, this.add, this.gap, this.gapSpeed] = [make(), make(), make(), make(), make(), make()];
		this.scratch = new (skeleton.constructor as new (data: Skeleton['data']) => Skeleton)(skeleton.data);
		this.swayClip = skeleton.data.findAnimation('sway');
		this.still = this.sample(skeleton.data.findAnimation('idle'), 0, make());
		const fire = skeleton.data.findAnimation('fire');
		if (fire) {
			const from = this.sample(fire, 0, make());
			for (let i = 0; i <= Math.ceil(fire.duration * 240); i++) {
				const at = this.sample(fire, Math.min(fire.duration, i / 240), make());
				for (let k = 0; k < this.n; k++) at[k] -= from[k];
				this.recoil.push(at);
			}
		}
		this.spots = Object.fromEntries(['hips', 'waist', 'chest', 'neck', 'head'].map((name) => [name, this.bones.findIndex((b) => b.data.name === name) * CH]));
		const named = (...names: string[]) => skeleton.slots.filter((slot) => names.includes(slot.data.name));
		const turning = skeleton.findBone('r3');
		this.coin = turning && { bone: turning, front: named('stock', 'rifle_rest'), back: named('gun_b', 'hand_b') };
		this.springs = this.buildSprings();

		const now = this.clock();
		if (carried && carried.who === who && now - carried.at < 500) {
			this.pose.set(carried.pose);
			this.speed.set(carried.speed);
			this.face.state = carried.face;
			this.phase = carried.phase;
			this.swayAt = carried.swayAt;
			this.weight = carried.weight;
			carried.springs.forEach((s, i) => Object.assign(this.springs[i], s));
			this.started = true;
		}

		const apply = state.apply, before = spine.beforeUpdateWorldTransforms, update = skeleton.updateWorldTransform;
		state.apply = (target) => {
			for (const bone of this.bones) bone.setToSetupPose();
			return apply.call(state, target);
		};
		spine.beforeUpdateWorldTransforms = (object) => { this.step(); before?.(object); };
		skeleton.updateWorldTransform = (physics) => {
			update.call(skeleton, NO_PHYSICS);
			this.swing();
			update.call(skeleton, physics);
		};
		this.undo = () => {
			state.apply = apply;
			spine.beforeUpdateWorldTransforms = before;
			skeleton.updateWorldTransform = update;
		};
	}

	destroy() { this.undo(); }

	/** the gun goes off at `at` (performance.now()) */
	kick(at = this.clock()) { this.kicks.push(at); }

	private sample(clip: Animation | null, time: number, out: Float64Array) {
		for (const bone of this.scratch.bones) bone.setToSetupPose();
		clip?.apply(this.scratch, time, time, false, [], 1, SETUP, MIX_IN);
		return this.read(this.scratch.bones, out);
	}
	private read(bones: Bone[], out: Float64Array) {
		bones.forEach((b, i) => { const k = i * CH; out[k] = b.rotation; out[k + 1] = b.x; out[k + 2] = b.y; out[k + 3] = b.scaleX; out[k + 4] = b.scaleY; });
		return out;
	}

	/** the gap left `t` s after a change that started with the gap x0 closing at v0: no jump in place or speed, still at the end */
	private left(x0: number, v0: number, t: number) {
		const T = this.length;
		if (t >= T) return 0;
		const u = t / T, v = v0 * T;
		return x0 + u * (v + u * u * (-(10 * x0 + 6 * v) + u * (15 * x0 + 8 * v - u * (6 * x0 + 3 * v))));
	}

	private step() {
		const now = this.clock(), dt = this.last < 0 ? 0 : Math.min(0.1, Math.max(0, (now - this.last) / 1000));
		this.last = now;
		this.read(this.bones, this.raw);
		const track = this.spine.state.tracks[0], name = track?.animation?.name ?? '';
		this.age += dt;
		if (track && track !== this.entry) {
			this.entry = track;
			if (this.started) this.change(track, dt);
			else this.age = 9;
			this.started = true;
		}
		const open = this.age < this.length;
		for (let k = 0; k < this.n; k++) {
			const at = this.raw[k] + (open ? this.left(this.gap[k], this.gapSpeed[k], this.age) : 0);
			if (dt > 0.0005) this.speed[k] = (at - this.pose[k]) / dt;
			this.pose[k] = at;
		}
		this.face.update(dt, this.talk);

		// breath, weight and the odd small turn of the head; shots on top
		this.phase += dt;
		this.weight += ((SWAY[name] ?? 0.45) - this.weight) * (1 - Math.exp(-dt / 0.35));
		const beats = this.beats?.() ?? null;
		this.keepTime(beats, dt);
		if (this.swayClip) this.sample(this.swayClip, this.swayAt, this.add);
		else this.add.set(this.still);
		for (let k = 0; k < this.n; k++) this.add[k] = (this.add[k] - this.still[k]) * this.weight;
		this.feel(now, beats);
		for (let i = this.kicks.length - 1; i >= 0; i--) {
			const at = ((now - this.kicks[i]) / 1000) * 240;
			if (at >= this.recoil.length - 1) { this.kicks.splice(i, 1); continue; }
			if (at < 0) continue;
			const j = Math.floor(at), a = this.recoil[j], b = this.recoil[j + 1];
			for (let k = 0; k < this.n; k++) this.add[k] += a[k] + (b[k] - a[k]) * (at - j);
		}
		this.bones.forEach((b, i) => {
			const k = i * CH;
			b.rotation = this.pose[k] + this.add[k]; b.x = this.pose[k + 1] + this.add[k + 1]; b.y = this.pose[k + 2] + this.add[k + 2];
			b.scaleX = this.pose[k + 3] + this.add[k + 3]; b.scaleY = this.pose[k + 4] + this.add[k + 4];
		});
		if (this.coin) {
			const { bone, front, back } = this.coin, near = bone.scaleY > 0;
			// edge-on it is still as thick as a barrel
			if (Math.abs(bone.scaleY) < 0.1) bone.scaleY = near ? 0.1 : -0.1;
			for (const slot of front) slot.color.a = near ? 1 : 0;
			for (const slot of back) slot.color.a = near ? 0 : 1;
		}
		const look = this.weight * (0.9 * Math.sin(this.phase * 0.71) + 0.55 * Math.sin(this.phase * 1.63 + 1.1));
		const head = this.spine.skeleton.findBone('head'), neck = this.spine.skeleton.findBone('neck');
		if (head) head.rotation += look;
		if (neck) neck.rotation += 0.45 * look;
		if (this.spine.parent && dt > 0) {
			carried = { who: this.who, at: now, pose: this.pose, speed: this.speed, face: this.face.state, phase: this.phase, swayAt: this.swayAt, weight: this.weight, springs: this.springs.map(({ x, v }) => ({ x, v })) };
		}
	}

	/** the sway runs at its own pace without music; with it, it eases onto the bar and stays there */
	private keepTime(beats: number | null, dt: number) {
		const length = this.swayClip?.duration || 6;
		this.time += ((beats === null ? 0 : 1) - this.time) * (1 - Math.exp(-dt / 0.6));
		let rate = 1;
		if (beats !== null) {
			const off = ((((beats / SWAY_BEATS) * length - this.swayAt) % length) + 1.5 * length) % length - length / 2;
			// behind or ahead is made up over a second or two, never in a jump
			rate = this.rate(beats, dt) * (1 + Math.max(-0.45, Math.min(0.45, off * 0.9)));
		}
		this.swayAt = (this.swayAt + dt * rate + length) % length;
	}
	private lastBeats = -1;
	private tempo = 1;
	/** how fast the clip has to run for a turn every SWAY_BEATS: measured, the music may change under her */
	private rate(beats: number, dt: number) {
		const went = beats - this.lastBeats;
		this.lastBeats = beats;
		if (dt > 0.004 && went > 0 && went / dt < 3) this.tempo += (((went / dt) * (this.swayClip?.duration || 6)) / SWAY_BEATS - this.tempo) * 0.08;
		return this.tempo;
	}
	/** the beat and the blows, added to the pose */
	private feel(now: number, beats: number | null) {
		const { hips, waist, chest, neck, head } = this.spots, add = this.add;
		if (beats !== null) {
			// lowest on the beat; every other one to the other side
			const nod = (0.5 + 0.5 * Math.cos(2 * Math.PI * beats)) ** 2, side = Math.cos(Math.PI * beats), a = this.groove * this.weight * this.time;
			add[hips + 2] -= 2.6 * a * nod;
			add[chest] += 0.42 * a * side;
			add[neck + 2] -= 0.9 * a * nod;
			add[head] += 0.95 * a * side * nod - 0.3 * a * side;
		}
		for (const blow of this.blows?.() ?? []) {
			const t = (now - blow.at) / 1000;
			if (t <= 0 || t > 1.1 || blow.power < 4) continue;
			const size = Math.min(1, blow.power / 12) * blow.down;
			add[hips + 2] -= 15 * size * jar(t);
			add[hips] += 0.9 * size * jar(t);
			add[waist] -= 1.5 * size * jar(t - 0.02);
			add[chest] += 2.1 * size * jar(t - 0.04);
			add[neck] -= 1.2 * size * jar(t - 0.06);
			add[head] += 3.4 * size * jar(t - 0.08);
			add[head + 2] -= 2.5 * size * jar(t - 0.05);
		}
	}

	/** a new clip: the gap to it, and how fast that gap was changing */
	private change(track: { animation: Animation | null; timeScale: number; getAnimationTime(): number }, dt: number) {
		const clip = track.animation, t = track.getAnimationTime(), h = 1 / 120;
		const a = this.sample(clip, t, new Float64Array(this.n)), b = this.sample(clip, Math.min(clip?.duration ?? 0, t + h), new Float64Array(this.n));
		this.length = Math.max(0.05, this.mix());
		this.bones.forEach((bone, i) => {
			for (let c = 0; c < CH; c++) {
				const k = i * CH + c;
				this.gap[k] = this.pose[k] + this.speed[k] * dt - this.raw[k];
				const v = this.speed[k] - ((b[k] - a[k]) / h) * track.timeScale;
				// a hand flung the other way may overshoot, but not by more than this
				const most = (c === 0 ? 60 : c < 3 ? 40 : 0.3) / this.length;
				this.gapSpeed[k] = Math.max(-most, Math.min(most, v));
			}
		});
		this.age = 0;
	}

	private buildSprings(): Spring[] {
		const s = this.scratch, up = Math.sign(s.scaleY) || 1;
		for (const bone of s.bones) bone.setToSetupPose();
		s.updateWorldTransform(NO_PHYSICS);
		return (CAST_SPRINGS[this.who] as readonly SpringRow[]).map(({ bone: name, tip, from, ...numbers }) => {
			const index = s.bones.findIndex((b) => b.data.name === name), bone = s.bones[index], parent = bone.parent!;
			const dx = tip[0] - bone.worldX, dy = tip[1] - bone.worldY * up, length = Math.hypot(dx, dy);
			// `from`: a strip on a planted leg hardly moves with it; it is thrown by the hips above
			const thrower = from ? s.bones.findIndex((b) => b.data.name === from) : s.bones.indexOf(parent), d = s.bones[thrower];
			const det = d.a * d.d - d.b * d.c, x = bone.worldX - d.worldX, y = bone.worldY - d.worldY;
			return { ...numbers, bone: this.bones[index], parent: this.bones[index].parent!, drive: this.bones[thrower], lx: (x * d.d - y * d.b) / det, ly: (y * d.a - x * d.c) / det, dx: dx / length, dy: dy / length, length, rest: Math.atan2(parent.c * up, parent.a) * DEG,
				x: 0, v: 0, ax: 0, ay: 0, vx: 0, vy: 0, angle: 0, turn: 0, seen: false };
		});
	}
	private swungAt = -1;
	/** the springs, from where their roots are now: a root that changes speed throws them, a turning one drags them */
	private swing() {
		const now = this.clock(), dt = this.swungAt < 0 ? 0 : Math.min(0.05, Math.max(0, (now - this.swungAt) / 1000));
		this.swungAt = now;
		const up = Math.sign(this.spine.skeleton.scaleY) || 1;
		for (const s of this.springs) {
			if (dt > 0.0005) {
				const p = s.parent, d = s.drive, ax = d.a * s.lx + d.b * s.ly + d.worldX, ay = (d.c * s.lx + d.d * s.ly + d.worldY) * up;
				const angle = wrap(Math.atan2(p.c * up, p.a) * DEG - s.rest);
				const vx = (ax - s.ax) / dt, vy = (ay - s.ay) / dt, turn = wrap(angle - s.angle) / dt;
				const r = (angle + s.x) / DEG, px = -(Math.sin(r) * s.dx + Math.cos(r) * s.dy), py = Math.cos(r) * s.dx - Math.sin(r) * s.dy;
				if (s.seen) {
					const push = s.g * (((vx - s.vx) * px + (vy - s.vy) * py) / s.length) * DEG + s.gr * (turn - s.turn);
					s.v -= Math.max(-260, Math.min(260, push));
				}
				const w = 2 * Math.PI * s.f, steps = Math.ceil(dt * 240), h = dt / steps;
				const blow = gust(this.phase + 0.35 * s.ph);
				const rest = s.wind * ((1 + 0.8 * blow) * (Math.sin(Math.PI * this.phase + s.ph) + 0.4 * Math.sin(1.37 * this.phase + 2 * s.ph)) - 2.6 * blow) - s.gravity * angle;
				for (let i = 0; i < steps; i++) { s.v += (-w * w * (s.x - rest) - 2 * s.z * w * s.v) * h; s.x += s.v * h; }
				Object.assign(s, { ax, ay, vx, vy, angle, turn: s.seen ? turn : 0, seen: true });
			}
			s.bone.rotation = s.bone.data.rotation + s.max * Math.tanh(s.x / s.max);
		}
	}
}
