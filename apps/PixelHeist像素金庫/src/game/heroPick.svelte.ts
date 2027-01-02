import { HERO_IDS, type HeroId } from './featureRules';

/**
 * The crew member the player picked (SPEC §3). Front end only: never sent to the RGS, never in a book; the three
 * share one math. Stored in localStorage; `?hero=locksmith` overrides it (dev and QA).
 * A replay never asks: it plays with the stored pick, or the hacker.
 */
const KEY = 'pixelHeist.crew';
const FIRST: HeroId = 'hacker';

const valid = (value: string | null | undefined): value is HeroId => !!value && (HERO_IDS as readonly string[]).includes(value);

const load = (): HeroId => {
	if (typeof window === 'undefined') return FIRST;
	try {
		const fromUrl = new URLSearchParams(window.location.search).get('hero');
		if (valid(fromUrl)) return fromUrl;
		const stored = window.localStorage.getItem(KEY);
		if (valid(stored)) return stored;
	} catch {
		// storage blocked (private mode, sandboxed iframe)
	}
	return FIRST;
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
});

export const setHeroPick = (hero: HeroId) => {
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

/** each one's light on the board: winning cells, way lines, the key's threads */
export const CREW_LIGHT: Record<HeroId, { band: number; hi: number }> = {
	hacker: { band: 0x49e7fb, hi: 0xfdfdfd },
	locksmith: { band: 0xfedd23, hi: 0xfdfdfd },
	demolition: { band: 0xfd7c13, hi: 0xfee9a6 },
};
