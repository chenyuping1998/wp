/**
 * THE BET BAR'S KIT — every texture the bar (components/ui/MummyBar.svelte) draws, and every number it needs
 * to draw it, in one table. Tan Lines 12-17: the bar is Fishnet Fatale's port (Hypno 12-09 / Hairpin v14 / Sumo
 * arrangement, house-rules D10) of the painted-kit bar; the kit is this game's beach set — navy fields, sea-glass
 * teal, coral, cream piping, a volleyball for Spin's ring and the slider knob.
 *
 * WHERE EACH SLOT COMES FROM (12-17). Final = painted for this bar; the three tanLinesHud pieces are the game's
 * own painted HUD parts, chosen on purpose (no bar-specific cut is planned for them):
 *
 *   slot                         file                                              state
 *   console                      tanLinesHud/bar_plate.png 1077x156                final (HUD strip)
 *   buy / buyLit                 tanLinesHud/buy_plate(_lit).png 640x640            final (HUD plate)
 *   popPanel                     tanLinesHud/panel.png 1060x639                     final (HUD card) - see note
 *   plate / plateLit             tanLinesUi/bar_kit/readout_plate(_lit).png         final
 *   round / roundLit / On / OnLit tanLinesUi/bar_kit/round*.png                     final
 *   spin / spinLit               tanLinesUi/bar_kit/spin(_lit).png                  final
 *   popTile / Hover / Sel        tanLinesUi/bar_kit/tile*.png                       final
 *   popCta / popCtaLit           tanLinesUi/bar_kit/cta(_lit).png                   final
 *   slider track / fill / knob   tanLinesUi/bar_kit/slider_*.png                    final
 *   divider                      tanLinesUi/bar_kit/divider.png                     final
 *   icons                        tanLinesUi/bar_kit/icon_<name>.png                 final
 *   (not used by the bar)        toggle_off/on, icon_exit, icon_stop, icon_turbo2, icon_sound_off
 *
 * Note: panel.png carries eyelets along its edges, and they sit in the nine-slice's stretch bands, so a pop-up whose
 * proportions differ from 1060x639 draws them a little stretched (the menu pop-up is near square). A frame cut for
 * the pop-ups would end that; until then POP_K in MummyBar keeps the stretch small.
 *
 * Every number below was measured off the PNG (alpha > 128 and the colour runs of each rim). The builder's
 * kit_numbers.json (design/tanlines/build_bar_kit.py) lists smaller slices (plate 28, tile 12/13, cta 7/8): those
 * are the rims' widths, not the corners' — the corner curves reach 56 / 26 / 17 px — so the slices here are the
 * coordinator's 61 / 33 / 27, which keep every corner whole.
 *
 * Swapping in new art = drop the PNGs in, then change this table only:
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
 * assets.ts registers `barKitAssets` (one spread); design/check_assets_exist.mjs checks the files through it.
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
};

const NO_PAD: Inset = { l: 0, r: 0, t: 0, b: 0 };

const kitUrl = {
	console: new URL('../../assets/sprites/tanLinesHud/bar_plate.png', import.meta.url).href,
	buy: new URL('../../assets/sprites/tanLinesHud/buy_plate.png', import.meta.url).href,
	buyLit: new URL('../../assets/sprites/tanLinesHud/buy_plate_lit.png', import.meta.url).href,
	plate: new URL('../../assets/sprites/tanLinesUi/bar_kit/readout_plate.png', import.meta.url).href,
	plateLit: new URL('../../assets/sprites/tanLinesUi/bar_kit/readout_plate_lit.png', import.meta.url).href,
	round: new URL('../../assets/sprites/tanLinesUi/bar_kit/round.png', import.meta.url).href,
	roundLit: new URL('../../assets/sprites/tanLinesUi/bar_kit/round_lit.png', import.meta.url).href,
	roundOn: new URL('../../assets/sprites/tanLinesUi/bar_kit/round_on.png', import.meta.url).href,
	roundOnLit: new URL('../../assets/sprites/tanLinesUi/bar_kit/round_on_lit.png', import.meta.url).href,
	spin: new URL('../../assets/sprites/tanLinesUi/bar_kit/spin.png', import.meta.url).href,
	spinLit: new URL('../../assets/sprites/tanLinesUi/bar_kit/spin_lit.png', import.meta.url).href,
	menu: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_menu.png', import.meta.url).href,
	close: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_close.png', import.meta.url).href,
	minus: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_minus.png', import.meta.url).href,
	plus: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_plus.png', import.meta.url).href,
	auto: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_auto.png', import.meta.url).href,
	autoOn: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_auto_on.png', import.meta.url).href,
	turbo: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_turbo.png', import.meta.url).href,
	turboOn: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_turbo_on.png', import.meta.url).href,
	info: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_info.png', import.meta.url).href,
	paytable: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_paytable.png', import.meta.url).href,
	settings: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_settings.png', import.meta.url).href,
	sound: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_sound_on.png', import.meta.url).href,
	music: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_music.png', import.meta.url).href,
	spinMark: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_spin.png', import.meta.url).href,
	play: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_play.png', import.meta.url).href,
	replay: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_replay.png', import.meta.url).href,
	infinity: new URL('../../assets/sprites/tanLinesUi/bar_kit/icon_infinity.png', import.meta.url).href,
};

/** console strip: a navy field in cream piping, rounded teal end caps with a coral dot (caps x 0-74 / 1001-1076,
 * the piping's curve ends by x 63) */
