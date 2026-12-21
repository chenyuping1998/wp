import { Assets, type Spritesheet, type Texture } from 'pixi.js';
import type { SkeletonData } from '../vendor/spine-core-4.3.13/index.js';
import { measureClip, readCastData, type CastRig } from './castSpine43';

/**
 * The two side characters (house rule B1: one figure for the main game, a different one for the free
 * games): the driver (MG) and the rival (FG and SFG). Packed by design/build_game_cast.py from
 * new-games/hairpin-heat/art/2026-11-23-side-cast/<driver|rival>/<name>_spine (spine-motion-kit stand34).
 *
 * Which figures exist is read from static/assets/cast43/index.json, which the exporter rewrites on every
 * run: a figure that was never exported is never fetched (no 404), and the rival appears in the free
 * games the first time her rig is exported — nothing here has to change (brief 1125G §4).
 */
export type CastWho = 'driver' | 'rival';

/**
 * Whether the game mirrors the rig to make it face the board. Both figures stand RIGHT of the board and
 * are drawn already looking toward the viewer's LEFT (the driver's rig has boardDir -1; the rival's master
 * faces left too, rival/BRIEF.md), so neither is mirrored and the side TOWARD the board is the rig's -x.
 * (Bounty Blade's ronin / kunoichi were drawn facing right and mirrored: their board side was rig +x.)
 */
export const CAST_MIRROR: Record<CastWho, boolean> = { driver: false, rival: false };
/** rig x direction pointing at the board: +1 when mirrored (drawn facing right), -1 when drawn facing left */
export const boardDir = (who: CastWho) => (CAST_MIRROR[who] ? 1 : -1);

/** atlas frame prefix per figure (must match design/build_game_cast.py) */
export const CAST_PREFIX: Record<CastWho, string> = { driver: 'hh43mg_', rival: 'hh43fg_' };

/**
 * Skeleton-unit extents a placement needs (y UP, feet on 0), already oriented: `toward` is the reach on
 * the board's side of the feet, whichever rig direction that is for this figure (boardDir).
 */
export type CastMeasure = {
	/** highest point of the idle clip (the crown at rest, hat or hair included) */
	height: number;
	/**
	 * furthest reach toward the board and away from it, over every clip except `enter`: that one
	 * travels in from off its spot (the driver slides in from the screen's right edge), and the
	 * figure is clipped at the band's inner edge instead (CastSpine.svelte)
	 */
	toward: number;
	away: number;
	/** highest point of any clip */
	top: number;
};
export type CastLoaded = {
	who: CastWho;
	rig: CastRig;
	data: SkeletonData;
	measure: CastMeasure;
	clips: Set<string>;
	/** the rig's drawings by atlas frame name (CAST_PREFIX + attachment name) */
	texture: (name: string) => Texture | undefined;
};

type CastIndex = { figures: Partial<Record<CastWho, { rig: string; atlas: string; prefix: string; sha1?: string }>> };
const INDEX_URL = new URL('../../assets/cast43/index.json', import.meta.url).href;

let index: Promise<CastIndex> | null = null;
const loadIndex = () =>
	(index ??= fetch(INDEX_URL).then((response) => {
		if (!response.ok) throw new Error(`Unable to load the cast index: ${response.status}`);
		return response.json() as Promise<CastIndex>;
	}));

const loads = new Map<CastWho, Promise<CastLoaded | null>>();
/**
 * The rig and its drawings, parsed and measured once per figure for the whole session; null when the
 * figure has not been exported yet (index.json does not list it).
 */
export const loadCast = (who: CastWho) => {
	let pending = loads.get(who);
	if (!pending) {
		pending = loadIndex().then(async (list) => {
			const entry = list.figures[who];
			if (!entry) return null;
			if (entry.prefix !== CAST_PREFIX[who]) throw new Error(`Cast ${who}: atlas prefix ${entry.prefix} != ${CAST_PREFIX[who]}`);
			const rigUrl = new URL(entry.rig, INDEX_URL).href;
			const atlasUrl = new URL(entry.atlas, INDEX_URL).href;
			const [rig, sheet] = await Promise.all([
				fetch(rigUrl).then((response) => {
					if (!response.ok) throw new Error(`Unable to load the ${who} cast rig: ${response.status}`);
					return response.json() as Promise<CastRig>;
				}),
				Assets.load<Spritesheet>(atlasUrl),
			]);
			const data = readCastData(rig);
			const clips = new Set(data.animations.map((a) => a.name));
			const boxes = new Map([...clips].map((clip) => [clip, measureClip(data, clip)]));
			const all = [...boxes.values()];
			const travels = [...boxes.entries()].filter(([clip]) => clip !== 'enter').map(([, box]) => box);
			const placed = travels.length > 0 ? travels : all;
			const idle = boxes.get('idle') ?? all[0];
			const dir = boardDir(who);
			// reach on the board side / the far side of the feet, in rig units, for this figure's facing
			const towardOf = (b: { minX: number; maxX: number }) => (dir > 0 ? b.maxX : -b.minX);
			const awayOf = (b: { minX: number; maxX: number }) => (dir > 0 ? -b.minX : b.maxX);
			const measure: CastMeasure = {
				height: idle.maxY,
				toward: Math.max(...placed.map(towardOf)),
				away: Math.max(...placed.map(awayOf)),
				top: Math.max(...all.map((b) => b.maxY)),
			};
			const textures = sheet.textures as Record<string, Texture>;
			return { who, rig, data, measure, clips, texture: (name: string) => textures[name] };
		});
		loads.set(who, pending);
	}
	return pending;
};

/**
 * Fetch and parse both figures while the loading screen is up (LoadingScreen onMount). Stone 2026-11-26
 * 「開場不知道為什麼人物很慢才出現」: the rig and its atlas (~0.9 MB a figure) were only requested when the
 * board appeared (CastSpine mounting), so the driver stood in about 1.0-1.3 s after the reels on a 5 Mbit
 * line (measured: board 0.96 s -> figure mounted 1.95 s -> fully shown 2.21 s), longer on the platform.
 * The driver first, then the rival (free games, cards). A failed preload is forgotten, so the figure's own
 * load (CastSpine / CardCast) tries again.
 */
export const preloadCast = () => {
	const one = (who: CastWho) =>
		loadCast(who).catch(() => {
			loads.delete(who);
			index = null;
			return null;
		});
	void one('driver').then(() => one('rival'));
};
