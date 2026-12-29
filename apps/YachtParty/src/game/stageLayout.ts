import { BOARD_SIZES, SYMBOL_SIZE } from './constants';
import { barShapes, type BarDisc, type BarRect } from '../components/ui/mummyBarGeometry';
import { castMeasure } from './castSet';

/**
 * The cast's reach, skeleton units (x right, y UP, the skeleton origin between the
 * feet), measured on the Spine rigs themselves (design/measure_cast.mjs over every
 * frame of every clip). Both face left: the board is on their left.
 *   height     soles to crown at rest
 *   jump       soles to the highest point of any clip (the big win's raised hand)
 *   bodyLeft / bodyRight   the body's reach over every clip but the point (the shrug is the widest)
 *   reachLeft  the point (gaze) toward the board; pointRight: that clip's reach away from it
 *   headLeft / headRight   his head's column at rest
 *   raiseLeft / raiseRight the big win's raised hand's column (it must not rise into the logo)
 *   sole       the soles' y at rest (the stage gives the soles' line; the figure's origin sits this far off it)
 *   inkProfile the hand-drawn moves' ink at each height (band k = [k*step, (k+1)*step) above the origin: left / right
 *              reach or null), `pad` the rig idle's sway; the portrait BONUS logo test (bonusStage)
 */
const castArt = (who: 'basegame' | 'freegame') => {
	const m = castMeasure(who);
	return {
		sole: m.sole,
		height: m.height,
		jump: m.jump,
		bodyLeft: m.bodyLeft,
		bodyRight: m.bodyRight,
		reachLeft: m.reachLeft,
		pointRight: m.pointRight,
		headLeft: m.headLeft,
		headRight: m.headRight,
		raiseLeft: m.raiseLeft,
		raiseRight: m.raiseRight,
		inkProfile: m.inkProfile,
	};
};
export const CAST_ART = { basegame: castArt('basegame'), freegame: castArt('freegame') } as const;

/**
 * Board and cast placement under the game's own bet bar (bar v3, the
 * connected console of ui/MummyBar.svelte). Pickle Panic, 2026-11-10.
 *
 * Before it the board was centred above the shared full-width strip
 * (uiTheme.barHeight 140) at BOARD_SHRINK 0.89, the Buy Bonus sign hung on its
 * left and the cast stood on its right. The v3 console stands on the SCREEN's
 * bottom and is taller at its right end, where the Spin disc rises over it, so
 * the room it leaves differs on every screen: on 16:9 a little less than the
 * strip left, on 16:10, 4:3 and phones more. This sizes the board to it.
 *
 * Landscape (desktop, landscape phone, tablet): the frame's drawn housing is
 * centred between the screen top and the highest bar piece under it, and
 * grows (×grow on the pre-bar scale, G_MIN..G_MAX) as far as all of these
 * allow:
 *   - the cast keeps at least K_MIN of its pre-bar height — it is sized by the
 *     room right of the frame (Mascot's rule) and never grows past it — and
 *     its feet stand above the bar pieces under it;
 *   - the free-spin counter keeps COUNTER_MIN of its size left of the frame;
 *   - the logo keeps LOGO_MIN of its size beside or above the frame.
 * The board stays on the screen and console centreline. Its width yields to
 * the side cast; the centreline never moves to make room for a figure. Base game
 * and free spins share one board: both casts must fit, so the feature never
 * resizes it.
 *
 * Portrait: the cast stands waist-up behind the housing's top beam and is
 * sized by that beam's height. The board grows wide and down where the screen
 * allows (tablets held upright); on a phone, whose width it already fills, it
 * comes down toward the controls row and the cast grows into the room above
 * it, up to the screen's width (Mascot's cap). What is left after that is split
 * between above the cast and under the board.
 *
 * Units: the solver compares with the bar in screen px; boards and casts come
 * back in main-layout units (the MainContainer box), as Mascot and every board
 * component already use them.
 */

