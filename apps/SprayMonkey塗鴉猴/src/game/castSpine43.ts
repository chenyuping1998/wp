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

export type CastRig = { skeleton: { spine: string }; wildAlchemy: { prefix: string } };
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

// Chest, wrist, can hand x/y, free hand x/y. Root-space IK keeps
// the elbows connected through the push, wrist lift and free-hand sweep.
const CONVERSION_POSES: readonly (readonly number[])[] = [
	// [leanIn, turnWrist, canX, canY, handX, handY]
	// 2026-12-20 (user: during WILD conversions the arm beside the board came off the body): handX/handY moved the
	// BACK hand — the one on the hip, beside the board — off the hip. (-120, 90) folded the elbow to ~119° and tore
	// the sleeve from the hand; even the milder (30, -18) / (-34, 29) bent the arm into shapes the drawing does not
	// hold. The back hand now stays where every authored clip keeps it; the can hand and the lean do the conducting.
	[5, -12, -102, 16, 0, 0],
	[-3, 20, 18, 96, 0, 0],
	[7, 7, -38, -48, 0, 0],
];

/**
 * One whole-page texture per atlas source, shared by every player. A Texture hooks its source's `resize`
 * and pixi's destroy() never unhooks it, so a new one per player stayed in memory for good, and every
 * symbol act builds its own player (2026-12-22). The heap still grows about 3 MB per free game after this
 * fix, so another holder remains to be found.
 */
