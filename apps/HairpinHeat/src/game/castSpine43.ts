import {
	AnimationState,
	AnimationStateData,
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
} from '../vendor/spine-core-4.3.13/index.js';
import { Container, Mesh, MeshGeometry, Texture } from 'pixi.js';

/**
 * The side characters as spine-motion-kit Spine 4.3 rigs (file ported from Bounty Blade, 1125G).
 *
 * The rigs (new-games/hairpin-heat/art/2026-11-23-side-cast/<driver|rival>/<name>_spine,
 * stand34 template, packed by
 * design/build_game_cast.py) are region attachments; the 12-26 rigs (castSet.ts, design/build_cast_spine.py)
 * add weighted meshes (the trousers, the arm on the belt). The head and a hand swap
 * drawings (driver: head idle / blink, hand open / fist), so each slot holds one mesh per drawing it
 * can show and only the one the slot points at is visible. The rest of the game
 * keeps the shared 4.2 runtime; this file and castRig43.ts are the only users of the vendored 4.3.
 *
 * Coordinates: skeleton units = source image px, y up, feet on y = 0. The view
 * flips y, so (0, 0) of the view is the point between the feet.
 */

/** the packed rig: the kit's json plus what the exporter stamped on it (atlas prefix, source, art sha1) */
export type CastRig = {
	skeleton: { spine: string };
	castPack: {
		prefix: string;
		source?: string;
		sha1?: string;
		/** 12-26 rigs: the placement numbers of the figure's v25 rig (same size, same spot), stamped by the packer */
		place?: { height: number; toward: number; away: number; top: number };
		/** … the ink height of that rig's rest pose (cardCast.inkTop) … */
		restTop?: number;
		/** … and how far each of this rig's own clips reaches */
		clips?: Record<string, { toward: number; away: number; top: number }>;
	};
};
/** a box in skeleton units, y UP */
export type CastBox = { minX: number; maxX: number; minY: number; maxY: number };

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
type Part = { attachment: CastAttachment; mesh: Mesh; positions: Float32Array };
const isCast = (attachment: unknown): attachment is CastAttachment => attachment instanceof RegionAttachment || attachment instanceof MeshAttachment;
const valuesOf = (attachment: CastAttachment) => (attachment instanceof MeshAttachment ? attachment.worldVerticesLength : 8);
/** the drawing's corners / mesh points in skeleton units (y up) into `out` */
const worldVertices = (skeleton: Skeleton, slot: Slot, attachment: CastAttachment, out: Float32Array) => {
	if (attachment instanceof MeshAttachment) attachment.computeWorldVertices(skeleton, slot, 0, attachment.worldVerticesLength, out, 0, 2);
	else attachment.computeWorldVertices(slot, attachment.getOffsets(slot.getAppliedPose()), out, 0, 2);
};

export const readCastData = (json: CastRig) => {
	if (!json.skeleton.spine.startsWith('4.3.')) throw new Error('Cast needs a Spine 4.3 rig');
	return new SkeletonJson(loader).readSkeletonData(json);
};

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
	const corners = new Map<CastAttachment, Float32Array>();
	skeleton.setupPose();
	for (let t = 0; ; t += 1 / 30) {
		state.update(t === 0 ? 0 : 1 / 30);
		state.apply(skeleton);
		skeleton.updateWorldTransform(Physics.none);
		for (const slot of skeleton.slots) {
			const attachment = slot.getAppliedPose().attachment;
			if (!isCast(attachment)) continue;
			let at = corners.get(attachment);
			if (!at) corners.set(attachment, (at = new Float32Array(valuesOf(attachment))));
			worldVertices(skeleton, slot, attachment, at);
			for (let k = 0; k < at.length; k += 2) {
				box.minX = Math.min(box.minX, at[k]);
				box.maxX = Math.max(box.maxX, at[k]);
				box.minY = Math.min(box.minY, at[k + 1]);
				box.maxY = Math.max(box.maxY, at[k + 1]);
			}
		}
		if (t >= duration) break;
	}
	return box;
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

export class CastSpine43 {
	readonly view = new Container();
	readonly skeleton: Skeleton;
	readonly state: AnimationState;
	/** fired at the rig's keyed events */
	onEvent: ((name: string) => void) | null = null;
	private readonly parts = new Map<CastAttachment, Part>();
	private readonly shown: (Part | null)[];
	private readonly slotLayers: Container[] = [];
	private lastMs: number | null = null;