type Size = { width: number; height: number };
type Box = Size & { scale: number };
export type LayoutType = 'desktop' | 'landscape' | 'tablet' | 'portrait';
export type GameType = 'basegame' | 'freegame';
export type BoardPlacement = { x: number; y: number; scale: number };
/**
 * Where a figure stands, main-layout units: `x` his skeleton origin, `y` the line his
 * soles stand on, `scale` main units per skeleton unit; the strip he performs in
 * (`inner` = the housing's edge plus air, nothing of him or of what he does passes
 * it); `lean`: how far he steps away from the board for the point (gaze), so the
 * pointing hand stops at `inner`. `clipY` (portrait): nothing of him is drawn below
 * it, the housing's top edge (he stands behind the beam, and the board's gutters
 * are not opaque).
 */
export type CastSpot = { x: number; y: number; scale: number; inner: number; outer: number; lean: number; clipY: number | null };
export type Stage = { board: BoardPlacement; grow: number; cast: Record<GameType, CastSpot | null> };
export type StageInput = { canvas: Size; main: Box; standard: Box; layoutType: LayoutType };

/** the pre-bar board scale (stateGame's old BOARD_SHRINK) */
export const BASE_SCALE = 0.89;
/** the housing sprite (ypBoardFrame.png), px: drawn at 2 px a board unit, its opening the board less 2 units a
 *  side, centred (art/2026-12-06-batch-b/tools/build_board.py; check_assets.mjs checks the file's size) */
export const FRAME_SPRITE = { width: 1720, height: 1097 };
/** BoardFrame draws the housing sprite at the board × these (its rope rim is 32 units a side, 36.5 top and
 *  bottom, as the delivery drew it: the two axes differ) */
export const FRAME_SCALE_X = FRAME_SPRITE.width / 2 / BOARD_SIZES.width;
export const FRAME_SCALE_Y = FRAME_SPRITE.height / 2 / BOARD_SIZES.height;
/** the housing's drawn ink (ypBoardFrame: the full sprite), board units about the board's centre */
export const FRAME_INK = {
	left: (-BOARD_SIZES.width / 2) * FRAME_SCALE_X,
	right: (BOARD_SIZES.width / 2) * FRAME_SCALE_X,
	top: (-BOARD_SIZES.height / 2) * FRAME_SCALE_Y,
	bottom: (BOARD_SIZES.height / 2) * FRAME_SCALE_Y,
};
/** the shared strip's height the pre-bar board was centred above (standard units) */
const PRE_BAR_HEIGHT = 140;

const G_MAX = 1.45;
/** 16:9 has a little less room than the strip left: the board may give up this much */
const G_MIN = 0.96;
const K_MIN = 0.88;
const COUNTER_MIN = 0.75;
const LOGO_MIN = 0.6;
/** sliding the board off centre must buy at least this much growth */
const SLIDE_GAIN = 1.03;
/** standard-box units: frame to the screen top / the bar; cast to a bar piece */
const MARGIN = 16;
const CLEAR = 12;
/** portrait: MARGINs between the board and the controls row */
const PORTRAIT_GAP = 3;

const BW = BOARD_SIZES.width;
const BH = BOARD_SIZES.height;
/** FreeSpinCounter.svelte's ticket, left of the frame: width with its edge, gap to the frame, outer margin */
// No counter stands left of the board (the FREE GAME level ladder is drawn by YachtFx, the BONUS counters sit on the BONUS board),
// so it reserves a token width only; the solver divides by it.
export const COUNTER = { width: 1, gap: 0, margin: SYMBOL_SIZE * 0.15 };
/** Game.svelte's logo, screen px at scale 1; its letters end at `ink` of its box's height */
export const LOGO = { width: 220, height: 220 * 0.375, inset: 20, gap: 6, ink: 0.7, hidden: 0.4 };
/** GameNameClock, screen px: 24px clock face at x 20 on one 32px line — the frame's corner stays off it */
const CLOCK = { right: 104, bottom: 34 };
/** Mascot: under this much room right of the frame there is no cast (tablets) */
const MIN_GAP = 260;
/** Mascot portrait: the share of the figure hidden under the top beam */
const BURY = 0.42;

