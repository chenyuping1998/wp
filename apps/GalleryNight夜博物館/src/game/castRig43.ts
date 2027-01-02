import type { SkeletonData } from '../vendor/spine-core-4.3.13/index.js';
import { measureClip, readCastData, type CastRig } from './castSpine43';

/**
 * The two cast rigs (SPEC §4, house rule: one figure for the main game, a
 * different one for the free games). Packed by design/build_game_cast.py from
 * new-games/wild-alchemy/art/2026-11-10-characters/<mg|fg>/spine.
 */
export type CastWho = 'alchemist' | 'homunculus';

/** Skeleton-unit extents a placement needs (y UP, feet on 0, board on the left). */
export type CastMeasure = {
	/** crown at rest */
	height: number;
	/** furthest reach toward the board (left) and away from it, over every clip the rig has */
	left: number;
	right: number;
	/** highest point of any clip (the raised flask) */
	top: number;
};
export type CastLoaded = { rig: CastRig; data: SkeletonData; measure: CastMeasure; clips: Set<string> };

const RIG_URL: Record<CastWho, string> = {
	// v10 (2026-12-25, design/qa_cast/act_cast_v10.mjs on v9; the atlas needs fix_joints_v10.py): shoulders and elbows
	// bend as one mesh, every clip acted again (body, shoulder, elbow, wrist, lamp in turn). Rollback: v9 below and
	// fix_joints_v10.py --restore, which puts the old atlas back.
	// v9 (2026-11-25, design/qa_cast/refine_cast_v9.mjs on v8): every part has an additive twin
	// lit by Blender (wp/tools/blender-fx/rim_light.py, frames <prefix>rim_* in cast_atlas), so the
	// figure has volume and the board-side light; v8 below is the rollback.
	// v8 (2026-11-23, design/qa_cast/refine_cast_v8.mjs on v7): torso, neck, arms and legs
	// are meshes weighted across their joints (2D Spine bending instead of hinged cut-outs).
	// v7 below is the rollback.
	// v7 (2026-11-23, design/qa_cast/refine_cast_v7.mjs on v6): the conversion set
	// performed (shake to charge, spring and snap the prop, cast_release 0.3 s →
	// CastStream), reactions scaled up. v6 below is the rollback.
	// v6 (2026-11-23, design/qa_cast/refine_cast_v6.mjs on v5): fake-3D head (the
	// faces are meshes with a `look` bone), glances in the idle variations and
	// reactions, win_01 / win_025 rebuilt with anticipation, a face change and a
	// held pose. v5 (mesh_robes_v5.mjs: bending coat tails and beard), v4
	// (build_cast_v4.mjs) and cast-signature-v1.json beside it are the rollbacks.
	alchemist: new URL('../../assets/castSpine43/alchemist/cast-motion-v10.json', import.meta.url).href,
	homunculus: new URL('../../assets/castSpine43/homunculus/cast-motion-v10.json', import.meta.url).href,
};
export const CAST_PREFIX: Record<CastWho, string> = { alchemist: 'wa43mg_', homunculus: 'wa43fg_' };

const loads = new Map<CastWho, Promise<CastLoaded>>();
/** The rig, parsed and measured once per figure for the whole session. */
export const loadCast = (who: CastWho) => {
	let pending = loads.get(who);
	if (!pending) {
		pending = fetch(RIG_URL[who])
			.then((response) => {
				if (!response.ok) throw new Error(`Unable to load the ${who} cast rig: ${response.status}`);
				return response.json() as Promise<CastRig>;
			})
			.then((rig) => {
				const data = readCastData(rig);
				const clips = new Set(data.animations.map((a) => a.name));
				// the figure keeps the size and place it had: v10 carries v9's extents
				const kept = rig.wildAlchemy.v10?.measure;
				const all = kept ? [] : [...clips].map((clip) => measureClip(data, clip));
				// The crown at rest is the head's top, not the flask: measured on the
				// idle with the hand and the prop left out would need the slots; the
				// rig's canvas is 1536 tall with the crown drawn at y = 160 and the
				// floor at 1456, so the figure is 1296 units from sole to crown.
				const measure: CastMeasure = kept ? { height: 1296, ...kept } : {
					height: 1296,
					left: Math.max(...all.map((b) => -b.minX)),
					right: Math.max(...all.map((b) => b.maxX)),
					top: Math.max(...all.map((b) => b.maxY)),
				};
				return { rig, data, measure, clips };
			});
		loads.set(who, pending);
	}
	return pending;
};
