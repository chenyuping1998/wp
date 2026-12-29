import {
	AnimationState,
	AnimationStateData,
	Physics,
	RegionAttachment,
	Skeleton,
	SkeletonJson,
	TextureRegion,
	type AttachmentLoader,
	type SkeletonData,
} from '../vendor/spine-core-4.3.13/index.js';
import { Container, Mesh, MeshGeometry, Texture } from 'pixi.js';

import type { Stride } from './castStride';
import type { Travel } from './pageLayout';

/**
 * A cast rig (Spine 4.3) on the stage. The rest of the game is on the shared 4.2 runtime; this file is the only user of the
 * vendored 4.3 one. What the figures DO is in castActs.ts, where they stand in pageLayout.ts. Plain node
 * loads this file too (design/cast_rig.mjs measures how far they reach).
 *
 * The rigs are regions only (design/build_game_cast.py refuses anything else). A slot can swap drawings (heads, raised
 * arms), so it has one mesh per drawing and shows the one it points at. Units are the drawing's pixels, y up, the feet on 0;
 * the view turns y round, so (0, 0) of `view` is the floor between the feet.
 */
export type RigJson = { skeleton: { spine: string } };

const refuse = (what: string) => (): never => {
	throw new Error(`A cast rig has ${what}, the player draws regions only`);
};
// Every texture is a frame of our own atlas, so there is no Spine atlas: a unit region gives the quad the attachment's own size.
const loader: AttachmentLoader = {
	newRegionAttachment: (_skin, _placeholder, name, _path, sequence) => {
		const region = new TextureRegion();
		region.u2 = region.v2 = 1;
		region.width = region.height = region.originalWidth = region.originalHeight = 1;
		sequence.regions.fill(region);
		return new RegionAttachment(name, sequence);
	},
	newMeshAttachment: refuse('a mesh'),
	newBoundingBoxAttachment: refuse('a bounding box'),
	newPathAttachment: refuse('a path'),
	newPointAttachment: refuse('a point'),
	newClippingAttachment: refuse('a clipping'),
};

export const readRig = (json: RigJson) => new SkeletonJson(loader).readSkeletonData(json);

/** the bone that carries the figure as a whole, and nothing else does (design/build_game_cast.py refuses it): a leap, a step back, a knock on the floor */
const WHOLE = 'hop';
/** the channels of a bone's local pose */
const CHANNELS = ['rotation', 'x', 'y', 'scaleX', 'scaleY', 'shearX', 'shearY'] as const;
/** a limb that would have to turn further than this from one clip to the next is another grip: it cuts */
const TURN = 70;
/** an arm in two pieces is one drawing: what cuts the forearm cuts the arm it hangs on, or a straight new arm would be seen
 *  for a frame at the old one's angle */
const FOREARM = /^fore_/;
/** ... and an arm that is another drawing is held as the new clip holds it: the lean the body still has from the old one is not
 *  added to it, or a long arm would swing out by as much for a frame */
const ARM = /^arm_/;

/**
 * The trousers are one drawing of two legs. While she walks each of them goes with its own foot: the drawing is cut from where the legs part, up
 * along the inner side of either leg, and off a little higher up, all of that behind the board. Units from the floor between her feet,
 * y down; `slant`: across, for one up; `top`, `side`: how high up a leg goes there and on its outer side.
 */
const LEGS = { drawing: 'trousers', x: -6.5, y: -134, slant: 0.6, top: -240, side: -350 } as const;

type Part = { attachment: RegionAttachment; mesh: Mesh; positions: Float32Array };

/**
 * From one clip into the next: the new clip begins at once, and what is left of the old pose is added to it and dies away
 * over `blend` seconds. Spine's own mix turns every bone from the old angle to the new one, whatever is drawn on it: a rig
 * that swaps drawings (an arm that hangs, an arm that is raised) would show the new arm at the old one's angle, a broken
 * limb, for as long as the mix lasts. So a bone whose drawing changes takes no rest of the old pose, nor do the bones on it.
 */