const PAGE_TEXTURES = new WeakMap<Texture['source'], Texture>();
const pageTexture = (source: Texture['source']) => {
	let page = PAGE_TEXTURES.get(source);
	if (!page || page.destroyed) PAGE_TEXTURES.set(source, (page = new Texture({ source })));
	return page;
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
			mix(`trans_out${set}`, `trans_loop${set}`, 0.35);
			mix(`trans_loop${set}`, 'trans_back', 0.4);
		}
		mix('convert_no', 'convert_yes', 0.28);
		// 2026-12-19 (task: each WILD conversion jolted the figure): every way INTO the cast used the 0.16 s default
		// — idle → trans_in, trans_in → trans_loop, trans_loop → trans_out, and (CastAlchemy, back-to-back
		// conversions) an answer or trans_back straight on into trans_loop. All blended now.
		for (const set of ['', '_02']) {
			for (const r of [...resting, ...acts, ...answers, 'trans_back']) mix(r, `trans_in${set}`, 0.3);
			for (const r of [...answers, 'trans_back', 'cheer']) mix(r, `trans_loop${set}`, 0.38);
			mix(`trans_in${set}`, `trans_loop${set}`, 0.24);
			mix(`trans_loop${set}`, `trans_out${set}`, 0.22);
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
			if (!page) sources.set(frame.source, (page = pageTexture(frame.source)));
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
		const unlook = this.applyLook(delta);
		const unlife = this.applyLife(delta);
		this.skeleton.update(delta);
		this.skeleton.updateWorldTransform(Physics.update);
		unlife();
		unlook();
		const slots = this.skeleton.slots;
		this.clock += delta;
		for (let i = 0; i < slots.length; i++) {
			const slot = slots[i];
			const pose = slot.getAppliedPose();
			const attachment = pose.attachment;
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
			const mix = swapU * swapU * (3 - 2 * swapU);
			if (out) {
				if (swapU >= 1) {
					out.part.mesh.visible = false;
					this.leaving[i] = null;
				} else {
					const o = out.part;
					if (o.attachment instanceof MeshAttachment) o.attachment.computeWorldVertices(this.skeleton, slot, 0, o.positions.length, o.positions, 0, 2);
					else o.attachment.computeWorldVertices(slot, o.attachment.getOffsets(pose), o.positions, 0, 2);
					for (let k = 1; k < o.positions.length; k += 2) o.positions[k] = -o.positions[k];
					o.mesh.alpha = pose.color.a * (1 - mix);
					o.mesh.geometry.getBuffer('aPosition').update();
				}
			}
			if (!part) continue;
			if (part.attachment instanceof MeshAttachment) {
				part.attachment.computeWorldVertices(this.skeleton, slot, 0, part.positions.length, part.positions, 0, 2);
			} else {
				part.attachment.computeWorldVertices(slot, part.attachment.getOffsets(pose), part.positions, 0, 2);
			}
			for (let k = 1; k < part.positions.length; k += 2) part.positions[k] = -part.positions[k];
			const c = pose.color;
			// Rim-light drawings add together. Keep their combined weight constant across the fade.
			part.mesh.alpha = c.a * (part.add ? mix : 1);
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
	private reelAct = { lean: 0, settle: 0, feature: false };

	watchReel(lean: number, settle: number, feature: boolean) {
		this.reelAct = { lean, settle, feature };
	}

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

	private conversionPose = [0, 0, 0, 0, 0, 0];
	private conversionTarget = [0, 0, 0, 0, 0, 0];
	/** 2026-12-19: the conducting pose carries from one converted card to the next (see conductConversion) */
	private conductFrom = [0, 0, 0, 0, 0, 0];
	private conductBase = [0, 0, 0, 0, 0, 0];
	private conductKey = -1;
	private conductFollow = 29;

	/**
	 * The hands leading the reveal, one card after another.
	 *
	 * 2026-12-19 (task: every WILD conversion made the figure stutter — the motion restarted on each card): each card
	 * used to raise its gesture from zero and drop it back to zero (rise 32%, fall 68% of its own window), and the
	 * three gestures took turns, so on a run of cards the arms flapped out and back to the body once per card. Now the
	 * figure HOLDS a conducting pose for the whole run: each new card glides the hands from wherever they are to its
	 * gesture (smoothstep, 0.24 s), the card's own beat is only an accent on top (+22% at 30% of its window, back to the
	 * held pose, never to rest), and the arms come down once, slowly, when the reveal is over.
	 */
	conductConversion(cue: { gesture: number; at: number; duration: number } | null, now: number) {
		if (!cue) {
			if (this.conductKey !== -1) {
				this.conductKey = -1;
				this.conductBase.fill(0);
			}
			this.conductFollow = 7;
			this.conversionTarget.fill(0);
			return;
		}
		if (cue.at !== this.conductKey) {
			// a new card: glide on from the pose the hands are actually in
			this.conductFrom = this.conductKey === -1 ? this.conversionPose.slice() : this.conductBase.slice();
			this.conductKey = cue.at;
		}
		const g = Math.min(1, Math.max(0, (now - cue.at) / 240));
		const glide = g * g * (3 - 2 * g);
		const phase = Math.min(1, Math.max(0, (now - cue.at) / cue.duration));
		const bump = phase < 0.3 ? phase / 0.3 : Math.max(0, 1 - (phase - 0.3) / 0.45);
		const accent = 0.82 + 0.18 * bump * bump * (3 - 2 * bump); // peaks AT the pose, never past it
		const pose = CONVERSION_POSES[cue.gesture];
		for (let i = 0; i < this.conversionTarget.length; i++) {
			this.conductBase[i] = this.conductFrom[i] + (pose[i] - this.conductFrom[i]) * glide;
			this.conversionTarget[i] = this.conductBase[i] * accent;
		}
		this.conductFollow = 16;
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
		const pull = beat(0, 0.23, 0.45);
		const punch = beat(0.10, 0.38, 0.26);
		const wrist = beat(0.15, 0.36, 0.27);
		const rebound = beat(0.31, 0.22, 0.42);
		const follow = 1 - Math.exp(-dt * this.conductFollow);
		for (let i = 0; i < this.conversionPose.length; i++) {
			this.conversionPose[i] += (this.conversionTarget[i] - this.conversionPose[i]) * follow;
		}
		const [leanIn, turnWrist, canX, canY, handX, handY] = this.conversionPose;
		const offsets: [name: string, rotation: number, x?: number, y?: number][] = [
			['chest', this.springs.chest.x + this.recoil.x + 5 * lean - (feature ? 5 : 3) * settle - 7 * pull + 9 * punch - 3 * rebound + leanIn],
			['neck', this.springs.neck.x + this.recoil.x * 0.5 + 2 * lean + 3 * pull - 4 * punch],
			['head', this.springs.head.x + this.nod.x + shake + 3 * lean + (feature ? -7 : 7) * settle - 9 * punch + 4 * rebound],
			['upperArmF', 4 * lean + (feature ? -7 : 3) * settle],
			['foreArmF', (feature ? -8 : 5) * settle],
			['ik-fist-front', 0, 46 * pull - 108 * punch + 23 * rebound + canX, -53 * pull + (feature ? 42 : 64) * punch - 16 * rebound + canY],
			['ik-fist-back', 0, -30 * pull - 34 * punch + handX, 21 * pull + 32 * rebound + handY],
			['handF', 9 * pull - 24 * wrist + 5 * rebound + turnWrist],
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

	/**
	 * Clip every slot but `keep` to a polygon in this view's space (y down): a
	 * symbol's picture inside its frame window, the way the pixi part stack masked
	 * it. The clipped slots must be contiguous in draw order (plate first, frame last).
	 */
	clipAllBut(keep: string[], points: number[]): Graphics | undefined {
		const layers = this.skeleton.drawOrder.appliedPose.filter((s) => !keep.includes(s.data.name)).map((s) => this.slotLayers[s.data.index]);
		if (!layers.length || points.length < 6) return;
		const clip = new Container({ label: 'clip' });
		this.view.addChildAt(clip, this.view.getChildIndex(layers[0]));
		for (const l of layers) clip.addChild(l);
		const mask = new Graphics().poly(points).fill(0xffffff);
		clip.addChild(mask);
		clip.mask = mask;
		// scaled about its bottom edge by the caller: a taller window lets the figure rise out of the frame
		let bottom = -Infinity;
		for (let i = 1; i < points.length; i += 2) bottom = Math.max(bottom, points[i]);
		mask.pivot.y = bottom;
		mask.position.y = bottom;
		return mask;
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
