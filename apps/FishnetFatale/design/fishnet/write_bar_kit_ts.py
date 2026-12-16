"""Write src/game/barKit.ts's kit section from static/assets/sprites/fishnetUi/bar_kit/kit_numbers.json
(design/fishnet/build_bar_kit.py measures them). Run after build_bar_kit.py:

    /Applications/anaconda3/bin/python3 design/fishnet/build_bar_kit.py && /Applications/anaconda3/bin/python3 design/fishnet/write_bar_kit_ts.py

Only the part between `const NO_PAD` and `/** The kit's textures for game/assets.ts` is rewritten (the types above
and barKitAssets below are the bar's, unchanged from Hypno 12-09).
"""
import json
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
N = json.loads((APP / 'static/assets/sprites/fishnetUi/bar_kit/kit_numbers.json').read_text())
P = APP / 'src/game/barKit.ts'
s = P.read_text()
head_end = s.index('const NO_PAD: Inset')
tail_start = s.index("/** The kit's textures for game/assets.ts")
header = s[:head_end]
OLD_HEAD = """to draw it, in one table. 2026-12-09 relayout (Stone: 「照相撲猴版型重排＋馬戲團手繪零件」; Hairpin Heat v14's
 * arrangement). The painted circus kit is in since 12-09 evening (design/art-1209/install/build_bar_kit.py)."""
NEW_HEAD = """to draw it, in one table. Fishnet Fatale 12-13: the bar is Hypno Monkey 12-09's port of Sumo Monkey / Hairpin
 * Heat v14's arrangement; the kit is the show's own chrome-and-navy parts (batch C). design/fishnet/build_bar_kit.py
 * cuts them and measures every number below (fishnetUi/bar_kit/kit_numbers.json); write_bar_kit_ts.py writes them here."""
header = header.replace(OLD_HEAD, NEW_HEAD)


def ins(d):
    return '{ l: %d, r: %d, t: %d, b: %d }' % (d['l'], d['r'], d['t'], d['b'])


def url(name):
    return f"new URL('../../assets/sprites/fishnetUi/bar_kit/{name}.webp', import.meta.url).href"