/** The board as the shared strip placed it. */
export function boardAtBase(main: Size, standard: Size): BoardPlacement {
	return {
		x: main.width * 0.5,
		y: main.height * (0.5 - (PRE_BAR_HEIGHT / standard.height) * 0.5),
		scale: BASE_SCALE,
	};
}

type SpotOptions = { ground?: number; maxHeight?: number; cap?: number; top?: number; ceiling?: number; logo?: { x0: number; bottom: number } };

/**
 * A figure's placement for a board, main units. Landscape: he stands right of the
 * housing, sized so that
 *   - his body (every clip but the point) fits in 86% of the room there,
 *   - the point fits between the housing and the screen edge with a step back
 *     (`lean`), his far side still on the screen (the host's lit fuse is there:
 *     the spark leaves from it),
 *   - his crown stays under `maxHeight` / `cap` and his raised hand (the big win)
 *     under `ceiling` (the screen's top),
 * soles on the housing's ground line unless `ground` is higher. Portrait:
 * waist-up behind the top beam, crown at `top`, his raised hand on the screen.
 */
export function castSpot(main: Size, layoutType: LayoutType, board: BoardPlacement, who: GameType, opts: SpotOptions = {}): CastSpot | null {
	const A = CAST_ART[who];
	const halfW = (BW * board.scale * FRAME_SCALE_X) / 2;
	const halfH = (BH * board.scale * FRAME_SCALE_Y) / 2;
	if (layoutType === 'portrait') {
		// his crown at `top` (under the logo), cut at the beam; at most as tall as the box is wide
		const frameTop = board.y - halfH;
		const shown = (1 - BURY) * A.height;
		const scaleFor = (ceiling: number) =>
			Math.min(
				main.width / A.height,
				// the point toward the board and his far side both on the screen
				(main.width - 8) / (A.reachLeft + A.bodyRight),
				// the big win's raised hand stays under `ceiling`
				(frameTop - ceiling) / (shown + A.jump - A.height),
				Math.max(160 / A.height, (frameTop - (opts.top ?? 0)) / shown),
			);
		const placeAt = (k: number) => Math.max(4 + A.reachLeft * k, Math.min(main.width * 0.76, main.width - 4 - A.bodyRight * k));
		let k = scaleFor(opts.ceiling ?? 0);
		let x = placeAt(k);
		// where the raised hand's column meets the logo's, it stays under the logo (it rose into it)
		if (opts.logo && x + A.raiseRight * k > opts.logo.x0) {
			k = scaleFor(Math.max(opts.ceiling ?? 0, opts.logo.bottom));
			x = placeAt(k);
		}
		return { x, y: frameTop + BURY * A.height * k, scale: k, inner: -Infinity, outer: main.width - 4, lean: 0, clipY: frameTop };
	}
	const gapLeft = board.x + halfW;
	const gapWidth = main.width - gapLeft;
	if (gapWidth < MIN_GAP) return null;
	const inner = gapLeft + 16;
	const outer = main.width - 10;
	const y = Math.min(board.y + halfH, opts.ground ?? Infinity);
	const k = Math.min(
		(opts.maxHeight ?? Infinity) / A.height,
		(opts.cap ?? Infinity) / A.height,
		opts.ceiling === undefined ? Infinity : (y - opts.ceiling) / A.jump,
		(gapWidth * 0.86) / (A.bodyLeft + A.bodyRight),
		(outer - inner) / (A.reachLeft + A.pointRight),
	);
	// the body centred in the room, never past the screen edge nor the housing
	const centred = gapLeft + gapWidth / 2 + ((A.bodyLeft - A.bodyRight) * k) / 2;
	const x = Math.max(inner + A.bodyLeft * k, Math.min(outer - A.bodyRight * k, centred));
	return { x, y, scale: k, inner, outer, lean: Math.max(0, inner + A.reachLeft * k - x), clipY: null };
}

