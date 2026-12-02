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
import { Container, Mesh, MeshGeometry, Sprite, Texture } from 'pixi.js';
import { castDrawn, drawnAt, type DrawnFrame, type DrawnSet } from './castDrawn';

/**
 * The cast as spine-motion-kit Spine 4.3 rigs, run live (nothing is baked).
 * Same runtime path as apps/StaticShift/src/game/castSpine43.ts. The big one-shot moves
 * (gaze, gaze_dud, win_big, win_big_loop, win_big_end) are hand-drawn since 2026-12-02
 * (castDrawn.ts): the rig still runs those clips for timing, events and the queue, and
 * the drawing for the clip's track time is shown instead of the rig's parts.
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
	/** the hand-drawn moves (castDrawn.ts) and the sprite they show on, over the rig's (hidden) parts */
	private readonly drawn: DrawnSet;
	private readonly drawnSprite = new Sprite(Texture.EMPTY);
	private drawnNow: DrawnFrame | null = null;
	private readonly texture: (name: string) => Texture | undefined;

	constructor(
		json: CastRig,
		data: SkeletonData,
		texture: (name: string) => Texture | undefined,
		readonly label: string,
		who = '',
	) {
		this.view.label = label;
		this.texture = texture;
		this.drawn = castDrawn(who);
		this.skeleton = new Skeleton(data);
		const stateData = new AnimationStateData(data);
		stateData.defaultMix = 0.16;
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
	}

	/** Replace whatever is queued after the current clip. */
	queue(names: string[]) {
		const current = this.state.getTrack(0);
		if (current) this.state.clearNext(current);
		names.forEach((next, i) => this.state.addAnimation(0, next, i === names.length - 1, 0));
	}

	/** the leftmost ink drawn now (the side facing the board), view units */
	inkLeft() {
		if (this.drawnNow) return this.drawnNow.left;
		let left = Infinity;
		for (const part of this.shown) if (part) for (let k = 0; k < 8; k += 2) left = Math.min(left, part.positions[k]);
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
