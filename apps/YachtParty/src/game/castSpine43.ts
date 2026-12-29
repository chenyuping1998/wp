import {
	Animation,
	AnimationState,
	AnimationStateData,
	Interpolation,
	MeshAttachment,
	Physics,
	RegionAttachment,
	Skeleton,
	SkeletonData,
	SkeletonJson,
	TextureRegion,
	type AttachmentLoader,
	type Sequence,
	type Slot,
	type TrackEntry,
} from '../vendor/spine-core-4.3.13/index.js';
import { Container, Mesh, MeshGeometry, Sprite, Texture } from 'pixi.js';
import { castDrawn, drawnAt, drawnLength, type DrawnFrame, type DrawnSet } from './castDrawn';
import { blendTime, dress, nearestTime, type CastPoses, type LimbPose } from './castPose';
import { castSpineOn, type CastWho } from './castSet';

/**
 * The cast as spine-motion-kit Spine 4.3 rigs, run live (nothing is baked).
 * Same runtime path as apps/StaticShift/src/game/castSpine43.ts. The big one-shot moves
 * (gaze, gaze_dud, win_big, win_big_loop, win_big_end) are hand-drawn since 2026-12-02
 * (castDrawn.ts): the rig still runs those clips for timing, events and the queue, and
 * the drawing for the clip's track time is shown instead of the rig's parts.
 *
 * The rigs (packed by design/build_game_cast.py) are region attachments only, but
 * the hands, the head, the forearms and the captain's raised upper arm SWAP
 * drawings during the moves (fist -> pointing hand, idle face -> grin). So each
 * slot holds one mesh per drawing it can show and the one the slot currently
 * points at is the only one visible. The rest of the game keeps the shared 4.2
 * runtime; this file is the only user of the vendored 4.3 one.
 *
 * 12-29 (castSet.ts): a figure whose rig carries `poses` (design/build_cast_spine.py) plays every move itself: region
 * pieces and weighted meshes, no hand-drawn frames. Its arms' drawings follow the bend on show (castPose.ts), so any clip
 * can be cut into any other: the bones blend, the drawings go along.
 *
 * Coordinates: skeleton units = source image px, y up, the skeleton origin
 * between the feet. The view flips y, so (0, 0) of the view is that origin.
 */

export type CastRig = {
	skeleton: { spine: string };
	/** written by design/build_game_cast.py; `flip`: the figure is drawn facing the viewer's right and is mirrored here */
	yachtParty: { who: string; prefix: string; flip: boolean; fuse?: { slot: string; attachment: string; u: number; v: number }; poses?: CastPoses; ink?: Record<string, number[]> };
};

// The textures are separate Pixi frames, so no Spine atlas: a unit region makes
// the region attachment size its quad from its own width/height.
const unitRegion = (sequence: Sequence) => {
	const region = new TextureRegion();
	region.u2 = region.v2 = 1;
	region.width = region.height = region.originalWidth = region.originalHeight = 1;
	sequence.regions.fill(region);
	return sequence;
};
const loader: AttachmentLoader = {
	newRegionAttachment: (_skin, _placeholder, name, _path, sequence) => new RegionAttachment(name, unitRegion(sequence)),
	newMeshAttachment: (_skin, _placeholder, name, _path, sequence) => new MeshAttachment(name, unitRegion(sequence)),
	newBoundingBoxAttachment: () => {
		throw new Error('Cast rigs have no bounding boxes');
	},
	newPathAttachment: () => {
		throw new Error('Cast rigs have no paths');
	},
	newPointAttachment: () => {
		throw new Error('Cast rigs have no points');
	},
	newClippingAttachment: () => {
		throw new Error('Cast rigs have no clipping');
	},
};

type CastAttachment = RegionAttachment | MeshAttachment;
type Part = { attachment: CastAttachment; mesh: Mesh; positions: Float32Array; uvs: Float32Array };
const isCast = (attachment: unknown): attachment is CastAttachment => attachment instanceof RegionAttachment || attachment instanceof MeshAttachment;
/** the drawing's corners / mesh points in skeleton units (y up) into `out` */
const worldVertices = (skeleton: Skeleton, slot: Slot, attachment: CastAttachment, out: Float32Array) => {
	if (attachment instanceof MeshAttachment) attachment.computeWorldVertices(skeleton, slot, 0, attachment.worldVerticesLength, out, 0, 2);
	else attachment.computeWorldVertices(slot, attachment.getOffsets(slot.getAppliedPose()), out, 0, 2);
};
/** the thing a figure throws: drawn in the hand, not part of the figure's own reach */
const PROP_SLOTS = ['card', 'cork'];

