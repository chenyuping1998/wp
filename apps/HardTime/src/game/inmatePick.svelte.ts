import { base } from '$app/paths';
import { stateBet, stateBetDerived, stateUrlDerived } from 'state-shared';

import { inmateMathsReady, inmateOfMode, modeOfInmate } from './inmates';
import { INMATES, stateGame, type Inmate } from './stateGame.svelte';

/**
 * Who the player picked, and whether the pick screen is up (SPEC 選角 #10, #16).
 *
 * - First visit: the screen opens over the board. After that the choice is
 *   remembered on this device and the game opens straight on it.
 * - It can be opened again from the bet bar or by tapping the figure, between
 *   rounds only.
 * - A round that is being replayed or resumed shows the inmate it was played
 *   with (its mode), never the remembered one, and a replay never asks.
 *
 * Off for players until all three inmates have their maths; until then it is
 * there to look at with `?hmdebug=1&pick=1`.
 */
const STORAGE_KEY = 'hardTime.inmate';

const query = typeof window === 'undefined' ? new URLSearchParams() : new URLSearchParams(window.location.search);
export const inmatePickEnabled = inmateMathsReady || (query.get('hmdebug') === '1' && query.get('pick') === '1');

/** the screen's fade in and out */
export const PICK_FADE_MS = 260;

export const stateInmatePick = $state({
	open: false,
	/** nobody chosen yet on this device: the screen has no way out but START */
	first: false,
	/** bumped by every choice: the figure beside the board makes its entrance */
	arrival: 0,
});

// Storage can be missing or refuse (private windows, blocked cookies in the
// casino's iframe): the pick then lasts for the visit.
const remembered = (): Inmate | null => {
	try {
		const saved = window.localStorage.getItem(STORAGE_KEY);
		return INMATES.find((name) => name === saved) ?? null;
	} catch {
		return null;
	}
};

const remember = (id: Inmate) => {
	try {
		window.localStorage.setItem(STORAGE_KEY, id);
	} catch {
		/* the pick lasts for the visit */
	}
};

/**
 * What the player sees right after the opening card and the asset loader knows nothing about: the three card pictures,
 * the figures' rigs, and the sheet of the inmate remembered on this device. The opening card waits for these as it
 * does for the assets (IntroFeatures; house rule A35). v35 let the player in on a timer, and on a slow line he chose
 * between empty cells. A piece that keeps failing counts as done, as in the asset loader.
 */
export const stateOpening = $state({ total: 0, done: 0 });

const RETRY_MS = [500, 1500, 4000];
const openingPiece = async (load: () => Promise<unknown>) => {
	stateOpening.total += 1;
	for (let attempt = 0; ; attempt++) {
		try {
			await load();
			break;
		} catch (error) {
			if (attempt >= RETRY_MS.length) {
				console.error(error);
				break;
			}
			await new Promise((resolve) => setTimeout(resolve, RETRY_MS[attempt]));
		}
	}
	stateOpening.done += 1;
};

/** the pick screen's own art; the screen draws it from these same addresses */
const ART = `${base}/assets/sprites`;
export const PICK_ART = {
	wall: `${ART}/hardTimeBackground/bg_base.jpg`,
	cardPlate: `${ART}/hardTimeUi/buybonus_plate.png`,
	buttonPlate: `${ART}/hardTimeUi/button_plate.png`,
	figure: { prisoner: `${ART}/hardTimePick/prisoner.webp`, digger: `${ART}/hardTimePick/digger.webp`, bruiser: `${ART}/hardTimePick/bruiser.webp` } as Record<Inmate, string>,
};

/**
 * Every picture above, held for the visit. A picture nobody holds is dropped by the browser, and the pick screen then
 * asks for it again behind the fifty sounds that start at the same tap: seconds of empty cell on a slow line. It has to
 * be read somewhere (InmatePick does), or the bundler throws the list away as unused, which is what happened first.
 */
export const heldPictures = new Map<string, HTMLImageElement>();
const picture = (src: string) =>
	new Promise<void>((resolve, reject) => {
		const image = new Image();
		heldPictures.set(src, image);
		image.onload = () => resolve();
		image.onerror = () => reject(new Error(`picture not loaded: ${src}`));
		image.src = src;
	});

/** into the browser's cache only: whoever draws it later reads it from there */
const fetched = async (url: string) => {
	const response = await fetch(url);
	if (!response.ok) throw new Error(`not loaded: ${url} ${response.status}`);
	await response.blob();
};

