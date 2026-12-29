/**
 * THE BET BAR'S KIT: every texture the bar (components/ui/MummyBar.svelte) draws, and every number it needs to draw it.
 *
 * Every file is static/assets/sprites/swan/bar/<slot>.webp (the pop-up card is the HUD panel, swan/hud/panel.webp);
 * design/slots/slots.py holds the sizes and new-games/early-bid/ASSET_SLOTS.md what each has to look like. The files there
 * now are flat placeholders of the right size, slice and field.
 *
 * Swapping in new art = drop the PNGs in, then change this table only:
 *   · `src`      the file, a static string relative to this file (two levels under the app: house-rules D9 / preflight B15)
 *   · `size`     the texture's pixel size
 *   · `pad`      transparent margins round the drawn shape (texture px); 0 when the art is cropped tight
 *   · `slice`    nine-slice margins from the TEXTURE's edges (texture px): corners never stretch
 *   · `field`    the flat area words sit in, from the texture's edges (texture px)
 *   · `face`     discs: the empty face's diameter / the texture's width (icons are sized off it)
 *   · `label`    the buy sign: the band BUY / BONUS sits in, fractions of the TEXTURE (pad included)
 *   · `crest`    the buy sign: the width of what stands on its plate
 *   · `width`    the buy sign: how wide it stands, bar units, landscape / portrait (its height follows `size`)
 *   · `icons`    { key, src } per icon (a square PNG, the mark across ~0.78 of it), or null: the bar draws its own vector mark
 *   · `colors`   the words and icons ON the kit (a light painted plate needs dark words)
 * Lit and normal drawings of a slot are drawn in the same place at the same scale (texel for texel), so a lit
 * drawing must be the same size as its normal one.
 *
 * assets.ts registers `tlKitAssets` (one spread); design/check_assets_exist.mjs checks the files through it.
 */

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
	/** how wide the crest over the plate is, texture px (centred; its height is pad.t) */
	crest: number;
};

const NO_PAD: Inset = { l: 0, r: 0, t: 0, b: 0 };

const kitUrl = {
	console: new URL('../../assets/sprites/swan/bar/console.webp', import.meta.url).href,
	consoleTall: new URL('../../assets/sprites/swan/bar/console_tall.webp', import.meta.url).href,
	buy: new URL('../../assets/sprites/swan/bar/buy.webp', import.meta.url).href,
	buyLit: new URL('../../assets/sprites/swan/bar/buy_lit.webp', import.meta.url).href,
	plate: new URL('../../assets/sprites/swan/bar/plate.webp', import.meta.url).href,
	plateLit: new URL('../../assets/sprites/swan/bar/plate_lit.webp', import.meta.url).href,
	round: new URL('../../assets/sprites/swan/bar/round.webp', import.meta.url).href,
	roundLit: new URL('../../assets/sprites/swan/bar/round_lit.webp', import.meta.url).href,
	roundOn: new URL('../../assets/sprites/swan/bar/round_on.webp', import.meta.url).href,
	roundOnLit: new URL('../../assets/sprites/swan/bar/round_on_lit.webp', import.meta.url).href,
	roundOn2: new URL('../../assets/sprites/swan/bar/round_on2.webp', import.meta.url).href,
	roundOn2Lit: new URL('../../assets/sprites/swan/bar/round_on2_lit.webp', import.meta.url).href,
	spin: new URL('../../assets/sprites/swan/bar/spin.webp', import.meta.url).href,
	spinLit: new URL('../../assets/sprites/swan/bar/spin_lit.webp', import.meta.url).href,
	menu: new URL('../../assets/sprites/swan/bar/icon_menu.webp', import.meta.url).href,
	close: new URL('../../assets/sprites/swan/bar/icon_close.webp', import.meta.url).href,
	minus: new URL('../../assets/sprites/swan/bar/icon_minus.webp', import.meta.url).href,
	plus: new URL('../../assets/sprites/swan/bar/icon_plus.webp', import.meta.url).href,
	auto: new URL('../../assets/sprites/swan/bar/icon_auto.webp', import.meta.url).href,
	turbo: new URL('../../assets/sprites/swan/bar/icon_turbo.webp', import.meta.url).href,
	turbo2: new URL('../../assets/sprites/swan/bar/icon_turbo2.webp', import.meta.url).href,
	info: new URL('../../assets/sprites/swan/bar/icon_info.webp', import.meta.url).href,
	paytable: new URL('../../assets/sprites/swan/bar/icon_paytable.webp', import.meta.url).href,
	settings: new URL('../../assets/sprites/swan/bar/icon_settings.webp', import.meta.url).href,
	sound: new URL('../../assets/sprites/swan/bar/icon_sound.webp', import.meta.url).href,
	music: new URL('../../assets/sprites/swan/bar/icon_music.webp', import.meta.url).href,
	spinMark: new URL('../../assets/sprites/swan/bar/icon_spin.webp', import.meta.url).href,
	play: new URL('../../assets/sprites/swan/bar/icon_play.webp', import.meta.url).href,
	replay: new URL('../../assets/sprites/swan/bar/icon_replay.webp', import.meta.url).href,
	infinity: new URL('../../assets/sprites/swan/bar/icon_infinity.webp', import.meta.url).href,
};

