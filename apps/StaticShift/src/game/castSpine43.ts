import {
	AnimationState,
	AnimationStateData,
	Physics,
	RegionAttachment,
	Skeleton,
	SkeletonData,
	SkeletonJson,
	TextureRegion,
	type AttachmentLoader,
} from '../vendor/spine-core-4.3.13/index.js';
import { Container, Mesh, MeshGeometry, Texture } from 'pixi.js';
import type { CastWho } from '../components/CastFigure43.svelte';
import {
	BIG_ANCHOR,
	BIG_DRAWINGS,
	BIG_FPS,
	BIG_IN,
	BIG_LOOP,
	BIG_OUT,
	BIG_OUT_SHARED,
	BIG_UNITS_PER_PX,
	DRAWN_MOVES,
	MOVE_SETTLE_S,
	MOVE_STEPS,
	stepsFrames,
	type DrawnMove,
} from './castBigWin';
import { WARP_EDGE, holdBreath, sampleWarp, warpAt, warpFor, type CastWarps } from './castWarp';

/**
 * The cast as spine-motion-kit Spine 4.3 rigs (2026-11-09).
 *
 * The rigs (design/cast_v2/spine_r7*, packed by design/cast_v2/build_game_cast.py)
 * are region attachments only, but the hands, the head, the headphones and the
 * glasses SWAP drawings during the moves (fist → pointing hand, idle face →
 * grin). So each slot holds one mesh per drawing it can show and the one the
 * slot currently points at is the only one visible. The rest of the game keeps
 * the shared 4.2 runtime; this file is the only user of the vendored 4.3 one.
 *
 * Coordinates: skeleton units = source image px, y up, feet on y = 0. The view
 * flips y, so (0, 0) of the view is the point between the feet.
 */

export type CastRig = { skeleton: { spine: string }; staticShift: { prefix: string } };
/** a box in skeleton units, y UP */
export type CastBox = { minX: number; maxX: number; minY: number; maxY: number };

// The textures are separate Pixi frames, so no Spine atlas: a unit region makes
// the region attachment size its quad from its own width/height.
const loader: AttachmentLoader = {
	newRegionAttachment: (_skin, _placeholder, name, _path, sequence) => {
		const region = new TextureRegion();
		region.u2 = region.v2 = 1;
		region.width = region.height = region.originalWidth = region.originalHeight = 1;
		sequence.regions.fill(region);
		return new RegionAttachment(name, sequence);
	},
	newMeshAttachment: () => {
		throw new Error('Static Shift cast rigs have no mesh attachments');
	},
	newBoundingBoxAttachment: () => {
		throw new Error('Static Shift cast rigs have no bounding boxes');
	},
	newPathAttachment: () => {
		throw new Error('Static Shift cast rigs have no paths');
	},
	newPointAttachment: () => {
		throw new Error('Static Shift cast rigs have no points');
	},
	newClippingAttachment: () => {
		throw new Error('Static Shift cast rigs have no clipping');
	},
};

type Part = { attachment: RegionAttachment; mesh: Mesh; positions: Float32Array };
/** which sheet a drawn run plays: the big win (in / loop / out) or one of the one-shot moves (castBigWin.ts) */
type Sheet = 'big' | DrawnMove;
/** a hand-drawn run (castBigWin.ts) while it plays */
type BigRun = {
	sheet: Sheet;
	phase: 'settle' | 'in' | 'loop' | 'out';
	frame: number;
	then: string[];
	endAfterCycle: boolean;
	settle: number;
	/**
	 * the next drawn run, asked for while this one plays: it starts on the rest drawing this one ends on, so two
	 * drawn moves meet without a cut (a win_big during the way out, a collect during the pump, as Sumo chains them)
	 */
	again: { sheet: Sheet; then: string[] } | null;
	/** the rig clip to go on to when the drawings end ('ready': a spin started meanwhile); null = idle */
	tail: string | null;
};
const isMove = (name: string): name is DrawnMove => (DRAWN_MOVES as readonly string[]).includes(name);
/** seconds the rig takes to mix home to idle before the drawings take over (from a point, a shrug, a nod) */
const BIG_SETTLE_S = 0.2;
const BIG_CLIPS = ['win_big', 'win_big_loop', 'win_big_end'];

