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
 * A cast rig (Spine 4.3, spine-motion-kit) on the stage. The rest of the game is on the shared 4.2 runtime; this file is
 * the only user of the vendored 4.3 one. What the figures DO is in castActs.ts, where they stand in castPlacement.ts.
 *
 * The rigs are regions only (design/build_game_cast.py refuses anything else). A slot can swap drawings (heads, raised
 * arms), so it has one mesh per drawing and shows the one it points at. Units are the drawing's pixels, y up, the feet on 0;
 * the view turns y round, so (0, 0) of `view` is the floor between the feet.
 */
export type RigJson = { skeleton: { spine: string } };
/** in rig units, y UP */
export type RigBox = { minX: number; maxX: number; minY: number; maxY: number };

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

const corners = new Float32Array(8);
/** how far a clip reaches: every visible quad at 30 frames a second, on a skeleton of its own */
export const measureClip = (data: SkeletonData, name: string): RigBox => {
	const skeleton = new Skeleton(data);
	const state = new AnimationState(new AnimationStateData(data));
	const duration = state.setAnimation(0, name, false).animation?.duration ?? 0;
	const box: RigBox = { minX: Infinity, maxX: -Infinity, minY: Infinity, maxY: -Infinity };
	skeleton.setupPose();
	for (let t = 0; t <= duration + 1e-6; t += 1 / 30) {
		state.update(t ? 1 / 30 : 0);
		state.apply(skeleton);
		skeleton.updateWorldTransform(Physics.none);
		for (const slot of skeleton.slots) {
			const pose = slot.getAppliedPose();
			if (!(pose.attachment instanceof RegionAttachment)) continue;
			pose.attachment.computeWorldVertices(slot, pose.attachment.getOffsets(pose), corners, 0, 2);
			for (let k = 0; k < 8; k += 2) {
				box.minX = Math.min(box.minX, corners[k]);
				box.maxX = Math.max(box.maxX, corners[k]);
				box.minY = Math.min(box.minY, corners[k + 1]);
				box.maxY = Math.max(box.maxY, corners[k + 1]);
			}
		}
	}
	return box;
};

type Part = { attachment: RegionAttachment; mesh: Mesh; positions: Float32Array };

export class RigFigure {
	readonly view = new Container();
	readonly state: AnimationState;
	onEvent: ((name: string) => void) | null = null;
	private readonly skeleton: Skeleton;
	private readonly parts = new Map<RegionAttachment, Part>();
	private shown: (Part | null)[] = [];

	/** `texture` finds a part's frame in the atlas by the part's name */
	constructor(data: SkeletonData, texture: (name: string) => Texture | undefined) {
		this.skeleton = new Skeleton(data);
		const mixes = new AnimationStateData(data);
		mixes.defaultMix = 0.16;
		this.state = new AnimationState(mixes);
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
		this.skeleton.setupPose();
		this.state.setAnimation(0, 'idle', true);
		this.update(0);
	}

	update(seconds: number) {
		this.state.update(seconds);
		this.state.apply(this.skeleton);
		this.skeleton.update(seconds);
		this.skeleton.updateWorldTransform(Physics.update);
		this.skeleton.slots.forEach((slot, i) => {
			const pose = slot.getAppliedPose();
			const part = pose.attachment instanceof RegionAttachment ? (this.parts.get(pose.attachment) ?? null) : null;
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
	}

	/** the atlas belongs to the asset loader; only this figure's meshes go */
	destroy() {
		this.state.clearTracks();
		this.onEvent = null;
		for (const { mesh } of this.parts.values()) mesh.geometry.destroy();
		this.view.removeFromParent();
		this.view.destroy({ children: true });
	}
}
