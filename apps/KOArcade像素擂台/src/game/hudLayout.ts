import type { getContext } from './context';
import { canvasToMain, castTopStd, housingRect, portraitBand, portraitLeftSlot } from './cornerLogo';
import { barFootprint } from './barFootprint.svelte';

/**
 * Where the free-game HUD sits, in MainContainer units: the FREE SPINS counter
 * (FreeSpinCounter.svelte) and, in SUPER BOUNTY HUNT, the six-pip SLASH SPIN
 * meter under it (SlashMeter.svelte). SPEC §2.6: both at the top left.
 *
 * Landscape: landscapeHud below (the band right of the housing, or beside
 * the bet bar on near-square screens).
 * Portrait: the strip above the housing (where the logo stands down during a
 * feature), counter left, meter right; short portrait: the compact strip.
 * Plates: hud/fs_counter.png and hud/meter_holder.png (2026-11-14 art).
 */

type Context = ReturnType<typeof getContext>;

export type Box = { x: number; y: number; width: number; height: number };
/**
 * compact: the plates are too narrow for their words (pop-out S, 400x225: the
 * band right of the housing is ~72 px, so the feature name came out 5 px and
 * SLASH SPIN 8 px; self-check 2026-11-17 [195]). FreeSpinCounter then drops
 * the feature name and lets the count fill the tag's paper; SlashMeter sets
 * its label across the meter's whole width.
 */
export type HudLayout = {
	portrait: boolean;
	scale: number;
	counter: Box;
	meter: Box;
	compact: boolean;
	/** the meter alone is narrower than COMPACT_PLATE (also beside the bar at 800x450): full-width label */
	compactMeter: boolean;
};

/** design size of the two plates (main units) */
// 12-11 batch 4: the quest notice board (124x121 art px) instead of Loot Knight's 595x183 tag
const COUNTER = { w: 150, h: 146 };
const METER = { w: 220, h: 112 };
const GAP = 12;

export const hudLayout = (context: Context): HudLayout => {
	const row = (a: { x: number; y: number }, b: { x: number; y: number }) => {
		const slotW = b.x - a.x;
		const slotH = b.y - a.y;
		const blockW = COUNTER.w + GAP + METER.w;
		const blockH = Math.max(COUNTER.h, METER.h);
		const scale = Math.min(1.2, slotW / blockW, (slotH * 0.94) / blockH);
		const s = (v: number) => v * scale;
		// 1123D: the flat ten-pip holder takes the rest of the strip's width (up to 1.7x its design width),
		// so its pips are not ~10 px on a 390 px phone; the counter and both heights are unchanged
		const meterW = Math.max(s(METER.w), Math.min(slotW - s(COUNTER.w + GAP), s(METER.w) * 1.7));
		const x0 = (a.x + b.x) / 2 - (s(COUNTER.w + GAP) + meterW) / 2;
		const yMid = (a.y + b.y) / 2;
		return {
			portrait: true,
			scale,
			compact: false,
			compactMeter: false,
			counter: { x: x0, y: yMid - s(COUNTER.h) / 2, width: s(COUNTER.w), height: s(COUNTER.h) },
			meter: { x: x0 + s(COUNTER.w + GAP), y: yMid - s(METER.h) / 2, width: meterW, height: s(METER.h) },
		};
	};

	const band = portraitBand(context);
	if (band) {
		// the whole strip's width: the logo stands down while a feature runs
		// (2026-11-14: in the left half alone the two plates were unreadable)
		const slot = portraitLeftSlot(band);
		return row(
			canvasToMain(context, 16, slot.y - slot.height / 2),
			canvasToMain(context, band.width - 16, slot.y + slot.height / 2),
		);
	}
	const strip = portraitCompactStrip(context);
	if (strip) return row(canvasToMain(context, strip.left, strip.top), canvasToMain(context, strip.right, strip.bottom));

	return landscapeHud(context);
};

/**
 * Landscape, decided in canvas px (self-check 2026-11-14 H13 / [195]): the
 * counter, its feature-name tag and the SLASH SPIN meter must be wholly on
 * screen, never over the housing, the bar or the side figure, and as large as
 * the free space allows.
 *
 *   A  the band right of the housing, at its top, counter over meter (the
 *      side figure stands under them, Cast.svelte). Used when the plate gets
 *      at least READABLE_PLATE px of width there (16:9, 16:10), and at pop-out
 *      sizes where nothing else is bigger: then the HUD takes the band's whole
 *      width (Cast.svelte draws no figure in a band that narrow).
 *   B  near-square screens (4:3, 5:4), where the housing fills the width: the
 *      counter in the band LEFT of the bet bar, the meter in the band RIGHT of
 *      it, both under the housing (the buy tile is hidden in the free games).
 *
 * Whichever of A and B gives the counter's plate more width wins. Nothing here
 * shrinks the board: the free games open at the base game's board size.
 */
const MARGIN = 4;
/** plate width at which the feature name reaches 14 CSS px (measured: name ≈ 0.07 × plate width) */
const READABLE_PLATE = 200;
/** the counter plate inside its box (hud/fs_counter.png, 595x183) */
const PLATE_H = COUNTER.h;
/**
 * Below this plate width (canvas px) the HUD goes compact (HudLayout.compact):
 * the feature name is 0.07 x plate width, so under ~150 px it is under ~10 px.
 */