export const readCastData = (json: CastRig) => {
	if (!json.skeleton.spine.startsWith('4.3.')) throw new Error('Cast needs a Spine 4.3 rig');
	return new SkeletonJson(loader).readSkeletonData(json);
};

const castAttachments = (skeleton: Skeleton) => {
	const out: { slotIndex: number; attachment: CastAttachment }[] = [];
	const skin = skeleton.data.defaultSkin;
	if (!skin) throw new Error('Cast rig has no default skin');
	for (const entry of skin.getAttachments()) {
		if (!isCast(entry.attachment)) throw new Error(`Cast attachment ${entry.placeholder} is neither a region nor a mesh`);
		out.push({ slotIndex: entry.slotIndex, attachment: entry.attachment });
	}
	return out;
};

type CastLog = { t: number; who: string; what: string; clip?: string; from?: number }[];
const devLog = (who: string, what: string, clip?: string, from?: number) => {
	if (!import.meta.env.DEV) return;
	const w = globalThis as unknown as { __TT_CAST__?: CastLog };
	(w.__TT_CAST__ ??= []).push({ t: performance.now(), who, what, clip, from });
};
/** the rig reports a clip's start inside setAnimation, before play() moves it in: put the real entry point on that row */
const devLogFrom = (who: string, clip: string, from: number) => {
	if (!import.meta.env.DEV) return;
	const log = (globalThis as unknown as { __TT_CAST__?: CastLog }).__TT_CAST__ ?? [];
	for (let i = log.length - 1; i >= 0; i--) {
		if (log[i].who === who && log[i].what === 'start') {
			if (log[i].clip === clip) log[i].from = from;
			return;
		}
	}
};

export class CastSpine43 {
	readonly view = new Container();
	readonly skeleton: Skeleton;
	readonly state: AnimationState;
	/** fired at the rig's keyed events (gaze `throw`, win_big `hat_off`, win_big_end `hat_on`) */
	onEvent: ((name: string) => void) | null = null;
	private readonly parts = new Map<CastAttachment, Part>();
	private readonly shown: (Part | null)[];
	private readonly slotLayers: Container[] = [];
	private lastMs: number | null = null;
	/** the hand-drawn moves (castDrawn.ts) and the sprite they show on, over the rig's (hidden) parts */
	private readonly drawn: DrawnSet;
	private readonly drawnSprite = new Sprite(Texture.EMPTY);
	private drawnNow: DrawnFrame | null = null;
	private readonly texture: (name: string) => Texture | undefined;
	/** the arms' painted bends of a figure whose rig plays every move (castSet.ts); null: the v23 set, drawn moves over a rig */
	private readonly poses: CastPoses | null;
	/** the arm paintings on show (castPose.ts `dress`) */
	private readonly arms: (LimbPose | undefined)[] = [];
	/** each region drawing's painted outline, fractions of its crop (design/build_cast_spine.py) */
	private readonly ink: Record<string, number[]> | undefined;
	/** the arms' angles on show (castPose.ts) */
	private angles: number[] = [];

