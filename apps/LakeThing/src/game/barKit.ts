/**
 * THE BET BAR'S KIT: every texture the bar (components/ui/MummyBar.svelte) draws, and every number it needs to draw it.
 *
 * Every file is static/assets/sprites/lake/bar/<slot>.webp (the pop-up card is hud/panel.webp); design/slots/slots.py holds
 * the sizes. What a look means, all over the UI (game/palette.ts): cocoa = at rest, mustard or mint = on or chosen,
 * the same colour a step warmer = under the pointer, tomato = a press does something.
 *
 * Swapping in new art = drop the files in, then change this table only:
 *   · `src`      the file, a static string relative to this file (two levels under the app: house-rules D9 / preflight B15)
 *   · `size`     the texture's pixel size
 *   · `pad`      transparent margins round the drawn shape (texture px); 0 when the art is cropped tight
 *   · `slice`    nine-slice margins from the TEXTURE's edges (texture px): corners never stretch
 *   · `field`    the flat area words sit in, from the texture's edges (texture px)
 *   · `face`     discs: the empty face's diameter / the texture's width (icons are sized off it)
 *   · `label`    the buy sign: the band BUY / BONUS sits in, fractions of the TEXTURE (pad included)
 *   · `width`    the buy sign: how wide it stands, bar units, landscape / portrait (its height follows `size`)
 *   · `icons`    { key, src } per icon (a square PNG, the mark across ~0.78 of it), or null: the bar draws its own vector mark
 *   · `colors`   the words and icons ON the kit (a light painted plate needs dark words)
 * Lit and normal drawings of a slot are drawn in the same place at the same scale (texel for texel), so a lit
 * drawing must be the same size as its normal one.
 *
 * assets.ts registers `lkKitAssets` (one spread); design/check_assets_exist.mjs checks the files through it.
 */

import { CONTOUR, LINE_LIGHT, PAPER } from './palette';

export type Inset = { l: number; r: number; t: number; b: number };
export type KitSprite = { key: string; src: string; size: [number, number]; pad: Inset };
export type KitPlate = KitSprite & { slice: Inset; field: Inset };
/** a painted icon drawn across a round button's face (square PNG, the mark filling ~0.78 of it), or null: vector */
export type KitIcon = { key: string; src: string } | null;
export type KitDisc = KitSprite & { face: number };
export type KitSign = KitSprite & {
	label: { x: number; y: number; w: number; h: number };
	/** how many lines BUY BONUS is set on (2: BUY / BONUS) */
	lines: number;
	/** true: the bar draws the theme glyph (game/buyIcon.ts) above the label band */
	drawsIcon: boolean;
	width: { wide: number; tall: number };
};

const NO_PAD: Inset = { l: 0, r: 0, t: 0, b: 0 };