const console_ = {
	key: 'tlBarConsole',
	src: kitUrl.console,
	size: [1077, 156] as [number, number],
	pad: NO_PAD,
	slice: { l: 78, r: 78, t: 20, b: 20 },
	field: { l: 75, r: 76, t: 10, b: 11 },
};
/** readout plate: a navy field in a cream rim (rest). The rim's corner curve reaches 56 px: slice 61. The field is
 * the LIT drawing's (its teal inner line stands 6-8 px inside the rest field), so words never touch that line. */
const plate = {
	key: 'tlBarPlate',
	src: kitUrl.plate,
	size: [839, 240] as [number, number],
	pad: NO_PAD,
	slice: { l: 61, r: 61, t: 61, b: 61 },
	field: { l: 28, r: 31, t: 29, b: 30 },
};
/** the same plate lit (WIN while a win shows, BET under the pointer): a teal inner line round the navy field */
const plateLit = { ...plate, key: 'tlBarPlateLit', src: kitUrl.plateLit };
/** round button: a teal face inside a cream piping ring (0.852 of the width); lit = a brighter teal */
const round = {
	key: 'tlBarRound',
	src: kitUrl.round,
	size: [256, 256] as [number, number],
	pad: { l: 2, r: 3, t: 2, b: 3 },
	face: 0.852,
};
const roundLit = { ...round, key: 'tlBarRoundLit', src: kitUrl.roundLit };
/** turbo ON, autoplay running (D12, 12-28): the same painting with a SUNFLOWER face, brighter than the teal of OFF / lit for hover
 * (new-games/tan-lines/art/2026-12-28-bar-states/bar_states.py) */
const roundOn = { ...round, key: 'tlBarRoundOn', src: kitUrl.roundOn };
const roundOnLit = { ...round, key: 'tlBarRoundOnLit', src: kitUrl.roundOnLit };
/** Spin: a flat navy centre (0.668 of the width) inside a coral-and-cream volleyball ring; lit = the centre lifted */
const spin = { key: 'tlBarSpin', src: kitUrl.spin, size: [512, 512] as [number, number], pad: { l: 7, r: 7, t: 5, b: 5 }, face: 0.668 };
const spinLit = { ...spin, key: 'tlBarSpinLit', src: kitUrl.spinLit };
/** the BUY BONUS plate: a WIDE sand plate in a coral frame (opaque rows 194-445 of a 640 canvas; sand field x 22-615,
 * y 218-421). BUY / BONUS on two lines inside the sand field. */