	constructor(json: CastRig, data: SkeletonData, texture: (name: string) => Texture | undefined, label: string) {
		this.view.label = label;
		this.skeleton = new Skeleton(data);
		const stateData = new AnimationStateData(data);
		stateData.defaultMix = 0.16;
		this.state = new AnimationState(stateData);
		this.state.addListener({ event: (_entry, event) => this.onEvent?.(event.data.name) });

		// One layer per slot, in draw order (the rigs key no draw-order changes).
		for (const slot of this.skeleton.drawOrder.appliedPose) {
			const layer = new Container({ label: slot.data.name });
			this.slotLayers[slot.data.index] = layer;
			this.view.addChild(layer);
		}
		const sources = new Map<unknown, Texture>();
		for (const { slotIndex, attachment } of castAttachments(this.skeleton)) {
			const name = json.castPack.prefix + attachment.name;
			const frame = texture(name);
			if (!frame) throw new Error(`Missing cast texture ${name}`);
			// One texture per atlas page; the UVs pick the frame out of it.
			let page = sources.get(frame.source);
			if (!page) sources.set(frame.source, (page = new Texture({ source: frame.source })));
			attachment.updateSequence();
			const isMesh = attachment instanceof MeshAttachment;
			const unit = isMesh ? attachment.regionUVs : attachment.sequence.getUVs(0);
			const { x, y, width, height } = frame.frame;
			const uvs = new Float32Array(valuesOf(attachment));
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
			this.parts.set(attachment, { attachment, mesh, positions });
		}
		this.shown = this.skeleton.slots.map(() => null);
		this.skeleton.setupPose();
		this.state.setAnimation(0, 'idle', true);
		this.update(0);
		this.lastMs = null;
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
			const part = isCast(attachment) ? (this.parts.get(attachment) ?? null) : null;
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
	}

	/**
	 * Furthest reach (skeleton units) of the drawings shown on the last update along rig x direction
	 * `dir` (+1: rig +x, -1: rig -x) — with castRig43.boardDir, the reach on the board's side.
	 */
	reachAlong(dir: 1 | -1) {
		let max = -Infinity;
		for (const part of this.shown) {
			if (!part) continue;
			for (let k = 0; k < part.positions.length; k += 2) max = Math.max(max, dir * part.positions[k]);
		}
		return max;
	}

	/** Show or hide the rig's own drawings (a hand-drawn sequence stands in for it meanwhile). */
	setRigVisible(visible: boolean) {
		for (const layer of this.slotLayers) if (layer) layer.visible = visible;
	}

	/** true when the base track plays `name` with no mix from an earlier clip left */
	settledOn(name: string) {
		const track = this.state.getTrack(0);
		return !!track && track.animation?.name === name && !track.mixingFrom;
	}

	/** The clip on the base track, or null between clips. */
	current() {
		return this.state.getTrack(0)?.animation?.name ?? null;
	}

	/**
	 * Play `name` once (or looping) now, then each of `then` in turn; the last one loops.
	 * `snap` starts the clip on its own first frame with no blend from the pose before it — for a clip that
	 * begins while the figure is hidden (trans_back after the release: blended, the thrown-up arm was seen
	 * dropping to the waist during the fade-in).
	 */
	play(name: string, then: string[] = ['idle'], loop = false, snap = false) {
		const entry = this.state.setAnimation(0, name, loop);
		if (snap) entry.mixDuration = 0;
		then.forEach((next, i) => this.state.addAnimation(0, next, i === then.length - 1, 0));
	}

	/**
	 * One of the rig's big moves (castSet.ts): `name` from `at` s into the clip, blended in over `mix` s (0 = cut), then `next`
	 * looping. The follow-up starts on the move's last frame with no blend: a blend would begin before the move is over, while
	 * its arm drawings still change.
	 */
	playMove(name: string, next: string | null = null, at = 0, mix = 0) {
		const entry = this.state.setAnimation(0, name, false);
		entry.mixDuration = mix;
		entry.trackTime = at;
		if (next) this.state.addAnimation(0, next, true, 0).setMixDuration(0, 0);
	}

	/** Pose the figure exactly `t` s into `name`, whatever it did before (a reel that runs on its own clock). */
	poseAt(name: string, t: number) {
		const track = this.state.getTrack(0);
		const entry = track?.animation?.name === name && !track.mixingFrom ? track : this.state.setAnimation(0, name, false);
		entry.mixDuration = 0;
		entry.trackTime = Math.max(0, t);
		this.lastMs = null;
		this.update(0);
	}

	/** Seconds of a clip (0 when the rig lacks it). */
	clipSeconds(name: string) {
		return this.skeleton.data.findAnimation(name)?.duration ?? 0;
	}

	/** Replace whatever is queued after the current clip. */
	queue(names: string[]) {
		const current = this.state.getTrack(0);
		if (current) this.state.clearNext(current);
		names.forEach((next, i) => this.state.addAnimation(0, next, i === names.length - 1, 0));
	}

	destroy() {
		this.state.clearTracks();
		this.onEvent = null;
		for (const { mesh } of this.parts.values()) mesh.geometry.destroy();
		this.view.removeFromParent();
		// the atlas belongs to the asset loader; only this figure's meshes go
		this.view.destroy({ children: true });
	}
}
