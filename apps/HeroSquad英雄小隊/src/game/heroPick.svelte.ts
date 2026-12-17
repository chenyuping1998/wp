import { HERO_IDS, type HeroId } from './featureRules';

/**
 * The hero the player picked (SPEC §3-1). Front end only: never sent to the RGS, never in a book; the
 * three heroes share one math. Stored in localStorage; `?hero=mage` overrides it (dev and QA).
 * A replay never asks: it plays with the stored pick, or the knight.
 */
const KEY = 'heroSquad.hero';

const valid = (value: string | null | undefined): value is HeroId => !!value && (HERO_IDS as readonly string[]).includes(value);

const load = (): HeroId => {
	if (typeof window === 'undefined') return 'knight';
	try {
		const fromUrl = new URLSearchParams(window.location.search).get('hero');
		if (valid(fromUrl)) return fromUrl;
		const stored = window.localStorage.getItem(KEY);
		if (valid(stored)) return stored;
	} catch {
		// storage blocked (private mode, sandboxed iframe): the knight
	}
	return 'knight';
};

const hasStored = () => {
	try {
		return typeof window !== 'undefined' && valid(window.localStorage.getItem(KEY));
	} catch {
		return false;
	}
};

export const heroPick = $state({
	hero: load(),
	/** whether the player has picked before (the pick cards show on the first visit only) */
	picked: hasStored(),
	arrival: null as { reactionSeq: number; at: number; showcase: boolean } | null,
});

export const setHeroPick = (hero: HeroId, reactionSeq: number, animate: boolean) => {
	heroPick.arrival = animate && (!heroPick.picked || heroPick.hero !== hero)
		? { reactionSeq, at: performance.now(), showcase: heroPick.picked }
		: null;
	heroPick.hero = hero;
	heroPick.picked = true;
	try {
		window.localStorage.setItem(KEY, hero);
	} catch {
		// storage blocked: the pick lasts this session
	}
};

/** The pick cards opened again from the bar or the side figure. */
export const heroPickUi = $state({ open: false });
export const openHeroPick = () => {
	heroPickUi.open = true;
};

/**
 * The HERO symbol shows the picked hero's badge (12-11: the mage's and the archer's badges are drawn). Maps the
 * knight badge's texture keys to the picked hero's: the flat art and the landing flip. Also the drawn idle (all three
 * badges drawn 12-11).
 */
const BADGE_FLAT: Record<HeroId, string> = { knight: 'hhCarRest', mage: 'hsHeroBadgeM', archer: 'hsHeroBadgeA' };
export const heroBadgeArt = (hero: HeroId) => BADGE_FLAT[hero];
const BADGE_TAG: Record<HeroId, string> = { knight: '', mage: 'M', archer: 'A' };
/**
 * Free games (美術需求單 §1-11): the HERO lands as the team crest and turns to its shape's owner when heroReel
 * names it. `crest` is set by every reveal (bookEventHandlerMap); `flips` holds the cells turned this board.
 */
export const heroBadgeState = $state({ crest: false, flips: {} as Record<string, { owner: HeroId; at: number }> });
const FLIP_TAG: Record<HeroId, string> = { knight: 'K', mage: 'M', archer: 'A' };
const cellId = (cell?: { reel: number; row: number }) => (cell ? `${cell.reel}:${cell.row}` : '');
export const heroFlipOf = (cell?: { reel: number; row: number }) => heroBadgeState.flips[cellId(cell)];
export const startHeroFlip = (cell: { reel: number; row: number }, owner: HeroId) => {
	heroBadgeState.flips[cellId(cell)] = { owner, at: performance.now() };
};
export const heroBadgeKey = (key: string, hero: HeroId = heroPick.hero, cell?: { reel: number; row: number }): string => {
	const flip = heroFlipOf(cell);
	const flipN = /^hsHEROflipf(\d+)$/.exec(key);
	if (flipN) return flip ? `hsHEROT2${FLIP_TAG[flip.owner]}f${flipN[1]}` : 'hsHeroBadgeT';
	const win = /^hsHEROwinf(\d+)$/.exec(key);
	if (flip) hero = flip.owner;
	else if (heroBadgeState.crest) {
		if (key === 'hhCarRest') return 'hsHeroBadgeT';
		const land = /^hsHEROf(\d+)$/.exec(key);
		if (land) return `hsHEROTf${land[1]}`;
		if (win) return `hsHEROTwinf${win[1]}`;
		if (/^hsIdleHEROf\d+$/.test(key)) return 'hsHeroBadgeT';
		return key;
	}
	if (key === 'hhCarRest') return BADGE_FLAT[hero];
	if (win) return `hsHERO${BADGE_TAG[hero]}winf${win[1]}`;
	const land = /^hsHEROf(\d+)$/.exec(key);
	if (land && BADGE_TAG[hero]) return `hsHERO${BADGE_TAG[hero]}f${land[1]}`;
	const idle = /^hsIdleHEROf(\d+)$/.exec(key);
	if (idle && BADGE_TAG[hero]) return `hsIdleHERO${BADGE_TAG[hero]}f${idle[1]}`;
	return key;
};
// 12-11: all three badges have their drawn idle; the crest has none (it waits for its owner)
export const heroIdleDrawn = (_hero: HeroId = heroPick.hero, cell?: { reel: number; row: number }) =>
	!heroBadgeState.crest || !!heroFlipOf(cell);