export class RigFigure {
	/** seconds, at the clip's own speed */
	blend = 0.14;
	readonly view = new Container();
	readonly state: AnimationState;
	onEvent: ((name: string) => void) | null = null;
	/** the figure stands as it is drawn in this frame: what hangs on one of its bones is put there now, not a frame behind */
	onPosed: ((seconds: number) => void) | null = null;
	private readonly skeleton: Skeleton;
	private readonly parts = new Map<RegionAttachment, Part>();
	private shown: (Part | null)[] = [];
	/** as it was drawn last: the bones' poses one after the other, and the drawings each bone was given by the clip. In which
	 *  of its slots makes no difference: the same thing is drawn behind the head or over the hand */
	private readonly posed: number[] = [];
	private given = new Map<unknown, string>();
	/** what is left of the pose before this clip */
	private readonly rest: number[] = [];
	private playing: unknown = null;
	/** the arms that are the new clip's own */
	private readonly fresh = new Set<unknown>();
	private since = 0;
	/** how much of the whole figure's way there is room for where it stands (pageLayout.ts) */
	travel: Travel = { left: 1, right: 1, up: 1, down: 1 };
	/** what it wears: drawing -> another one of the same slot, or null for none. The clips know only the healthy drawings */
	dress: Readonly<Record<string, string | null>> = {};

	/** it walks: where its feet are (castStride.ts). null: it stands on them as its clip has it */
	stride: Stride | null = null;
	private legs: { side: 'left' | 'right'; /** the corners, in shares of the drawing */ corners: number[]; mesh: Mesh; positions: Float32Array }[] | null = null;

	/** `texture` finds a part's frame in the atlas by the part's name */
	constructor(data: SkeletonData, texture: (name: string) => Texture | undefined) {
		this.skeleton = new Skeleton(data);
		// no mix of its own: see `blend`
		this.state = new AnimationState(new AnimationStateData(data));
		this.state.addListener({ event: (_entry, event) => this.onEvent?.(event.data.name) });

		const layers: Container[] = [];
		for (const slot of this.skeleton.drawOrder.appliedPose) {
			const layer = new Container({ label: slot.data.name });
			layers[slot.data.index] = layer;
			this.view.addChild(layer);
		}
		const pages = new Map<unknown, Texture>();
		for (const { slotIndex, attachment } of data.defaultSkin?.getAttachments() ?? []) {
			if (!(attachment instanceof RegionAttachment)) throw new Error('A cast rig has more than regions');
			const frame = texture(attachment.name);
			if (!frame) throw new Error(`The cast atlas has no ${attachment.name}`);
			let page = pages.get(frame.source);
			if (!page) pages.set(frame.source, (page = new Texture({ source: frame.source })));
			attachment.updateSequence();
			const unit = attachment.sequence.getUVs(0);
			const { x, y, width, height } = frame.frame;
			const uvs = new Float32Array(8);
			for (let i = 0; i < 8; i += 2) {
				uvs[i] = (x + unit[i] * width) / frame.source.width;
				uvs[i + 1] = (y + unit[i + 1] * height) / frame.source.height;
			}
			const positions = new Float32Array(8);
			const mesh = new Mesh({ geometry: new MeshGeometry({ positions, uvs, indices: new Uint32Array([0, 1, 2, 2, 3, 0]) }), texture: page });
			mesh.label = attachment.name;
			mesh.visible = false;
			layers[slotIndex].addChild(mesh);
			this.parts.set(attachment, { attachment, mesh, positions });
		}
		this.shown = this.skeleton.slots.map(() => null);
		this.state.setAnimation(0, 'idle', true);
		this.update(0);
	}

	/**
	 * The clip that is on goes on alone. Spine keeps the one before it for one more frame, to mix from it. With two cues in the same frame there are
	 * three in a row, and the first of them is drawn once more, at its full strength, wherever the last one leaves a bone to itself: the figure would stand
	 * for that frame as it stood, `settle` would find nothing left of the old pose to bring over, and in the next one it would be somewhere else.
	 */
	private alone() {
		for (const entry of this.state.tracks) {
			if (!entry?.mixingFrom) continue;
			entry.mixingFrom.mixingTo = null;
			entry.mixingFrom = null;
		}
	}