/** console strip: a green field in a gold rim with paper piping; everything of the end caps is inside the slice */
const console_ = {
	key: 'tlBarConsole',
	src: kitUrl.console,
	size: [1077, 156] as [number, number],
	pad: NO_PAD,
	slice: { l: 78, r: 78, t: 20, b: 20 },
	field: { l: 75, r: 76, t: 10, b: 11 },
};
/** the upright layout's console: the panel the three rows of controls stand on; the brass corner pieces reach 94 px in */
const consoleTall = {
	key: 'tlBarConsoleTall',
	src: kitUrl.consoleTall,
	size: [1088, 391] as [number, number],
	pad: NO_PAD,
	slice: { l: 100, r: 100, t: 100, b: 100 },
	field: { l: 33, r: 33, t: 33, b: 33 },
};
/** readout plate: a dark green field in a gold rim. The rim's corner curve reaches 56 px: slice 61. The field is the LIT
 * drawing's (its paper line stands inside the rest field), so words never touch that line. */
const plate = {
	key: 'tlBarPlate',
	src: kitUrl.plate,
	size: [839, 240] as [number, number],
	pad: NO_PAD,
	slice: { l: 61, r: 61, t: 61, b: 61 },
	field: { l: 28, r: 31, t: 29, b: 30 },
};
/** the same plate lit (WIN while a win shows, BET under the pointer) */
const plateLit = { ...plate, key: 'tlBarPlateLit', src: kitUrl.plateLit };
/** round button: a flat face inside a ring (0.852 of the width); lit = a brighter face */
const round = {
	key: 'tlBarRound',
	src: kitUrl.round,
	size: [256, 256] as [number, number],
	pad: { l: 2, r: 3, t: 2, b: 3 },
	face: 0.852,
};
const roundLit = { ...round, key: 'tlBarRoundLit', src: kitUrl.roundLit };
/** ON (turbo, an autoplay run): the same painting with a lamplight-yellow face; super turbo: a signal-red one (house-rules D12).
 * Made by new-games/early-bid/art/tools/bar_states.py. */
const roundOn = { ...round, key: 'tlBarRoundOn', src: kitUrl.roundOn };
const roundOnLit = { ...round, key: 'tlBarRoundOnLit', src: kitUrl.roundOnLit };
const roundOn2 = { ...round, key: 'tlBarRoundOn2', src: kitUrl.roundOn2 };
const roundOn2Lit = { ...round, key: 'tlBarRoundOn2Lit', src: kitUrl.roundOn2Lit };
/** Spin: a flat red centre (0.668 of the width) inside its ring; lit = the centre lifted */
const spin = { key: 'tlBarSpin', src: kitUrl.spin, size: [512, 512] as [number, number], pad: { l: 7, r: 7, t: 5, b: 5 }, face: 0.668 };
const spinLit = { ...spin, key: 'tlBarSpinLit', src: kitUrl.spinLit };
/** the BUY BONUS sign: a wide peacock plate in a gold frame, yellow under the pointer (D13), a fan of feathers and the gavel
 * standing on it. The plate is rows 161-391 (field x 42-597, y 188-358); the crest above it counts as `pad`, so everything
 * that places the sign places its plate. BUY / BONUS on two lines inside the field. */
const buy = {
	key: 'tlBarBuy',
	src: kitUrl.buy,
	size: [640, 391] as [number, number],
	pad: { l: 0, r: 0, t: 161, b: 0 },
	label: { x: 52 / 640, y: 194 / 391, w: 536 / 640, h: 160 / 391 }, // the field, measured on the drawing
	crest: 290,
	lines: 2,
	drawsIcon: false,
	// landscape: a little lower than the readout plates (280 wide -> 101 units); portrait: the WIN row's right column
	// (262 wide -> 94 units, 10 clear of WIN)
	width: { wide: 280, tall: 262 },
};
const buyLit = { ...buy, key: 'tlBarBuyLit', src: kitUrl.buyLit };
const icon = (name: string, src: string) => ({ key: `tlBarIcon_${name}`, src }) as KitIcon;

