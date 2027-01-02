import {
	AnimationState,
	AnimationStateData,
	BlendMode,
	Interpolation,
	MeshAttachment,
	Physics,
	RegionAttachment,
	Skeleton,
	SkeletonData,
	SkeletonJson,
	TextureRegion,
	type AttachmentLoader,
} from '../vendor/spine-core-4.3.13/index.js';
import symbolManifestTheme from './artBriefSymbols.json';
import { Container, Graphics, Mesh, MeshGeometry, Texture } from 'pixi.js';

/**
 * The cast as spine-motion-kit Spine 4.3 rigs (2026-11-10; file ported from
 * Static Shift's castSpine43.ts).
 *
 * The rigs (new-games/wild-alchemy/art/2026-11-10-characters/<mg|fg>/spine,
 * stand34 robe template with the flask motion set, packed by
 * design/build_game_cast.py) are region attachments only; the head swaps
 * drawings (idle / blink / focus), so each slot holds one mesh per drawing it
 * can show and only the one the slot points at is visible. The rest of the game
 * keeps the shared 4.2 runtime; this file is the only user of the vendored 4.3.
 *
 * Coordinates: skeleton units = source image px, y up, feet on y = 0. The view
 * flips y, so (0, 0) of the view is the point between the feet.
 */

export type CastRig = { skeleton: { spine: string }; wildAlchemy: { prefix: string; /** a card's slots its frame window does not cut */ still?: string[]; v10?: { measure: { left: number; right: number; top: number } } } };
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
	// v5 (2026-11-22): the coat tails and beard are weighted meshes so they can
	// bend (design/qa_cast/mesh_robes_v5.mjs); same unit region as a region
	// attachment, the atlas frame is applied to the UVs below
	newMeshAttachment: (_skin, _placeholder, name, _path, sequence) => {
		const region = new TextureRegion();
		region.u2 = region.v2 = 1;
		region.width = region.height = region.originalWidth = region.originalHeight = 1;
		sequence.regions.fill(region);
		return new MeshAttachment(name, sequence);
	},
	newBoundingBoxAttachment: () => {
		throw new Error('Wild Alchemy cast rigs have no bounding boxes');
	},
	newPathAttachment: () => {
		throw new Error('Wild Alchemy cast rigs have no paths');
	},
	newPointAttachment: () => {
		throw new Error('Wild Alchemy cast rigs have no points');
	},
	newClippingAttachment: () => {
		throw new Error('Wild Alchemy cast rigs have no clipping');
	},
};

type Part = { attachment: RegionAttachment | MeshAttachment; mesh: Mesh; positions: Float32Array; add: boolean };

export const readCastData = (json: CastRig) => {
	if (!json.skeleton.spine.startsWith('4.3.')) throw new Error('Wild Alchemy cast needs a Spine 4.3 rig');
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
			let points: Float32Array;
			if (attachment instanceof MeshAttachment) {
				points = new Float32Array(attachment.worldVerticesLength);
				attachment.computeWorldVertices(skeleton, slot, 0, attachment.worldVerticesLength, points, 0, 2);
			} else if (attachment instanceof RegionAttachment) {
				attachment.computeWorldVertices(slot, attachment.getOffsets(pose), corners, 0, 2);
				points = corners;
			} else continue;
			for (let k = 0; k < points.length; k += 2) {
				box.minX = Math.min(box.minX, points[k]);
				box.maxX = Math.max(box.maxX, points[k]);
				box.minY = Math.min(box.minY, points[k + 1]);
				box.maxY = Math.max(box.maxY, points[k + 1]);
			}
		}
		if (t >= duration) break;
	}
	return box;
};

const regionAttachments = (skeleton: Skeleton) => {
	const out: { slotIndex: number; attachment: RegionAttachment | MeshAttachment }[] = [];
	const skin = skeleton.data.defaultSkin;
	if (!skin) throw new Error('Wild Alchemy cast rig has no default skin');
	for (const entry of skin.getAttachments()) {
		if (!(entry.attachment instanceof RegionAttachment) && !(entry.attachment instanceof MeshAttachment))
			throw new Error(`Cast attachment ${entry.placeholder} is neither a region nor a mesh`);
		out.push({ slotIndex: entry.slotIndex, attachment: entry.attachment });
	}
	return out;
};

export type CastCellAct = { gesture: number; at: number; duration: number; /** performance.now() of its outcome */ hit: number; last: boolean };

/**
 * 12-25 (user: the conversion acting was stiff, the joints had to be better): how the figure conducts the cards, on top
 * of a stance that stays alive (trans_released). One stroke per card: it draws back while the card gathers and lands on
 * the outcome, which is on the beat. Each row: hand angle round its shoulder (deg), reach (share of the arm), lean of the
 * lamp (deg), chest (deg), hip x, hip y.
 */