const kitUrl = {
	console: new URL('../../assets/sprites/lake/bar/console.webp', import.meta.url).href,
	buy: new URL('../../assets/sprites/lake/bar/buy.webp', import.meta.url).href,
	buyLit: new URL('../../assets/sprites/lake/bar/buy_lit.webp', import.meta.url).href,
	plate: new URL('../../assets/sprites/lake/bar/plate.webp', import.meta.url).href,
	plateLit: new URL('../../assets/sprites/lake/bar/plate_lit.webp', import.meta.url).href,
	round: new URL('../../assets/sprites/lake/bar/round.webp', import.meta.url).href,
	roundLit: new URL('../../assets/sprites/lake/bar/round_lit.webp', import.meta.url).href,
	roundOn: new URL('../../assets/sprites/lake/bar/round_on.webp', import.meta.url).href,
	roundOnLit: new URL('../../assets/sprites/lake/bar/round_on_lit.webp', import.meta.url).href,
	spin: new URL('../../assets/sprites/lake/bar/spin.webp', import.meta.url).href,
	spinLit: new URL('../../assets/sprites/lake/bar/spin_lit.webp', import.meta.url).href,
	menu: new URL('../../assets/sprites/lake/bar/icon_menu.webp', import.meta.url).href,
	close: new URL('../../assets/sprites/lake/bar/icon_close.webp', import.meta.url).href,
	minus: new URL('../../assets/sprites/lake/bar/icon_minus.webp', import.meta.url).href,
	plus: new URL('../../assets/sprites/lake/bar/icon_plus.webp', import.meta.url).href,
	auto: new URL('../../assets/sprites/lake/bar/icon_auto.webp', import.meta.url).href,
	turbo: new URL('../../assets/sprites/lake/bar/icon_turbo.webp', import.meta.url).href,
	turbo2: new URL('../../assets/sprites/lake/bar/icon_turbo2.webp', import.meta.url).href,
	info: new URL('../../assets/sprites/lake/bar/icon_info.webp', import.meta.url).href,
	paytable: new URL('../../assets/sprites/lake/bar/icon_paytable.webp', import.meta.url).href,
	settings: new URL('../../assets/sprites/lake/bar/icon_settings.webp', import.meta.url).href,
	sound: new URL('../../assets/sprites/lake/bar/icon_sound.webp', import.meta.url).href,
	music: new URL('../../assets/sprites/lake/bar/icon_music.webp', import.meta.url).href,
	spinMark: new URL('../../assets/sprites/lake/bar/icon_spin.webp', import.meta.url).href,
	play: new URL('../../assets/sprites/lake/bar/icon_play.webp', import.meta.url).href,
	replay: new URL('../../assets/sprites/lake/bar/icon_replay.webp', import.meta.url).href,
	infinity: new URL('../../assets/sprites/lake/bar/icon_infinity.webp', import.meta.url).href,
};

/** console strip: cocoa with a darker foot (124-154), round ends inside the slice */
const console_ = {
	key: 'lkBarConsole',
	src: kitUrl.console,
	size: [1077, 156] as [number, number],
	pad: { l: 2, r: 2, t: 2, b: 2 },
	slice: { l: 90, r: 90, t: 44, b: 62 },
	field: { l: 84, r: 86, t: 10, b: 36 },
};
/** readout plate: a flat field of ink, no line round it; the corners (50-58) end inside the slice */
const plate = {
	key: 'lkBarPlate',
	src: kitUrl.plate,
	size: [839, 240] as [number, number],
	pad: { l: 2, r: 2, t: 2, b: 2 },
	slice: { l: 63, r: 63, t: 63, b: 63 },
	field: { l: 33, r: 33, t: 33, b: 33 },
};
/** the same plate lit (WIN while a win shows, BET under the pointer) */
const plateLit = { ...plate, key: 'lkBarPlateLit', src: kitUrl.plateLit };
/** round button: one flat disc, darker along its foot; `face`: what an icon is sized by. Lit = the same a step warmer */
const round = {
	key: 'lkBarRound',
	src: kitUrl.round,
	size: [256, 256] as [number, number],
	pad: { l: 2, r: 1, t: 3, b: 1 },
	face: 0.809,
};
const roundLit = { ...round, key: 'lkBarRoundLit', src: kitUrl.roundLit };
/** turbo ON: deep mint / the same under the pointer */
const roundOn = { ...round, key: 'lkBarRoundOn', src: kitUrl.roundOn };
const roundOnLit = { ...round, key: 'lkBarRoundOnLit', src: kitUrl.roundOnLit };
/** Spin: a tomato disc, 434 px of the picture; `face`: what its icon and the autoplay count are sized by. Lit = a step lighter */
const spin = { key: 'lkBarSpin', src: kitUrl.spin, size: [512, 512] as [number, number], pad: { l: 38, r: 38, t: 38, b: 38 }, face: 0.52 };
const spinLit = { ...spin, key: 'lkBarSpinLit', src: kitUrl.spinLit };
/** the BUY BONUS sign: a birch board (opaque rows 195-444 of a 640 canvas) with a darker foot from 412 on; under the pointer the birch is paler.
 * BUY / BONUS on two lines over the foot. */
