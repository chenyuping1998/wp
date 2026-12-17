import { Container, Mesh, MeshGeometry, Sprite, Texture } from 'pixi.js';
import { AnimationState, AnimationStateData, Skeleton, SkeletonJson, Physics, type AttachmentLoader } from '@esotericsoftware/spine-core';
import kingRig from './dragonKingData.json';
import kingAtlas from './dragonKingAtlas.json';
import princessRig from './dragonPrincessData.json';
import princessAtlas from './dragonPrincessAtlas.json';
import extents from './dragonCastExtents.json';
import { castDrawn, drawnAt, drawnExtents, type DrawnFrame } from './castDrawn';
import { CAST_HIP_Y } from './castPlacement';

// Plumed Altar (2026-11-13): the sun priest (base game) and the feathered-serpent priestess
// (free game) on the stand34 kit's Spine 4.3 rigs, finished by art/cast/tools/finish_rig.py:
// a separately painted raised arm swaps in on the fastest frame of each swing (黑帝斯 act1),
// with the arm IK off and the elbow and wrist held at the painted angles while it is up.
// Built by design/cast_obsidian/build_runtime.py (file names kept from Dragon Tide). Bones and
// curves run in the real 4.3 runtime; every region attachment is a full 1024x1536 canvas,
// drawn here as one Pixi mesh over its alpha crop.
//
// Root space: x right, y down, feet at y≈0, origin = canvas x 512 / y 1456. Both are drawn
// facing screen-left (face, eyes and body turned toward the board on their left), so neither
// is mirrored; each holds the prop out on the outer side. Checked in the game, not from the art
// (11-09: a mirrored princess looked AWAY from the board although her pearl hand faced it).

const loader = {
	newRegionAttachment: () => null, newMeshAttachment: () => null,
	newBoundingBoxAttachment: () => null, newPathAttachment: () => null,
	newPointAttachment: () => null, newClippingAttachment: () => null,
} as unknown as AttachmentLoader;
type Attachment = { x?: number; y?: number; rotation?: number; width: number; height: number };
/** width/height: the crop in canvas pixels; aw/ah: its size in the atlas (smaller when packed scaled) */
type Part = { x: number; y: number; width: number; height: number; aw?: number; ah?: number; cropX: number; cropY: number };
type Rig = typeof kingRig;
type Box = { minX: number; maxX: number; minY: number; maxY: number };
export type DragonCastKind = 'mg' | 'fg';

const CAST: Record<DragonCastKind, {
	rig: Rig; atlas: { width: number; height: number; parts: Record<string, Part> }; mirror: boolean;
	/** canvas pixels on the prop: the centre of the sun disc / of the obsidian mirror */
	release: { slot: string; drawing: string; x: number; y: number };
	/** canvas y of the hip joint (portrait tucks everything below it behind the frame) */
	hipY: number;
}> = {
	// Fishnet Fatale (12-13): the headliner (MG) and the lounge singer (FG), built by design/cast_fishnet/build_runtime.py
	// from art/cast/<who>/export (report.json): the near hand's widest painted point and the hip bone. The idle is the
	// rig's own motion; every other clip is a clock for the hand-drawn acts (castDrawn.ts), which give their own hand.
	mg: { rig: kingRig as unknown as Rig, atlas: kingAtlas, mirror: false, release: { slot: 'hand_r', drawing: 'hand_r_open', x: 717, y: 440 }, hipY: CAST_HIP_Y.mg },
	fg: { rig: princessRig as unknown as Rig, atlas: princessAtlas, mirror: false, release: { slot: 'hand_r', drawing: 'hand_r_open', x: 766, y: 331 }, hipY: CAST_HIP_Y.fg },
};
const ORIGIN = { x: 512, y: 1456 };