// ── the bar's pop-ups (menu, autoplay) ───────────────────────────────────────────────────────────────────────────
const pop = {
	panel: new URL('../../assets/sprites/swan/hud/panel.webp', import.meta.url).href,
	tile: new URL('../../assets/sprites/swan/bar/tile.webp', import.meta.url).href,
	tileHover: new URL('../../assets/sprites/swan/bar/tile_hover.webp', import.meta.url).href,
	tileSel: new URL('../../assets/sprites/swan/bar/tile_sel.webp', import.meta.url).href,
	cta: new URL('../../assets/sprites/swan/bar/cta.webp', import.meta.url).href,
	ctaLit: new URL('../../assets/sprites/swan/bar/cta_lit.webp', import.meta.url).href,
};
/** the pop-up card: a green mount round a PAPER field (dark words). Corner pieces reach 117 px in: slice 125. */
const popPanel = { key: 'tlPopPanel', src: pop.panel, size: [1060, 662] as [number, number], pad: NO_PAD, slice: { l: 125, r: 125, t: 125, b: 125 }, field: { l: 84, r: 88, t: 87, b: 86 } };
/** an option tile / under the pointer / the selected one */
const popTile = { key: 'tlPopTile', src: pop.tile, size: [240, 103] as [number, number], pad: NO_PAD, slice: { l: 33, r: 33, t: 33, b: 33 }, field: { l: 8, r: 8, t: 9, b: 9 } };
const popTileHover = { ...popTile, key: 'tlPopTileHover', src: pop.tileHover };
const popTileSel = { ...popTile, key: 'tlPopTileSel', src: pop.tileSel };
/** START: the red plate / lit */
const popCta = { key: 'tlPopCta', src: pop.cta, size: [320, 76] as [number, number], pad: NO_PAD, slice: { l: 27, r: 27, t: 27, b: 27 }, field: { l: 3, r: 3, t: 3, b: 4 } };
const popCtaLit = { ...popCta, key: 'tlPopCtaLit', src: pop.ctaLit };
/** the menu's volume sliders (round ends 13 px, inside the slice); drawn at the slider's height, k = height / texture height */
const sliderCap = 20;
const sliderTrack = { key: 'tlSliderTrack', src: new URL('../../assets/sprites/swan/bar/slider_track.webp', import.meta.url).href, size: [761, 40] as [number, number], pad: NO_PAD, slice: { l: sliderCap, r: sliderCap, t: 0, b: 0 }, field: NO_PAD };
const sliderFill = { key: 'tlSliderFill', src: new URL('../../assets/sprites/swan/bar/slider_fill.webp', import.meta.url).href, size: [761, 40] as [number, number], pad: NO_PAD, slice: { l: sliderCap, r: sliderCap, t: 0, b: 0 }, field: NO_PAD };
const sliderKnob = { key: 'tlSliderKnob', src: new URL('../../assets/sprites/swan/bar/slider_knob.webp', import.meta.url).href };
/** a rod with round ends (421x15, horizontal): the replay summary's column rules, turned upright */
const divider = { key: 'tlDivider', src: new URL('../../assets/sprites/swan/bar/divider.webp', import.meta.url).href, size: [421, 15] as [number, number] };

// the poster's inks (game/palette.ts has the same table for the HTML panels)
const INK = 0x2b211c;
const PAPER = 0xf3e7cf;
const LAMP = 0xffd978; // lamplight gold: the lit words on green

export const BAR_KIT = {
	console: console_ as KitPlate,
	consoleTall: consoleTall as KitPlate,
	plate: plate as KitPlate,
	plateLit: plateLit as KitPlate,
	round: round as KitDisc,
	roundLit: roundLit as KitDisc,
	/** ON (yellow face) / ON under the pointer */
	roundOn: roundOn as KitDisc,
	roundOnLit: roundOnLit as KitDisc,
	/** super turbo (red face) / under the pointer */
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
	/** words and marks drawn on the kit: the plates and tiles are dark green and Spin's centre is signal red (paper words);
	 * the buy sign is peacock (paper words; ink on its yellow lit drawing), the pop-up card and the selected tile are light (ink words) */
	colors: {
		caption: PAPER, // BALANCE / WIN / BET over a figure
		figure: PAPER,
		winFigure: LAMP, // the WIN figure while a win shows, on the lit plate
		icon: PAPER, // vector marks on a round button's face (only if a painted icon failed to load)
		iconOn: INK, // a painted mark on a yellow face: cream on yellow does not read, so it is tinted to ink
		iconLit: 0xffffff,
		iconMuted: 0xa9bdb2, // a control that cannot act right now: a pale green, never grey
		/** a whole control that cannot act right now: its painting under this shade. It stays solid: until v6 it went half
		 * transparent and the hall showed through (front v5 returned 12-27: "Poor bet UI bar") */
		resting: 0x8f9d95,
		onDark: LAMP,
		onSpin: PAPER, // the autoplay count on Spin's red centre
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
	[console_, consoleTall, plate, plateLit, round, roundLit, roundOn, roundOnLit, roundOn2, roundOn2Lit, spin, spinLit, buy, buyLit, popPanel, popTile, popTileHover, popTileSel, popCta, popCtaLit, sliderTrack, sliderFill, sliderKnob, divider, ...Object.values(BAR_KIT.icons)]
		.filter((s): s is { key: string; src: string } => !!s)
		.map((s) => [s.key, { type: 'sprite' as const, src: s.src, preload: true }]),
) as Record<string, { type: 'sprite'; src: string; preload: boolean }>;