export const readCastData = (json: CastRig) => {
	if (!json.skeleton.spine.startsWith('4.3.')) throw new Error('Static Shift cast needs a Spine 4.3 rig');
	return new SkeletonJson(loader).readSkeletonData(json);
};

const corners = new Float32Array(8);
/**
 * The ink's reach over a whole clip, in skeleton units (y up): every frame at
 * 30 fps on a private skeleton, every visible quad (crops are alpha-tight).
 * Taken from the rig itself so a re-rig can never leave stale layout numbers.
 */
export const measureClip = (data: SkeletonData, animation: string): CastBox => {
	if (!data.findAnimation(animation)) throw new Error(`Cast rig has no ${animation}`);
	const skeleton = new Skeleton(data);
	const state = new AnimationState(new AnimationStateData(data));
	const duration = state.setAnimation(0, animation, false).animation?.duration ?? 0;
	const box: CastBox = { minX: Infinity, maxX: -Infinity, minY: Infinity, maxY: -Infinity };
	skeleton.setupPose();
	for (let t = 0; ; t += 1 / 30) {
		state.update(t === 0 ? 0 : 1 / 30);
		state.apply(skeleton);
		skeleton.updateWorldTransform(Physics.none);
		for (const slot of skeleton.slots) {
			const pose = slot.getAppliedPose();
			const attachment = pose.attachment;
			if (!(attachment instanceof RegionAttachment)) continue;
			// the raised forearm is drawn diagonally and stretched while the arm is up: its crop box is mostly empty and
			// would shrink the whole figure; the upper arm and the hand around it already bound it (2026-11-12)
			if (attachment.name === 'arm_r_lower_up') continue;
			attachment.computeWorldVertices(slot, attachment.getOffsets(pose), corners, 0, 2);
			for (let k = 0; k < 8; k += 2) {
				box.minX = Math.min(box.minX, corners[k]);
				box.maxX = Math.max(box.maxX, corners[k]);
				box.minY = Math.min(box.minY, corners[k + 1]);
				box.maxY = Math.max(box.maxY, corners[k + 1]);
			}
		}
		if (t >= duration) break;
	}
	return box;
};

const regionAttachments = (skeleton: Skeleton) => {
	const out: { slotIndex: number; attachment: RegionAttachment }[] = [];
	const skin = skeleton.data.defaultSkin;
	if (!skin) throw new Error('Static Shift cast rig has no default skin');
	for (const entry of skin.getAttachments()) {
		if (!(entry.attachment instanceof RegionAttachment)) throw new Error(`Cast attachment ${entry.placeholder} is not a region`);
		out.push({ slotIndex: entry.slotIndex, attachment: entry.attachment });
	}
	return out;
};

/** the drawn figure's mesh, vertices across and down */
const BIG_VX = 21;
const BIG_VY = 29;
/** the rig parked on idle t = 0, which is drawing 0 */
const RIG_REST = [0, 0] as const;

export class CastSpine43 {
	readonly view = new Container();
	readonly skeleton: Skeleton;
	readonly state: AnimationState;
	/** fired at the rig's keyed events (gaze `throw`, win_big `hat_off`, win_big_end `hat_on`) */
	onEvent: ((name: string) => void) | null = null;
	private readonly parts = new Map<RegionAttachment, Part>();
	private readonly shown: (Part | null)[];
	private readonly slotLayers: Container[] = [];
	private lastMs: number | null = null;
	/** the hand-drawn sheets (useBigWin / useDrawn): the big win instead of the rig's own win_big clips, the moves */
	private sheets: Partial<Record<Sheet, Texture[]>> = {};
	/** the drawing on screen: a mesh, so it can be pushed toward its neighbours (castWarp.ts); at rest it is the plain quad */
	private bigSprite: Mesh<MeshGeometry> | null = null;
	private bigUnits = 1;
	private warps: CastWarps | null = null;
	private big: BigRun | null = null;
	private bigClock = 0;

