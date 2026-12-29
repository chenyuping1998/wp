/**
 * THE BET BAR'S KIT — every texture the bar (components/ui/MummyBar.svelte) draws, and every number it needs
 * to draw it, in one table. 2026-12-09 relayout (Stone: 「照相撲猴版型重排＋馬戲團手繪零件」; Hairpin Heat v14's
 * arrangement). The painted circus kit is in since 12-09 evening (design/art-1209/install/build_bar_kit.py).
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

// ── the painted circus kit (12-09 evening): design/art-1209/install/build_bar_kit.py cuts the PNGs and prints every
// number below off them (style frame bar-console-a / readout-plate-a, batch1 round-buttons-b / spin-button-a /
// buy-sign-a / icon-sheet-b). Cropped tight: no pad.
const kitUrl = {
	console: new URL('../../assets/sprites/hypnoUi/bar_kit/console.png', import.meta.url).href,
	plate: new URL('../../assets/sprites/hypnoUi/bar_kit/readout_plate.png', import.meta.url).href,
	plateLit: new URL('../../assets/sprites/hypnoUi/bar_kit/readout_plate_lit.png', import.meta.url).href,
	round: new URL('../../assets/sprites/hypnoUi/bar_kit/round.png', import.meta.url).href,
	roundLit: new URL('../../assets/sprites/hypnoUi/bar_kit/round_lit.png', import.meta.url).href,
	spin: new URL('../../assets/sprites/hypnoUi/bar_kit/spin.png', import.meta.url).href,
	spinLit: new URL('../../assets/sprites/hypnoUi/bar_kit/spin_lit.png', import.meta.url).href,
	buy: new URL('../../assets/sprites/hypnoUi/bar_kit/buy_sign.png', import.meta.url).href,
	buyLit: new URL('../../assets/sprites/hypnoUi/bar_kit/buy_sign_lit.png', import.meta.url).href,
	menu: new URL('../../assets/sprites/hypnoUi/bar_kit/icon_menu.png', import.meta.url).href,
	close: new URL('../../assets/sprites/hypnoUi/bar_kit/icon_close.png', import.meta.url).href,
	minus: new URL('../../assets/sprites/hypnoUi/bar_kit/icon_minus.png', import.meta.url).href,
	plus: new URL('../../assets/sprites/hypnoUi/bar_kit/icon_plus.png', import.meta.url).href,
	auto: new URL('../../assets/sprites/hypnoUi/bar_kit/icon_auto.png', import.meta.url).href,
	turbo: new URL('../../assets/sprites/hypnoUi/bar_kit/icon_turbo.png', import.meta.url).href,
	turbo2: new URL('../../assets/sprites/hypnoUi/bar_kit/icon_turbo2.png', import.meta.url).href,
	info: new URL('../../assets/sprites/hypnoUi/bar_kit/icon_info.png', import.meta.url).href,
	paytable: new URL('../../assets/sprites/hypnoUi/bar_kit/icon_paytable.png', import.meta.url).href,
	settings: new URL('../../assets/sprites/hypnoUi/bar_kit/icon_settings.png', import.meta.url).href,
	sound: new URL('../../assets/sprites/hypnoUi/bar_kit/icon_sound_on.png', import.meta.url).href,
	spinMark: new URL('../../assets/sprites/hypnoUi/bar_kit/icon_spin.png', import.meta.url).href,
};
/** console strip: gold rim, dark red plank, red-and-cream striped end blocks (inside the slice) */
const console_ = {
	key: 'hmBarConsole',
	src: kitUrl.console,
	size: [1385, 200] as [number, number],
	pad: NO_PAD,
	slice: { l: 112, r: 112, t: 38, b: 38 },
	field: { l: 112, r: 112, t: 38, b: 38 },
};
/** readout plate: red band with a gold pinstripe round a cream field (the field's rounded corners inside the slice) */
const plate = {
	key: 'hmBarPlate',
	src: kitUrl.plate,
	size: [1043, 320] as [number, number],
	pad: NO_PAD,
	slice: { l: 80, r: 80, t: 111, b: 85 },
	field: { l: 51, r: 51, t: 82, b: 56 },
};
/** the same plate lit (WIN while a win shows, BET under the pointer): orange-red band, pale gold field */
const plateLit = { ...plate, key: 'hmBarPlateLit', src: kitUrl.plateLit };
/** round button: cream face (0.652 of the width) in a gold bezel and a red ring; lit = light gold face */
const round = {
	key: 'hmBarRound',
	src: kitUrl.round,
	size: [256, 256] as [number, number],
	pad: NO_PAD,
	face: 0.652,
};
const roundLit = { ...round, key: 'hmBarRoundLit', src: kitUrl.roundLit };
/** Spin: red push face (0.575) in a gold bezel and a red-and-cream rosette ring; lit = orange face, gold ring */
const spin = { key: 'hmBarSpin', src: kitUrl.spin, size: [320, 320] as [number, number], pad: NO_PAD, face: 0.575 };
const spinLit = { ...spin, key: 'hmBarSpinLit', src: kitUrl.spinLit };
/** the BUY BONUS sign: red plate, the hypno watch on its chain, BUY / BONUS on the cream lower panel */
const buy = {
	key: 'hmBarBuy',
	src: kitUrl.buy,
	size: [482, 640] as [number, number],
	pad: NO_PAD,
	label: { x: 0.1488, y: 0.6081, w: 0.692, h: 0.2791 },
	lines: 2,
	drawsIcon: false,
	// landscape: 160 wide stands 212 tall (as the 212-square placeholder did); the panel is 59 units tall ≥ the ~52
	// D10 needs. Portrait: 130 wide (173 tall, rising into the empty column right of WIN), so the narrower panel
	// still carries long BUY BONUS words at the placeholder's size
	width: { wide: 160, tall: 130 },
};
const buyLit = { ...buy, key: 'hmBarBuyLit', src: kitUrl.buyLit };
const icon = (name: string, src: string) => ({ key: `hmBarIcon_${name}`, src }) as KitIcon;