const STROKES = [
	{ back: [-24, -0.06, -18, -5, 8, -7], hit: [18, 0.12, 26, 6, -9, 3] }, // over the top
	{ back: [-40, -0.12, -20, -3, 5, -12], hit: [8, 0.16, 14, 4, -6, 8] }, // a scoop from below
	{ back: [14, -0.14, 16, 3, -6, -3], hit: [-12, 0.14, -10, -2, 6, 6] }, // round the head
];
/** the last card lost: the arm sinks with the shoulders */
const LOST = [-30, -0.16, 18, 5, 4, -16];
/** speed and damping of each channel: the body leads, the lamp trails and swings through */
const CONDUCT_SPRINGS = [[15, 0.62], [15, 0.7], [12, 0.45], [12, 0.75], [11, 0.8], [11, 0.8]];
const smoothstep = (x: number) => {
	const u = Math.max(0, Math.min(1, x));
	return u * u * (3 - 2 * u);
};

export class CastSpine43 {
	readonly view = new Container();
	readonly skeleton: Skeleton;
	readonly state: AnimationState;
	/** fired at the rig's keyed events (`foretell` at trans_in 0 s, `cast_release` at trans_out 0.3 s since v7) */
	onEvent: ((name: string) => void) | null = null;
	/** a point in a bone's own space (x along the bone) → this view's local coordinates (y down); null without the bone */
	pointOn(bone: string, x: number, y = 0): { x: number; y: number } | null {
		const b = this.skeleton.findBone(bone);
		if (!b) return null;
		const p = b.appliedPose;
		return { x: p.a * x + p.b * y + p.worldX, y: -(p.c * x + p.d * y + p.worldY) };
	}
	private readonly parts = new Map<RegionAttachment | MeshAttachment, Part>();
	private readonly shown: (Part | null)[];
	// 2026-11-26: a slot that changes drawing (the face's idle / blink / focus, a hand's open / fist, their
	// rim twins) cross-fades over SWAP_S instead of cutting: the user saw the face change as a picture
	// swap. The outgoing drawing keeps following its bones while it fades.
	private static readonly SWAP_S = 0.1;
	// 11-28 (user: the blink was an obvious picture cut): Spray Monkey's blink heads now differ from the open
	// head only round the eyes (design/qa_cast/fix_blink_heads.py), so a blink can take a quick fade — the
	// in-between frame reads as the lids half down. Gallery / Fjord keep the cut until theirs are aligned too.
	private static readonly BLINK_S = 0.04;
	// 11-28 second pass: all three casts' blink heads are aligned now (fix_blink_heads.py)
	private static readonly BLINK_FADE = !!symbolManifestTheme;
	private leavingBlink: boolean[] = [];
	private readonly leaving: ({ part: Part; t: number } | null)[] = [];
	private clock = 0;
	private readonly slotLayers: Container[] = [];
	private lastMs: number | null = null;
	/** the cast; a card's skeleton has no chest to look or breathe with */
	private readonly figure: boolean;