	constructor(
		json: CastRig,
		data: SkeletonData,
		texture: (name: string) => Texture | undefined,
		readonly label: string,
		who = '',
	) {
		this.view.label = label;
		this.texture = texture;
		this.poses = json.yachtParty.poses ?? null;
		this.ink = json.yachtParty.ink;
		this.drawn = this.poses || castSpineOn(who as CastWho) ? {} : castDrawn(who);
		this.skeleton = new Skeleton(data);
		// mirrored about the origin between the feet (the hand-drawn frames are exported mirrored to match)
		if (json.yachtParty.flip) this.skeleton.scaleX = -1;
		// A drawn clip with no clip of its own in the rig (the host's anticipation, castDrawn.ts) gets one here, as long
		// as its drawings: the rig's idle keys under it (its parts are hidden while the drawings show). Added once to the
		// session's parsed rig (CastFigure loadCast), before the mixes below are set.
		const idle = data.findAnimation('idle');
		for (const [name, clip] of Object.entries(this.drawn))
			if (clip && idle && !data.findAnimation(name)) data.animations.push(new Animation(name, idle.timelines, drawnLength(clip)));
		const stateData = new AnimationStateData(data);
		stateData.defaultMix = 0.16;
		// Out of a hand-drawn clip the rig cuts straight to the next one: its own version of that clip (the kit's,
		// kept only for timing and events) must never show, not even blended for a mix (measure_cast.mjs relies on it).
		// Into another hand-drawn clip too (2026-12-05, 「可以再順一點」): the drawing shown is the new clip's from its
		// first frame, so a mix adds nothing on screen and only starts the queued clip that much early. With the
		// default 0.16 s, win_big -> win_big_loop cut win_big's raised hat (f6) from 0.33 s to 0.18 s, unlike the
		// timing Stone approved, and the loop ran 0.16 s ahead of Cast.svelte onLoopTop, so the host's win_big_end
		// started just past the loop's f6, on its first drawing (in-game drawing log, desktop and portrait).
		for (const name of Object.keys(this.drawn))
			for (const other of data.animations) if (other.name !== name) stateData.setMix(name, other.name, 0);
		// Out of the crouch's stand-up (ready_up, art/cast/tools/add_ready.py) into a hand-drawn clip: no mix either. It
		// ends on the rest pose, so the drawing takes over at once, as from idle; with a mix the rig would first blend
		// toward its own version of that clip for 0.16 s (showDrawn mixingIn) and then jump to the drawing.
		if (data.findAnimation('ready_up')) for (const name of Object.keys(this.drawn)) stateData.setMix('ready_up', name, 0);
		this.state = new AnimationState(stateData);
		this.state.addListener({
			event: (_entry, event) => {
				devLog(label, `event:${event.data.name}`);
				this.onEvent?.(event.data.name);
			},
			start: (entry) => devLog(label, 'start', entry.animation?.name, entry.trackTime),
		});

		// One layer per slot, in draw order (the rigs key no draw-order changes).
		for (const slot of this.skeleton.drawOrder.appliedPose) {
			const layer = new Container({ label: slot.data.name });
			this.slotLayers[slot.data.index] = layer;
			this.view.addChild(layer);
		}
		const sources = new Map<unknown, Texture>();
		for (const { slotIndex, attachment } of castAttachments(this.skeleton)) {
			const name = json.yachtParty.prefix + attachment.name;
			const frame = texture(name);
			if (!frame) throw new Error(`Missing cast texture ${name}`);
			// One texture per atlas page; the UVs pick the frame out of it.
			let page = sources.get(frame.source);
			if (!page) sources.set(frame.source, (page = new Texture({ source: frame.source })));
			attachment.updateSequence();
			const isMesh = attachment instanceof MeshAttachment;
			const unit = isMesh ? attachment.regionUVs : attachment.sequence.getUVs(0);
			const { x, y, width, height } = frame.frame;
			const uvs = new Float32Array(isMesh ? attachment.worldVerticesLength : 8);
			for (let i = 0; i < uvs.length; i += 2) {
				uvs[i] = (x + unit[i] * width) / frame.source.width;
				uvs[i + 1] = (y + unit[i + 1] * height) / frame.source.height;
			}
			const positions = new Float32Array(uvs.length);
			const mesh = new Mesh({
				geometry: new MeshGeometry({ positions, uvs, indices: new Uint32Array(isMesh ? attachment.triangles : [0, 1, 2, 2, 3, 0]) }),
				texture: page,
			});
			mesh.label = attachment.name;
			mesh.visible = false;
			this.slotLayers[slotIndex].addChild(mesh);
			this.parts.set(attachment, { attachment, mesh, positions, uvs: new Float32Array(unit) });
		}
		this.drawnSprite.label = 'drawn';
		this.drawnSprite.visible = false;
		this.view.addChild(this.drawnSprite);
		this.shown = this.skeleton.slots.map(() => null);
		this.skeleton.setupPose();
		this.state.setAnimation(0, 'idle', true);
		this.update(0);
		this.lastMs = null;
		// QA (dev only): headless filming reaches the live figures here
		if (import.meta.env.DEV) ((globalThis as unknown as { __ttCast?: Record<string, CastSpine43> }).__ttCast ??= {})[label] = this;
	}

