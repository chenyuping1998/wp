/**
 * THE BET BAR'S KIT: every texture the bar (components/ui/MummyBar.svelte) draws, and every number it needs to draw it.
 *
 * Every file is static/assets/sprites/marg/bar/<slot>.webp (the pop-up card is hud/panel.webp); design/slots/slots.py holds
 * the sizes. What a look means, all over the UI: dark leather = at rest, lead-tin yellow = on or chosen, verdigris = under
 * the pointer, vermilion = a press does something.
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
 * assets.ts registers `maKitAssets` (one spread); design/check_assets_exist.mjs checks the files through it.
 */

import { CONTOUR, GOLD_LIGHT, VELLUM } from './palette';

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
	console: new URL('../../assets/sprites/marg/bar/console.webp', import.meta.url).href,
	buy: new URL('../../assets/sprites/marg/bar/buy.webp', import.meta.url).href,
	buyLit: new URL('../../assets/sprites/marg/bar/buy_lit.webp', import.meta.url).href,
	plate: new URL('../../assets/sprites/marg/bar/plate.webp', import.meta.url).href,
	plateLit: new URL('../../assets/sprites/marg/bar/plate_lit.webp', import.meta.url).href,
	round: new URL('../../assets/sprites/marg/bar/round.webp', import.meta.url).href,
	roundLit: new URL('../../assets/sprites/marg/bar/round_lit.webp', import.meta.url).href,
	roundOn: new URL('../../assets/sprites/marg/bar/round_on.webp', import.meta.url).href,
	roundOnLit: new URL('../../assets/sprites/marg/bar/round_on_lit.webp', import.meta.url).href,
	roundOn2: new URL('../../assets/sprites/marg/bar/round_on2.webp', import.meta.url).href,
	roundOn2Lit: new URL('../../assets/sprites/marg/bar/round_on2_lit.webp', import.meta.url).href,
	spin: new URL('../../assets/sprites/marg/bar/spin.webp', import.meta.url).href,
	spinLit: new URL('../../assets/sprites/marg/bar/spin_lit.webp', import.meta.url).href,
	menu: new URL('../../assets/sprites/marg/bar/icon_menu.webp', import.meta.url).href,
	close: new URL('../../assets/sprites/marg/bar/icon_close.webp', import.meta.url).href,
	minus: new URL('../../assets/sprites/marg/bar/icon_minus.webp', import.meta.url).href,
	plus: new URL('../../assets/sprites/marg/bar/icon_plus.webp', import.meta.url).href,
	auto: new URL('../../assets/sprites/marg/bar/icon_auto.webp', import.meta.url).href,
	turbo: new URL('../../assets/sprites/marg/bar/icon_turbo.webp', import.meta.url).href,
	turbo2: new URL('../../assets/sprites/marg/bar/icon_turbo2.webp', import.meta.url).href,
	info: new URL('../../assets/sprites/marg/bar/icon_info.webp', import.meta.url).href,
	paytable: new URL('../../assets/sprites/marg/bar/icon_paytable.webp', import.meta.url).href,
	settings: new URL('../../assets/sprites/marg/bar/icon_settings.webp', import.meta.url).href,
	sound: new URL('../../assets/sprites/marg/bar/icon_sound.webp', import.meta.url).href,
	music: new URL('../../assets/sprites/marg/bar/icon_music.webp', import.meta.url).href,
	spinMark: new URL('../../assets/sprites/marg/bar/icon_spin.webp', import.meta.url).href,
	play: new URL('../../assets/sprites/marg/bar/icon_play.webp', import.meta.url).href,
	replay: new URL('../../assets/sprites/marg/bar/icon_replay.webp', import.meta.url).href,
	infinity: new URL('../../assets/sprites/marg/bar/icon_infinity.webp', import.meta.url).href,
};

