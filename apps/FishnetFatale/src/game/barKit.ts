/**
 * THE BET BAR'S KIT — every texture the bar (components/ui/MummyBar.svelte) draws, and every number it needs
 * to draw it, in one table. Fishnet Fatale 12-13: the bar is Hypno Monkey 12-09's port of Sumo Monkey / Hairpin
 * Heat v14's arrangement; the kit is the show's own chrome-and-navy parts (batch C). design/fishnet/build_bar_kit.py
 * cuts them and measures every number below (fishnetUi/bar_kit/kit_numbers.json); write_bar_kit_ts.py writes them here.
 *
 * Swapping in the painted kit = drop the PNGs in, then change this table only:
 *   · `src`      the file, a static string relative to this file (two levels under the app: house-rules D9 / preflight B15)
 *   · `size`     the texture's pixel size
 *   · `pad`      transparent margins round the drawn shape (texture px); 0 when the art is cropped tight
 *   · `slice`    nine-slice margins from the TEXTURE's edges (texture px): corners never stretch
 *   · `field`    the flat area words sit in, from the texture's edges (texture px)
 *   · `face`     discs: the empty face's diameter / the texture's width (icons are sized off it)
 *   · `label`    the buy sign: the band its two lines of BUY / BONUS sit in, fractions of the texture
 *   · `width`    the buy sign: how wide it stands, bar units, landscape / portrait (its height follows `size`)
 *   · `icons`    { key, src } per icon (a square PNG, the mark across ~0.78 of it), or null: the bar draws its own vector mark
 *   · `colors`   the words and icons ON the kit (a light painted plate needs dark words)
 * Lit and normal drawings of a slot are drawn in the same place at the same scale (texel for texel), so a lit
 * drawing must be the same size as its normal one. Shapes each slot is drawn at: design/qa/1209-optimize/bar/NOTES.md.
 *
 * assets.ts registers `barKitAssets` (one spread); design/check_assets.mjs checks the files here too.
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
	/** true: the bar draws the theme glyph (game/buyIcon.ts, the pocket watch) above the label band */
	drawsIcon: boolean;
	width: { wide: number; tall: number };
};

const NO_PAD: Inset = { l: 0, r: 0, t: 0, b: 0 };