c, pl, sp, rd, by = N['console'], N['plate'], N['spin'], N['round'], N['buy']
pp, pt, pc, sl = N['popPanel'], N['popTile'], N['popCta'], N['slider']
L = by['label']
body = f"""const NO_PAD: Inset = {{ l: 0, r: 0, t: 0, b: 0 }};

// ── the show's kit (12-13): batch C bar-console-a, cell-plates-a, spin-and-plate-a, buy-tag-b, ui-icons-b,
// option-controls-a, modal-frame-a, panel-a. Cropped tight: no pad.
const kitUrl = {{
	console: {url('console')},
	plate: {url('readout_plate')},
	plateLit: {url('readout_plate_lit')},
	round: {url('round')},
	roundLit: {url('round_lit')},
	roundOn: {url('round_on')},
	roundOnLit: {url('round_on_lit')},
	spin: {url('spin')},
	spinLit: {url('spin_lit')},
	buy: {url('buy_tag')},
	buyLit: {url('buy_tag_lit')},
	menu: {url('icon_menu')},
	close: {url('icon_close')},
	minus: {url('icon_minus')},
	plus: {url('icon_plus')},
	auto: {url('icon_auto')},
	turbo: {url('icon_turbo')},
	turbo2: {url('icon_turbo2')},
	info: {url('icon_info')},
	paytable: {url('icon_paytable')},
	settings: {url('icon_settings')},
	sound: {url('icon_sound_on')},
	music: {url('icon_music')},
	spinMark: {url('icon_spin')},
}};
/** console strip: a chrome pill round a navy enamel strip with a turquoise inner line (the round end caps inside the slice) */
const console_ = {{
	key: 'fnBarConsole',
	src: kitUrl.console,
	size: [{c['size'][0]}, {c['size'][1]}] as [number, number],
	pad: NO_PAD,
	slice: {ins(c['slice'])},
	field: {ins(c['field'])},
}};
/** readout plate: a navy inset panel in a thin chrome rim (rest) */
const plate = {{
	key: 'fnBarPlate',
	src: kitUrl.plate,
	size: [{pl['size'][0]}, {pl['size'][1]}] as [number, number],
	pad: NO_PAD,
	slice: {ins(pl['slice'])},
	field: {ins(pl['field'])},
}};
/** the same plate lit (WIN while a win shows, BET under the pointer): brighter rim, turquoise inner line (painted) */
const plateLit = {{ ...plate, key: 'fnBarPlateLit', src: kitUrl.plateLit }};
/** round button: a navy enamel face ({rd['face']} of the width) in a chrome rim; lit = the face lifted to a lighter blue */
const round = {{
	key: 'fnBarRound',
	src: kitUrl.round,
	size: [256, 256] as [number, number],
	pad: NO_PAD,
	face: {rd['face']},
}};
const roundLit = {{ ...round, key: 'fnBarRoundLit', src: kitUrl.roundLit }};
/** turbo ON: the same painting with its navy face sunk dark / lit for hover (build_bar_kit.py round_on; was a code circle) */
const roundOn = {{ ...round, key: 'fnBarRoundOn', src: kitUrl.roundOn }};
const roundOnLit = {{ ...round, key: 'fnBarRoundOnLit', src: kitUrl.roundOnLit }};
/** Spin: a turquoise enamel face ({sp['face']}) in a thick chrome rim, its painted arrows lifted into icons.spin; lit = brighter face */
const spin = {{ key: 'fnBarSpin', src: kitUrl.spin, size: [320, 320] as [number, number], pad: NO_PAD, face: {sp['face']} }};
const spinLit = {{ ...spin, key: 'fnBarSpinLit', src: kitUrl.spinLit }};
/** the BUY BONUS tag: a coral show ticket on a chrome chain, a chrome starburst at its top; BUY / BONUS below the star */
const buy = {{
	key: 'fnBarBuy',
	src: kitUrl.buy,
	size: [{by['size'][0]}, {by['size'][1]}] as [number, number],
	pad: NO_PAD,
	label: {{ x: {L['x']}, y: {L['y']}, w: {L['w']}, h: {L['h']} }},
	lines: 2,
	drawsIcon: false,
	// the tag is tall and narrow (with its chain): 140 wide in landscape keeps the label band ({L['w']} of the width)
	// about Hypno's 110 units for long BUY BONUS words; portrait 130 wide as Hypno
	width: {{ wide: 140, tall: 130 }},
}};
const buyLit = {{ ...buy, key: 'fnBarBuyLit', src: kitUrl.buyLit }};
const icon = (name: string, src: string) => ({{ key: `fnBarIcon_${{name}}`, src }}) as KitIcon;

// ── the bar's pop-ups (menu, autoplay): the show's window frame, option tiles and coral buttons ─────────────────
const pop = {{
	panel: {url('popup')},
	tile: {url('tile')},
	tileSel: {url('tile_sel')},
	cta: {url('cta')},
	ctaLit: {url('cta_lit')},
}};
/** the pop-up frame: chrome band, turquoise sequin trim, chrome starbursts on the corners, a navy field */
const popPanel = {{ key: 'fnPopPanel', src: pop.panel, size: [{pp['size'][0]}, {pp['size'][1]}] as [number, number], pad: NO_PAD, slice: {ins(pp['slice'])}, field: {ins(pp['field'])} }};
/** an option tile (navy face, chrome rim) / the selected one (turquoise face) */
const popTile = {{ key: 'fnPopTile', src: pop.tile, size: [{pt['size'][0]}, {pt['size'][1]}] as [number, number], pad: NO_PAD, slice: {ins(pt['slice'])}, field: {ins(pt['field'])} }};
const popTileSel = {{ ...popTile, key: 'fnPopTileSel', src: pop.tileSel }};
/** START: the coral button / lit */
const popCta = {{ key: 'fnPopCta', src: pop.cta, size: [{pc['size'][0]}, {pc['size'][1]}] as [number, number], pad: NO_PAD, slice: {ins(pc['slice'])}, field: {ins(pc['field'])} }};
const popCtaLit = {{ ...popCta, key: 'fnPopCtaLit', src: pop.ctaLit }};
/** the menu's volume sliders: a navy groove and its turquoise fill in chrome rims (round ends inside the slice), a
 * chrome knob with a rhinestone; drawn at the slider's height, so k = height / texture height */
const sliderCap = {sl["track"][1] // 2};
const sliderTrack = {{ key: 'fnSliderTrack', src: {url('slider_track')}, size: [{sl['track'][0]}, {sl['track'][1]}] as [number, number], pad: NO_PAD, slice: {{ l: sliderCap, r: sliderCap, t: 0, b: 0 }}, field: NO_PAD }};
const sliderFill = {{ key: 'fnSliderFill', src: {url('slider_fill')}, size: [{sl['fill'][0]}, {sl['fill'][1]}] as [number, number], pad: NO_PAD, slice: {{ l: sliderCap, r: sliderCap, t: 0, b: 0 }}, field: NO_PAD }};
const sliderKnob = {{ key: 'fnSliderKnob', src: {url('slider_knob')} }};
/** a chrome rod with round ends (421x20, horizontal): the replay summary's column rules, turned upright (12-13; were code lines) */
const divider = {{ key: 'fnDivider', src: {url('divider')}, size: [421, 20] as [number, number] }};

export const BAR_KIT = {{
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
	slider: {{ track: sliderTrack as KitPlate, fill: sliderFill as KitPlate, knob: sliderKnob }},
	/** the replay summary's column rules (MummyBar) */
	divider,
	/** painted icons, each drawn across the face ({{ key, src }}: registered by barKitAssets) */
	icons: {{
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
	}},
	/** words and marks drawn on the kit: the plates and faces are NAVY enamel, so words are light */
	colors: {{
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
	}},
}};

"""
P.write_text(header + body + s[tail_start:])
print('barKit.ts: kit section written from kit_numbers.json')