	constructor(json: CastRig, data: SkeletonData, texture: (name: string) => Texture | undefined, label: string) {
		this.view.label = label;
		this.skeleton = new Skeleton(data);
		const stateData = new AnimationStateData(data);
		stateData.defaultMix = 0.16;
		// Crossfades (review: "keyframe transitions ... require refined easing curves,
		// crossfades"): the trans_* chain keeps the short default (it is timed to the
		// cast_release event), everything that leaves or returns to the idle loop
		// blends over 0.28-0.4 s instead of 0.16.
		const has = (n: string) => !!data.findAnimation(n);
		const mix = (from: string, to: string, d: number) => {
			if (has(from) && has(to)) stateData.setMix(from, to, d);
		};
		const resting = ['idle_refined', 'idle'];
		const acts = ['idle_look', 'idle_shift', 'idle_prop', 'react_small', 'tease', 'cheer', 'signature', 'win_01', 'win_02', 'win_025', 'win_03'];
		for (const r of resting) {
			for (const a of acts) {
				mix(r, a, a === 'react_small' || a.startsWith('win_') ? 0.22 : 0.3);
				mix(a, r, 0.4);
			}
		}
		for (const a of acts) for (const b of acts) if (a !== b) mix(a, b, 0.28);
		// 11-27 (user: smoother character motion): the conversion's answers and the return from the cast
		// still fell back to the 0.16 s default — the nod / flinch snapped in and out of the idle, and
		// trans_back cut into whatever followed it. They blend like the other acts now.
		const answers = ['convert_yes', 'convert_no'];
		for (const r of resting) {
			for (const a of answers) {
				mix(r, a, 0.26);
				mix(a, r, 0.45);
			}
			mix('trans_back', r, 0.42);
		}
		for (const a of answers) {
			mix('trans_back', a, 0.3);
			for (const b of acts) {
				mix(a, b, 0.28);
				mix(b, a, 0.28);
			}
		}
		mix('convert_yes', 'convert_no', 0.28);
		// 11-28: a figure that stays on through the conversion throws, keeps casting, then comes back — blended
		for (const set of ['', '_02']) {
			mix(`trans_out${set}`, `trans_released${set}`, 0.35);
			mix(`trans_released${set}`, 'trans_back', 0.4);
			mix(`trans_out${set}`, 'trans_back', 0.4);
		}
		mix('convert_no', 'convert_yes', 0.28);
		// 12-25: raise, sway and throw run into each other, and the answer comes straight out of the conducting stance
		for (const set of ['', '_02']) {
			mix(`trans_in${set}`, `trans_loop${set}`, 0.3);
			mix(`trans_in${set}`, `trans_out${set}`, 0.22);
			mix(`trans_loop${set}`, `trans_out${set}`, 0.2);
			for (const from of [`trans_released${set}`, `trans_out${set}`]) {
				mix(from, 'convert_yes', 0.32);
				mix(from, 'convert_no', 0.45);
				mix(from, 'idle_refined', 0.45);
			}
		}
		this.state = new AnimationState(stateData);
		// round 21 (11-27, smoother motion): every crossfade eases in and out (smoothstep) instead of a
		// linear blend — the outgoing pose lets go gently and the new one settles in, no visible kink at
		// either end of the mix. spine 4.3's own TrackEntry.mixInterpolation; set as each entry starts.
		this.state.addListener({ start: (entry) => entry.setMixInterpolation(Interpolation.smooth) });
		this.state.addListener({ event: (_entry, event) => this.onEvent?.(event.data.name) });

		// One layer per slot, in draw order (the rigs key no draw-order changes).
		for (const slot of this.skeleton.drawOrder.appliedPose) {
			const layer = new Container({ label: slot.data.name });
			this.slotLayers[slot.data.index] = layer;
			this.view.addChild(layer);
		}
		const sources = new Map<unknown, Texture>();
		for (const { slotIndex, attachment } of regionAttachments(this.skeleton)) {
			const name = json.wildAlchemy.prefix + attachment.name;
			const frame = texture(name);
			if (!frame) throw new Error(`Missing cast texture ${name}`);
			// One texture per atlas page; the UVs pick the frame out of it.
			let page = sources.get(frame.source);
			if (!page) sources.set(frame.source, (page = new Texture({ source: frame.source })));
			const { x, y, width, height } = frame.frame;
			const toPage = (unit: ArrayLike<number>) => {
				const uvs = new Float32Array(unit.length);
				for (let i = 0; i < unit.length; i += 2) {
					uvs[i] = (x + unit[i] * width) / frame.source.width;
					uvs[i + 1] = (y + unit[i + 1] * height) / frame.source.height;
				}
				return uvs;
			};
			let uvs: Float32Array;
			let indices: Uint32Array;
			let positions: Float32Array;
			if (attachment instanceof MeshAttachment) {
				// a unit region, so the region UVs are the frame-relative UVs
				uvs = toPage(attachment.regionUVs);
				indices = new Uint32Array(attachment.triangles);
				positions = new Float32Array(attachment.worldVerticesLength);
			} else {
				attachment.updateSequence();
				uvs = toPage(attachment.sequence.getUVs(0));
				indices = new Uint32Array([0, 1, 2, 2, 3, 0]);
				positions = new Float32Array(8);
			}
			const mesh = new Mesh({
				geometry: new MeshGeometry({ positions, uvs, indices }),
				texture: page,
			});
			mesh.label = attachment.name;
			mesh.visible = false;
			// additive slots (a Spine symbol's glow copy, 2026-11-23)
			const add = this.skeleton.slots[slotIndex].data.blendMode === BlendMode.Additive;
			if (add) mesh.blendMode = 'add';
			this.slotLayers[slotIndex].addChild(mesh);
			this.parts.set(attachment, { attachment, mesh, positions, add });
		}
		this.shown = this.skeleton.slots.map(() => null);
		this.figure = !!this.skeleton.findBone('chest');
		this.skeleton.setupPose();
		this.state.setAnimation(0, 'idle', true);
		this.update(0);
		this.lastMs = null;
	}