const buy = {
	key: 'tlBarBuy',
	src: kitUrl.buy,
	size: [640, 640] as [number, number],
	pad: { l: 0, r: 0, t: 194, b: 194 },
	label: { x: 22 / 640, y: 218 / 640, w: 594 / 640, h: 204 / 640 },
	lines: 2,
	drawsIcon: false,
	// landscape: as tall as the readout plates (280 wide -> 110 units); portrait: the WIN row's right column
	// (270 wide -> 106 units, 15 clear of WIN)
	width: { wide: 280, tall: 270 },
};
const buyLit = { ...buy, key: 'tlBarBuyLit', src: kitUrl.buyLit };
const icon = (name: string, src: string) => ({ key: `tlBarIcon_${name}`, src }) as KitIcon;

// ── the bar's pop-ups (menu, autoplay): the HUD's net-banner card, painted option tiles and coral START ─────────
const pop = {
	panel: new URL('../../assets/sprites/tanLinesHud/panel.png', import.meta.url).href,
	tile: new URL('../../assets/sprites/tanLinesUi/bar_kit/tile.png', import.meta.url).href,
	tileHover: new URL('../../assets/sprites/tanLinesUi/bar_kit/tile_hover.png', import.meta.url).href,
	tileSel: new URL('../../assets/sprites/tanLinesUi/bar_kit/tile_sel.png', import.meta.url).href,
	cta: new URL('../../assets/sprites/tanLinesUi/bar_kit/cta.png', import.meta.url).href,
	ctaLit: new URL('../../assets/sprites/tanLinesUi/bar_kit/cta_lit.png', import.meta.url).href,
};
/** the pop-up card: white poles with elbow corners, a teal band, coral corner flaps, a SAND field (light: dark words).
 * The corner pieces (elbow + coral flap) reach 117 px in; the first eyelets start at ~145: slice 125. */
const popPanel = { key: 'tlPopPanel', src: pop.panel, size: [1060, 639] as [number, number], pad: NO_PAD, slice: { l: 125, r: 125, t: 125, b: 125 }, field: { l: 84, r: 88, t: 87, b: 86 } };
/** an option tile (navy field, cream rim) / under the pointer (lighter blue) / the selected one (teal field) */
const popTile = { key: 'tlPopTile', src: pop.tile, size: [240, 103] as [number, number], pad: NO_PAD, slice: { l: 33, r: 33, t: 33, b: 33 }, field: { l: 8, r: 8, t: 9, b: 9 } };
const popTileHover = { ...popTile, key: 'tlPopTileHover', src: pop.tileHover };
const popTileSel = { ...popTile, key: 'tlPopTileSel', src: pop.tileSel };
/** START: the coral plate in a cream rim / lit */
const popCta = { key: 'tlPopCta', src: pop.cta, size: [320, 76] as [number, number], pad: NO_PAD, slice: { l: 27, r: 27, t: 27, b: 27 }, field: { l: 3, r: 3, t: 3, b: 4 } };
const popCtaLit = { ...popCta, key: 'tlPopCtaLit', src: pop.ctaLit };
/** the menu's volume sliders: a navy groove and its teal fill in cream rims (round ends 13 px, inside the slice),
 * a volleyball knob; drawn at the slider's height, so k = height / texture height */
