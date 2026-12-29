import { Assets, type Spritesheet, type Texture } from 'pixi.js';
import type { SkeletonData } from '../vendor/spine-core-4.3.13/index.js';
import { castSpineOn } from './castSet';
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
	/** 12-26: true = this rig plays the big moves itself (castSet.ts), no drawn sheets */
	spine: boolean;
};

type CastIndex = { figures: Partial<Record<CastWho, { rig: string; atlas: string; prefix: string; sha1?: string }>> };
const V25_INDEX = new URL('../../assets/cast43/index.json', import.meta.url).href;
/** 12-26: the figures whose rig plays every move (castSet.ts) */
const SPINE_INDEX = new URL('../../assets/castSpine/index.json', import.meta.url).href;
const indexUrl = (who: CastWho) => (castSpineOn(who) ? SPINE_INDEX : V25_INDEX);

const indexes = new Map<string, Promise<CastIndex>>();
const loadIndex = (url: string) => {
	let pending = indexes.get(url);
	if (!pending) {
		pending = fetch(url).then((response) => {
			if (!response.ok) throw new Error(`Unable to load the cast index: ${response.status}`);
			return response.json() as Promise<CastIndex>;
		});
		indexes.set(url, pending);
	}
	return pending;
};

const loads = new Map<CastWho, Promise<CastLoaded | null>>();
/**
 * The rig and its drawings, parsed and measured once per figure for the whole session; null when the
 * figure has not been exported yet (index.json does not list it).
 */
export const loadCast = (who: CastWho) => {
	let pending = loads.get(who);
	if (!pending) {
		const from = indexUrl(who);
		pending = loadIndex(from).then(async (list) => {
			const entry = list.figures[who];
			if (!entry) return null;
			if (entry.prefix !== CAST_PREFIX[who]) throw new Error(`Cast ${who}: atlas prefix ${entry.prefix} != ${CAST_PREFIX[who]}`);
			const rigUrl = new URL(entry.rig, from).href;
			const atlasUrl = new URL(entry.atlas, from).href;
			const [rig, sheet] = await Promise.all([
				fetch(rigUrl).then((response) => {
					if (!response.ok) throw new Error(`Unable to load the ${who} cast rig: ${response.status}`);
					return response.json() as Promise<CastRig>;
				}),
				Assets.load<Spritesheet>(atlasUrl),
			]);
			const data = readCastData(rig);
			const clips = new Set(data.animations.map((a) => a.name));
			const textures = sheet.textures as Record<string, Texture>;
			const texture = (name: string) => textures[name];
			// a 12-26 rig stands exactly where and as large as the figure's v25 rig: those numbers came with it
			const place = rig.castPack.place;
			if (place) return { who, rig, data, measure: { ...place }, clips, texture, spine: true };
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
			return { who, rig, data, measure, clips, texture, spine: false };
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
			indexes.delete(indexUrl(who));
			return null;
		});
	void one('driver').then(() => one('rival'));
};