	constructor(json: CastRig, data: SkeletonData, texture: (name: string) => Texture | undefined, label: string) {
		this.view.label = label;
		this.skeleton = new Skeleton(data);
		const stateData = new AnimationStateData(data);
		stateData.defaultMix = 0.16;
		// ready_up starts at the crouch's depth: a short mix, or the stand-up waits on a 0.16 s blend (12-14)
		if (data.findAnimation('ready') && data.findAnimation('ready_up')) stateData.setMix('ready', 'ready_up', 0.08);
		this.state = new AnimationState(stateData);
		this.state.addListener({ event: (_entry, event) => this.onEvent?.(event.data.name) });

		// One layer per slot, in draw order (the rigs key no draw-order changes).
		for (const slot of this.skeleton.drawOrder.appliedPose) {
			const layer = new Container({ label: slot.data.name });
			this.slotLayers[slot.data.index] = layer;
			this.view.addChild(layer);
		}
		const sources = new Map<unknown, Texture>();
		for (const { slotIndex, attachment } of regionAttachments(this.skeleton)) {
			const name = json.staticShift.prefix + attachment.name;
			const frame = texture(name);
			if (!frame) throw new Error(`Missing cast texture ${name}`);
			// One texture per atlas page; the UVs pick the frame out of it.
			let page = sources.get(frame.source);
			if (!page) sources.set(frame.source, (page = new Texture({ source: frame.source })));
			attachment.updateSequence();
			const unit = attachment.sequence.getUVs(0);
			const { x, y, width, height } = frame.frame;
			const uvs = new Float32Array(8);
			for (let i = 0; i < 8; i += 2) {
				uvs[i] = (x + unit[i] * width) / frame.source.width;
				uvs[i + 1] = (y + unit[i + 1] * height) / frame.source.height;
			}
			const positions = new Float32Array(8);
			const mesh = new Mesh({
				geometry: new MeshGeometry({ positions, uvs, indices: new Uint32Array([0, 1, 2, 2, 3, 0]) }),
				texture: page,
			});
			mesh.label = attachment.name;
			mesh.visible = false;
			this.slotLayers[slotIndex].addChild(mesh);
			this.parts.set(attachment, { attachment, mesh, positions });
		}
		this.shown = this.skeleton.slots.map(() => null);
		this.skeleton.setupPose();
		this.state.setAnimation(0, 'idle', true);
		this.update(0);
		this.lastMs = null;
		// QA (dev only): headless filming reaches the live figures here
		if (import.meta.env.DEV) ((globalThis as unknown as { __ssCast?: Record<string, CastSpine43> }).__ssCast ??= {})[label] = this;
	}

	/** QA: which drawing of the hand-drawn run shows, or null when the rig shows */
	bigDrawing() {
		const frames = this.big ? this.sheets[this.big.sheet] : null;
		return this.big && this.big.phase !== 'settle' && frames && this.bigSprite ? frames.indexOf(this.bigSprite.texture) : null;
	}

	/** a hand-drawn run (big win or move) is playing or mixing in */
	drawing() {
		return this.big !== null;
	}

	/** the drawn run queued after the one playing (it starts on the rest drawing), or null */
	queued(): string | null {
		const next = this.big?.again?.sheet ?? null;
		return next === 'big' ? 'win_big' : next;
	}

	/** whether the figure has the drawn sheet for `move` (else the caller plays a rig clip instead) */
	hasMove(move: DrawnMove) {
		return !!this.sheets[move];
	}