	update(timeMs: number) {
		const delta = this.lastMs === null ? 0 : Math.max(0, Math.min(0.1, (timeMs - this.lastMs) / 1000));
		this.lastMs = timeMs;
		// a card is posed by its own clock (drive), not by how many frames were drawn since: after a late frame it is
		// where it should be, and it is back at rest when the still card takes over
		const driven = this.driven ? this.state.getTrack(0) : null;
		this.state.update(driven && this.driven ? Math.max(0, this.driven.at - driven.trackTime) : this.warped(delta, timeMs));
		this.state.apply(this.skeleton);
		const unlook = this.figure ? this.applyLook(delta) : null;
		const unlife = this.figure ? this.applyLife(delta) : null;
		this.skeleton.update(delta);
		this.skeleton.updateWorldTransform(Physics.update);
		unlife?.();
		unlook?.();
		const slots = this.skeleton.slots;
		this.clock += delta;
		for (let i = 0; i < slots.length; i++) {
			const slot = slots[i];
			const pose = slot.getAppliedPose();
			const name = slot.data.name;
			const face = this.conversionFace && (name === 'head' || name === 'rim_head')
				? this.skeleton.getAttachment(i, name + '_' + this.conversionFace)
				: null;
			const attachment = face ?? pose.attachment;
			const part = attachment instanceof RegionAttachment || attachment instanceof MeshAttachment ? (this.parts.get(attachment) ?? null) : null;
			const was = this.shown[i];
			if (was !== part) {
				// the first pose of the rig, or a slot emptied: no fade. Round 27: nor a blink — it lasts 0.09 s,
				// shorter than the 0.1 s fade, so faded it only smeared the face; a blink is a cut by nature
				const blink = (p: Part | null) => !!p && p.attachment.name.includes('blink');
				// 11-29 (user: Gallery / Fjord still showed a cut on the blink): only an idle <-> blink swap is a blink. The
				// blink heads are aligned to the open head (and share its mesh now); the focus head is a different
				// drawing, so focus <-> blink takes the ordinary cross-fade, not the 0.04 s blink one
				const focus = (p: Part | null) => !!p && p.attachment.name.includes('focus');
				const blinkSwap = (blink(was) || blink(part)) && !focus(was) && !focus(part);
				const fade = this.clock > 0 && !!was && !!part && (!blinkSwap || CastSpine43.BLINK_FADE);
				this.leavingBlink[i] = blinkSwap;
				const prev = this.leaving[i];
				if (prev) prev.part.mesh.visible = false;
				this.leaving[i] = fade && was ? { part: was, t: this.clock } : null;
				// the outgoing drawing on top of the new one, fading off it: the head is never see-through
				if (fade && was) was.mesh.parent?.addChild(was.mesh);
				if (was && !fade) was.mesh.visible = false;
				if (part) part.mesh.visible = true;
				this.shown[i] = part;
			}
			const out = this.leaving[i];
			const swapU = out ? Math.min(1, (this.clock - out.t) / (this.leavingBlink[i] ? CastSpine43.BLINK_S : CastSpine43.SWAP_S)) : 1;
			if (out) {
				if (swapU >= 1) {
					out.part.mesh.visible = false;
					this.leaving[i] = null;
				} else {
					const o = out.part;
					if (o.attachment instanceof MeshAttachment) o.attachment.computeWorldVertices(this.skeleton, slot, 0, o.positions.length, o.positions, 0, 2);
					else o.attachment.computeWorldVertices(slot, o.attachment.getOffsets(pose), o.positions, 0, 2);
					for (let k = 1; k < o.positions.length; k += 2) o.positions[k] = -o.positions[k];
					o.mesh.alpha = pose.color.a * (1 - swapU);
					o.mesh.geometry.getBuffer('aPosition').update();
				}
			}
			if (!part) continue;
			// what is not lit is not worked out: a card keeps its closed eyes, its pages, its petals and its light in
			// slots of their own, and up to 36 cards take the stop together
			if (pose.color.a < 0.004) {
				part.mesh.visible = false;
				continue;
			}
			part.mesh.visible = true;
			if (part.attachment instanceof MeshAttachment) {
				part.attachment.computeWorldVertices(this.skeleton, slot, 0, part.positions.length, part.positions, 0, 2);
			} else {
				part.attachment.computeWorldVertices(slot, part.attachment.getOffsets(pose), part.positions, 0, 2);
			}
			for (let k = 1; k < part.positions.length; k += 2) part.positions[k] = -part.positions[k];
			const c = pose.color;
			part.mesh.alpha = c.a;
			// the slot's colour times the caller's tint (white on every cast rig: no change there)
			if (c.r !== 1 || c.g !== 1 || c.b !== 1 || this.lookTint !== 0xffffff) {
				const t = this.lookTint;
				part.mesh.tint = (Math.round(c.r * ((t >> 16) & 255)) << 16) | (Math.round(c.g * ((t >> 8) & 255)) << 8) | Math.round(c.b * (t & 255));
			}
			part.mesh.geometry.getBuffer('aPosition').update();
		}
	}