export function stageLayout(input: StageInput): Stage {
	return input.layoutType === 'portrait' ? portraitStage(input) : landscapeStage(input) ?? fallbackStage(input);
}

/** screen-px helpers */
function frameOf(input: StageInput) {
	const { canvas, main, standard } = input;
	const ms = main.scale;
	const ox = canvas.width / 2 - (main.width * ms) / 2;
	const oy = canvas.height / 2 - (main.height * ms) / 2;
	const bar = barShapes(canvas, standard);
	const rects: BarRect[] = [bar.buy, bar.panel];
	const discs: BarDisc[] = bar.discs;
	return {
		ms,
		px: (x: number) => ox + x * ms,
		py: (y: number) => oy + y * ms,
		mx: (p: number) => (p - ox) / ms,
		my: (p: number) => (p - oy) / ms,
		margin: MARGIN * standard.scale,
		clear: CLEAR * standard.scale,
		rects,
		discs,
		/** px: the top of the highest bar piece reaching into x0..x1 */
		under: (x0: number, x1: number) => {
			let y = canvas.height;
			for (const r of rects) if (r.x1 > x0 && r.x0 < x1) y = Math.min(y, r.y0);
			for (const d of discs) if (d.x + d.r > x0 && d.x - d.r < x1) y = Math.min(y, d.y - d.r);
			return y;
		},
	};
}

const logoScale = (canvasWidth: number, spriteRight: number, spriteTop: number) =>
	Math.min(1, Math.max((canvasWidth - LOGO.inset - spriteRight - LOGO.gap) / LOGO.width, (spriteTop - LOGO.gap) / LOGO.height));

/** Centre is a hard constraint. Size the frame and side cast in the space it leaves. */
function landscapeStage(input: StageInput): Stage | null {
 const {canvas}=input;
 const f=frameOf(input);
 const centre=canvas.width/2;
 const floor=Math.min(...f.rects.map(r=>r.y0),...f.discs.map(d=>d.y-d.r))-canvas.height*0.025;
 const ceiling=Math.max(36,f.margin);
 const maxWidth=Math.min(canvas.width*0.58,(floor-ceiling)*(BW*FRAME_SCALE_X)/(BH*FRAME_SCALE_Y));
 const minWidth=Math.min(maxWidth,canvas.width*0.40);
 const fit=(width:number):Stage=>{
  const scale=width/(BW*FRAME_SCALE_X*f.ms);
  const bottom=f.my(floor);
  const board={x:f.mx(centre),y:bottom-BH*FRAME_SCALE_Y*scale/2,scale};
  const inner=f.mx(centre+width/2+canvas.width*0.03);
  const outer=f.mx(canvas.width-Math.max(8,canvas.width*0.008));
  const figure=(who:GameType):CastSpot=>{
   const A=CAST_ART[who];
   const room=Math.max(1,outer-inner);
   const k=Math.max(0.01,Math.min(canvas.height*0.52/f.ms/A.height,(bottom-f.my(6))/A.jump,room/(A.bodyLeft+A.bodyRight),room/(A.reachLeft+A.pointRight)));
   const x=Math.max(inner+A.bodyLeft*k,Math.min(outer-A.bodyRight*k,(inner+outer)/2+(A.bodyLeft-A.bodyRight)*k/2));
   return {x,y:bottom,scale:k,inner,outer,lean:Math.max(0,inner+A.reachLeft*k-x),clipY:null};
  };
  return {board,grow:scale/BASE_SCALE,cast:{basegame:figure('basegame'),freegame:figure('freegame')}};
 };
 let pick=fit(maxWidth);
 for(let width=maxWidth;width>=minWidth;width-=2){
  pick=fit(width);
  if((['basegame','freegame'] as const).every(w=>(pick.cast[w]?.scale??0)*CAST_ART[w].height*f.ms>=canvas.height*0.43))break;
 }
 return pick;
}