	/** where a drawn run goes when it ends: 'ready' (a spin started meanwhile) or null (idle) */
	setTail(clip: string | null) {
		if (this.big) this.big.tail = clip;
	}

	update(timeMs: number) {
		const delta = this.lastMs === null ? 0 : Math.max(0, Math.min(0.1, (timeMs - this.lastMs) / 1000));
		this.lastMs = timeMs;
		if (this.big?.phase === 'settle') {
			// the rig mixes home to idle first, then hands over to drawing 0 (its own rest drawing)
			this.big.settle -= delta;
			if (this.big.settle <= 0) {
				this.swapToDrawings();
				return;
			}
		} else if (this.big) {
			// the rig waits hidden on idle t = 0 (= drawing 0) and comes back on it
			this.stepBig(delta);
			if (this.big) return;
		}
		this.state.update(delta);
		this.state.apply(this.skeleton);
		this.skeleton.update(delta);
		this.skeleton.updateWorldTransform(Physics.update);
		const slots = this.skeleton.slots;
		for (let i = 0; i < slots.length; i++) {
			const slot = slots[i];
			const pose = slot.getAppliedPose();
			const attachment = pose.attachment;
			const part = attachment instanceof RegionAttachment ? (this.parts.get(attachment) ?? null) : null;
			const was = this.shown[i];
			if (was !== part) {
				if (was) was.mesh.visible = false;
				if (part) part.mesh.visible = true;
				this.shown[i] = part;
			}
			if (!part) continue;
			part.attachment.computeWorldVertices(slot, part.attachment.getOffsets(pose), part.positions, 0, 2);
			for (let k = 1; k < 8; k += 2) part.positions[k] = -part.positions[k];
			part.mesh.alpha = pose.color.a;
			part.mesh.geometry.getBuffer('aPosition').update();
		}
	}

	/** The clip on the base track, or null between clips (the drawn big win reports the rig clip it stands in for, a
	 *  drawn move its own name). */
	current() {
		if (this.big && this.big.sheet !== 'big') return this.big.sheet;
		if (this.big) return this.big.phase === 'in' || this.big.phase === 'settle' ? 'win_big' : this.big.phase === 'loop' ? 'win_big_loop' : 'win_big_end';
		return this.state.getTrack(0)?.animation?.name ?? null;
	}

	/** Seconds into the clip on the base track (animation time, which lags the wall clock when frames drop). */
	clipTime() {
		if (this.big) return this.big.frame / BIG_FPS;
		return this.state.getTrack(0)?.trackTime ?? 0;
	}

	/** Play `name` once (or looping) now, then each of `then` in turn; the last one loops. */
	play(name: string, then: string[] = ['idle'], loop = false) {
		if (this.sheets.big && BIG_CLIPS.includes(name)) {
			this.playBig(name, then);
			return;
		}
		if (isMove(name) && this.sheets[name]) {
			this.playMove(name, then);
			return;
		}
		if (this.big) this.stopBig();
		this.state.setAnimation(0, name, loop);
		then.forEach((next, i) => this.state.addAnimation(0, next, i === then.length - 1, 0));
	}

	/** Replace whatever is queued after the current clip. */
	queue(names: string[]) {
		if (this.big) {
			this.big.then = [...names];
			if (this.big.phase === 'loop' && names[0] === 'win_big_end') this.endLoop();
			return;
		}
		const current = this.state.getTrack(0);
		if (current) this.state.clearNext(current);
		names.forEach((next, i) => this.state.addAnimation(0, next, i === names.length - 1, 0));
	}

	/**
	 * Play the hand-drawn big win (castBigWin.ts) instead of the rig's win_big clips. `frames` is the
	 * figure's sheet in atlas order; a sheet of another length is ignored (the rig keeps its own clips).
	 */
	useBigWin(frames: Texture[] | null, who: CastWho) {
		this.useSheet('big', frames, who);
	}