	update(timeMs: number) {
		const delta = this.lastMs === null ? 0 : Math.max(0, Math.min(0.1, (timeMs - this.lastMs) / 1000));
		this.lastMs = timeMs;
		this.state.update(delta);
		this.state.apply(this.skeleton);
		this.skeleton.update(delta);
		this.skeleton.updateWorldTransform(Physics.update);
		if (this.poses) this.angles = dress(this.skeleton, this.poses, this.arms);
		// let go, and the flying one not on the stage yet: still in the hand, for two draws at most
		const stillHeld = this.gone && this.holdOn > 0 && !this.flying?.();
		this.holdOn = stillHeld ? this.holdOn - 1 : 0;
		const slots = this.skeleton.slots;
		for (let i = 0; i < slots.length; i++) {
			const slot = slots[i];
			const pose = slot.getAppliedPose();
			const attachment = pose.attachment;
			const thrown = this.gone && !stillHeld && PROP_SLOTS.includes(slot.data.name);
			const part = isCast(attachment) && !thrown ? (this.parts.get(attachment) ?? null) : null;
			const was = this.shown[i];
			if (was !== part) {
				if (was) was.mesh.visible = false;
				if (part) part.mesh.visible = true;
				this.shown[i] = part;
			}
			if (!part) continue;
			worldVertices(this.skeleton, slot, part.attachment, part.positions);
			for (let k = 1; k < part.positions.length; k += 2) part.positions[k] = -part.positions[k];
			part.mesh.alpha = pose.color.a;
			part.mesh.geometry.getBuffer('aPosition').update();
		}
		this.showDrawn();
	}

	/** the drawing for the base track's clip, when that clip is hand-drawn; otherwise the rig's parts */
	private showDrawn() {
		const track = this.state.getTrack(0);
		// Coming from a rig clip (idle, a hat pinch cut short), the rig first mixes back toward rest for its usual
		// 0.16 s, and only then the drawings take over: cutting straight to the rest drawing from a raised hand
		// would jump (the pinch's head sits 39 px higher than rest). Drawn -> drawn (win_big -> loop) never waits.
		// From idle (within 3-5 px of the rest image) the drawings start at once, in-betweens included.
		const from = track?.mixingFrom;
		const fromName = from?.animation?.name ?? '';
		const mixingIn = !!from && fromName !== 'idle' && track!.mixTime < track!.mixDuration && !this.drawn[fromName];
		const clip = track?.animation && !mixingIn ? this.drawn[track.animation.name] : undefined;
		const frame = clip ? drawnAt(clip, track!.trackTime) : null;
		const texture = frame ? this.texture(frame.key) : undefined;
		const next = frame && texture ? frame : null;
		if (next !== this.drawnNow) {
			if (!next !== !this.drawnNow) for (const layer of this.slotLayers) if (layer) layer.visible = !next;
			this.drawnNow = next;
			devLog(this.label, 'drawn', next?.key ?? 'rig');   // QA: every drawing switch, with its time (dev only)
			this.drawnSprite.visible = !!next;
			if (next && texture) {
				this.drawnSprite.texture = texture;
				this.drawnSprite.anchor.set(next.ax, next.ay);
				this.drawnSprite.scale.set(next.scale);
			}
		}
	}

	/** QA: the drawing on show, or null while the rig shows */
	drawnKey() {
		return this.drawnNow?.key ?? null;
	}

	/** The clip on the base track, or null between clips. */
	current() {
		return this.state.getTrack(0)?.animation?.name ?? null;
	}

	/** The clip queued after the one on the base track, or null. */
	next() {
		return this.state.getTrack(0)?.next?.animation?.name ?? null;
	}

	/** Seconds into the clip on the base track (animation time, which lags the wall clock when frames drop). */
	clipTime() {
		return this.state.getTrack(0)?.trackTime ?? 0;
	}

	/** plays every move on its own rig (castSet.ts); false: the v23 set, the drawn moves over a rig */
	get whole() {
		return !!this.poses;
	}

	/** the moment of `name`, between `a` and `b` s, at which its arms stand nearest to the ones on show (a whole figure; else `a`) */
	match(name: string, a = 0, b = Infinity) {
		return this.poses ? nearestTime(this.poses, this.angles, name, a, b) : a;
	}

	/** a queued clip of a whole figure starts on the very pose the one before it ends on: no blend, so none of either is cut short */
	private follow(entry: TrackEntry) {
		if (this.poses) entry.setMixDuration(0, 0);
		return entry;
	}

	/**
	 * Play `name` once (or looping) now, `from` seconds into it, then each of `then`
	 * in turn; the last one loops.
	 */
	play(name: string, then: string[] = ['idle'], loop = false, from = 0) {
		this.gone = false;
		const entry = this.state.setAnimation(0, name, loop);
		if (this.poses) {
			entry.mixDuration = blendTime(this.poses, this.angles, name, from);
			entry.mixInterpolation = Interpolation.smooth;
		}
		if (from > 0) {
			entry.trackTime = from;
			devLogFrom(this.label, name, from);
		}
		then.forEach((next, i) => this.follow(this.state.addAnimation(0, next, i === then.length - 1, 0)));
	}

	/** the prop has left the hand (letGo); the next clip played may hold one again */
	private gone = false;
	/** draws it may still be shown in the hand after that, and whether the flying one is on the stage */
	private holdOn = 0;
	private flying: (() => boolean) | undefined;