	// ── the figure watches the board, and reacts (2026-11-25) ─────────────────────
	// An additive layer over whatever clip plays: the chest, neck and head turn toward
	// lookAt() (the cell being revealed, the line being paid), each on its own spring
	// so the head arrives first and the chest a beat later (follow-through); react()
	// kicks a quick nod (a gold) or a flinch with a small head shake (a fail). The
	// offsets are added to the bones' local pose after the clip is applied and taken
	// back off after the world transform, so a clip that does not key those bones
	// never inherits them. The art faces -x (left) in skeleton space.
	private lookTarget: { x: number; y: number } | null = null;
	private springs = {
		chest: { x: 0, v: 0, w: 6, z: 0.9, share: 0.2 },
		neck: { x: 0, v: 0, w: 9, z: 0.85, share: 0.3 },
		head: { x: 0, v: 0, w: 13, z: 0.8, share: 0.5 },
	};
	private nod = { x: 0, v: 0 };
	private recoil = { x: 0, v: 0 };
	private shakeT = -1;
	private payoffT = Infinity;
	private payoffWeight = 0;

	setPayoffWeight(weight: number) {
		this.payoffWeight = weight;
		if (weight === 0) this.payoffT = Infinity;
	}
	private reelAct = { lean: 0, settle: 0, feature: false };
	/** a point in this view's local space (y down), or null to look back to the clip's own direction */
	lookAt(p: { x: number; y: number } | null) {
		this.lookTarget = p ? { x: p.x, y: -p.y } : null;
	}
	react(kind: 'nod' | 'flinch' | 'payoff') {
		if (kind === 'payoff') this.payoffT = 0;
		else if (kind === 'nod') this.nod.v += 260;
		else {
			this.shakeT = 0;
			this.recoil.v -= 150;
		}
	}
	/** A small performance layer for regular spins. Conversion and win clips own their own poses. */
	watchReel(lean: number, settle: number, feature: boolean) {
		this.reelAct = { lean, settle, feature };
	}
	// 2026-11-28 (user: bigger breathing and more flowing clothes on all three — like Laser Shrimp's breath and
	// Fang Frenzy's cape): an additive life layer on whatever clip plays, undone after the world transform like
	// the look. Breath: Laser Shrimp's shape (quick in, a held top, a long out) over 4.6 s — the chest lengthens
	// 4 % and widens 3 % with a little turn, neck and upper arms take the inverse scale so head and arms keep their
	// size, the head counters a touch. Robes: Fang's travelling wave down each chain (front, left, right), the
	// lower links swinging further and later, a quicker ripple on the tips, the hem flaring on the breath; the
	// beard the same, smaller. Full on the resting clips, half on the acts, a third through the cast.
	private lifeT = Math.random() * 10;
	private applyLife(dt: number) {
		this.lifeT += dt;
		const clip = this.current() ?? '';
		const w = clip.startsWith('idle') || clip === 'signature' ? 1 : clip.startsWith('trans') ? 0.35 : 0.55;
		const u = (this.lifeT / 4.6) % 1;
		const keys = [[0, 0], [0.11, 0.3], [0.32, 1], [0.41, 0.95], [0.73, 0.42], [0.95, 0], [1, 0]];
		let b = 0;
		for (let i = 1; i < keys.length; i++) {
			if (u <= keys[i][0]) {
				const v = (u - keys[i - 1][0]) / (keys[i][0] - keys[i - 1][0]);
				b = keys[i - 1][1] + (keys[i][1] - keys[i - 1][1]) * v * v * (3 - 2 * v);
				break;
			}
		}
		b *= w;
		const undo: (() => void)[] = [];
		const bone = (name: string) => this.skeleton.findBone(name)?.pose;
		const add = (name: string, rot: number, sx = 1, sy = 1) => {
			const p = bone(name);
			if (!p) return;
			const r0 = p.rotation, x0 = p.scaleX, y0 = p.scaleY;
			p.rotation += rot;
			p.scaleX *= sx;
			p.scaleY *= sy;
			undo.push(() => {
				p.rotation = r0;
				p.scaleX = x0;
				p.scaleY = y0;
			});
		};
		const lx = 1 + 0.04 * b, ly = 1 + 0.03 * b;
		add('chest', 1.1 * b, lx, ly);
		add('neck', -0.5 * b, 1 / lx, 1 / ly);
		add('head', -0.7 * b);
		add('upperArmB', -1.2 * b, 1 / lx, 1 / ly);
		add('upperArmF', 1.2 * b, 1 / lx, 1 / ly);
		const t = this.lifeT;
		const wave = 0.6 + 0.4 * w;
		const chains: [string, number, number][] = [['robeFront', 0, 1], ['robeL', 1.7, -1], ['robeR', 3.1, 1], ['beard1', 0.6, 1]];
		for (const [root, off, side] of chains) {
			const amp = root === 'beard1' ? 0.55 : root === 'robeFront' ? 0.66 : 1;
			const links = [root, `${root}_2`, `${root}_3`];
			links.forEach((name, k) => {
				const A = [0.65, 3.1, 6][k] * amp * wave;
				const sway = Math.sin(2 * Math.PI * 0.42 * t - k * 0.9 + off) * A;
				const ripple = k === 2 ? Math.sin(2 * Math.PI * 1.3 * t + off * 2) * 1.6 * amp * wave : 0;
				const flare = side * b * [0.15, 0.85, 2.2][k] * amp;
				add(name, sway + ripple + flare);
			});
		}
		return () => {
			for (let i = undo.length - 1; i >= 0; i--) undo[i]();
		};
	}

