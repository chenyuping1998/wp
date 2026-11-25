/**
 * Optical vertical centring for one line of HTML text in its box: the ink's
 * centre (canvas measureText, the same maths as the skill's
 * scripts/ui_center_audit.js html()) onto the box's centre.
 *
 * Why: CSS centres the line box (ascent + descent), not the ink. Two strings
 * flagged in self-check 2026-11-17 H12 sat off by more than the audit's 1 px:
 *   · bet-menu amounts from 1,000.00 up: the comma's tail reaches 6 px under
 *     the digits, so the ink box is 1.3 px low of the chip's centre;
 *   · German BESTÄTIGEN on the buy confirm: the umlaut dots lift the ink box,
 *     2 px high (1440) / 1.2 px (390).
 *
 * The text element is moved with position: relative; top (works on inline
 * elements, and getBoundingClientRect sees it), never by editing the string.
 * `inkCentreGroup` moves a set of chips by ONE shared offset (the middle of
 * their spread), so a grid of amounts keeps one baseline: every chip lands
 * within half the spread (0.65 px for the bet list) instead of the long amounts
 * jumping 1.3 px above the short ones.
 */

let ctx: CanvasRenderingContext2D | null = null;

const textNode = (el: HTMLElement) =>
	[...el.childNodes].find((n) => n.nodeType === Node.TEXT_NODE && (n.textContent ?? '').trim()) as Text | undefined;

/** px the ink's centre sits below the box's centre (null if it cannot be measured) */
export const inkLowBy = (el: HTMLElement, box: HTMLElement): number | null => {
	const node = textNode(el);
	if (!node) return null;
	ctx ??= document.createElement('canvas').getContext('2d');
	if (!ctx) return null;
	const cs = getComputedStyle(el);
	ctx.font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
	const m = ctx.measureText((node.textContent ?? '').trim());
	const range = document.createRange();
	range.selectNodeContents(node);
	const rr = range.getBoundingClientRect();
	if (!rr.height) return null;
	const base = rr.top + rr.height / 2 + (m.fontBoundingBoxAscent - m.fontBoundingBoxDescent) / 2;
	const ink = base - (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2;
	const br = box.getBoundingClientRect();
	return ink - (br.top + br.height / 2);
};

const shift = (el: HTMLElement, top: number) => {
	el.style.position = 'relative';
	el.style.top = `${Math.round(top * 10) / 10}px`;
};

/**
 * The box a text is judged against: the first button, bordered or filled
 * ancestor under 90 px tall (the audit's own walk).
 */
export const boxOf = (el: HTMLElement): HTMLElement | null => {
	let b: HTMLElement | null = el.parentElement;
	while (b && b !== document.body) {
		const s = getComputedStyle(b);
		const h = b.getBoundingClientRect().height;
		if (
			b.tagName === 'BUTTON' ||
			b.getAttribute('role') === 'button' ||
			(parseFloat(s.borderTopWidth) > 0 && s.borderTopStyle !== 'none') ||
			(s.backgroundColor !== 'rgba(0, 0, 0, 0)' && h < 90)
		)
			return h > 90 ? null : b;
		b = b.parentElement;
	}
	return null;
};

/** centre each element on its own box */
export const inkCentre = (pairs: { el: HTMLElement; box: HTMLElement }[]) => {
	for (const { el } of pairs) el.style.top = '0px';
	for (const { el, box } of pairs) {
		const low = inkLowBy(el, box);
		if (low !== null) shift(el, -low);
	}
};

/** centre a set of like chips by one shared offset (see above); per chip if their spread is over 1.8 px */
export const inkCentreGroup = (pairs: { el: HTMLElement; box: HTMLElement }[]) => {
	for (const { el } of pairs) el.style.top = '0px';
	const lows = pairs.map(({ el, box }) => inkLowBy(el, box));
	const known = lows.filter((v): v is number => v !== null);
	if (!known.length) return;
	const lo = Math.min(...known);
	const hi = Math.max(...known);
	if (hi - lo > 1.8) {
		inkCentre(pairs);
		return;
	}
	for (const { el } of pairs) shift(el, -(lo + hi) / 2);
};

/** run `fn` now, once the web fonts are in, and on resize; returns the cleanup */
export const whenLaidOut = (fn: () => void) => {
	let alive = true;
	const run = () => alive && requestAnimationFrame(() => alive && fn());
	run();
	void document.fonts?.ready.then(run);
	window.addEventListener('resize', run);
	return () => {
		alive = false;
		window.removeEventListener('resize', run);
	};
};
