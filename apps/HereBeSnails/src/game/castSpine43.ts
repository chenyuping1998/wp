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

/**
 * A cast rig (Spine 4.3) on the stage. The rest of the game is on the shared 4.2 runtime; this file is the only user of the
 * vendored 4.3 one. What the figures DO is in castActs.ts and beastActs.ts, where they stand in marginLayout.ts. Plain node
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
	 *  of its slots makes no difference: the same quill is drawn behind the head or over the hand */
	private readonly posed: number[] = [];
	private given = new Map<unknown, string>();
	/** what is left of the pose before this clip */
	private readonly rest: number[] = [];
	private playing: unknown = null;
	/** the arms that are the new clip's own */
	private readonly fresh = new Set<unknown>();
	private since = 0;
	/** what it wears: drawing -> another one of the same slot, or null for none. The clips know only the healthy drawings */
	dress: Readonly<Record<string, string | null>> = {};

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

	/** the old pose dies away over the new clip */
	private settle(seconds: number) {
		const { bones, slots } = this.skeleton;
		const entry = this.state.getTrack(0);
		const { posed, rest } = this;
		const first = !posed.length;
		if (entry !== this.playing) {
			this.playing = entry;
			this.since = 0;
			this.fresh.clear();
			bones.forEach((bone, i) => {
				const pose = bone.getPose();
				CHANNELS.forEach((channel, k) => {
					const off = first ? 0 : posed[i * 7 + k] - pose[channel];
					rest[i * 7 + k] = channel === 'rotation' ? off - 360 * Math.round(off / 360) : off;
				});
			});
		} else this.since += seconds * Math.max(1, entry?.timeScale ?? 1);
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

	update(seconds: number) {
		this.state.update(seconds);
		// from the bones as they were set up: a clip leaves nothing behind in the ones the next does not move
		this.skeleton.setupPose();
		this.state.apply(this.skeleton);
		this.settle(seconds);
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
		});
		this.onPosed?.(seconds);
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
		for (const { mesh } of this.parts.values()) mesh.geometry.destroy();
		this.view.removeFromParent();
		this.view.destroy({ children: true });
	}
}