const buy = {
	key: 'lkBarBuy',
	src: kitUrl.buy,
	size: [640, 640] as [number, number],
	pad: { l: 3, r: 3, t: 195, b: 195 },
	label: { x: 28 / 640, y: 206 / 640, w: 584 / 640, h: 206 / 640 }, // the birch over its foot; the bar keeps to 86 % x 84 % of it
	lines: 2,
	drawsIcon: false,
	// landscape: as tall as the readout plates (280 wide -> 110 units); portrait: the WIN row's right column
	// (270 wide -> 106 units, 15 clear of WIN)
	width: { wide: 280, tall: 270 },
};
const buyLit = { ...buy, key: 'lkBarBuyLit', src: kitUrl.buyLit };
const icon = (name: string, src: string) => ({ key: `lkBarIcon_${name}`, src }) as KitIcon;

// ── the bar's pop-ups (menu, autoplay) ───────────────────────────────────────────────────────────────────────────
const pop = {
	panel: new URL('../../assets/sprites/lake/hud/panel.webp', import.meta.url).href,
	tile: new URL('../../assets/sprites/lake/bar/tile.webp', import.meta.url).href,
	tileHover: new URL('../../assets/sprites/lake/bar/tile_hover.webp', import.meta.url).href,
	tileSel: new URL('../../assets/sprites/lake/bar/tile_sel.webp', import.meta.url).href,
	cta: new URL('../../assets/sprites/lake/bar/cta.webp', import.meta.url).href,
	ctaLit: new URL('../../assets/sprites/lake/bar/cta_lit.webp', import.meta.url).href,
};
/** the pop-up card: a sheet of the instructions, folded down its middle: a tomato band along the top (to 98), paper under it (dark words), another sheet
 *  showing under its foot (from 630 on). Its corners and the band are inside the slice. */
const popPanel = { key: 'lkPopPanel', src: pop.panel, size: [1060, 662] as [number, number], pad: { l: 2, r: 2, t: 2, b: 2 }, slice: { l: 125, r: 125, t: 125, b: 125 }, field: { l: 56, r: 56, t: 110, b: 56 } };
/** an option tile / under the pointer / the selected one */
const popTile = { key: 'lkPopTile', src: pop.tile, size: [240, 103] as [number, number], pad: { l: 1, r: 1, t: 1, b: 1 }, slice: { l: 33, r: 33, t: 33, b: 33 }, field: { l: 11, r: 12, t: 12, b: 12 } };
const popTileHover = { ...popTile, key: 'lkPopTileHover', src: pop.tileHover };
const popTileSel = { ...popTile, key: 'lkPopTileSel', src: pop.tileSel };
/** START: a tomato pill with a darker foot / lit. Its ends are half circles of 37: between them one row and the middle are stretched */
const popCta = { key: 'lkPopCta', src: pop.cta, size: [320, 76] as [number, number], pad: { l: 1, r: 1, t: 1, b: 1 }, slice: { l: 40, r: 40, t: 37, b: 38 }, field: { l: 22, r: 22, t: 8, b: 20 } };
const popCtaLit = { ...popCta, key: 'lkPopCtaLit', src: pop.ctaLit };
/** the menu's volume sliders (round ends 20 px, inside the slice); drawn at the slider's height, k = height / texture height */
const sliderCap = 22;
const sliderTrack = { key: 'lkSliderTrack', src: new URL('../../assets/sprites/lake/bar/slider_track.webp', import.meta.url).href, size: [761, 40] as [number, number], pad: NO_PAD, slice: { l: sliderCap, r: sliderCap, t: 0, b: 0 }, field: NO_PAD };
const sliderFill = { key: 'lkSliderFill', src: new URL('../../assets/sprites/lake/bar/slider_fill.webp', import.meta.url).href, size: [761, 40] as [number, number], pad: NO_PAD, slice: { l: sliderCap, r: sliderCap, t: 0, b: 0 }, field: NO_PAD };
const sliderKnob = { key: 'lkSliderKnob', src: new URL('../../assets/sprites/lake/bar/slider_knob.webp', import.meta.url).href };
/** a rod with round ends (421x15, horizontal): the replay summary's column rules, turned upright */
const divider = { key: 'lkDivider', src: new URL('../../assets/sprites/lake/bar/divider.webp', import.meta.url).href, size: [421, 15] as [number, number] };

const INK = CONTOUR;
const LAMP = LINE_LIGHT; // birch: captions, and the lit words on the dark panel

