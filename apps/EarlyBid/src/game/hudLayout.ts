import type { getContext } from './context';
import { HUD_ART, RESERVE_ART, SALE_ART } from './artMetrics';
import { canvasToMain, castTopStd, clockBottom, clockFont, housingRect, portraitBand, portraitLeftSlot } from './cornerLogo';
import { isTinyLandscape } from '../components/ui/mummyBarGeometry';
import { HOUSING_INK } from './stateGame.svelte';

/**
 * Where the counters stand, in game-box units.
 *
 *   landscape   one column left of the housing: the multiplier at the height of the seats, under it what the feature
 *               needs (FREE SPINS and the reserve board, or the sale's counter)
 *   phone on its side   low but wide: the reserve board stands beside the plates, as tall as the housing (one column
 *               left its numbers 10 px high at 932 x 430)
 *   pop-out S   the whole space left of the housing, with the reserve as a row: a column left the numbers 4 px high
 *   portrait    the left half of the strip above the housing. The logo stands there while nothing has to be told; the
 *               multiplier takes its place as soon as there is one, the feature's counters for as long as it runs
 *               (in RISING RESERVE, FREE SPINS stands beside the clock)
 */
type Context = ReturnType<typeof getContext>;
export type Box = { x: number; y: number; width: number; height: number };
export type HudLayout = {
	portrait: boolean;
	multiplier: Box;
	freeSpins: Box;
	/** a column of numbers (landscape) or one row of them (portrait) */
	reserve: Box & { row: boolean };
	sale: Box;
};

const ratio = (plate: { w: number; h: number }) => plate.h / plate.w;
const COLUMN = 236;
const GAP = 12;

const centred = (cx: number, y: number, width: number, height: number): Box => ({ x: cx - width / 2, y, width, height });

type Slot = { left: number; right: number; top: number; bottom: number };

/**
 * RISING RESERVE on a phone (canvas px): FREE SPINS stands right of the clock, above the figure's head, and the row of
 * numbers and the multiplier share the slot. Three plates on top of each other left FREE SPINS 6 px letters.
 */
const besideClock = (context: Context, slot: Slot): HudLayout => {
	const left = 24 + clockFont(context) * 2.65;
	const width = Math.min(150, context.stateLayoutDerived.canvasSizes().width * 0.63 - left);
	const height = width * ratio(HUD_ART.freeSpins);
	const p = canvasToMain(context, left, 4);
	const q = canvasToMain(context, left + width, 4 + height);
	const a = canvasToMain(context, slot.left, Math.max(slot.top, 4 + height + 4));
	const b = canvasToMain(context, slot.right, slot.bottom);
	const w = b.x - a.x;
	const h = b.y - a.y;
	const cx = (a.x + b.x) / 2;
	const gap = Math.min(GAP, h * 0.05);
	const rowH = Math.min(w * 0.32, h * 0.5);
	const numberW = Math.min(w, (h - rowH - gap) / ratio(HUD_ART.number));
	const numberH = numberW * ratio(HUD_ART.number);
	const y = a.y + (h - rowH - gap - numberH) / 2;
	return {
		portrait: true,
		freeSpins: { x: p.x, y: p.y, width: q.x - p.x, height: q.y - p.y },
		reserve: { x: a.x, y, width: w, height: rowH, row: true },
		multiplier: centred(cx, y + rowH + gap, numberW, numberH),
		sale: centred(cx, a.y, w, w * ratio(SALE_ART)),
	};
};