const sliderCap = 20;
const sliderTrack = { key: 'tlSliderTrack', src: new URL('../../assets/sprites/tanLinesUi/bar_kit/slider_track.png', import.meta.url).href, size: [761, 40] as [number, number], pad: NO_PAD, slice: { l: sliderCap, r: sliderCap, t: 0, b: 0 }, field: NO_PAD };
const sliderFill = { key: 'tlSliderFill', src: new URL('../../assets/sprites/tanLinesUi/bar_kit/slider_fill.png', import.meta.url).href, size: [761, 40] as [number, number], pad: NO_PAD, slice: { l: sliderCap, r: sliderCap, t: 0, b: 0 }, field: NO_PAD };
const sliderKnob = { key: 'tlSliderKnob', src: new URL('../../assets/sprites/tanLinesUi/bar_kit/slider_knob.png', import.meta.url).href };
/** a teal rod in cream piping with round ends (421x15, horizontal): the replay summary's column rules, turned upright */
const divider = { key: 'tlDivider', src: new URL('../../assets/sprites/tanLinesUi/bar_kit/divider.png', import.meta.url).href, size: [421, 15] as [number, number] };

// palette (the brief's): navy #1d2b4a, sea-glass teal #2fb3a8, coral #f0604d, cream #faf7f0, sunflower #f6c445
const NAVY = 0x1d2b4a;
const CREAM = 0xfaf7f0;
const SUNFLOWER = 0xf6c445;

export const BAR_KIT = {
	console: console_ as KitPlate,
	plate: plate as KitPlate,
	plateLit: plateLit as KitPlate,
	round: round as KitDisc,
	roundLit: roundLit as KitDisc,
	/** ON (sunflower face) / ON under the pointer */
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
		/** the navy mark for the sunflower face (ON / running) */
		autoOn: icon('auto_on', kitUrl.autoOn),
		turbo: icon('turbo', kitUrl.turbo),
		/** the navy mark for the sunflower face (ON / running) */
		turboOn: icon('turbo_on', kitUrl.turboOn),
		/** one turbo tier in this game (uiTheme.turboTiers 1): turbo 2 is never shown, so icon_turbo2 is not loaded */
		turbo2: null as KitIcon,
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
	/** words and marks drawn on the kit: the plates, tiles and Spin's centre are NAVY; the buy plate, the pop-up
	 * card's field and START are light (sand / coral), so their words are navy */
	colors: {
		caption: CREAM, // BALANCE / WIN / BET over a figure
		figure: CREAM,
		winFigure: SUNFLOWER, // the WIN figure while a win shows, on the lit plate
		icon: CREAM, // vector marks on a round button's teal face (only if a painted icon failed to load)
		iconLit: 0xffffff,
		iconMuted: 0x9fc9c4, // a control that cannot act right now: a pale sea-glass, never grey
		onDark: SUNFLOWER,
		onSpin: CREAM, // the autoplay count on Spin's NAVY centre
		onSpinLit: SUNFLOWER,
		onSpinSub: 0x2fb3a8, // the small run size under it, sea-glass teal
		turboBolt: SUNFLOWER,
		buyLabel: NAVY, // BUY / BONUS in navy on the sand plate
		buyLabelLit: 0x101a30,
		// the pop-ups: words on the card's SAND field, on the navy tiles, on the teal selected tile and on coral START
		panelText: NAVY,
		panelSub: 0x3e5478,
		tileText: CREAM,
		tileHoverText: SUNFLOWER,
		tileSelText: NAVY,
		ctaText: NAVY,
	},
};

/** The kit's textures for game/assets.ts (preloaded: the bar is on screen from the first frame). */
export const barKitAssets = Object.fromEntries(
	[console_, plate, plateLit, round, roundLit, roundOn, roundOnLit, spin, spinLit, buy, buyLit, popPanel, popTile, popTileHover, popTileSel, popCta, popCtaLit, sliderTrack, sliderFill, sliderKnob, divider, ...Object.values(BAR_KIT.icons)]
		.filter((s): s is { key: string; src: string } => !!s)
		.map((s) => [s.key, { type: 'sprite' as const, src: s.src, preload: true }]),
) as Record<string, { type: 'sprite'; src: string; preload: boolean }>;