/**
 * Nothing above fits (a screen unlike any measured): the board, no larger than
 * before, centred in whatever room the bar leaves, so it never sits on a
 * control; the casts by Mascot's rule beside it, hidden where there is none.
 */
function fallbackStage(input: StageInput): Stage {
	const { main, standard, layoutType } = input;
	const f = frameOf(input);
	const base = boardAtBase(main, standard);
	const unit = BASE_SCALE * f.ms;
	const cx = f.px(base.x);
	const floor = f.under(cx + FRAME_INK.left * unit - f.margin, cx + FRAME_INK.right * unit + f.margin) - f.margin;
	const g = Math.max(0.5, Math.min(1, (floor - f.margin) / ((FRAME_INK.bottom - FRAME_INK.top) * unit)));
	const cy = (f.margin + floor) / 2 - ((FRAME_INK.top + FRAME_INK.bottom) / 2) * unit * g;
	const board = { x: base.x, y: f.my(cy), scale: BASE_SCALE * g };
	const halfH = (BH * board.scale * FRAME_SCALE_Y) / 2;
	const ceiling = f.my(6);
	const spot = (who: GameType) => {
		const s = castSpot(main, layoutType, board, who, { ceiling });
		if (!s) return null;
		const ground = f.my(f.under(f.px(s.x - CAST_ART[who].bodyLeft * s.scale) - f.clear, f.px(main.width - 10) + f.clear) - f.clear);
		const feet = Math.min(board.y + halfH, ground);
		return castSpot(main, layoutType, board, who, { ground, maxHeight: (feet - f.my(0)) * 0.94, ceiling });
	};
	return { board, grow: g, cast: { basegame: spot('basegame'), freegame: spot('freegame') } };
}

function portraitStage(input: StageInput): Stage {
	const { canvas, main, standard, layoutType } = input;
	const f = frameOf(input);
	const base = boardAtBase(main, standard);
	const unit = BASE_SCALE * f.ms;
	const halfSprite = (BH / 2) * FRAME_SCALE_Y; // board units
	const inkTop = f.py(base.y) + FRAME_INK.top * unit;
	const inkTall = (FRAME_INK.bottom - FRAME_INK.top) * unit;
	// the frame spans the width: every control under it counts
	const floor = Math.min(...f.rects.map((r) => r.y0), ...f.discs.map((d) => d.y - d.r)) - f.margin * PORTRAIT_GAP;
	const wide = (canvas.width - 2 * f.margin) / ((FRAME_INK.right - FRAME_INK.left) * unit);
	const tall = (floor - inkTop) / inkTall;
	const g = Math.max(1, Math.min(G_MAX, wide, tall));
	// room left under the grown board, px
	const slack = Math.max(0, floor - (inkTop + inkTall * g));
	// his head keeps under the logo's letters where the two share a column
	// (Game.svelte puts the logo in the top-right corner, above the board, at
	// full size): he stands at 0.76 of the box, his head's column at most as wide
	// as at his tallest (as tall as the box is wide)
	const headHalf = Math.max(...(['basegame', 'freegame'] as const).map((w) => (CAST_ART[w].headRight * main.width) / CAST_ART[w].height)) * f.ms;
	const underLogo = f.px(main.width * 0.76) + headHalf > canvas.width - LOGO.inset - LOGO.width;
	const headTop = underLogo ? Math.max(0, f.my(1 + LOGO.height * LOGO.ink + LOGO.gap)) : 0;
	// the logo's box at full size, for the big win's raised hand
	const logo = { x0: f.mx(canvas.width - LOGO.inset - LOGO.width), bottom: f.my(LOGO.height + LOGO.gap) };
	// how far the beam may come down before the cast reaches the screen's width
	// (Mascot caps him there); up to that, all of it, past it half
	const spriteTop = f.my(inkTop) - (halfSprite + FRAME_INK.top) * BASE_SCALE * g;
	const toCap = Math.max(0, (headTop + main.width * (1 - BURY) - spriteTop) * f.ms);
	const down = slack <= toCap ? slack : toCap + (slack - toCap) / 2;
	// the board grows about its top beam
	const inkTopNow = inkTop + down;
	const cy = inkTopNow - FRAME_INK.top * unit * g;
	const board = { x: base.x, y: f.my(cy), scale: BASE_SCALE * g };
	return {
		board,
		grow: g,
		cast: {
			basegame: castSpot(main, layoutType, board, 'basegame', { top: headTop, ceiling: f.my(6), logo }),
			freegame: castSpot(main, layoutType, board, 'freegame', { top: headTop, ceiling: f.my(6), logo }),
		},
	};
}