const COMPACT_PLATE = 150;
/** compact: extra canvas px between the counter and the meter, for the meter's bigger label */
const COMPACT_GAP = 8;
/** landscape A: the meter may run this wide, as a share of the housing (canvas px) */
const METER_OF_HOUSING = 0.42;
const MAX_K = 0.9; // 2026-11-15: 1.25 made the counter + SLASH SPIN meter huge once the band ran to the screen edge and squeezed the kunoichi (Stone)

const landscapeHud = (context: Context): HudLayout => {
	const canvas = context.stateLayoutDerived.canvasSizes();
	const main = context.stateLayoutDerived.mainLayout();
	const housing = housingRect(context);
	/** a box given in canvas px -> MainContainer units */
	const toMain = (x: number, y: number, width: number, height: number): Box => {
		const p = canvasToMain(context, x, y);
		return { x: p.x, y: p.y, width: width / main.scale, height: height / main.scale };
	};

	// A: 12-19 上機回饋 (KO Arcade): the LEFT band, top — the KO logo stands down in the free games, and the right
	// band is the opponent's alone (its HUD at the top, the opponent as big as the fighter under it, Cast.svelte)
	const bandL = MARGIN;
	const bandW = housing.left - MARGIN - bandL;
	const kA = Math.max(0.05, Math.min(MAX_K, bandW / COUNTER.w));
	const placeA = (): HudLayout => {
		const k = kA;
		const cx = bandL + bandW / 2;
		// from the screen's top, not the housing's (2026-11-15: the board now stands on the bar,
		// so its top came down and the counter + meter pushed the kunoichi down to half size)
		const top = MARGIN + 6 * k;
		const compact = COUNTER.w * k < COMPACT_PLATE;
		const meterTop = top + (COUNTER.h + GAP) * k + (compact ? COMPACT_GAP : 0);
		// 1123D: the ten-pip odometer holder is flat (1561x198), so at the counter's width its pips came out
		// ~13 px at 1440x900. It takes the band's whole width instead, up to METER_OF_HOUSING of the board's
		// housing (brief: >= 40 % of the board), never narrower than before; its height (label + holder) is
		// unchanged, so the side figure's room under it is the same.
		const meterW = Math.max(METER.w * k, Math.min(bandW - 2 * MARGIN, (housing.right - housing.left) * METER_OF_HOUSING));
		return {
			portrait: false,
			scale: k / main.scale,
			compact,
			compactMeter: compact,
			counter: toMain(cx - (COUNTER.w * k) / 2, top, COUNTER.w * k, COUNTER.h * k),
			meter: toMain(cx - meterW / 2, meterTop, meterW, METER.h * k),
		};
	};
	if (kA * COUNTER.w >= READABLE_PLATE) return placeA();

	// B: beside the bar, under the housing
	// (only where no side figure stands right of the bar: Cast.svelte draws one
	// in a band of 130 px or more, and the meter would stand on its legs)
	const bar = barFootprint;
	const castBand = canvas.width - Math.max(housing.right, bar.right) - 10;
	if (bar.right > 0 && castBand < 130) {
		const top = housing.bottom + MARGIN;
		const bottom = canvas.height - MARGIN;
		const h = bottom - top;
		const leftW = bar.left - MARGIN * 2;
		const rightL = bar.right + MARGIN;
		const rightW = canvas.width - MARGIN - rightL;
		const kC = Math.min(MAX_K, leftW / COUNTER.w, h / PLATE_H);
		const kM = Math.min(MAX_K, rightW / METER.w, h / METER.h);
		if (h > 0 && Math.min(kC, kM) > 0 && kC > kA) {
			const yMid = (top + bottom) / 2;
			const cx = MARGIN + leftW / 2;
			const mx = rightL + rightW / 2;
			return {
				portrait: false,
				scale: kC / main.scale,
				compact: false,
				compactMeter: METER.w * kM < COMPACT_PLATE,
				counter: toMain(cx - (COUNTER.w * kC) / 2, yMid - (COUNTER.h * kC) / 2, COUNTER.w * kC, COUNTER.h * kC),
				meter: toMain(mx - (METER.w * kM) / 2, yMid - (METER.h * kM) / 2, METER.w * kM, METER.h * kM),
			};
		}
	}
	return placeA();
};

/** Clock ("13:42", REM-sized canvas text 20 px in) — kept clear on the left. */
const CLOCK_RESERVE = 100;

/**
 * Portrait with no logo/cast strip (cornerLogo.portraitBand null: the strip is
 * thinner than its minimum, e.g. 320x568) and no side band: the strip above the
 * housing in canvas px, right of the clock — where the free-game HUD goes. Null
 * in every other layout. Game.svelte drops the typed name while the feature
 * runs in this mode, so the HUD has the line the name was on.
 */
export const portraitCompactStrip = (context: Context) => {
	if (context.stateLayoutDerived.layoutType() !== 'portrait') return null;
	if (portraitBand(context) || castTopStd(context, 0) !== null) return null;
	const canvas = context.stateLayoutDerived.canvasSizes();
	const top = 6;
	const bottom = housingRect(context).top - 6;
	if (bottom - top < 48) return null;
	return { left: CLOCK_RESERVE, right: canvas.width - 6, top, bottom };
};
