#!/usr/bin/env node
/**
 * What the layout (src/game/pageLayout.ts) comes to in pixels.
 *
 *   node design/layout_table.mjs            the table: a reel's width, the cabinet's height and the figures' ink at six window sizes
 *   node design/layout_table.mjs --json     the same, and every picture's slot: how large it is on a 1920x1080 page (`shown`), and twice that
 *   node design/layout_table.mjs --art      the sizes of the pictures on the wall, at UNIT px a cell (design/slots/slots.py reads this)
 */
import { execFileSync } from 'node:child_process';
import { registerHooks } from 'node:module';
import path from 'node:path';

registerHooks({
	resolve: (specifier, context, next) => {
		try {
			return next(specifier, context);
		} catch (error) {
			if (!specifier.startsWith('.')) throw error;
			return next(`${specifier}.ts`, context);
		}
	},
});
const ROOT = path.resolve(import.meta.dirname, '..');
const load = (file) => import(path.join(ROOT, 'src', file));
const { FIGURE_INK, growthOf, grownLabel, labelOf, letters, lineLetters, maximumAt, pageLayout, tagOf } = await load('game/pageLayout.ts');
const cabinet = await load('game/cabinet.ts');
const { BOOK, CABINET, DOOR, DOWEL, HINGE, HOLE, KNOB, LABEL, LEG, OUTLINE, RIM, STOOL, TAG, TALL } = cabinet;
const { BLOCK, fileOf, SCENE_ART } = await load('game/sceneArt.ts');
const { fullPage, sheetsOn } = await load('game/fullPage.ts');
const { titlePlates } = await load('game/winTitle.ts');
const { HUD_ART } = await load('game/artMetrics.ts');
const { symbolInfoOf } = await load('game/constants.ts');
const { CARD_SHARE } = await load('game/symbolCards.ts');
const { barBoost } = await load('components/ui/mummyBarGeometry.ts');

/** px of a picture for one cell: twice the largest cell on a 2560 px wide screen */
const UNIT = 400;
const px = (...cells) => cells.map((share) => Math.round(share * UNIT));
/** ... with nothing round it, for the painted edge */
const rimmed = (...cells) => px(...cells.map((share) => share + RIM * 2));
export const art = {
	unit: UNIT,
	/** an empty place, and a little over its line */
	outline: px(1, CABINET.outline + OUTLINE.air),
	/** the frame of a section; an end is thicker by its side */
	frame: px(1, CABINET.frame),
	frame_end: px(1 + CABINET.side, CABINET.frame),
	base: px(1, CABINET.base),
	leg: px(LEG.width, CABINET.legs + LEG.tuck),
	stack: px(1, TALL.full),
	slice: px(1, 0.1),
	door: rimmed(DOOR.width, DOOR.height),
	handle: rimmed(KNOB.radius * 2, KNOB.radius * 2),
	hinge: rimmed(HINGE.leaf.width, HINGE.leaf.height),
	leaf: rimmed(HINGE.loose.width, HINGE.loose.height),
	holes: rimmed(HOLE.radius * 2, HOLE.radius * 2),
	wedge: rimmed(BOOK.width, BOOK.high),
	dowel: px(DOWEL.size, DOWEL.size),
	stool: px(STOOL.width, STOOL.height),
	/** as wide as it gets; it is made narrower to its figure (pageLayout tagOf) */
	tag: rimmed(OUTLINE.width, TAG.figure + TAG.rim * 2),
	label: rimmed(2, LABEL.height),
	/** what moves behind the board */
	scenes: Object.fromEntries(Object.keys(SCENE_ART).map((name) => [name, fileOf(name)])),
	block: BLOCK,
	/** what cabinet_art.py cuts out by */
	cells: { outline: OUTLINE },
};
if (process.argv.includes('--art')) {
	console.log(JSON.stringify(art));
	process.exit(0);
}

const SIZES = [[1440, 900], [1920, 1080], [1280, 800], [390, 844], [844, 390], [320, 568]];
/** the longest a figure gets, over all published books: a number, a stool's tag, a total */
const LONGEST = { number: '21', tag: '1.8×', total: '398,034×' };
const TALLEST = TALL.height + TALL.full;
const round = (value, digits = 1) => Number(value.toFixed(digits));
const rows = SIZES.map(([width, height]) => {
	const canvas = { width, height };
	const page = pageLayout(canvas, 'mg', barBoost(canvas));
	const { cell } = page;
	const ink = (what) => round(letters(page, what) * FIGURE_INK);
	const all = { from: 0, to: 5 };
	const label = labelOf(page, all, LONGEST.total);
	const win = titlePlates(fullPage(canvas));
	return {
		size: `${width}x${height}`,
		kind: page.kind,
		reel: round(cell),
		wall: round(page.lake.height),
		outline: round(cell * CABINET.outline),
		cabinet: round(cell * CABINET.height),
		tallest: round(cell * TALLEST),
		lowest: round(cell * growthOf([1])),
		legs: round(cell * CABINET.legs),
		door: [round(cell * DOOR.width), round(cell * DOOR.height)],
		stool: [round(cell * STOOL.width), round(cell * STOOL.height)],
		tag: Object.values(tagOf(page, 0, LONGEST.tag)).slice(2).map((side) => round(side)),
		label: [round(label.width), round(label.height)],
		/** how much of the wall's height is left over the label: at rest, once it is paid, over the tallest cabinet, and over that one's last total */
		spare: [label, grownLabel(label, LABEL.paid), labelOf(page, all, LONGEST.total, TALLEST)].map((box) => round(box.y - page.lake.y)),
		/** what names the maximum win: px of its letters, beside a total (two rows) and over WIN (one) */
		note: [{ from: 0, to: 5 }, { from: 0, to: 1 }].map((free) => round(maximumAt(page, labelOf(page, { from: 0, to: 1 }, '9,261×'), ['MAX WIN', '25,000×'], { x: width / 2, top: height * 0.8 }, free).letter)),
		ink: { number: ink('number'), total: ink('total'), tag: ink('tag') },
		/** the short lines on the wall: letters, px */
		line: round(lineLetters(page)),
		/** how much of the door's height its number takes */
		share: round((100 * ink('number')) / (cell * DOOR.height), 0),
		lead: page.lead && [round(page.lead.width), round(page.lead.height)],
		/** a tall phone: the lead behind the low wall. Its rail, top and foot; the figure's feet, under it; and all of it that is seen, x and y */
		rail: page.behind && [page.behind.rail.y, page.behind.rail.y + page.behind.rail.height].map((y) => round(y)),
		feet: page.behind && round(page.lead.y + page.lead.height),
		shown: page.behind && [page.behind.shown.x, page.behind.shown.y, page.behind.shown.width, page.behind.shown.height].map((side) => round(side)),
		sheet: [round(win.paper.width), round(win.paper.height)],
		print: [round(win.print.width), round(win.print.height)],
		/** of an amount that has room for its full size: letters, and their ink */
		amount: [round(win.amountH), round(win.amountH * FIGURE_INK)],
	};
});
/**
 * px on a 1920 x 1080 page, measured there: the pictures of the opening card, of a feature's card, and of the feature menu, whole
 * (a card of the menu shows its full width, a switch an upright strip out of it: components/ui/ModalBuyBonus.svelte).
 */