	private conversionFace: 'blink' | null = null;
	private strokes: { hit: number; kind: number; lead: number; last: boolean; won: boolean | null }[] = [];
	private readonly conducted = CONDUCT_SPRINGS.map(() => ({ x: 0, v: 0 }));
	private readonly conductTarget = CONDUCT_SPRINGS.map(() => 0);
	/** 0..1 as a stroke lands: the lamp flares with it (castActFx) */
	spark = 0;

	conductConversion(cue: CastCellAct | null, result: { success: boolean; at: number } | null, now: number) {
		if (cue && this.strokes[this.strokes.length - 1]?.hit !== cue.hit)
			this.strokes.push({ hit: cue.hit, kind: cue.gesture % STROKES.length, lead: cue.duration / 1000, last: cue.last, won: null });
		const answered = result ? this.strokes.find((s) => s.won === null && Math.abs(s.hit - result.at) < 90) : undefined;
		if (answered && result) answered.won = result.success;
		this.strokes = this.strokes.filter((s) => now - s.hit < 1400);
		this.conversionFace = result && !result.success && now - result.at < 130 ? 'blink' : null;
		this.conductTarget.fill(0);
		this.spark = 0;
		for (const s of this.strokes) {
			const u = (now - s.hit) / 1000;
			const lead = Math.max(0.16, Math.min(s.lead, s.last ? 0.85 : 0.34));
			const size = (s.last ? 1.35 : 1) * Math.max(0.5, Math.min(1, s.lead / 0.34));
			const back = u < -0.1 ? smoothstep((u + lead) / (lead - 0.1)) : 1 - smoothstep((u + 0.1) / 0.12);
			const land = smoothstep((u + 0.08) / 0.12) * (1 - smoothstep((u - 0.06) / (s.last ? 0.9 : 0.34)));
			const lost = s.won === false;
			const stroke = STROKES[s.kind];
			const to = lost && s.last ? LOST : stroke.hit;
			const weight = lost && !s.last ? 0.45 : 1;
			for (let i = 0; i < this.conductTarget.length; i++) this.conductTarget[i] += size * (stroke.back[i] * back + to[i] * land * weight);
			if (!lost) this.spark = Math.max(this.spark, land * (s.last ? 1 : 0.7));
		}
	}

	/** the lamp hand moved round its own shoulder: the offset of its IK target, and how far the forearm turns with it (deg) */
	private swingArm(angle: number, reach: number) {
		const shoulder = this.skeleton.findBone('upperArmF');
		const elbow = this.skeleton.findBone('foreArmF');
		const fist = this.skeleton.findBone('ik-fist-front');
		if (!shoulder || !elbow || !fist || (Math.abs(angle) < 0.05 && Math.abs(reach) < 1e-3)) return { x: 0, y: 0, turn: 0 };
		const sx = shoulder.appliedPose.worldX, sy = shoulder.appliedPose.worldY;
		const upper = shoulder.data.length, lower = elbow.data.length, full = upper + lower;
		const d0 = Math.max(1, Math.hypot(fist.pose.x - sx, fist.pose.y - sy));
		const a0 = Math.atan2(fist.pose.y - sy, fist.pose.x - sx);
		const d1 = Math.max(0.3 * full, Math.min(0.965 * full, d0 + reach * full));
		const a1 = a0 + (angle * Math.PI) / 180;
		const fore = (d: number, a: number) => {
			const e = a - Math.acos(Math.max(-1, Math.min(1, (upper * upper + d * d - lower * lower) / (2 * upper * d))));
			return Math.atan2(d * Math.sin(a) - upper * Math.sin(e), d * Math.cos(a) - upper * Math.cos(e));
		};
		const turn = ((fore(d1, a1) - fore(d0, a0)) * 180) / Math.PI;
		return { x: sx + d1 * Math.cos(a1) - fist.pose.x, y: sy + d1 * Math.sin(a1) - fist.pose.y, turn: ((turn + 540) % 360) - 180 };
	}