	/**
	 * A whole figure's throw: the prop in the hand is taken off it as the flying one appears (`flying`), and where it
	 * was is returned: view units (y down) and radians. Null: nothing in the hand.
	 */
	letGo(flying?: () => boolean) {
		if (!this.poses || this.gone) return null;
		const index = this.skeleton.slots.findIndex((s, i) => PROP_SLOTS.includes(s.data.name) && this.shown[i]);
		if (index < 0) return null;
		const p = this.shown[index]!;
		const q = p.positions; // corners (0,1) (0,0) (1,0) (1,1)
		this.gone = true;
		this.holdOn = 2;
		this.flying = flying;
		return { x: (q[2] + q[6]) / 2, y: (q[3] + q[7]) / 2, turn: Math.atan2(q[5] - q[3], q[4] - q[2]), size: Math.hypot(q[4] - q[2], q[5] - q[3]) };
	}

	/** Run the clip on the base track `speed` times as fast from now (1: as drawn). */
	speed(speed: number) {
		const entry = this.state.getTrack(0);
		if (entry) entry.timeScale = speed;
	}

	/** After the current clip, play `name` from `from` seconds into it (its first drawings skipped), then `then`. */
	queueFrom(name: string, from: number, then: string[] = ['idle']) {
		const current = this.state.getTrack(0);
		if (current) this.state.clearNext(current);
		const entry = this.follow(this.state.addAnimation(0, name, false, 0));
		entry.trackTime = Math.max(0, from);
		then.forEach((next, i) => this.follow(this.state.addAnimation(0, next, i === then.length - 1, 0)));
	}

	/** Replace whatever is queued after the current clip. */
	queue(names: string[]) {
		const current = this.state.getTrack(0);
		if (current) this.state.clearNext(current);
		names.forEach((next, i) => this.follow(this.state.addAnimation(0, next, i === names.length - 1, 0)));
	}

	/** the leftmost ink drawn now (the side facing the board), view units */
	inkLeft() {
		if (this.drawnNow) return this.drawnNow.left;
		let left = Infinity;
		for (const [i, part] of this.shown.entries()) {
			if (!part || (this.poses && PROP_SLOTS.includes(this.skeleton.slots[i].data.name))) continue;
			const p = part.positions;
			// a region: its painted outline (corners in the order (0,1) (0,0) (1,0) (1,1)); a mesh: its points
			const ink = p.length === 8 ? this.ink?.[part.attachment.name] : undefined;
			if (ink) for (let k = 0; k < ink.length; k += 2) left = Math.min(left, p[2] + ink[k] * (p[4] - p[2]) + ink[k + 1] * (p[0] - p[2]));
			else for (let k = 0; k < p.length; k += 2) left = Math.min(left, p[k]);
		}
		return left;
	}

	/**
	 * A point on a drawing as it is drawn now, in view units (y down), or null when
	 * `slot` shows another drawing. (u, v): fractions of the drawing's crop, from its
	 * top-left corner.
	 */
	pointOn(slotName: string, attachmentName: string, u: number, v: number) {
		const slot = this.skeleton.findSlot(slotName);
		if (!slot) return null;
		const part = this.shown[slot.data.index];
		if (!part || part.attachment.name !== attachmentName) return null;
		// the quad's corners and their unit UVs: bilinear in (u, v)
		const p = part.positions;
		const uv = part.uvs;
		const corner = (cu: number, cv: number) => {
			for (let i = 0; i < 8; i += 2) if (Math.abs(uv[i] - cu) < 1e-3 && Math.abs(uv[i + 1] - cv) < 1e-3) return { x: p[i], y: p[i + 1] };
			return null;
		};
		const tl = corner(0, 0), tr = corner(1, 0), bl = corner(0, 1);
		if (!tl || !tr || !bl) return null;
		return { x: tl.x + (tr.x - tl.x) * u + (bl.x - tl.x) * v, y: tl.y + (tr.y - tl.y) * u + (bl.y - tl.y) * v };
	}

	destroy() {
		this.state.clearTracks();
		this.onEvent = null;
		for (const { mesh } of this.parts.values()) mesh.geometry.destroy();
		this.view.removeFromParent();
		// the atlas belongs to the asset loader; only this figure's meshes go
		this.view.destroy({ children: true });
		if (import.meta.env.DEV) {
			const all = (globalThis as unknown as { __ttCast?: Record<string, CastSpine43> }).__ttCast;
			if (all?.[this.label] === this) delete all[this.label];
		}
	}
}
