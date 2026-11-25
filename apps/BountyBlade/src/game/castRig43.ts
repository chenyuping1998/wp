import type { SkeletonData } from '../vendor/spine-core-4.3.13/index.js';
import { measureClip, readCastData, type CastRig } from './castSpine43';

/**
 * The two cast rigs (SPEC §4, house rule: one figure for the main game, a
 * different one for the free games). Packed by design/build_game_cast.py from
 * new-games/bounty-blade/art/2026-11-14-side-cast/<ronin|kunoichi>/<name>_spine.
 */
export type CastWho = 'ronin' | 'kunoichi';

/**
 * Skeleton-unit extents a placement needs (y UP, feet on 0). Both rigs are
 * drawn looking toward the viewer's RIGHT and the game mirrors them (they stand
 * right of the board), so the rig's +x side is the side TOWARD the board.
 */
export type CastMeasure = {
	/** highest point of the idle clip (the crown at rest, hat or hair included) */
	height: number;
	/**
	 * furthest reach toward the board (rig +x) and away from it (rig -x), over
	 * every clip except `enter`: that one travels in from off its spot, and the
	 * figure is clipped at the band's inner edge instead (CastSpine.svelte)
	 */
	toward: number;
	away: number;
	/** highest point of any clip */
	top: number;
};
export type CastLoaded = { rig: CastRig; data: SkeletonData; measure: CastMeasure; clips: Set<string> };

const RIG_URL: Record<CastWho, string> = {
	ronin: new URL('../../assets/cast43/ronin/cast.json', import.meta.url).href,
	kunoichi: new URL('../../assets/cast43/kunoichi/cast.json', import.meta.url).href,
};
export const CAST_PREFIX: Record<CastWho, string> = { ronin: 'bb43mg_', kunoichi: 'bb43fg_' };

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
				const boxes = new Map([...clips].map((clip) => [clip, measureClip(data, clip)]));
				const all = [...boxes.values()];
				const travels = [...boxes.entries()].filter(([clip]) => clip !== 'enter').map(([, box]) => box);
				const placed = travels.length > 0 ? travels : all;
				const idle = boxes.get('idle') ?? all[0];
				const measure: CastMeasure = {
					height: idle.maxY,
					toward: Math.max(...placed.map((b) => b.maxX)),
					away: Math.max(...placed.map((b) => -b.minX)),
					top: Math.max(...all.map((b) => b.maxY)),
				};
				return { rig, data, measure, clips };
			});
		loads.set(who, pending);
	}
	return pending;
};