export const BAR_KIT = {
	console: console_ as KitPlate,
	plate: plate as KitPlate,
	plateLit: plateLit as KitPlate,
	round: round as KitDisc,
	roundLit: roundLit as KitDisc,
	/** turbo ON (dark face) / ON under the pointer */
	roundOn: roundOn as KitDisc,
	roundOnLit: roundOnLit as KitDisc,
	spin: spin as KitDisc,
	spinLit: spinLit as KitDisc,
	buy: buy as KitSign,
	buyLit: buyLit as KitSign,
	/** the menu / autoplay pop-ups: frame, option tiles, START */
	popPanel: popPanel as KitPlate,
	popTile: popTile as KitPlate,
	popTileHover: popTileHover as KitPlate,
	popTileSel: popTileSel as KitPlate,
	popCta: popCta as KitPlate,
	popCtaLit: popCtaLit as KitPlate,
	/** the menu's volume sliders (track and fill: 3-slice pills; knob: a square sprite) */
	slider: { track: sliderTrack as KitPlate, fill: sliderFill as KitPlate, knob: sliderKnob },
	/** the replay summary's column rules (MummyBar) */
	divider,
	/** painted icons, each drawn across the face ({ key, src }: registered by barKitAssets) */
	icons: {
		menu: icon('menu', kitUrl.menu),
		menuClose: icon('close', kitUrl.close),
		minus: icon('minus', kitUrl.minus),
		plus: icon('plus', kitUrl.plus),
		auto: icon('auto', kitUrl.auto),
		turbo: icon('turbo', kitUrl.turbo),
		/** the second tier (uiTheme.turboTiers 2) */
		turbo2: icon('turbo2', kitUrl.turbo2),
		/** the menu pop-up's rows */
		info: icon('info', kitUrl.info),
		paytable: icon('paytable', kitUrl.paytable),
		settings: icon('settings', kitUrl.settings),
		sound: icon('sound', kitUrl.sound),
		music: icon('music', kitUrl.music),
		spin: icon('spin', kitUrl.spinMark),
		/** Spin while the autoplay panel is open (a press starts the run) */
		play: icon('play', kitUrl.play),
		/** the replay-again button on Spin's ring */
		replay: icon('replay', kitUrl.replay),
		/** ∞: the endless autoplay run, on Spin and on its tile */
		infinity: icon('infinity', kitUrl.infinity),
	},
	/** words and marks drawn on the kit: the plates, the tiles and Spin's face are dark (paper words);
	 * the buy sign, the pop-up card and the selected tile are light (ink words) */
	colors: {
		caption: LAMP, // BALANCE / WIN / BET over a figure
		figure: PAPER,
		winFigure: PAPER, // the WIN figure while a win shows, on the lit plate
		icon: PAPER, // vector marks on a round button's face (only if a painted icon failed to load)
		iconLit: 0xffffff,
		iconMuted: 0xb59d94, // a control that cannot act right now: darker than the others, still readable
		onDark: LAMP,
		onSpin: PAPER, // the autoplay count on Spin's face
		onSpinLit: 0xffffff,
		onSpinSub: PAPER, // the small run size under it
		turboBolt: LAMP,
		buyLabel: INK,
		buyLabelLit: CONTOUR,
		panelText: INK,
		panelSub: 0x5f4a44,
		tileText: PAPER,
		tileHoverText: 0xffffff,
		tileSelText: INK,
		ctaText: PAPER,
	},
};

/** The kit's textures for game/assets.ts (preloaded: the bar is on screen from the first frame). */
export const barKitAssets = Object.fromEntries(
	[console_, plate, plateLit, round, roundLit, roundOn, roundOnLit, spin, spinLit, buy, buyLit, popPanel, popTile, popTileHover, popTileSel, popCta, popCtaLit, sliderTrack, sliderFill, sliderKnob, divider, ...Object.values(BAR_KIT.icons)]
		.filter((s): s is { key: string; src: string } => !!s)
		.map((s) => [s.key, { type: 'sprite' as const, src: s.src, preload: true }]),
) as Record<string, { type: 'sprite'; src: string; preload: boolean }>;