/** console strip: dark leather in a paper and vermilion border; the riveted end caps and their red line (77-85) are inside the slice */
const console_ = {
	key: 'maBarConsole',
	src: kitUrl.console,
	size: [1077, 156] as [number, number],
	pad: NO_PAD,
	slice: { l: 90, r: 90, t: 30, b: 30 },
	field: { l: 84, r: 86, t: 28, b: 28 },
};
/** readout plate: a dark field inside a pale line; the line's corners end inside the slice, words inside the line */
const plate = {
	key: 'maBarPlate',
	src: kitUrl.plate,
	size: [839, 240] as [number, number],
	pad: NO_PAD,
	slice: { l: 61, r: 61, t: 61, b: 61 },
	field: { l: 33, r: 33, t: 33, b: 33 },
};
/** the same plate lit (WIN while a win shows, BET under the pointer) */
const plateLit = { ...plate, key: 'maBarPlateLit', src: kitUrl.plateLit };
/** round button: a flat face inside a ring (0.809 of the width); lit = the face in verdigris */
const round = {
	key: 'maBarRound',
	src: kitUrl.round,
	size: [256, 256] as [number, number],
	pad: { l: 2, r: 1, t: 3, b: 1 },
	face: 0.809,
};
const roundLit = { ...round, key: 'maBarRoundLit', src: kitUrl.roundLit };
/** ON (turbo, an autoplay run): the whole face in lead-tin yellow, a paler yellow under the pointer. Stone 12-26: a darker face
 * with a yellow ring did not read as on. The leather rim stays, where a button that is off turns verdigris all over */
const roundOn = { ...round, key: 'maBarRoundOn', src: kitUrl.roundOn };
const roundOnLit = { ...round, key: 'maBarRoundOnLit', src: kitUrl.roundOnLit };
/** super turbo: the face in vermilion */
const roundOn2 = { ...round, key: 'maBarRoundOn2', src: kitUrl.roundOn2 };
const roundOn2Lit = { ...round, key: 'maBarRoundOn2Lit', src: kitUrl.roundOn2Lit };
/** Spin: a snail's shell round a flat dark face (0.52 of the width); lit = a paler shell. The pad is the shell's ring, not
 * the picture's edge: its middle is the middle of the face, so the shell turns without a wobble. The shell's mouth, at the
 * lower left, stands out over the ring (to 1.165 of its radius). */
const spin = { key: 'maBarSpin', src: kitUrl.spin, size: [512, 512] as [number, number], pad: { l: 38, r: 38, t: 38, b: 38 }, face: 0.52 };
const spinLit = { ...spin, key: 'maBarSpinLit', src: kitUrl.spinLit };
/** the BUY BONUS sign: a wide vermilion plate in a leather frame (opaque rows 194-445 of a 640 canvas); under the pointer it turns yellow.
 * BUY / BONUS on two lines inside the field. */
const buy = {
	key: 'maBarBuy',
	src: kitUrl.buy,
	size: [640, 640] as [number, number],
	pad: { l: 0, r: 0, t: 194, b: 194 },
	label: { x: 28 / 640, y: 222 / 640, w: 583 / 640, h: 197 / 640 }, // the whole of the plate's face; the bar keeps to 86 % x 84 % of it
	lines: 2,
	drawsIcon: false,
	// landscape: as tall as the readout plates (280 wide -> 110 units); portrait: the WIN row's right column
	// (270 wide -> 106 units, 15 clear of WIN)
	width: { wide: 280, tall: 270 },
};
const buyLit = { ...buy, key: 'maBarBuyLit', src: kitUrl.buyLit };
const icon = (name: string, src: string) => ({ key: `maBarIcon_${name}`, src }) as KitIcon;