	/** A hand-drawn move (castBigWin.ts MOVE_STEPS): `play(move)` plays it once instead of a rig clip. */
	useDrawn(move: DrawnMove, frames: Texture[] | null, who: CastWho) {
		this.useSheet(move, frames, who);
	}

	/** the in-between warps of the drawn sheets (castWarp.ts); without them the drawings cut, as before 12-28 */
	useWarps(warps: CastWarps | null) {
		this.warps = warps;
	}

	private useSheet(sheet: Sheet, frames: Texture[] | null, who: CastWho) {
		if (!frames || frames.length !== BIG_DRAWINGS || this.sheets[sheet]) return;
		this.sheets[sheet] = frames;
		// every sheet shares the rest drawing, canvas and anchor: one sprite shows them all
		if (this.bigSprite) return;
		const uvs = new Float32Array(BIG_VX * BIG_VY * 2);
		const indices: number[] = [];
		for (let j = 0; j < BIG_VY; j++)
			for (let i = 0; i < BIG_VX; i++) {
				const k = j * BIG_VX + i;
				uvs[k * 2] = i / (BIG_VX - 1);
				uvs[k * 2 + 1] = j / (BIG_VY - 1);
				if (i < BIG_VX - 1 && j < BIG_VY - 1) indices.push(k, k + 1, k + BIG_VX, k + 1, k + BIG_VX + 1, k + BIG_VX);
			}
		const geometry = new MeshGeometry({ positions: new Float32Array(BIG_VX * BIG_VY * 2), uvs, indices: new Uint32Array(indices) });
		const sprite = new Mesh({ geometry, texture: frames[0] });
		sprite.label = `ss-cast-big-${who}`;
		sprite.visible = false;
		this.bigUnits = BIG_UNITS_PER_PX[who];
		sprite.scale.set(this.bigUnits);
		// view space is y down, the mesh's origin is the point between the drawing's feet
		sprite.position.set(BIG_ANCHOR[who].x, -BIG_ANCHOR[who].y);
		this.bigSprite = sprite;
		this.view.addChild(sprite);
	}

	/** a drawn move: from rest, or after the run that is playing (they meet on the rest drawing) */
	private playMove(move: DrawnMove, then: string[]) {
		const big = this.big;
		if (big) {
			// a queued big win keeps its place; the latest move otherwise
			if (big.again?.sheet !== 'big' && !(big.sheet === move && big.phase === 'settle')) big.again = { sheet: move, then: [...then] };
			return;
		}
		this.startBig(then, move);
	}

	/** win_big starts the drawings; win_big_loop / win_big_end steer a run that is already playing */
	private playBig(name: string, then: string[]) {
		const big = this.big;
		if (big && big.sheet !== 'big') {
			// a move is playing: the big win starts as it lands on the rest drawing, and its end steers the queued run
			if (name === 'win_big') big.again = { sheet: 'big', then: [...then] };
			else if (big.again?.sheet === 'big') {
				if (name === 'win_big_end') big.again.then = ['win_big_end', ...then];
				else big.again.then = ['win_big_loop'];
			}
			return;
		}
		if (name === 'win_big') {
			// a higher tier while it plays only changes what follows; anything else starts it from rest
			if (big && (big.phase === 'settle' || big.phase === 'in' || big.phase === 'loop')) {
				big.then = [...then];
				if (big.phase === 'loop' && then[0] !== 'win_big_loop') this.endLoop();
				return;
			}
			if (big?.phase === 'out') {
				// the way out ends on the rest drawing, where a new run starts: no cut mid-move (a big win closing
				// straight into the broadcast wipe's mascotThrow)
				big.again = { sheet: 'big', then: [...then] };
				return;
			}
			this.startBig(then);
			return;
		}
		if (!big) {
			// asked for the middle or the end with nothing playing: the rig is at rest already
			if (name === 'win_big_loop') this.startBig(['win_big_loop']);
			return;
		}
		if (name === 'win_big_end') {
			big.then = [...then];
			if (big.phase === 'loop') this.endLoop();
			else if (big.phase === 'in' || big.phase === 'settle') big.then = ['win_big_end', ...then];
		} else if (big.phase === 'in' || big.phase === 'settle') {
			big.then = ['win_big_loop'];
		}
	}