// ── the show's kit (12-13): batch C bar-console-a, cell-plates-a, spin-and-plate-a, buy-tag-b, ui-icons-b,
// option-controls-a, modal-frame-a, panel-a. Cropped tight: no pad.
const kitUrl = {
	console: new URL('../../assets/sprites/fishnetUi/bar_kit/console.webp', import.meta.url).href,
	plate: new URL('../../assets/sprites/fishnetUi/bar_kit/readout_plate.webp', import.meta.url).href,
	plateLit: new URL('../../assets/sprites/fishnetUi/bar_kit/readout_plate_lit.webp', import.meta.url).href,
	round: new URL('../../assets/sprites/fishnetUi/bar_kit/round.webp', import.meta.url).href,
	roundLit: new URL('../../assets/sprites/fishnetUi/bar_kit/round_lit.webp', import.meta.url).href,
	roundOn: new URL('../../assets/sprites/fishnetUi/bar_kit/round_on.webp', import.meta.url).href,
	roundOnLit: new URL('../../assets/sprites/fishnetUi/bar_kit/round_on_lit.webp', import.meta.url).href,
	spin: new URL('../../assets/sprites/fishnetUi/bar_kit/spin.webp', import.meta.url).href,
	spinLit: new URL('../../assets/sprites/fishnetUi/bar_kit/spin_lit.webp', import.meta.url).href,
	buy: new URL('../../assets/sprites/fishnetUi/bar_kit/buy_tag.webp', import.meta.url).href,
	buyLit: new URL('../../assets/sprites/fishnetUi/bar_kit/buy_tag_lit.webp', import.meta.url).href,
	menu: new URL('../../assets/sprites/fishnetUi/bar_kit/icon_menu.webp', import.meta.url).href,
	close: new URL('../../assets/sprites/fishnetUi/bar_kit/icon_close.webp', import.meta.url).href,
	minus: new URL('../../assets/sprites/fishnetUi/bar_kit/icon_minus.webp', import.meta.url).href,
	plus: new URL('../../assets/sprites/fishnetUi/bar_kit/icon_plus.webp', import.meta.url).href,
	auto: new URL('../../assets/sprites/fishnetUi/bar_kit/icon_auto.webp', import.meta.url).href,
	turbo: new URL('../../assets/sprites/fishnetUi/bar_kit/icon_turbo.webp', import.meta.url).href,
	turbo2: new URL('../../assets/sprites/fishnetUi/bar_kit/icon_turbo2.webp', import.meta.url).href,
	info: new URL('../../assets/sprites/fishnetUi/bar_kit/icon_info.webp', import.meta.url).href,
	paytable: new URL('../../assets/sprites/fishnetUi/bar_kit/icon_paytable.webp', import.meta.url).href,
	settings: new URL('../../assets/sprites/fishnetUi/bar_kit/icon_settings.webp', import.meta.url).href,
	sound: new URL('../../assets/sprites/fishnetUi/bar_kit/icon_sound_on.webp', import.meta.url).href,
	music: new URL('../../assets/sprites/fishnetUi/bar_kit/icon_music.webp', import.meta.url).href,
	spinMark: new URL('../../assets/sprites/fishnetUi/bar_kit/icon_spin.webp', import.meta.url).href,
};
/** console strip: a chrome pill round a navy enamel strip with a turquoise inner line (the round end caps inside the slice) */
const console_ = {
	key: 'fnBarConsole',
	src: kitUrl.console,
	size: [1329, 200] as [number, number],
	pad: NO_PAD,
	slice: { l: 100, r: 100, t: 37, b: 36 },
	field: { l: 35, r: 35, t: 33, b: 32 },
};
/** readout plate: a navy inset panel in a thin chrome rim (rest) */
const plate = {
	key: 'fnBarPlate',
	src: kitUrl.plate,
	size: [824, 320] as [number, number],
	pad: NO_PAD,
	slice: { l: 35, r: 37, t: 37, b: 36 },
	field: { l: 26, r: 31, t: 31, b: 30 },
};
/** the same plate lit (WIN while a win shows, BET under the pointer): brighter rim, turquoise inner line (painted) */
const plateLit = { ...plate, key: 'fnBarPlateLit', src: kitUrl.plateLit };
/** round button: a navy enamel face (0.816 of the width) in a chrome rim; lit = the face lifted to a lighter blue */
const round = {
	key: 'fnBarRound',
	src: kitUrl.round,
	size: [256, 256] as [number, number],
	pad: NO_PAD,
	face: 0.816,
};
const roundLit = { ...round, key: 'fnBarRoundLit', src: kitUrl.roundLit };
/** turbo ON: the same painting with its navy face sunk dark / lit for hover (build_bar_kit.py round_on; was a code circle) */
const roundOn = { ...round, key: 'fnBarRoundOn', src: kitUrl.roundOn };
const roundOnLit = { ...round, key: 'fnBarRoundOnLit', src: kitUrl.roundOnLit };
/** Spin: a turquoise enamel face (0.838) in a thick chrome rim, its painted arrows lifted into icons.spin; lit = brighter face */
const spin = { key: 'fnBarSpin', src: kitUrl.spin, size: [320, 320] as [number, number], pad: NO_PAD, face: 0.838 };
const spinLit = { ...spin, key: 'fnBarSpinLit', src: kitUrl.spinLit };
/** the BUY BONUS tag: a coral show ticket on a chrome chain, a chrome starburst at its top; BUY / BONUS below the star */
const buy = {
	key: 'fnBarBuy',
	src: kitUrl.buy,
	size: [323, 640] as [number, number],
	pad: NO_PAD,
	label: { x: 0.0781, y: 0.3673, w: 0.788, h: 0.5102 },
	lines: 2,
	drawsIcon: false,
	// the tag is tall and narrow (with its chain): 140 wide in landscape keeps the label band (0.788 of the width)
	// about Hypno's 110 units for long BUY BONUS words; portrait 130 wide as Hypno
	width: { wide: 140, tall: 130 },
};
const buyLit = { ...buy, key: 'fnBarBuyLit', src: kitUrl.buyLit };
const icon = (name: string, src: string) => ({ key: `fnBarIcon_${name}`, src }) as KitIcon;

// ── the bar's pop-ups (menu, autoplay): the show's window frame, option tiles and coral buttons ─────────────────
const pop = {
	panel: new URL('../../assets/sprites/fishnetUi/bar_kit/popup.webp', import.meta.url).href,
	tile: new URL('../../assets/sprites/fishnetUi/bar_kit/tile.webp', import.meta.url).href,
	tileSel: new URL('../../assets/sprites/fishnetUi/bar_kit/tile_sel.webp', import.meta.url).href,
	cta: new URL('../../assets/sprites/fishnetUi/bar_kit/cta.webp', import.meta.url).href,
	ctaLit: new URL('../../assets/sprites/fishnetUi/bar_kit/cta_lit.webp', import.meta.url).href,
};
/** the pop-up frame: chrome band, turquoise sequin trim, chrome starbursts on the corners, a navy field */
const popPanel = { key: 'fnPopPanel', src: pop.panel, size: [640, 456] as [number, number], pad: NO_PAD, slice: { l: 92, r: 92, t: 92, b: 92 }, field: { l: 41, r: 41, t: 46, b: 48 } };
/** an option tile (navy face, chrome rim) / the selected one (turquoise face) */
const popTile = { key: 'fnPopTile', src: pop.tile, size: [240, 119] as [number, number], pad: NO_PAD, slice: { l: 14, r: 14, t: 14, b: 15 }, field: { l: 9, r: 10, t: 9, b: 11 } };
const popTileSel = { ...popTile, key: 'fnPopTileSel', src: pop.tileSel };
/** START: the coral button / lit */
const popCta = { key: 'fnPopCta', src: pop.cta, size: [320, 78] as [number, number], pad: NO_PAD, slice: { l: 15, r: 16, t: 15, b: 16 }, field: { l: 11, r: 12, t: 11, b: 12 } };
const popCtaLit = { ...popCta, key: 'fnPopCtaLit', src: pop.ctaLit };
/** the menu's volume sliders: a navy groove and its turquoise fill in chrome rims (round ends inside the slice), a
 * chrome knob with a rhinestone; drawn at the slider's height, so k = height / texture height */