// ── the bar's pop-ups (menu, autoplay): the HTML panels' painted kit (game/panelKit.ts, the same PNGs) ────────
const pop = {
	panel: new URL('../../assets/sprites/hypnoUi/panel_kit/popup.png', import.meta.url).href,
	tile: new URL('../../assets/sprites/hypnoUi/panel_kit/tile.png', import.meta.url).href,
	tileSel: new URL('../../assets/sprites/hypnoUi/panel_kit/tile_sel.png', import.meta.url).href,
	cta: new URL('../../assets/sprites/hypnoUi/panel_kit/cta.png', import.meta.url).href,
	ctaLit: new URL('../../assets/sprites/hypnoUi/panel_kit/cta_lit.png', import.meta.url).href,
};
/** the pop-up frame: red-and-gold rails, candy knobs on the corners, a cream field */
const popPanel = { key: 'hmPopPanel', src: pop.panel, size: [640, 409] as [number, number], pad: NO_PAD, slice: { l: 90, r: 90, t: 90, b: 90 }, field: { l: 48, r: 49, t: 61, b: 47 } };
/** an option tile (cream face, red rim) / the selected one (red face, gold rim) */
const popTile = { key: 'hmPopTile', src: pop.tile, size: [240, 92] as [number, number], pad: NO_PAD, slice: { l: 22, r: 24, t: 22, b: 22 }, field: { l: 14, r: 16, t: 14, b: 14 } };
const popTileSel = { ...popTile, key: 'hmPopTileSel', src: pop.tileSel, slice: { l: 25, r: 23, t: 23, b: 24 } };
/** START: the red push button / lit */
const popCta = { key: 'hmPopCta', src: pop.cta, size: [320, 110] as [number, number], pad: NO_PAD, slice: { l: 34, r: 34, t: 32, b: 36 }, field: { l: 16, r: 19, t: 16, b: 17 } };
const popCtaLit = { ...popCta, key: 'hmPopCtaLit', src: pop.ctaLit };

export const BAR_KIT = {
	console: console_ as KitPlate,
	plate: plate as KitPlate,
	plateLit: plateLit as KitPlate,
	round: round as KitDisc,
	roundLit: roundLit as KitDisc,
	spin: spin as KitDisc,
	spinLit: spinLit as KitDisc,
	buy: buy as KitSign,
	buyLit: buyLit as KitSign,
	/** the menu / autoplay pop-ups: frame, option tiles, START (12-09 evening) */
	popPanel: popPanel as KitPlate,
	popTile: popTile as KitPlate,
	popTileSel: popTileSel as KitPlate,
	popCta: popCta as KitPlate,
	popCtaLit: popCtaLit as KitPlate,
	/** painted icons, each drawn across the face ({ key, src }: registered by barKitAssets); null = the bar's vector placeholder */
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
		spin: icon('spin', kitUrl.spinMark),
	},
	/** words and marks drawn on the kit */
	colors: {
		// 12-09 painted kit: words sit on CREAM plates and marks on CREAM faces, so they are dark now
		caption: 0x8a1c1c, // BALANCE / WIN / BET over a figure, on the plate's cream field
		figure: 0x2a1410,
		winFigure: 0xa8201a, // the WIN figure while a win shows, on the lit (pale gold) plate
		icon: 0x3a1a12, // vector marks (turbo 2, ∞) on a round button's cream face
		iconLit: 0x7a1820, // hover / press: dark red on the lit gold face
		iconMuted: 0xb39478, // a control that cannot act right now: warm, never grey
		onDark: 0xffd65a, // words on the dark turbo-on face (the buy sign's ON pill)
		onSpin: 0xfff1d6, // the autoplay count / ∞ on Spin's RED face
		onSpinLit: 0xffe27a,
		onSpinSub: 0xffd65a, // the small run size under it
		turboOnFace: 0x1c0d08, // turbo on: a dark face inside the ring, gold bolt(s)
		turboBolt: 0xffc94a,
		buyLabel: 0x8a1c1c, // BUY / BONUS on the sign's cream panel
		buyLabelLit: 0x7a1820,
		// the menu / autoplay pop-ups: words on the painted frame's CREAM field and tiles (12-09 evening)
		panel: 0x3b1512, // (the buy sign's drawn glyph only: drawsIcon false)
		panelText: 0x2a1410,
		panelSub: 0x6b3a2c,
		tileSel: 0xc8242a, // a menu row under the pointer: its words turn circus red
		tileSelText: 0xfff4dc, // words on the selected (red) tile and on START
		sliderTrack: 0xd9c3a0,
		sliderFill: 0xc8242a,
		sliderKnob: 0xfff4dc,
		sliderKnobRim: 0x8a1c1c,
	},
};

/** The kit's textures for game/assets.ts (preloaded: the bar is on screen from the first frame). */
export const barKitAssets = Object.fromEntries(
	[console_, plate, plateLit, round, roundLit, spin, spinLit, buy, buyLit, popPanel, popTile, popTileSel, popCta, popCtaLit, ...Object.values(BAR_KIT.icons)]
		.filter((s): s is { key: string; src: string } => !!s)
		.map((s) => [s.key, { type: 'sprite' as const, src: s.src, preload: true }]),
) as Record<string, { type: 'sprite'; src: string; preload: boolean }>;

