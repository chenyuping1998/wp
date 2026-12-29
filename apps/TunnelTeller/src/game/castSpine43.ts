import {
	Animation,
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
import { castDrawn, drawnLength, type DrawnSet } from './castDrawn';
import { CastLive, type LiveData, type Mat } from './castLive';

/**
 * The cast as spine-motion-kit Spine 4.3 rigs, run live (nothing is baked).
 * Same runtime path as apps/StaticShift/src/game/castSpine43.ts. The big one-shot moves
 * (gaze, gaze_dud, win_big, win_big_loop, win_big_end) are hand-drawn since 2026-12-02
 * (castDrawn.ts): the rig still runs those clips for timing, events and the queue, and
 * the drawing for the clip's track time is shown instead of the rig's parts. Since
 * 2026-12-24 those drawings are posed live, every frame (castLive.ts), not shown as cels.
 *
 * The rigs (packed by design/build_game_cast.py) are region attachments only, but
 * the hands, the head, the forearms and the teller's raised upper arm SWAP
 * drawings during the moves (fist -> pointing hand, idle face -> grin). So each
 * slot holds one mesh per drawing it can show and the one the slot currently
 * points at is the only one visible. The rest of the game keeps the shared 4.2
 * runtime; this file is the only user of the vendored 4.3 one.
 *
 * Coordinates: skeleton units = source image px, y up, the skeleton origin
 * between the feet. The view flips y, so (0, 0) of the view is that origin.
 */

export type CastRig = {
	skeleton: { spine: string };
	tunnelTeller: { prefix: string; fuse?: { slot: string; attachment: string; u: number; v: number } };
};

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
		throw new Error('Tunnel Teller cast rigs have no mesh attachments');
	},
	newBoundingBoxAttachment: () => {
		throw new Error('Tunnel Teller cast rigs have no bounding boxes');
	},
	newPathAttachment: () => {
		throw new Error('Tunnel Teller cast rigs have no paths');
	},
	newPointAttachment: () => {
		throw new Error('Tunnel Teller cast rigs have no points');
	},
	newClippingAttachment: () => {
		throw new Error('Tunnel Teller cast rigs have no clipping');
	},
};

type Part = { attachment: RegionAttachment; mesh: Mesh; positions: Float32Array; uvs: Float32Array };

export const readCastData = (json: CastRig) => {
	if (!json.skeleton.spine.startsWith('4.3.')) throw new Error('Tunnel Teller cast needs a Spine 4.3 rig');
	return new SkeletonJson(loader).readSkeletonData(json);
};