	// 12-25: a clip whose accent has to fall on the beat. The run-up is drawn out (or hurried) where the figure is
	// coiled, at full speed at both ends; from the accent on it runs as keyed.
	private warp: { name: string; from: number; accent: number; stretch: number } | null = null;
	playAccent(name: string, then: string[], accent: number, stretch: number, from = performance.now()) {
		this.play(name, then);
		this.warp = { name, from, accent, stretch };
	}
	private warped(delta: number, timeMs: number) {
		const w = this.warp;
		const track = w ? this.state.getTrack(0) : null;
		if (!w || !track || track.animation?.name !== w.name) {
			this.warp = null;
			return delta;
		}
		const e = Math.max(0, (timeMs - w.from) / 1000);
		const span = Math.max(0.05, w.accent + w.stretch);
		let t = e - w.stretch;
		if (e < span) {
			const u = e / span, u2 = u * u, u3 = u2 * u;
			t = (u3 - 2 * u2 + u) * span + (3 * u2 - 2 * u3) * w.accent + (u3 - u2) * span;
		} else this.warp = null;
		return Math.max(0, t - track.trackTime);
	}

	private applyLook(dt: number) {
		const head = this.skeleton.findBone('head');
		let total = 0;
		if (this.lookTarget && head) {
			const p = head.appliedPose;
			const dx = this.lookTarget.x - p.worldX;
			const dy = this.lookTarget.y - p.worldY;
			const theta = (Math.atan2(-dy, -dx) * 180) / Math.PI;
			total = Math.max(-12, Math.min(16, theta * 0.6));
		}
		const step = (s: { x: number; v: number }, target: number, w: number, z: number) => {
			const n = Math.max(1, Math.ceil(dt / (1 / 120)));
			const h = dt / n;
			for (let i = 0; i < n; i++) {
				s.v += (-w * w * (s.x - target) - 2 * z * w * s.v) * h;
				s.x += s.v * h;
			}
		};
		for (const s of Object.values(this.springs)) step(s, total * s.share, s.w, s.z);
		step(this.nod, 0, 17, 0.42);
		step(this.recoil, 0, 10, 0.5);
		let shake = 0;
		if (this.shakeT >= 0) {
			this.shakeT += dt;
			shake = 4.5 * Math.sin(2 * Math.PI * 7 * this.shakeT) * Math.exp(-6 * this.shakeT);
			if (this.shakeT > 0.7) this.shakeT = -1;
		}
		const { lean, settle, feature } = this.reelAct;
		this.payoffT += dt;
		const beat = (start: number, duration: number, apex: number) => {
			const u = (this.payoffT - start) / duration;
			if (u <= 0 || u >= 1) return 0;
			const rise = u < apex ? u / apex : (1 - u) / (1 - apex);
			return rise * rise * (3 - 2 * rise) * this.payoffWeight;
		};
		const bow = beat(0, 0.37, 0.33);
		const present = beat(0.10, 0.55, 0.31);
		const wrist = beat(0.17, 0.42, 0.33);
		this.conducted.forEach((s, i) => step(s, this.conductTarget[i], CONDUCT_SPRINGS[i][0], CONDUCT_SPRINGS[i][1]));
		const [swing, reach, tip, conduct, hipX, hipY] = this.conducted.map((s) => s.x);
		const arm = this.swingArm(swing, reach);
		const offsets: [name: string, rotation: number, x?: number, y?: number][] = [
			['hip', 0, hipX, hipY],
			['chest', this.springs.chest.x + this.recoil.x + lean * (feature ? 4 : 6) - settle * 2 + 8 * bow - 7 * present + conduct],
			['neck', this.springs.neck.x + this.recoil.x * 0.5 + lean * (feature ? -7 : 2) + 5 * bow + 4 * present - 0.3 * conduct],
			['head', this.springs.head.x + this.nod.x + shake + lean * (feature ? 3 : 5) + settle * (feature ? -7 : 8) + (feature ? 7 : 12) * bow - 9 * present - 0.3 * conduct],
			['upperArmF', lean * (feature ? -8 : 5) + settle * (feature ? 5 : -2)],
			['foreArmF', lean * (feature ? -5 : 3) - settle * (feature ? 7 : 4)],
			['upperArmB', -lean * 2 + settle * (feature ? 3 : 2)],
			['foreArmB', settle * (feature ? -3 : 2)],
			['ik-fist-front', 0, -(feature ? 83 : 51) * present + arm.x + hipX, -23 * bow + (feature ? 78 : 104) * present + arm.y + hipY],
			['ik-fist-back', 0, 45 * bow - 34 * present + hipX, 35 * bow + 24 * present + hipY],
			['handF', (feature ? -12 : -18) * wrist + tip - arm.turn],
		];
		// Move the IK targets with the gesture so the elbows keep tracking the wrists.
		const undo: [pose: { rotation: number; x: number; y: number }, rotation: number, x: number, y: number][] = [];
		for (const [name, rotation, x = 0, y = 0] of offsets) {
			if (Math.max(Math.abs(rotation), Math.abs(x), Math.abs(y)) < 1e-3) continue;
			const pose = this.skeleton.findBone(name)?.pose;
			if (!pose) continue;
			undo.push([pose, pose.rotation, pose.x, pose.y]);
			pose.rotation += rotation;
			pose.x += x;
			pose.y += y;
		}
		return () => {
			for (const [pose, rotation, x, y] of undo) {
				pose.rotation = rotation;
				pose.x = x;
				pose.y = y;
			}
		};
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
		entry.setMixInterpolation(Interpolation.smooth);
		if (snap) entry.mixDuration = 0;
		then.forEach((next, i) => this.state.addAnimation(0, next, i === then.length - 1, 0).setMixInterpolation(Interpolation.smooth));
	}