const RIGS = [
	new URL('../../assets/castLayers/v6/prisoner/cast.spine.json', import.meta.url).href,
	new URL('../../assets/castLayers/v6/warden/cast.spine.json', import.meta.url).href,
];
/** the two whose sheets are not among the assets (CastFigureV6): only a player who picks one of them needs it */
const OWN_SHEET: Partial<Record<Inmate, string[]>> = {
	digger: [
		new URL('../../assets/castLayers/v7/digger/cast_atlas.png', import.meta.url).href,
		new URL('../../assets/castLayers/v7/digger/cast_atlas.json', import.meta.url).href,
		new URL('../../assets/castLayers/v7/digger/cast.spine.json', import.meta.url).href,
	],
	bruiser: [
		new URL('../../assets/castLayers/v7/bruiser/cast_atlas.png', import.meta.url).href,
		new URL('../../assets/castLayers/v7/bruiser/cast_atlas.json', import.meta.url).href,
		new URL('../../assets/castLayers/v7/bruiser/cast.spine.json', import.meta.url).href,
	],
};

if (typeof Image !== 'undefined') {
	const { figure, ...plates } = PICK_ART;
	if (inmatePickEnabled) for (const src of [...Object.values(figure), ...Object.values(plates)]) void openingPiece(() => picture(src));
	const saved = inmatePickEnabled ? remembered() : null;
	for (const url of [...RIGS, ...((saved && OWN_SHEET[saved]) || [])]) void openingPiece(() => fetched(url));
}

/** how much of an inmate's sheet is in (0 to 100), for the START button; only the two with a sheet of their own */
export const stateSheet = $state<Partial<Record<Inmate, number>>>({});
/** no bytes for this long: the player is let through, and the figure joins the board when it comes */
const SHEET_STALL_MS = 10_000;

const sheetPiece = async (url: string, onbytes: (part: number) => void) => {
	for (let attempt = 0; ; attempt++) {
		try {
			const response = await fetch(url, { priority: 'high' });
			if (!response.ok || !response.body) throw new Error(`not loaded: ${url} ${response.status}`);
			const size = Number(response.headers.get('content-length')) || 0;
			const reader = response.body.getReader();
			for (let got = 0; ; ) {
				const { done, value } = await reader.read();
				if (done) return;
				got += value.byteLength;
				onbytes(size ? Math.min(1, got / size) : 0);
			}
		} catch (error) {
			if (attempt >= RETRY_MS.length) return console.error(error);
			await new Promise((resolve) => setTimeout(resolve, RETRY_MS[attempt]));
		}
	}
};

const sheets = new Map<Inmate, Promise<void>>();
/**
 * His card is chosen: fetch his sheet, and START waits for it (InmatePick), so he is at the board when the screen
 * closes. Found on the platform with v36: card and START within a second left the place beside the board empty.
 * Settles in every case: a line that has gone quiet or a file that keeps failing must not keep the player here.
 */
export const fetchInmate = (id: Inmate): Promise<void> => {
	const urls = OWN_SHEET[id];
	if (!urls) return Promise.resolve();
	const running = sheets.get(id);
	if (running) return running;
	const sheet = new Promise<void>((resolve) => {
		stateSheet[id] = 0;
		let timer: ReturnType<typeof setTimeout>;
		const settle = () => {
			clearTimeout(timer);
			resolve();
		};
		const alive = () => {
			clearTimeout(timer);
			timer = setTimeout(() => {
				sheets.delete(id);
				settle();
			}, SHEET_STALL_MS);
		};
		alive();
		// the picture is all but a few kB of it
		void Promise.all(
			urls.map((url) =>
				sheetPiece(url, (part) => {
					alive();
					if (url.includes('.png')) stateSheet[id] = Math.min(99, Math.floor(part * 100));
				}),
			),
		).then(() => {
			stateSheet[id] = 100;
			settle();
		});
	});
	sheets.set(id, sheet);
	return sheet;
};

/** He sits beside the reels, and plain play goes back to his mode after a bought round. */
const seat = (id: Inmate) => {
	stateGame.inmate = id;
	stateBet.baseBetModeKey = modeOfInmate(id);
};

/** Called once when the board first appears. `roundMode` is the unfinished or replayed round's, if any. */
export const startInmatePick = (roundMode: string | undefined) => {
	if (stateUrlDerived.replay() || roundMode) {
		const played = inmateOfMode(roundMode);
		if (played) seat(played);
		if (stateUrlDerived.replay() || played) return;
	}
	if (!inmatePickEnabled) return;
	const saved = remembered();
	if (saved) {
		seat(saved);
		// a bought round being resumed keeps its own mode until it ends
		if (!roundMode) stateBet.activeBetModeKey = modeOfInmate(saved);
	} else if (!roundMode) {
		stateInmatePick.first = true;
		stateInmatePick.open = true;
	}
};

export const openInmatePick = () => {
	stateInmatePick.first = false;
	stateInmatePick.open = true;
};

export const closeInmatePick = () => {
	if (!stateInmatePick.first) stateInmatePick.open = false;
};

export const chooseInmate = (id: Inmate) => {
	remember(id);
	seat(id);
	if (stateBetDerived.activeBetMode()?.type !== 'buy') stateBet.activeBetModeKey = modeOfInmate(id);
	stateInmatePick.arrival += 1;
	stateInmatePick.first = false;
	stateInmatePick.open = false;
};