const regionAttachments = (skeleton: Skeleton) => {
	const out: { slotIndex: number; attachment: RegionAttachment }[] = [];
	const skin = skeleton.data.defaultSkin;
	if (!skin) throw new Error('Tunnel Teller cast rig has no default skin');
	for (const entry of skin.getAttachments()) {
		if (!(entry.attachment instanceof RegionAttachment)) throw new Error(`Cast attachment ${entry.placeholder} is not a region`);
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

const times = (m: Mat, n: Mat): Mat => [m[0] * n[0] + m[2] * n[1], m[1] * n[0] + m[3] * n[1], m[0] * n[2] + m[2] * n[3], m[1] * n[2] + m[3] * n[3], m[0] * n[4] + m[2] * n[5] + m[4], m[1] * n[4] + m[3] * n[5] + m[5]];
const invert = (m: Mat): Mat => {
	const d = m[0] * m[3] - m[1] * m[2];
	return [m[3] / d, -m[1] / d, -m[2] / d, m[0] / d, (m[2] * m[5] - m[3] * m[4]) / d, (m[1] * m[4] - m[0] * m[5]) / d];
};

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
	/** the hand-drawn moves' drawings and holds (castDrawn.ts), and what poses them every frame over the rig */
	private readonly drawn: DrawnSet;
	private live: CastLive | null = null;
	private liveOn = false;
	/** each slot's rig drawing at rest and its quad there, and each bone's inverse setup matrix: what castLive places */
	private readonly restQuads = new Map<string, { part: Part; quad: Float32Array }>();
	private readonly restBones = new Map<string, Mat>();

	constructor(
		json: CastRig,
		data: SkeletonData,
		texture: (name: string) => Texture | undefined,
		readonly label: string,
		who: string,
		live: LiveData,
	) {
		this.view.label = label;
		this.drawn = castDrawn(who);
		this.skeleton = new Skeleton(data);
		// The drawn-only clips (castDrawn.ts ANTICIPATION, 2026-12-08: the miner's hand up at the board through a slow-stop
		// tease, re-sequenced from his accepted point drawings) have no rig animation: they run on the rig's idle
		// timelines (the parts stay hidden under the drawing) for the drawings' own length. Starboard Sweetheart's way.
		const idle = data.findAnimation('idle');
		for (const [name, clip] of Object.entries(this.drawn))
			if (clip && idle && !data.findAnimation(name)) data.animations.push(new Animation(name, idle.timelines, drawnLength(clip)));
		const stateData = new AnimationStateData(data);
		stateData.defaultMix = 0.16;
		// A hand-drawn clip into another hand-drawn clip (win_big -> win_big_loop / win_big_end, react_small -> win_big,
		// idle_fidget -> gaze_dud) does not mix (2026-12-06, the fix Starboard Sweetheart found on 12-05): the drawing
		// shown is the new clip's from its first frame, so a mix adds nothing on screen and only starts the queued clip
		// 0.16 s early, cutting the last drawing of the clip before short (win_big's raised arm, the hat tip's last frame).
		// Out of a rig clip into a drawn one keeps the default mix (showDrawn waits it out coming from a rig clip).
		// A drawn clip into idle does not mix either (v21, 12-08): every drawn move ends on the rest drawing, the rig's
		// own picture, but the 0.16 s mix started idle 0.16 s early, so the rig (its clip under the drawing not yet
		// down, blended toward idle) showed instead of the closing rest drawing and the one before it was cut short
		// (strict A17 log: point_m_f7_rest / collect_m_f7_rest / tip_f7 -> rig on every hand). Now the rest drawing
		// shows its whole hold and the rig takes over on the same picture.
		for (const a of Object.keys(this.drawn)) {
			if (!data.findAnimation(a)) continue;
			for (const b of Object.keys(this.drawn)) if (a !== b && data.findAnimation(b)) stateData.setMix(a, b, 0);
			if (idle) stateData.setMix(a, 'idle', 0);
		}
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
		for (const { slotIndex, attachment } of regionAttachments(this.skeleton)) {
			const name = json.tunnelTeller.prefix + attachment.name;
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
			this.parts.set(attachment, { attachment, mesh, positions, uvs: new Float32Array(unit) });
		}
		this.shown = this.skeleton.slots.map(() => null);
		this.skeleton.setupPose();
		this.skeleton.updateWorldTransform(Physics.reset);
		for (const bone of this.skeleton.bones) this.restBones.set(bone.data.name, invert(this.boneNow(bone.data.name)));
		for (const slot of this.skeleton.slots) {
			const pose = slot.getAppliedPose();
			// (the setup pose holds the head and the still hand the drawings were painted on)
			const part = pose.attachment instanceof RegionAttachment ? this.parts.get(pose.attachment) : undefined;
			if (!part) continue;
			const quad = new Float32Array(8);
			part.attachment.computeWorldVertices(slot, part.attachment.getOffsets(pose), quad, 0, 2);
			for (let k = 1; k < 8; k += 2) quad[k] = -quad[k];
			this.restQuads.set(slot.data.name, { part, quad });
		}
		this.live = new CastLive(live, `tt43d_${who}_`, texture, (slot) => this.slotLayers[this.skeleton.findSlot(slot)!.data.index]);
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
		this.showLive(delta);
	}

	/** a bone's world matrix now, y down */
	private boneNow(name: string): Mat {
		const p = this.skeleton.findBone(name)!.getAppliedPose();
		return [p.a, -p.c, -p.b, p.d, p.worldX, -p.worldY];
	}

	/** the drawn move of the base track's clip posed for this very frame over the rig, or the rig itself (castLive.ts) */
	private showLive(delta: number) {
		const live = this.live;
		if (!live) return;   // (the constructor's own setup pose)
		const track = this.state.getTrack(0);
		const clip = track?.animation ? this.drawn[track.animation.name] : undefined;
		const time = clip && track ? (clip.loop ? track.trackTime : Math.min(track.trackTime, drawnLength(clip))) : 0;
		const was = live.drawing;
		const on = live.step(
			live.has(clip) ? clip : null, time, delta,
			(name) => times(this.boneNow(name), this.restBones.get(name)!),
			(slot, m) => {
				const rest = this.restQuads.get(slot);
				const index = this.skeleton.findSlot(slot)?.data.index;
				if (index === undefined) return;   // (the teller has no neck layer)
				const shown = this.shown[index];
				const part = m ? (rest?.part ?? null) : null;
				const h = shown === part ? live.home : 0;   // (part.positions: the rig's own layer, posed just now)
				if (shown !== part) {
					if (shown) shown.mesh.visible = false;
					if (part) part.mesh.visible = true;
					this.shown[index] = part;
				}
				if (!part || !m) return;
				for (let k = 0; k < 8; k += 2) {
					const x = m[0] * rest!.quad[k] + m[2] * rest!.quad[k + 1] + m[4], y = m[1] * rest!.quad[k] + m[3] * rest!.quad[k + 1] + m[5];
					part.positions[k] = x + (part.positions[k] - x) * h;
					part.positions[k + 1] = y + (part.positions[k + 1] - y) * h;
				}
				part.mesh.alpha = 1;
				part.mesh.geometry.getBuffer('aPosition').update();
			},
		);
		this.liveOn = on;
		if (live.drawing !== was) devLog(this.label, 'drawn', live.drawing ?? 'rig');
	}

	/** a point of the miner's resting right hand (his stick's wick) where the live pose has it, null when another drawing holds the stick */
	onHand(x: number, y: number) {
		return this.liveOn ? this.live!.onHand(x, y) : null;
	}
	/** the drawn moves are posed live and one is on show */
	get posed() {
		return this.liveOn;
	}

	/** QA: the drawing on show, or null while the rig shows */
	drawnKey() {
		return this.live?.drawing ?? null;
	}

	/** The clip on the base track, or null between clips. */
	current() {
		return this.state.getTrack(0)?.animation?.name ?? null;
	}

	/** Seconds into the clip on the base track (animation time, which lags the wall clock when frames drop). */
	clipTime() {
		return this.state.getTrack(0)?.trackTime ?? 0;
	}

	/**
	 * Play `name` once (or looping) now, `from` seconds into it, then each of `then`
	 * in turn; the last one loops.
	 */
	play(name: string, then: string[] = ['idle'], loop = false, from = 0) {
		const entry = this.state.setAnimation(0, name, loop);
		if (from > 0) {
			entry.trackTime = from;
			devLogFrom(this.label, name, from);
		}
		then.forEach((next, i) => this.state.addAnimation(0, next, i === then.length - 1, 0));
		// v21 (12-08): the drawing at `from` shows on the next frame, whatever that frame's length: a slow frame (the
		// press, a round start) used to carry the clip past its 0.03-0.04 s entry drawing (rig -> point_m_rest_f2)
		if (this.drawn[name]) this.lastMs = null;
	}

	/** Play the clip on the base track `speed` times as fast as drawn (the tease's hand coming down quickly). */
	speed(speed: number) {
		const entry = this.state.getTrack(0);
		if (entry) entry.timeScale = speed;
	}

	/** Replace whatever is queued after the current clip. */
	queue(names: string[]) {
		const current = this.state.getTrack(0);
		if (current) this.state.clearNext(current);
		names.forEach((next, i) => this.state.addAnimation(0, next, i === names.length - 1, 0));
	}

	/** the leftmost ink drawn now (the side facing the board), view units */
	inkLeft() {
		let left = this.liveOn ? this.live!.left() : Infinity;
		for (const part of this.shown) if (part) for (let k = 0; k < 8; k += 2) left = Math.min(left, part.positions[k]);
		return left;
	}

	/** the topmost ink drawn now, view units (y down, so negative above the origin) */
	inkTop() {
		let top = this.liveOn ? this.live!.top() : Infinity;
		for (const part of this.shown) if (part) for (let k = 1; k < 8; k += 2) top = Math.min(top, part.positions[k]);
		return top;
	}

	/**
	 * The leftmost the figure's ink reaches in its parent, relative to view.x: the left edge of its ink box, scaled and
	 * turned about the origin as the view is (castSpring.ts turns it a fraction of a degree; a turn away from the board
	 * swings the box's top corner right, toward it the top corner left, so the box's two left corners bound it).
	 */
	inkLeftInParent() {
		const { x: sx, y: sy } = this.view.scale;
		const c = Math.cos(this.view.rotation);
		const s = Math.sin(this.view.rotation);
		const left = this.inkLeft() * sx;
		const top = Math.min(0, this.inkTop()) * sy;
		return Math.min(left * c - top * s, left * c);
	}

	/** a point in view units (x right, y down, about the origin) in the parent's units: the view's position, scale and turn */
	toParent(p: { x: number; y: number }) {
		const { x: sx, y: sy } = this.view.scale;
		const c = Math.cos(this.view.rotation);
		const s = Math.sin(this.view.rotation);
		const ax = p.x * sx;
		const ay = p.y * sy;
		return { x: this.view.x + ax * c - ay * s, y: this.view.y + ax * s + ay * c };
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
		this.live?.destroy();
		this.view.removeFromParent();
		// the atlas belongs to the asset loader; only this figure's meshes go
		this.view.destroy({ children: true });
		if (import.meta.env.DEV) {
			const all = (globalThis as unknown as { __ttCast?: Record<string, CastSpine43> }).__ttCast;
			if (all?.[this.label] === this) delete all[this.label];
		}
	}
}
