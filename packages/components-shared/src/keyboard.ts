/**
 * The keyboard as hotkeys need it: every key that went down comes up again.
 *
 * The browser sends the release to whatever has the keyboard by then. When the player clicks the site round the game's
 * iframe, changes tab or calls up another program with a key held, the page never hears of it, and whatever runs while the
 * key is held ran on by itself: a held Space went on betting after the hand was off it (Here Be Snails, 2026-12-25). So a page
 * that loses the keyboard, or goes out of sight, lets go of everything. The player has to press again: the keyboard's own
 * repeats that follow when the page is back carry `repeat`, and OnHotkey does not take them for a press.
 */
type Page = Pick<Window, 'addEventListener' | 'removeEventListener'> & { document: Pick<Document, 'addEventListener' | 'removeEventListener' | 'hidden'> };
type Hear = {
	/** false: this press is not a hotkey (it is typed into a field) */
	accepts: (event: KeyboardEvent) => boolean;
	down: (key: string, event: KeyboardEvent) => void;
	up: (key: string, event?: KeyboardEvent) => void;
};

export const listenToKeys = ({ accepts, down, up }: Hear, page: Page = window) => {
	/** what went down here, by its place on the keyboard: the letter it writes changes when Shift comes up first */
	const held = new Map<string, string>();
	const nameOf = (event: KeyboardEvent) => (event.key === ' ' ? 'Space' : event.key);
	const placeOf = (event: KeyboardEvent) => event.code || event.key;
	const release = (place: string, event?: KeyboardEvent) => {
		const key = held.get(place);
		if (key === undefined) return;
		held.delete(place);
		up(key, event);
	};
	const releaseAll = () => [...held.keys()].forEach((place) => release(place));

	const onDown = (event: KeyboardEvent) => {
		const key = nameOf(event);
		// macOS does not report the release of any other key while Command is down
		if (key === 'Meta') releaseAll();
		if (!key || !accepts(event)) return;
		if (!event.repeat) held.set(placeOf(event), key);
		down(key, event);
	};
	const onUp = (event: KeyboardEvent) => {
		if (event.key === 'Meta') releaseAll();
		else release(placeOf(event), event);
	};
	const onHide = () => {
		if (page.document.hidden) releaseAll();
	};

	page.addEventListener('keydown', onDown as EventListener);
	page.addEventListener('keyup', onUp as EventListener);
	page.addEventListener('blur', releaseAll);
	page.document.addEventListener('visibilitychange', onHide);
	return () => {
		page.removeEventListener('keydown', onDown as EventListener);
		page.removeEventListener('keyup', onUp as EventListener);
		page.removeEventListener('blur', releaseAll);
		page.document.removeEventListener('visibilitychange', onHide);
		releaseAll();
	};
};