/**
 * The clear room under the base housing, board units: from the frame's outer bottom edge (`top`) down to the
 * highest bar piece standing under the board's middle (`halfWidth` either side of it). Landscape: the console;
 * portrait: the Spin disc. WinLines puts the win amount there (Stone 2026-12-23).
 */
export function roomUnderFrame(input: StageInput, board: BoardPlacement, halfWidth: number) {
	const f = frameOf(input);
	const unit = board.scale * f.ms;
	const cx = f.px(board.x);
	const barTop = f.under(cx - halfWidth * unit, cx + halfWidth * unit);
	const top = BH / 2 + FRAME_INK.bottom;
	return { top, height: (barTop - f.py(board.y)) / unit - FRAME_INK.bottom };
}

/** the BONUS board's design size (constants.ts BONUS); repeated here so this module stays free of game state */
const BONUS_W = 640;
const BONUS_H = 720;
/** Stone 2026-11-28: in portrait the BONUS board takes about 85% of the width, standing on the controls */
const PORTRAIT_BONUS_WIDTH = 0.85;
/** the captain's half-length figure: the share of her height shown above the board's top edge */
const PORTRAIT_CAPTAIN_SHOWN = 0.5;
/** the portrait BONUS logo's box, screen px (Game.svelte draws it here, upper-left; the logo snippet's container
 *  sits at the canvas width less 20, ui/MummyBar.svelte) */
export const portraitBonusLogo = (canvasWidth: number) => {
	const width = Math.min(200, canvasWidth * 0.47);
	return { x: 16, y: 36, width, height: width * 0.375 };
};
/** where the logo snippet's container sits (ui/MummyBar.svelte), screen px */
export const LOGO_SNIPPET_X = (canvasWidth: number) => canvasWidth - 20;

/** the captain in portrait BONUS: `x` her skeleton origin, `feet` her soles' line, `clipY` nothing of her below it */
export type BonusCast = { x: number; feet: number; scale: number; clipY: number };
export type BonusStage = { board: { x: number; y: number; scale: number }; cast: BonusCast | null };

/**
 * Where the BONUS board stands, main-layout units, and (portrait only) where the
 * captain stands.
 *
 * Landscape: inside the base housing's width, from the top margin down to the bar;
 * the captain keeps the base cast spot beside the housing (castSpot 'freegame').
 *
 * Portrait (Stone 2026-11-28): the board is PORTRAIT_BONUS_WIDTH of the screen's
 * width, centred, standing on the controls; the captain's half-length figure stands
 * top-right in the band between the logo and the board's top edge, right-aligned to
 * the margin. The board is drawn over her; `clipY` lies behind it, below the lowest the
 * bottle in her hand reaches, so she never shows on the board and nothing is cut in the air.
 */
