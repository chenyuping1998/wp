import { HERO_IDS, type HeroId } from './featureRules';

/**
 * The survivor the player picked (SPEC §3). Front end only: never sent to the RGS, never in a book; the three
 * share one math. Stored in localStorage; `?hero=courier` overrides it (dev and QA).
 * A replay never asks: it plays with the stored pick, or the sheriff.
 */
const KEY = 'zombieSiege.crew';
const FIRST: HeroId = 'sheriff';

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

/** each one's light on the board: the frame on a winning cell, the shot's trail, the plate's edge */
export const CREW_LIGHT: Record<HeroId, { band: number; hi: number }> = {
	sheriff: { band: 0xfdcb25, hi: 0xfdfdfd },
	cheer: { band: 0xf63787, hi: 0xfde5b9 },
	courier: { band: 0xfc8718, hi: 0xfeef6f },
};