	/**
	 * Pose the base track by an outside clock, `seconds` into `name` (the board's
	 * Spine symbols, whose acts are timed by their cell): the clip starts from its
	 * own first frame, unblended, whenever it changes or the clock runs back.
	 */
	private driven: { name: string; at: number } | null = null;
	drive(name: string, seconds: number) {
		if (!this.driven || this.driven.name !== name || seconds < this.driven.at) {
			const entry = this.state.setAnimation(0, name, false);
			entry.mixDuration = 0;
			this.skeleton.setupPose();
			this.lastMs = null;
		}
		this.driven = { name, at: seconds };
		this.update(seconds * 1000);
	}
	/** a card's player goes back on the shelf (symbolSpine.ts): the next act starts it from its first frame */
	rest() {
		this.driven = null;
		this.lastMs = null;
		this.openTop(0);
		this.view.removeFromParent();
	}

	/**
	 * Clip every slot but `keep` to a polygon in this view's space (y down): a
	 * symbol's picture inside its frame window, the way the pixi part stack masked
	 * it. The clipped slots must be contiguous in draw order (plate first, frame last).
	 *
	 * `rise` (px) lets openTop() raise the top of the window. That is a plain slab which waits inside the window and
	 * slides up out of it: a window stretched to the same height kept the frame's own outline along its top, and the
	 * carved leaf in the middle of a WILD frame bit a piece out of every hat that came past it.
	 */
	clipAllBut(keep: string[], points: number[], rise = 0) {
		const layers = this.skeleton.drawOrder.appliedPose.filter((s) => !keep.includes(s.data.name)).map((s) => this.slotLayers[s.data.index]);
		if (!layers.length || points.length < 6) return;
		const clip = new Container({ label: 'clip' });
		this.view.addChildAt(clip, this.view.getChildIndex(layers[0]));
		for (const l of layers) clip.addChild(l);
		const mask = new Container();
		mask.addChild(new Graphics().poly(points).fill(0xffffff));
		clip.addChild(mask);
		clip.mask = mask;
		if (!rise) return;
		const xs = points.filter((_, i) => i % 2 === 0);
		const left = Math.min(...xs);
		// the lowest point of the window's top edge: from there down its sides are straight
		const top = Math.max(...points.filter((v, i) => i % 2 === 1 && v < 0));
		const slab = new Graphics().rect(left, 0, Math.max(...xs) - left, rise).fill(0xffffff);
		slab.y = top;
		mask.addChild(slab);
		this.lid = { slab, top, rise };
	}
	private lid: { slab: Graphics; top: number; rise: number } | null = null;
	/** 0 = the frame's own window, 1 = open at the top: the figure comes right out of the painting */
	openTop(k: number) {
		if (this.lid) this.lid.slab.y = this.lid.top - this.lid.rise * k;
	}

	/** tint every part and draw it additively or not (a symbol's impact-flash / bloom copy) */
	private lookTint = 0xffffff;
	setLook(tint: number, add: boolean) {
		this.lookTint = tint;
		for (const part of this.parts.values()) {
			part.mesh.tint = tint;
			part.mesh.blendMode = add || part.add ? 'add' : 'normal';
		}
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