/** Requests from the game (Hypno-era names included) → this rig's staff set. */
const CAST_REQUESTS = new Set(['cast', 'gaze', 'gaze_turbo', 'fg_gaze', 'fg_gaze_turbo']);
const READY_REQUESTS = new Set(['ready', 'fg_ready', 'fg_end']);
const TRANSFORM_REQUESTS = new Set(['transform', 'fg_transform']);
// 天使奧丁 (SPEC §4, Stone 11-05): no victory act on a big win — the caster stays in idle
// and turns into a translucent silhouette until the win display ends.
const SILHOUETTE_REQUESTS = new Set(['win_big', 'win_max', 'silhouette']);
const SILHOUETTE = { tint: 0x2c4652, alpha: 0.45 };
// Review 2026-11-19 (4.0/9, "character animations could be improved" x2): the side figure stood breathing through
// every ordinary win. Stone picked "骨架反應＋逐格大反應": a win reaching 2x the bet (bookEventHandlerMap winInfo,
// throttled), the free-game trigger / retrigger and a gem collect: the priest raises the staff (win_big, the act
// the full-screen big win already plays) and brings it down (win_big_end), a little faster than the big-win scene;
// Fishnet Fatale: the headliner and the singer both play their hand-drawn win act up and down (castDrawn).
// win_big's ink box stays inside cast's on the board side (dragonCastExtents.json), so the board stays clear.
// only the explicit 'cheer' (a win, a gem collect): the free-game trigger is followed within a second by the
// ready wind-up, which would cut a raised staff. ~1.4 s in all, so it is down before a tumble's refill cast; a cast /
// ready / transform that still arrives mid-cheer blends over CHEER_CUT_MIX instead of the 0.12 s default.
// 12-15: the free game opening (fg_trigger, as the portal reveals the lounge) cheers too; it used to play nothing.
const CHEER_REQUESTS = new Set(['cheer', 'fg_trigger']);
// 12-15 (Stone 「加一段手繪每手小動作」): a round with no chip opens with a small upper-body act (headliner: a wave and
// a wink; singer: snapping to the beat). It plays on the rig's spare 0.85 s clip `cast_empty` (nothing else asks for
// it since the Delft priestess's stand-in went), whose drawings export_game.py now takes from the `spin` move.
const SPIN_REQUESTS = new Set(['spin']);
const CHEER_RATE = { up: 1.8, down: 1.6 };
const CHEER_CUT_MIX = 0.22;
const CHEER_CLIPS = new Set(['win_big', 'win_big_end']);