// ── the bar's pop-ups (menu, autoplay) ───────────────────────────────────────────────────────────────────────────
const pop = {
	panel: new URL('../../assets/sprites/marg/hud/panel.webp', import.meta.url).href,
	tile: new URL('../../assets/sprites/marg/bar/tile.webp', import.meta.url).href,
	tileHover: new URL('../../assets/sprites/marg/bar/tile_hover.webp', import.meta.url).href,
	tileSel: new URL('../../assets/sprites/marg/bar/tile_sel.webp', import.meta.url).href,
	cta: new URL('../../assets/sprites/marg/bar/cta.webp', import.meta.url).href,
	ctaLit: new URL('../../assets/sprites/marg/bar/cta_lit.webp', import.meta.url).href,
};
/** the pop-up card: a PAPER field in a painted border (dark words). Corner pieces reach 117 px in: slice 125. */
const popPanel = { key: 'maPopPanel', src: pop.panel, size: [1060, 662] as [number, number], pad: NO_PAD, slice: { l: 125, r: 125, t: 125, b: 125 }, field: { l: 84, r: 88, t: 87, b: 86 } };
/** an option tile / under the pointer / the selected one */
const popTile = { key: 'maPopTile', src: pop.tile, size: [240, 103] as [number, number], pad: NO_PAD, slice: { l: 33, r: 33, t: 33, b: 33 }, field: { l: 11, r: 12, t: 12, b: 12 } };
const popTileHover = { ...popTile, key: 'maPopTileHover', src: pop.tileHover };
const popTileSel = { ...popTile, key: 'maPopTileSel', src: pop.tileSel };
/** START: the red plate / lit */
const popCta = { key: 'maPopCta', src: pop.cta, size: [320, 76] as [number, number], pad: NO_PAD, slice: { l: 27, r: 27, t: 27, b: 27 }, field: { l: 10, r: 10, t: 10, b: 10 } };
const popCtaLit = { ...popCta, key: 'maPopCtaLit', src: pop.ctaLit };
/** the menu's volume sliders (round ends 13 px, inside the slice); drawn at the slider's height, k = height / texture height */
const sliderCap = 20;
const sliderTrack = { key: 'maSliderTrack', src: new URL('../../assets/sprites/marg/bar/slider_track.webp', import.meta.url).href, size: [761, 40] as [number, number], pad: NO_PAD, slice: { l: sliderCap, r: sliderCap, t: 0, b: 0 }, field: NO_PAD };
const sliderFill = { key: 'maSliderFill', src: new URL('../../assets/sprites/marg/bar/slider_fill.webp', import.meta.url).href, size: [761, 40] as [number, number], pad: NO_PAD, slice: { l: sliderCap, r: sliderCap, t: 0, b: 0 }, field: NO_PAD };
const sliderKnob = { key: 'maSliderKnob', src: new URL('../../assets/sprites/marg/bar/slider_knob.webp', import.meta.url).href };
/** a rod with round ends (421x15, horizontal): the replay summary's column rules, turned upright */
const divider = { key: 'maDivider', src: new URL('../../assets/sprites/marg/bar/divider.webp', import.meta.url).href, size: [421, 15] as [number, number] };

const INK = CONTOUR;
const PAPER = VELLUM;
const LAMP = GOLD_LIGHT; // the lit words on leather

export const BAR_KIT = {
	console: console_ as KitPlate,
	plate: plate as KitPlate,
	plateLit: plateLit as KitPlate,
	round: round as KitDisc,
	roundLit: roundLit as KitDisc,
	/** ON (yellow face) / ON under the pointer */
	roundOn: roundOn as KitDisc,
	roundOnLit: roundOnLit as KitDisc,
	/** super turbo (vermilion face) / under the pointer */
	roundOn2: roundOn2 as KitDisc,
	roundOn2Lit: roundOn2Lit as KitDisc,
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
	 * the pop-up card, the selected tile, a yellow face and the buy sign under the pointer are light (ink words) */
	colors: {
		caption: PAPER, // BALANCE / WIN / BET over a figure
		figure: PAPER,
		winFigure: LAMP, // the WIN figure while a win shows, on the lit plate
		icon: PAPER, // vector marks on a round button's face (only if a painted icon failed to load)
		iconLit: 0xffffff,
		iconOn: INK, // a painted mark on a yellow face: cream on yellow does not read, so it is tinted to ink
		iconMuted: 0xc2ab85, // a control that cannot act right now: a paler parchment, never grey
		resting: 0xa39176, // laid over a whole control that cannot act right now: solid under a warm shade, the page never shows through
		onDark: LAMP,
		onSpin: PAPER, // the autoplay count on Spin's face
		onSpinLit: 0xffffff,
		onSpinSub: 0xffe6b8, // the small run size under it
		turboBolt: LAMP,
		buyLabel: PAPER,
		buyLabelLit: 0x1a120d,
		panelText: INK,
		panelSub: 0x5d4a3a,
		tileText: PAPER,
		tileHoverText: 0xffffff,
		tileSelText: INK,
		ctaText: PAPER,
	},
};

/** The kit's textures for game/assets.ts (preloaded: the bar is on screen from the first frame). */
export const barKitAssets = Object.fromEntries(
	[console_, plate, plateLit, round, roundLit, roundOn, roundOnLit, roundOn2, roundOn2Lit, spin, spinLit, buy, buyLit, popPanel, popTile, popTileHover, popTileSel, popCta, popCtaLit, sliderTrack, sliderFill, sliderKnob, divider, ...Object.values(BAR_KIT.icons)]
		.filter((s): s is { key: string; src: string } => !!s)
		.map((s) => [s.key, { type: 'sprite' as const, src: s.src, preload: true }]),
) as Record<string, { type: 'sprite'; src: string; preload: boolean }>;