const sliderCap = 20;
const sliderTrack = { key: 'fnSliderTrack', src: new URL('../../assets/sprites/fishnetUi/bar_kit/slider_track.webp', import.meta.url).href, size: [823, 40] as [number, number], pad: NO_PAD, slice: { l: sliderCap, r: sliderCap, t: 0, b: 0 }, field: NO_PAD };
const sliderFill = { key: 'fnSliderFill', src: new URL('../../assets/sprites/fishnetUi/bar_kit/slider_fill.webp', import.meta.url).href, size: [812, 40] as [number, number], pad: NO_PAD, slice: { l: sliderCap, r: sliderCap, t: 0, b: 0 }, field: NO_PAD };
const sliderKnob = { key: 'fnSliderKnob', src: new URL('../../assets/sprites/fishnetUi/bar_kit/slider_knob.webp', import.meta.url).href };
/** a chrome rod with round ends (421x20, horizontal): the replay summary's column rules, turned upright (12-13; were code lines) */
const divider = { key: 'fnDivider', src: new URL('../../assets/sprites/fishnetUi/bar_kit/divider.webp', import.meta.url).href, size: [421, 20] as [number, number] };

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
		/** turbo 2 (two bolts), drawn on the dark turbo-on face */
		turbo2: icon('turbo2', kitUrl.turbo2),
		/** the menu pop-up's rows */
		info: icon('info', kitUrl.info),
		paytable: icon('paytable', kitUrl.paytable),
		settings: icon('settings', kitUrl.settings),
		sound: icon('sound', kitUrl.sound),
		music: icon('music', kitUrl.music),
		spin: icon('spin', kitUrl.spinMark),
	},
	/** words and marks drawn on the kit: the plates and faces are NAVY enamel, so words are light */
	colors: {
		caption: 0xe6cf9a, // BALANCE / WIN / BET over a figure: champagne on the navy field
		figure: 0xf8f6f2,
		winFigure: 0xffe08a, // the WIN figure while a win shows, on the lit plate
		icon: 0xf8f6f2, // vector marks (∞) on a round button's navy face
		iconLit: 0xffffff,
		iconMuted: 0x7f93b8, // a control that cannot act right now: a cool blue, never grey
		onDark: 0xffd36a, // words on the dark turbo-on face
		onSpin: 0x1b2546, // the autoplay count / ∞ on Spin's TURQUOISE face: navy ink
		onSpinLit: 0x0e1530,
		onSpinSub: 0x1b2546, // the small run size under it
		turboOnFace: 0x0b1020, // turbo on: a dark face inside the ring, turquoise bolt(s)
		turboBolt: 0x3fe6df,
		buyLabel: 0x1b2546, // BUY / BONUS in navy on the coral tag
		buyLabelLit: 0x0e1530,
		// the menu / autoplay pop-ups: words on the painted frame's NAVY field and tiles
		panel: 0xe6cf9a,
		panelText: 0xf8f6f2,
		panelSub: 0xb8c4dc,
		tileSel: 0x7fe8e3, // a menu row under the pointer: its words turn light turquoise
		tileSelText: 0x1b2546, // words on the selected (turquoise) tile and on START (coral): navy
		sliderTrack: 0x101833,
		sliderFill: 0x1fb5b0,
		sliderKnob: 0xe9eef5,
		sliderKnobRim: 0x8a98b0,
	},
};

/** The kit's textures for game/assets.ts (preloaded: the bar is on screen from the first frame). */
export const barKitAssets = Object.fromEntries(
	[console_, plate, plateLit, round, roundLit, roundOn, roundOnLit, spin, spinLit, buy, buyLit, popPanel, popTile, popTileSel, popCta, popCtaLit, sliderTrack, sliderFill, sliderKnob, divider, ...Object.values(BAR_KIT.icons)]
		.filter((s): s is { key: string; src: string } => !!s)
		.map((s) => [s.key, { type: 'sprite' as const, src: s.src, preload: true }]),
) as Record<string, { type: 'sprite'; src: string; preload: boolean }>;