const inSlot = (context: Context, slot: Slot): HudLayout => {
	const a = canvasToMain(context, slot.left, slot.top);
	const b = canvasToMain(context, slot.right, slot.bottom);
	const w = b.x - a.x;
	const h = b.y - a.y;
	const cx = (a.x + b.x) / 2;
	const wide = w / h > 2.6;
	if (wide) {
		// a flat strip: multiplier | FREE SPINS | reserve, side by side
		const third = (w - 2 * GAP) / 3;
		const place = (index: number, plate: { w: number; h: number }): Box => {
			const width = Math.min(third, h / ratio(plate));
			const x = a.x + index * (third + GAP) + (third - width) / 2;
			return { x, y: a.y + (h - width * ratio(plate)) / 2, width, height: width * ratio(plate) };
		};
		const reserveH = Math.min(h, third * 0.34);
		return {
			portrait: true,
			multiplier: place(0, HUD_ART.number),
			freeSpins: place(1, HUD_ART.freeSpins),
			sale: place(1, SALE_ART),
			reserve: { x: a.x + 2 * (third + GAP), y: a.y + (h - reserveH) / 2, width: third, height: reserveH, row: true },
		};
	}
	// stacked: FREE SPINS, the row of numbers, the multiplier. The row gets its height first: its figures are the smallest
	const gap = Math.min(GAP, h * 0.04);
	const reserveH = Math.min(h * 0.29, w * 0.32);
	const multiplierW = Math.min(w, (h * 0.36) / ratio(HUD_ART.number));
	const multiplierH = multiplierW * ratio(HUD_ART.number);
	const upper = h - multiplierH - gap;
	const freeSpinsW = Math.min(w * 0.86, (upper - reserveH - gap) / ratio(HUD_ART.freeSpins));
	const freeSpinsH = freeSpinsW * ratio(HUD_ART.freeSpins);
	const saleW = Math.min(w, upper / ratio(SALE_ART));
	// RISING RESERVE on a low strip (390 x 844): three plates on top of each other left FREE SPINS 6 px letters. There it
	// stands beside the multiplier, and the numbers get the rest of the height.
	const besideW = (w - gap) * 0.55;
	if (context.stateGame.reserve.show && freeSpinsW < besideW) {
		const topH = besideW * ratio(HUD_ART.freeSpins);
		const numberW = w - gap - besideW;
		const numberH = numberW * ratio(HUD_ART.number);
		const rowH = Math.min(h - topH - gap, w * 0.32);
		const y = a.y + Math.max(0, (h - topH - gap - rowH) / 2);
		return {
			portrait: true,
			multiplier: { x: a.x + besideW + gap, y: y + (topH - numberH) / 2, width: numberW, height: numberH },
			freeSpins: { x: a.x, y, width: besideW, height: topH },
			reserve: { x: a.x, y: y + topH + gap, width: w, height: rowH, row: true },
			sale: centred(cx, a.y, saleW, saleW * ratio(SALE_ART)),
		};
	}
	return {
		portrait: true,
		multiplier: centred(cx, b.y - multiplierH, multiplierW, multiplierH),
		freeSpins: centred(cx, a.y, freeSpinsW, freeSpinsH),
		reserve: { ...centred(cx, a.y + freeSpinsH + gap, w, reserveH), row: true },
		sale: centred(cx, a.y, saleW, saleW * ratio(SALE_ART)),
	};
};

const tinyColumn = (context: Context): HudLayout => {
	const housing = housingRect(context);
	const a = canvasToMain(context, 5, clockBottom(context) + 5);
	const b = canvasToMain(context, housing.left - 5, housing.bottom - 4);
	const ROW = 0.31;
	const heights = ratio(HUD_ART.number) + ratio(HUD_ART.freeSpins) + ROW;
	const w = Math.min(b.x - a.x, (b.y - a.y - 2 * GAP) / heights);
	const cx = b.x - w / 2;
	const under = a.y + w * ratio(HUD_ART.number) + GAP;
	const freeSpinsH = w * ratio(HUD_ART.freeSpins);
	return {
		portrait: false,
		multiplier: centred(cx, a.y, w, w * ratio(HUD_ART.number)),
		freeSpins: centred(cx, under, w, freeSpinsH),
		reserve: { ...centred(cx, under + freeSpinsH + GAP, w, w * ROW), row: true },
		sale: centred(cx, under, w, w * ratio(SALE_ART)),
	};
};