	/** the old pose dies away over the new clip */
	private settle(seconds: number) {
		const { bones, slots } = this.skeleton;
		const entry = this.state.getTrack(0);
		const { posed, rest } = this;
		const first = !posed.length;
		const step = seconds * Math.max(1, entry?.timeScale ?? 1);
		if (entry !== this.playing) {
			this.playing = entry;
			// by the time it is drawn the clip is a frame old: from nought on, the figure would stand still for a frame at every join
			this.since = step;
			this.fresh.clear();
			bones.forEach((bone, i) => {
				const pose = bone.getPose();
				CHANNELS.forEach((channel, k) => {
					const off = first ? 0 : posed[i * 7 + k] - pose[channel];
					rest[i * 7 + k] = channel === 'rotation' ? off - 360 * Math.round(off / 360) : off;
				});
			});
		} else this.since += step;
		// what is drawn on it now is another drawing: it is where this clip has it, with all that hangs on it
		const cut = new Set(bones.filter((_, i) => Math.abs(rest[i * 7]) > TURN));
		const given = new Map<unknown, string>();
		for (const { bone, name } of slots.flatMap((slot) => ({ bone: slot.bone, name: slot.getPose().attachment?.name ?? '' })).sort((a, b) => (a.name < b.name ? -1 : 1))) given.set(bone, (given.get(bone) ?? '') + name);
		for (const [bone, names] of given) if (!first && this.given.get(bone) !== names) cut.add(bone as (typeof bones)[number]);
		for (const bone of cut) if (bone.parent && FOREARM.test(bone.data.name)) cut.add(bone.parent);
		this.given = given;
		const left = this.blend > 0 ? Math.max(0, 1 - this.since / this.blend) ** 2 : 0;
		/** what is left of the old pose in all that a bone hangs on, degrees */
		const lean = new Map<unknown, number>();
		bones.forEach((bone, i) => {
			const over = lean.get(bone.parent) ?? 0;
			if (cut.has(bone) || (bone.parent && cut.has(bone.parent))) {
				if (ARM.test(bone.data.name) && !cut.has(bone.parent as (typeof bones)[number])) this.fresh.add(bone);
				cut.add(bone);
				rest.fill(0, i * 7, i * 7 + 7);
			}
			const pose = bone.getPose();
			const off = this.fresh.has(bone) ? -over : 0;
			lean.set(bone, over + off + rest[i * 7] * left);
			pose.rotation += off;
			CHANNELS.forEach((channel, k) => (posed[i * 7 + k] = pose[channel] += rest[i * 7 + k] * left));
		});
	}

	/** ... taken off the pose that is drawn, not off what the next clip goes on from */
	private hold() {
		const bone = this.skeleton.findBone(WHOLE);
		if (!bone) return;
		const pose = bone.getPose();
		const { x, y } = bone.data.setupPose;
		const [across, up] = [pose.x - x, pose.y - y];
		pose.x = x + across * (across < 0 ? this.travel.left : this.travel.right);
		pose.y = y + up * (up < 0 ? this.travel.down : this.travel.up);
	}

	update(seconds: number) {
		this.state.update(seconds);
		this.alone();
		// from the bones as they were set up: a clip leaves nothing behind in the ones the next does not move
		this.skeleton.setupPose();
		this.state.apply(this.skeleton);
		this.settle(seconds);
		this.hold();
		this.skeleton.update(seconds);
		this.skeleton.updateWorldTransform(Physics.update);
		this.skeleton.slots.forEach((slot, i) => {
			const pose = slot.getAppliedPose();
			const worn = pose.attachment ? this.dress[pose.attachment.name] : undefined;
			const drawing = worn === undefined ? pose.attachment : worn && this.skeleton.data.defaultSkin?.getAttachment(i, worn);
			const part = drawing instanceof RegionAttachment ? (this.parts.get(drawing) ?? null) : null;
			const was = this.shown[i];
			if (was !== part) {
				if (was) was.mesh.visible = false;
				if (part) part.mesh.visible = true;
				this.shown[i] = part;
			}
			if (!part) return;
			part.attachment.computeWorldVertices(slot, part.attachment.getOffsets(pose), part.positions, 0, 2);
			for (let k = 1; k < 8; k += 2) part.positions[k] = -part.positions[k];
			part.mesh.alpha = pose.color.a;
			part.mesh.geometry.getBuffer('aPosition').update();
			if (part.attachment.name === LEGS.drawing) this.walk(part);
		});
		this.onPosed?.(seconds);
	}