export function createDragonCastScene(texture: Texture, kind: DragonCastKind, opts: { devHandle?: boolean; drawnTexture?: (key: string) => Texture | undefined } = {}) {
	const cast = CAST[kind], rig = cast.rig, atlas = cast.atlas;
	const data = new SkeletonJson(loader).readSkeletonData(rig);
	const skeleton = new Skeleton(data);
	const stateData = new AnimationStateData(data); stateData.defaultMix = 0.12;
	// Fishnet Fatale (12-13, SPEC 6.2 method A): every act but the idle is hand-drawn (castDrawn.ts). Out of a drawn
	// clip the rig cuts straight to the next one: its own placeholder version of the drawn clip must never show, not
	// even blended for a mix, and drawn -> drawn needs no mix (the new clip's first drawing shows at once).
	const drawn = castDrawn(kind);
	for (const name of Object.keys(drawn)) for (const other of data.animations) if (other.name !== name) stateData.setMix(name, other.name, 0);
	const state = new AnimationState(stateData);
	const root = new Container(); root.label = `Fishnet Fatale / ${kind === 'mg' ? 'base-game cast' : 'free-game cast'} / Spine 4.3`;
	root.eventMode = 'none';
	const figure = new Container(); figure.sortableChildren = true; figure.scale.x = cast.mirror ? -1 : 1; root.addChild(figure);
	const skin = rig.skins[0].attachments as unknown as Record<string, Record<string, Attachment>>;
	const parts = atlas.parts;
	const meshes = new Map<string, { mesh: Mesh; geometry: MeshGeometry; positions: Float32Array }>();
	const drawnSprite = new Sprite(Texture.EMPTY); drawnSprite.label = 'drawn'; drawnSprite.visible = false; drawnSprite.zIndex = 10_000;
	figure.addChild(drawnSprite);
	let drawnNow: DrawnFrame | null = null;
	let hidden = new Set<string>(), reduced = false, disposed = false, inspection = false, silhouetteOn = false, cheering = false;
	state.setAnimation(0, 'idle', true);

	function matrix(slotName: string, drawing: string) {
		const slot = rig.slots.find((s) => s.name === slotName)!;
		const bone = skeleton.findBone(slot.bone)!.getAppliedPose();
		const attachment = skin[slotName][drawing];
		const angle = (attachment.rotation ?? 0) * Math.PI / 180, c = Math.cos(angle), s = Math.sin(angle);
		const a = bone.a * c + bone.b * s, b = -bone.a * s + bone.b * c;
		const c1 = bone.c * c + bone.d * s, d = -bone.c * s + bone.d * c;
		const qx = bone.worldX + bone.a * (attachment.x ?? 0) + bone.b * (attachment.y ?? 0);
		const qy = bone.worldY + bone.c * (attachment.x ?? 0) + bone.d * (attachment.y ?? 0);
		return { a, b, c: c1, d, x: qx - a * attachment.width / 2 + b * attachment.height / 2, y: qy - c1 * attachment.width / 2 + d * attachment.height / 2 };
	}
	/** a canvas pixel of one drawing → root space (mirror applied) */
	function canvasPoint(slot: string, drawing: string, x: number, y: number) {
		const m = matrix(slot, drawing);
		return { x: (m.x + m.a * x - m.b * y) * figure.scale.x, y: -(m.y + m.c * x - m.d * y) };
	}
	function applyTint() {
		for (const item of meshes.values()) item.mesh.tint = silhouetteOn ? SILHOUETTE.tint : 0xffffff;
		drawnSprite.tint = silhouetteOn ? SILHOUETTE.tint : 0xffffff;
		figure.alpha = silhouetteOn ? SILHOUETTE.alpha : 1;
	}
	function update(seconds: number) {
		if (disposed) return;
		const dt = Math.max(0, Math.min(0.1, seconds));
		if (!reduced && !inspection) { state.update(dt); skeleton.update(dt); }
		state.apply(skeleton); skeleton.updateWorldTransform(Physics.none);
		for (const item of meshes.values()) item.mesh.visible = false;
		const current = state.tracks[0];
		const name = current?.animation?.name ?? 'idle';
		const time = current ? current.loop ? current.trackTime % current.animation!.duration : Math.min(current.trackTime, current.animation!.duration) : 0;
		const animation = (rig.animations as unknown as Record<string, { slots?: Record<string, { attachment?: { time?: number; name?: string | null }[] }> }>)[name];
		// a drawn clip shows its drawing instead of the rig's parts; coming out of a rig clip other than the idle the
		// rig first finishes its mix (the idle is within a few px of the rest drawing, so from it the drawings start at once)
		const from = current?.mixingFrom, fromName = from?.animation?.name ?? '';
		const mixingIn = !!from && fromName !== 'idle' && !drawn[fromName] && current!.mixTime < current!.mixDuration;
		const clip = current && !mixingIn ? drawn[name] : undefined;
		const frame = clip ? drawnAt(clip, current!.trackTime) : null;
		const frameTexture = frame ? opts.drawnTexture?.(frame.key) : undefined;
		const next = frame && frameTexture ? frame : null;
		if (next !== drawnNow) {
			drawnNow = next; drawnSprite.visible = !!next;
			if (next && frameTexture) { drawnSprite.texture = frameTexture; drawnSprite.anchor.set(next.ax, next.ay); drawnSprite.scale.set(next.scale); }
		}
		if (drawnNow) { figure.sortChildren(); return; }
		for (const [index, slot] of rig.slots.entries()) {
			if (hidden.has(slot.name)) continue;
			let drawing: string | null = slot.attachment;
			for (const key of animation?.slots?.[slot.name]?.attachment ?? []) if ((key.time ?? 0) <= time + 1e-6) drawing = key.name ?? null;
			if (!drawing || !parts[drawing]) continue;
			const part = parts[drawing]; let item = meshes.get(drawing);
			if (!item) {
				const positions = new Float32Array(8);
				const u0 = part.x / atlas.width, v0 = part.y / atlas.height, u1 = (part.x + (part.aw ?? part.width)) / atlas.width, v1 = (part.y + (part.ah ?? part.height)) / atlas.height;
				const geometry = new MeshGeometry({ positions, uvs: new Float32Array([u0, v0, u1, v0, u1, v1, u0, v1]), indices: new Uint32Array([0, 1, 2, 0, 2, 3]) });
				const mesh = new Mesh({ geometry, texture }); mesh.tint = silhouetteOn ? SILHOUETTE.tint : 0xffffff;
				figure.addChild(mesh); item = { mesh, geometry, positions }; meshes.set(drawing, item);
			}
			const m = matrix(slot.name, drawing);
			const points = [[part.cropX, part.cropY], [part.cropX + part.width, part.cropY], [part.cropX + part.width, part.cropY + part.height], [part.cropX, part.cropY + part.height]];
			for (const [i, [x, y]] of points.entries()) { item.positions[i * 2] = m.x + m.a * x - m.b * y; item.positions[i * 2 + 1] = -(m.y + m.c * x - m.d * y); }
			item.geometry.getBuffer('aPosition').update(); item.mesh.visible = true; item.mesh.zIndex = index;
		}
		figure.sortChildren();
	}
	update(0);

	/** Ink extents per animation in root space (mirror applied), from design/cast_dragon/motion_extents.mjs. */
	const extentsOf = (name: string): Box => {
		const box = drawnExtents(drawn[name]) ?? (extents as Record<string, Record<string, Box>>)[kind][name] ?? (extents as Record<string, Record<string, Box>>)[kind].idle;
		return cast.mirror ? { minX: -box.maxX, maxX: -box.minX, minY: box.minY, maxY: box.maxY } : { ...box };
	};
	function toIdle() { state.setAnimation(0, 'idle', true); }
	const api = {
		root, state, skeleton, update, kind,
		/** ink box at rest (idle) and over every clip the side figure plays (Fishnet 12-13: the drawn kiss and the
		 *  finale reach toward the board, so the view places the figure by this box's inner edge, not the idle's) */
		rest: extentsOf('idle'),
		reach: ['idle', 'cast', 'cast_empty', 'ready', 'ready_loop', 'transform', 'win_big', 'win_big_loop', 'win_big_end'].map(extentsOf).reduce((a, b) => ({ minX: Math.min(a.minX, b.minX), maxX: Math.max(a.maxX, b.maxX), minY: Math.min(a.minY, b.minY), maxY: Math.max(a.maxY, b.maxY) })),
		hipDepth: ORIGIN.y - cast.hipY,
		inspect(name: string, seconds: number) {
			if (!import.meta.env.DEV || !data.findAnimation(name)) return;
			state.clearTracks(); skeleton.setupPose();
			state.setAnimation(0, name, false); state.update(seconds); skeleton.update(seconds); state.apply(skeleton); skeleton.updateWorldTransform(Physics.none);
			inspection = true; update(0);
		},
		/** leave a QA hold straight to idle (the held clip has no idle queued behind it) */
		resume() { inspection = false; silhouetteOn = false; applyTint(); state.clearTracks(); skeleton.setupPose(); toIdle(); update(0); },
		/** slots left undrawn */
		setHidden(names: string[]) { hidden = new Set(names); update(0); },
		setReducedMotion(value: boolean) { reduced = value; if (value) { state.clearTracks(); skeleton.setupPose(); toIdle(); update(0); } },
		/** Plays a game request; false when this rig has nothing for it (Odin: no reaction). */
		play(request: string) {
			// a held QA pose (?castqa) must not be replaced by the game's next cue
			if (disposed || inspection) return false;
			if (SILHOUETTE_REQUESTS.has(request)) { silhouetteOn = true; applyTint(); return true; }
			if (reduced) return false;
			const current = state.tracks[0]?.animation?.name;
			const cutsCheer = !!current && CHEER_CLIPS.has(current) && cheering;
			const softly = (entry: { mixDuration: number }) => { if (cutsCheer) entry.mixDuration = CHEER_CUT_MIX; cheering = false; return true; };
			if (CAST_REQUESTS.has(request)) {
				// a cast mid-ready (a refill pearl during the plaque) must not drop the wind-up
				if (current === 'ready' || current === 'ready_loop' || current === 'transform') return false;
				softly(state.setAnimation(0, 'cast', false)); state.addAnimation(0, 'idle', true, 0); return true;
			}
			if (READY_REQUESTS.has(request)) {
				if (current === 'ready' || current === 'ready_loop') return true;
				softly(state.setAnimation(0, 'ready', false)); state.addAnimation(0, 'ready_loop', true, 0); return true;
			}
			if (TRANSFORM_REQUESTS.has(request)) { softly(state.setAnimation(0, 'transform', false)); state.addAnimation(0, 'idle', true, 0); return true; }
			if (SPIN_REQUESTS.has(request)) {
				// only from rest: a cheer still coming down from the last round, a cast or a wind-up is never cut
				if (current && current !== 'idle') return false;
				state.setAnimation(0, 'cast_empty', false); state.addAnimation(0, 'idle', true, 0); return true;
			}
			if (CHEER_REQUESTS.has(request)) {
				// only from rest or from the small round-start act: never cut a cast, a wind-up or a transform
				const act = current === 'cast_empty' ? state.tracks[0] : null;
				if (current && current !== 'idle' && !act) return false;
				// Fishnet Fatale 12-13: both figures cheer with their own hand-drawn win act (the Delft priestess's
				// cast_empty stand-in for a rig win_big_end with sleeve fragments is gone with that rig)
				cheering = true;
				// 12-15: a win can land inside the 0.85 s round-start act (turbo, a quick first tumble). Drawn clips
				// switch drawing to drawing with no blend, so cutting it would jump from mid-wave to the cheer: the cheer
				// takes the idle's place in the queue and starts as the act ends (at most 0.85 s late)
				if (act) state.clearNext(act);
				const up = act ? state.addAnimation(0, 'win_big', false, 0) : state.setAnimation(0, 'win_big', false);
				up.timeScale = CHEER_RATE.up;
				const down = state.addAnimation(0, 'win_big_end', false, 0); down.timeScale = CHEER_RATE.down;
				state.addAnimation(0, 'idle', true, 0);
				return true;
			}
			return false;
		},
		/** Full-screen big win (11-18): the figure in the win scene raises the staff / mirror and
		 *  holds it up (win_big -> win_big_loop); reduced motion shows the raised pose still. */
		celebrate() {
			if (disposed || inspection) return;
			cheering = false; // the held big-win pose is not a cheer: reset() must still bring it down
			state.clearTracks(); skeleton.setupPose();
			if (reduced) { state.setAnimation(0, 'win_big_loop', true); update(0); return; }
			state.setAnimation(0, 'win_big', false); state.addAnimation(0, 'win_big_loop', true, 0); update(0);
		},
		/** Back to plain idle, silhouette off. */
		reset() {
			if (inspection) return;
			silhouetteOn = false; applyTint();
			const name = state.tracks[0]?.animation?.name;
			if (name === 'cast' || name === 'cast_empty' || name === 'transform') return; // let the act finish into idle
			// 12-14 (Stone: "the character frames are too choppy"): the next reveal / the win display's end sent 'rest'
			// mid-cheer and the figure popped from arms-up straight to the rest drawing; the cheer is queued into idle
			// already (~1.4 s), so let it come down. A cast / ready / transform still cuts it softly (CHEER_CUT_MIX).
			if (cheering && name && CHEER_CLIPS.has(name)) return;
			state.clearTracks(); skeleton.setupPose(); toIdle(); update(0);
		},
		/** Release point (prop tip) in the parent's space, for the bolt and pearl effects. */
		getGazeAnchors() {
			// a drawing on show gives its own hand (castDrawn.ts); otherwise the rig's release point
			const rel = cast.release, hand = drawnNow?.hand;
			const p = hand ? { x: hand.x * figure.scale.x, y: hand.y } : canvasPoint(rel.slot, rel.drawing, rel.x, rel.y);
			const point = (q: { x: number; y: number }) => ({ x: root.x + q.x * root.scale.x, y: root.y + q.y * root.scale.y });
			const l = point({ x: p.x - 5, y: p.y }), r = point({ x: p.x + 5, y: p.y });
			return { left: l, right: r, center: { x: (l.x + r.x) / 2, y: (l.y + r.y) / 2 } };
		},
		destroy() {
			if (disposed) return; disposed = true; state.clearTracks(); state.clearListeners();
			root.destroy({ children: true }); for (const item of meshes.values()) item.geometry.destroy(); meshes.clear();
		},
	};
	if (import.meta.env.DEV && opts.devHandle !== false) (globalThis as typeof globalThis & { __dragonCastScene?: unknown }).__dragonCastScene = api;
	return api;
}
