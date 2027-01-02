import { stateBet, stateBetDerived, stateModal, stateUi, stateUrlDerived } from 'state-shared';

import { stateGame } from './stateGame.svelte';

/**
 * Scarlet Draw (2027-01-01 math, proposals/ScarletDraw西部女槍手/SCARLET_SPEC.md §5): the hostess the player
 * picks decides the GAMEPLAY, so each play exists twice in the maths — base_scarlett / base_delilah, bonus_*, duel5_*,
 * duel10_*, boost_*, bonus300_* and bonus500_*.
 *
 * The shared packages only know one base key: the bet bar, autoplay, the buy confirm and the end of a bought round
 * all set stateBet.activeBetModeKey = 'BASE'. So the client works in LOGICAL keys (BASE, BONUS, DUEL5, DUEL10,
 * BOOST — betModeMeta has these and the hostess-suffixed aliases), and the key is turned into the hostess's maths
 * mode only for the request: toMathMode() at the top of onNewGameStart (actor.ts, before /wallet/play reads the key),
 * fromMathMode() as the round starts playing. A resumed or replayed round arrives with the maths name
 * (Authenticate copies round.mode), and the suffix tells us whose round it is.
 */
export type HostessId = 'scarlett' | 'delilah';
export const HOSTESS_IDS: readonly HostessId[] = ['scarlett', 'delilah'];
export const HOSTESS_NAME: Record<HostessId, string> = { scarlett: 'SCARLETT', delilah: 'DELILAH' };
export const HOSTESS_FEATURE: Record<HostessId, string> = { scarlett: 'QUICK DRAW', delilah: 'SECOND SHOT' };

const SUFFIX = /_(SCARLETT|DELILAH)$/i;
export const LOGICAL_KEYS = ['BASE', 'BONUS', 'BONUS300', 'BONUS500', 'DUEL5', 'DUEL10', 'BOOST'] as const;

/** BASE_DELILAH -> BASE; BASE -> BASE */
export const logicalKey = (key: string) => key.toUpperCase().replace(SUFFIX, '');
/** the hostess a maths mode name belongs to, or null for a logical key */
export const hostessOfKey = (key: string): HostessId | null => {
	const m = SUFFIX.exec(key);
	return m ? (m[1].toLowerCase() as HostessId) : null;
};

const STORE = 'scarletDraw.hostess'; // stateGame.svelte.ts storedHostess reads the same key
const valid = (v: unknown): v is HostessId => v === 'scarlett' || v === 'delilah';

const stored = (): HostessId | null => {
	if (typeof window === 'undefined') return null;
	try {
		const fromUrl = new URLSearchParams(window.location.search).get('hostess');
		if (valid(fromUrl)) return fromUrl;
		const v = window.localStorage.getItem(STORE);
		return valid(v) ? v : null;
	} catch {
		return null;
	}
};

export const hostessPick = $state({
	/** whether the player has chosen before: the cards open on the first visit only */
	picked: stored() !== null,
	/** the cards opened again (settings, the Features menu) */
	open: false,
});

export const canOpenHostessPick = (idle: boolean, fromFeatures = false) =>
	idle && stateGame.gameType === 'basegame' && !stateBetDerived.hasAutoBetCounter() &&
	!stateUrlDerived.replay() && !hostessPick.open &&
	(stateModal.modal === null || (fromFeatures && stateModal.modal?.name === 'buyBonus'));

export const openHostessPick = (idle: boolean, fromFeatures = false) => {
	if (!canOpenHostessPick(idle, fromFeatures)) return false;
	if (fromFeatures) stateModal.modal = null;
	stateUi.menuOpen = false;
	hostessPick.open = true;
	return true;
};

export const setHostess = (hostess: HostessId) => {
	stateGame.hostess = hostess;
	hostessPick.picked = true;
	hostessPick.open = false;
	try {
		window.localStorage.setItem(STORE, hostess);
	} catch {
		// storage blocked: the choice lasts this session
	}
};

/** Before the request: the logical key becomes the chosen hostess's maths mode. */
export const toMathMode = () => {
	stateBet.activeBetModeKey = `${logicalKey(stateBet.activeBetModeKey)}_${stateGame.hostess.toUpperCase()}`;
};

/**
 * As the round plays: back to the logical key (the menus and the shared resets compare against those), and a
 * resumed / replayed round's suffix decides whose round is on screen.
 */
export const fromMathMode = () => {
	const owner = hostessOfKey(stateBet.activeBetModeKey);
	if (owner && owner !== stateGame.hostess) stateGame.hostess = owner;
	stateBet.activeBetModeKey = logicalKey(stateBet.activeBetModeKey);
};

/** the logical key the bar is on (BASE when a maths name is still set) */
export const activeLogicalKey = () => logicalKey(stateBet.activeBetModeKey);