	private startBig(then: string[], sheet: Sheet = 'big') {
		if (!this.bigSprite) return;
		// always mixed home first, even from idle: its breath (or a nod, a point, the spin crouch) eases onto
		// idle t = 0, the pose drawing 0 is drawn on, instead of snapping to it
		const settle = sheet === 'big' ? BIG_SETTLE_S : MOVE_SETTLE_S[sheet];
		this.big = { sheet, phase: 'settle', frame: 0, then: [...then], endAfterCycle: false, settle, again: null, tail: null };
		const entry = this.state.setAnimation(0, 'idle', true);
		entry.mixDuration = settle;
	}

	/** the queued run takes over on the rest drawing the last one ended on */
	private chain(next: { sheet: Sheet; then: string[] }) {
		const big = this.big;
		if (!big) return;
		big.sheet = next.sheet;
		big.phase = 'in';
		big.then = next.then;
		big.again = null;
		big.endAfterCycle = false;
		big.frame = 0;
		this.bigClock = 0;
	}

	private swapToDrawings() {
		if (!this.big || !this.bigSprite) return;
		// the rig parks hidden on idle t = 0, the rest drawing the sheet starts and ends on
		const entry = this.state.setAnimation(0, 'idle', true);
		entry.mixDuration = 0;
		this.state.update(0);
		this.state.apply(this.skeleton);
		this.big.phase = 'in';
		this.big.frame = 0;
		this.bigClock = 0;
		for (const layer of this.slotLayers) layer.visible = false;
		this.bigSprite.visible = true;
		this.poseBig();
	}

	/** out of the loop: straight on when the loop is in its first half (the same drawings), else after this cycle */
	private endLoop() {
		const big = this.big;
		if (!big || big.phase !== 'loop') return;
		const pos = big.frame % stepsFrames(BIG_LOOP);
		if (pos < BIG_OUT_SHARED - WARP_EDGE) {
			big.phase = 'out';
			big.frame = pos;
			this.bigClock = pos / BIG_FPS;
		} else {
			big.endAfterCycle = true;
		}
	}

	private stepBig(delta: number) {
		const big = this.big;
		if (!big) return;
		this.bigClock += delta;
		big.frame = Math.floor(this.bigClock * BIG_FPS + 1e-6);
		if (big.sheet !== 'big') {
			// a move plays once, rest drawing to rest drawing
			if (big.frame >= stepsFrames(MOVE_STEPS[big.sheet])) {
				if (big.again) this.chain(big.again);
				else {
					this.stopBig();
					return;
				}
			}
		} else if (big.phase === 'in' && big.frame >= stepsFrames(BIG_IN)) {
			const next = big.then.shift();
			big.phase = next === 'win_big_loop' ? 'loop' : 'out';
			big.frame = 0;
			this.bigClock = 0;
		} else if (big.phase === 'loop') {
			const cycle = stepsFrames(BIG_LOOP);
			if (big.endAfterCycle && big.frame >= cycle) {
				big.phase = 'out';
				big.frame = 0;
				this.bigClock = 0;
				big.endAfterCycle = false;
			} else if (big.frame >= cycle) {
				big.frame %= cycle;
				this.bigClock = big.frame / BIG_FPS;
			}
		} else if (big.phase === 'out' && big.frame >= stepsFrames(BIG_OUT)) {
			if (big.again) {
				this.chain(big.again);
			} else {
				this.stopBig();
				return;
			}
		}
		this.poseBig();
	}