	/** the two halves of the trousers, put where the feet are on the floor, however the whole figure leans and rises over them */
	private walk({ mesh, positions: [x0, y0, x1, y1, x2, y2, x3, y3] }: Part) {
		const { stride } = this;
		if (!stride && !this.legs) return;
		// the corners of the drawing as it stands: left, right, top, bottom
		const [left, right, top, bottom] = [Math.min(x0, x1, x2, x3), Math.max(x0, x1, x2, x3), Math.min(y0, y1, y2, y3), Math.max(y0, y1, y2, y3)];
		this.legs ??= (['left', 'right'] as const).map((side) => {
			const across = (x: number) => (x - left) / (right - left);
			const down = (LEGS.y - top) / (bottom - top);
			const reach = LEGS.slant * (LEGS.y - LEGS.top) * (side === 'left' ? 1 : -1);
			const [cut, high] = [LEGS.top, LEGS.side].map((y) => (y - top) / (bottom - top));
			const outer = side === 'left' ? 0 : 1;
			const middle = across(LEGS.x);
			const corners = [outer, high, across(LEGS.x + reach), cut, middle, down, middle, 1, outer, 1];
			const { uvs } = mesh.geometry;
			/** which corner of the drawing is which: the one at the top left, the one beside it, the one under it */
			const all = [x0, y0, x1, y1, x2, y2, x3, y3];
			const at = (x: number, y: number) => [0, 2, 4, 6].sort((a, b) => Math.hypot(all[a] - x, all[a + 1] - y) - Math.hypot(all[b] - x, all[b + 1] - y))[0];
			const [origin, beside, under] = [at(left, top), at(right, top), at(left, bottom)];
			const own = new Float32Array(corners.map((_, i) => {
				const [a, b] = [corners[i - (i % 2)], corners[i - (i % 2) + 1]];
				const k = i % 2;
				return uvs[origin + k] + a * (uvs[beside + k] - uvs[origin + k]) + b * (uvs[under + k] - uvs[origin + k]);
			}));
			const positions = new Float32Array(10);
			const half = new Mesh({ geometry: new MeshGeometry({ positions, uvs: own, indices: new Uint32Array([0, 1, 2, 0, 2, 3, 0, 3, 4]) }), texture: mesh.texture });
			half.label = `${LEGS.drawing}_${side}`;
			mesh.parent?.addChild(half);
			return { side, corners, mesh: half, positions };
		});
		mesh.visible = !stride;
		for (const { side, corners, mesh: half, positions } of this.legs) {
			half.visible = !!stride;
			if (!stride) continue;
			const { x: ahead, lift } = stride[side];
			const [cos, sin] = [Math.cos(stride.turn), Math.sin(stride.turn)];
			for (let i = 0; i < 10; i += 2) {
				const x = left + corners[i] * (right - left) + ahead;
				const y = top + corners[i + 1] * (bottom - top) - lift + stride.up;
				positions[i] = x * cos + y * sin;
				positions[i + 1] = y * cos - x * sin;
			}
			half.geometry.getBuffer('aPosition').update();
		}
	}

	/** where a bone is now, in the view's units and turned as the view turns */
	bone(name: string) {
		const pose = this.skeleton.findBone(name)?.getAppliedPose();
		if (!pose) throw new Error(`The rig has no bone ${name}`);
		return { x: pose.worldX, y: -pose.worldY, turn: -Math.atan2(pose.c, pose.a) };
	}

	/** what is on show, back to front: the slot, the drawing, and its corners (x, y four times, y down) */
	drawn() {
		return this.skeleton.drawOrder.appliedPose.flatMap((slot) => {
			const part = this.shown[slot.data.index];
			return part ? [{ slot: slot.data.name, name: part.attachment.name, positions: part.positions, alpha: part.mesh.alpha }] : [];
		});
	}

	/** the atlas belongs to the asset loader; only this figure's meshes go */
	destroy() {
		this.state.clearTracks();
		this.onEvent = null;
		this.onPosed = null;
		for (const { mesh } of [...this.parts.values(), ...(this.legs ?? [])]) mesh.geometry.destroy();
		this.view.removeFromParent();
		this.view.destroy({ children: true });
	}
}