export function bonusStage(input: StageInput, board: BoardPlacement): BonusStage {
	const { canvas, layoutType } = input;
	const f = frameOf(input);
	const halfW = (BW / 2) * FRAME_SCALE_X * board.scale;
	if (layoutType === 'portrait') {
		const floor = f.my(Math.min(...f.rects.map((r) => r.y0), ...f.discs.map((d) => d.y - d.r)) - f.margin);
		const left = f.mx(f.margin);
		const right = f.mx(canvas.width - f.margin);
		const logoBottom = f.my(LOGO.height + LOGO.gap);
		const minBand = f.my(canvas.height * 0.12) - f.my(0);
		const scale = Math.min(((right - left) * PORTRAIT_BONUS_WIDTH) / BONUS_W, (floor - logoBottom - minBand) / BONUS_H);
		const top = floor - BONUS_H * scale;
		const gap = f.margin / f.ms;
		const clipY = top - gap;
		// the visible half of her figure (and the big win's raised hand over it) fills the band
		// under the logo; her collecting palm and her far side both stay on the screen
		const A = CAST_ART.freegame;
		// The portrait BONUS logo sits at upper-left; she stands in the right column. Yacht Party 2026-12-05: the
		// captain is mirrored to face the board, so her salute and the big win's raised cap go up-LEFT, toward that
		// logo. She takes the largest scale up to the band's own limit (screen top, screen width) at which her drawn
		// ink (every height band of every drawing, castDrawnExtents `_profile`, widened by the rig idle's sway) stays
		// right of the logo's real box wherever it is level with it; the smallest candidate keeps all of her below
		// that box, so a clear scale always exists. On a 390 x 844 phone that is 0.614 (all of her below the box:
		// 0.544; the band's limit 0.83 would put her hand at the brim, her raised cap and her bottle into the logo:
		// at head height they reach x 80-100 px). Larger needs a smaller logo or BONUS board (qa/2026-12-05-cast-final/
		// portrait_bonus_options.jpg in the art folder: logo 117 px -> 0.69, board 75 % -> 0.66).
		const shown = A.height * PORTRAIT_CAPTAIN_SHOWN + A.jump - A.height;
		const fit = (right - left) / (A.reachLeft + A.bodyRight);
		const L = portraitBonusLogo(canvas.width);
		const logoRight = f.mx(L.x + L.width + LOGO.gap);
		const logoLow = f.my(L.y + L.height + LOGO.gap);
		const safe = Math.max(0, Math.min((clipY - Math.max(f.my(6), logoLow)) / shown, fit));
		const most = Math.max(0, Math.min((clipY - f.my(6)) / shown, fit));
		const ink = A.inkProfile;
		// her legs always go down behind the board (v23): on an upright tablet the board is narrower than the screen, and
		// against the margin she stood beside it, cut off in the air. A phone's board reaches far enough: the margin holds.
		const boardRight = (left + right) / 2 + (BONUS_W * scale) / 2;
		const standAt = (s: number) => Math.min(right - A.bodyRight * s, boardRight - A.bodyRight * 0.5 * s);
		const clear = (s: number) => {
			if (!ink) return false;
			const x = standAt(s);
			const origin = clipY + A.height * (1 - PORTRAIT_CAPTAIN_SHOWN) * s + A.sole * s;
			return ink.left.every((lo, k) => lo === null || origin - ((k + 1) * ink.step + ink.pad) * s >= logoLow || x + (lo - ink.pad) * s >= logoRight);
		};
		let castScale = safe;
		for (let s = most; s > safe; s *= 0.98)
			if (clear(s)) {
				castScale = s;
				break;
			}
		const cast =
			castScale * A.height > 40
				? {
						x: standAt(castScale),
						feet: clipY + A.height * (1 - PORTRAIT_CAPTAIN_SHOWN) * castScale,
						scale: castScale,
						// v23: she runs on down behind the board (drawn over her); cut at the gap she floated 7 px above it, and the
						// bottle, which swings out past the board's corner, was cut flat in the air
						clipY: top + A.height * castScale * 0.14,
					}
				: null;
		return { board: { x: (left + right) / 2, y: floor - (BONUS_H * scale) / 2, scale }, cast };
	}
	const left = board.x - halfW;
	const right = board.x + halfW;
	const top = f.my(f.margin);
	// Same lower edge as the centred base housing, including its bar clearance.
	const floor = board.y + (BH / 2) * FRAME_SCALE_Y * board.scale;
	const scale = Math.min((right - left) / BONUS_W, (floor - top) / BONUS_H);
	return { board: { x: board.x, y: floor - BONUS_H * scale / 2, scale }, cast: null };
}