	private poseBig() {
		const big = this.big;
		const frames = big ? this.sheets[big.sheet] : null;
		if (!big || !this.bigSprite || !frames) return;
		const steps = big.sheet !== 'big' ? MOVE_STEPS[big.sheet] : big.phase === 'in' ? BIG_IN : big.phase === 'loop' ? BIG_LOOP : BIG_OUT;
		// which step, and how far into its hold: the clock itself, not the whole frame, so a 120 Hz screen moves 120 times
		let at = this.bigClock * BIG_FPS;
		let i = 0;
		while (i < steps.length - 1 && at + 1e-6 >= steps[i][1]) at -= steps[i++][1];
		const [drawing, hold] = steps[i];
		at = Math.max(0, Math.min(hold, at));
		// the rig stands on the rest drawing before a run and after it (a neighbour of 0 frames); the big win's phases meet
		// on F5 -> M_56
		const loopEnd = BIG_LOOP[BIG_LOOP.length - 1];
		const before = i > 0 ? steps[i - 1] : big.sheet !== 'big' ? RIG_REST : big.phase === 'in' ? null : loopEnd;
		const after = i < steps.length - 1 ? steps[i + 1] : big.sheet !== 'big' ? null : big.phase === 'out' ? RIG_REST : BIG_LOOP[0];
		const w = warpAt(at, hold, before && before[0] !== drawing ? before[1] : null, after && after[0] !== drawing ? after[1] : null);
		const other = w.toward < 0 ? before : w.toward > 0 ? after : null;
		const warp = other && w.amount > 0 ? warpFor(this.warps, big.sheet === 'big' ? 'win_big' : big.sheet, drawing, other[0]) : null;

		const texture = frames[drawing];
		if (this.bigSprite.texture !== texture) this.bigSprite.texture = texture;
		const anchor = texture.defaultAnchor ?? { x: 0.5, y: 1 };
		const { geometry } = this.bigSprite;
		const vertices = geometry.positions;
		const moved: [number, number] = [0, 0];
		for (let j = 0; j < BIG_VY; j++)
			for (let c = 0; c < BIG_VX; c++) {
				const k = (j * BIG_VX + c) * 2;
				let x = (c / (BIG_VX - 1) - anchor.x) * texture.width;
				let y = (j / (BIG_VY - 1) - anchor.y) * texture.height;
				if (warp) {
					sampleWarp(warp, x, y, moved);
					x += w.amount * moved[0];
					y += w.amount * moved[1];
				}
				vertices[k] = x;
				vertices[k + 1] = y;
			}
		geometry.getBuffer('aPosition').update();
		const [bx, by] = holdBreath(at, hold);
		this.bigSprite.scale.set(this.bigUnits * bx, this.bigUnits * by);
	}

	/** back to the rig on idle t = 0 (the rest drawing), with whatever else was queued after the big win */
	private stopBig() {
		const after = (this.big?.then ?? []).filter((name) => !BIG_CLIPS.includes(name) && name !== 'idle' && !isMove(name));
		const tail = this.big?.tail ?? null;
		this.big = null;
		if (this.bigSprite) this.bigSprite.visible = false;
		for (const layer of this.slotLayers) layer.visible = true;
		const entry = this.state.setAnimation(0, 'idle', true);
		entry.mixDuration = 0;
		if (after.length) this.play(after[0], after.slice(1).length ? after.slice(1) : ['idle']);
		// a spin started while the drawings played: down into its crouch from the rest pose (idle t = 0)
		else if (tail === 'ready') this.state.setAnimation(0, 'ready', true).mixDuration = 0.16;
		this.lastMs = null;
	}

	destroy() {
		this.state.clearTracks();
		this.onEvent = null;
		for (const { mesh } of this.parts.values()) mesh.geometry.destroy();
		this.bigSprite?.geometry.destroy();
		this.view.removeFromParent();
		// the atlas belongs to the asset loader; only this figure's meshes go
		this.view.destroy({ children: true });
	}
}