export const hudLayout = (context: Context): HudLayout => {
	const band = portraitBand(context);
	if (band) {
		const box = portraitLeftSlot(band);
		const slot = {
			left: box.x - box.width / 2,
			right: box.x + box.width / 2,
			top: box.y - box.height / 2,
			bottom: box.y + box.height / 2,
		};
		return context.stateGame.reserve.show ? besideClock(context, slot) : inSlot(context, slot);
	}
	const strip = portraitCompactStrip(context);
	if (strip) return inSlot(context, strip);
	if (isTinyLandscape(context.stateLayoutDerived.canvasSizes())) return tinyColumn(context);

	const board = context.stateGameDerived.boardLayout();
	const half = (board.height * board.scale) / 2;
	const inkLeft = board.x - (board.width * board.scale * HOUSING_INK) / 2;
	const multiplierH = COLUMN * ratio(HUD_ART.number);
	const freeSpinsW = COLUMN * 0.92;
	const freeSpinsH = freeSpinsW * ratio(HUD_ART.freeSpins);
	const saleH = COLUMN * ratio(SALE_ART);
	const reserveH = 366;
	const total = multiplierH + GAP * 2 + freeSpinsH + GAP + reserveH;
	// under the clock, wherever that ends in this window
	const top = Math.max(board.y - half + 6, canvasToMain(context, 0, clockBottom(context) + 4).y);
	const scale = Math.max(0.5, Math.min(1.3, (inkLeft - 20) / COLUMN, (board.y + half - top) / total));
	const s = (value: number) => value * scale;

	const tallH = board.height * board.scale - 12;
	const tallW = (tallH * RESERVE_ART.w) / RESERVE_ART.h;
	const windowLeft = canvasToMain(context, 0, 0).x;
	const besideW = Math.min(COLUMN * 1.5, inkLeft - 10 - tallW - GAP - (windowLeft + 14));
	if (context.stateGame.reserve.show && besideW > s(COLUMN) * 1.15) {
		const k = besideW / COLUMN;
		const plateX = inkLeft - 10 - tallW - GAP - besideW / 2;
		return {
			portrait: false,
			multiplier: centred(plateX, top, besideW, multiplierH * k),
			freeSpins: centred(plateX, top + (multiplierH + GAP) * k, freeSpinsW * k, freeSpinsH * k),
			reserve: { ...centred(inkLeft - 10 - tallW / 2, board.y - half + 6, tallW, tallH), row: false },
			sale: centred(plateX, top + (multiplierH + GAP) * k, besideW, saleH * k),
		};
	}

	const cx = inkLeft - s(COLUMN) / 2 - 10;
	const under = top + s(multiplierH + GAP * 2);
	return {
		portrait: false,
		multiplier: centred(cx, top, s(COLUMN), s(multiplierH)),
		freeSpins: centred(cx, under, s(freeSpinsW), s(freeSpinsH)),
		reserve: { ...centred(cx, under + s(freeSpinsH + GAP), s((reserveH * RESERVE_ART.w) / RESERVE_ART.h), s(reserveH)), row: false },
		sale: centred(cx, under, s(COLUMN), s(saleH)),
	};
};

/** clear of the clock at the left end of the strip (canvas px) */
const CLOCK_RESERVE = 100;
/**
 * Portrait windows with no room for the logo strip and no side band (412 x 575, 480 x 800): what is left between the clock
 * line and the housing, or null when that is nothing.
 */
export const portraitCompactStrip = (context: Context) => {
	if (context.stateLayoutDerived.layoutType() !== 'portrait') return null;
	if (portraitBand(context) || castTopStd(context, 0) !== null) return null;
	const canvas = context.stateLayoutDerived.canvasSizes();
	const top = 6;
	const bottom = housingRect(context).top - 6;
	if (bottom - top < 40) return null;
	return { left: CLOCK_RESERVE, right: canvas.width - 6, top, bottom };
};