const MEASURED = { 'rules/intro': [255, 150], 'rules/hold': [237, 139], 'rules/big': [237, 139], 'cards/tipoff': [370, 185], 'cards/twologs': [370, 185], cards: [328, 164] };
/** px of a slot's picture on a 1920 x 1080 page, or null: the bar's pictures, the lights and the stretched panel have no one size */
const shownAt1080 = () => {
	const canvas = { width: 1920, height: 1080 };
	const page = pageLayout(canvas, 'hold', barBoost(canvas));
	const { cell } = page;
	const full = fullPage(canvas);
	const win = titlePlates(full);
	const sheet = sheetsOn(canvas, HUD_ART.introHold, false).first;
	const size = (box) => box && [box.width, box.height];
	const lead = Math.max(page.lead.height, full.lead.height);
	const logo = pageLayout(canvas, 'mg', barBoost(canvas)).logo;
	const falling = 104;
	const exact = {
		'board/frame': size(page.frame),
		'jam/area': [cell * 3, cell * 3], 'jam/burst': [cell * 1.3, cell * 1.3],
		'hud/fs_plate': size(page.spins), 'hud/logo': size(logo),
		'win/upper': [win.paper.width, win.paper.height / 2], 'win/lower': [win.paper.width, win.paper.height / 2], 'win/more': [win.paper.width / 2, win.paper.height], 'win/room': [1920, 1080],
	};
	return ({ path: file, w, h }) => {
		const name = file.replace('.webp', '');
		const [folder, what] = name.split('/');
		if (exact[name]) return exact[name];
		const measured = MEASURED[name.replace(/_\d$/, '')] ?? MEASURED[folder];
		if (measured) return measured;
		if (folder === 'lake') return [(w / UNIT) * cell, (h / UNIT) * cell];
		if (folder === 'jam') return [cell * 0.4, cell * 0.4];
		if (folder === 'symbols') return Object.values(symbolInfoOf({ name: what.toUpperCase() }).static.sizeRatios).map((share) => share * cell);
		// an act's canvas is a quarter larger than the resting picture
		if (folder === 'acts') return Object.values(symbolInfoOf({ name: what.split('_')[0].toUpperCase() }).static.sizeRatios).map((share) => share * cell * 1.25);
		if (folder === 'scenes' && what in SCENE_ART) return [SCENE_ART[what].w, SCENE_ART[what].h];
		if (folder === 'cells') return [cell * CARD_SHARE, cell * CARD_SHARE];
		if (folder === 'cast') return [lead / 2, lead];
		if (folder === 'win') return what.startsWith('print') ? [win.print.width, win.print.height] : [falling, falling];
		if (folder === 'fold') return [1920 / 6, 1080];
		if (what.startsWith('low_')) return [1080, 1840];
		if (folder === 'scenes') return what.endsWith('wide') ? [1920, 1080] : [1080, 1920];
		if (name.startsWith('hud/intro') || name === 'hud/outro') return size(sheet);
		return null;
	};
};
if (process.argv.includes('--json')) {
	const shown = shownAt1080();
	const slots = JSON.parse(execFileSync('python3', [path.join(ROOT, 'design/slots/build_slots.py'), 'list'], { encoding: 'utf8' })).map((slot) => {
		const now = shown(slot);
		return { ...slot, shown: now && now.map((side) => round(side)), twice: now && now.map((side) => Math.ceil(side * 2)) };
	});
	console.log(JSON.stringify({ sizes: rows, art, slots }, null, '\t'));
} else {
	for (const row of rows) console.log(`${row.size.padEnd(10)} reel ${String(row.reel).padStart(5)}  cabinet ${String(row.cabinet).padStart(5)} (${row.lowest} to ${row.tallest})  legs ${row.legs}  ink: number ${row.ink.number} (${row.share} % of the door)  total ${row.ink.total}  stool's tag ${row.ink.tag}  a line ${row.line}`);
}
