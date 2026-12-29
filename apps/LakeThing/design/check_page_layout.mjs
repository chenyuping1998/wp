#!/usr/bin/env node
/**
 * Gate: the page's layout (src/game/pageLayout.ts) at every window shape and in every scene.
 *
 *   1. nothing overlaps: the frame, the wall over it, the lead, the logo, the spin count;
 *   2. everything is on the canvas, over the bet bar and off the clock;
 *   3. the wall stands on the frame: its six places are the six reels, and a place is as wide as a cell. The six outlines are always
 *      drawn, whatever stands in front of them, and never a seventh;
 *   4. the board stands still when a feature starts: same cell, same place in all three scenes;
 *   5. what is written can be read, after it has been fitted into its door or its label: no figure under LEAST px, and on a phone or a
 *      desktop the ink of a number on a door and of a total is PHONE px high at the least, NARROW px on a phone 320 px wide. (On a phone that
 *      lies on its side a number is as high as goes on a door that has dropped, NUMBER.most: 19 px at 844x390.) What a stool
 *      pays is a small tag on its seat: TAG.least px, and hanging over with the stool no wider than the outline of its place;
 *   6. the spin count is there in both features, and nowhere else;
 *   7. a big win's sheet: the cabinet is printed in its green field over the fold, the title and the amount are under it, one over the other, on
 *      clean paper. The title is whole on the page in every frame of its landing. The amount, short or as long as they get, in any
 *      currency, has one size from the first figure to the last; however wide the number is on the way it is on one line, on the sheet, and OVER_BAND px
 *      over the band at the foot, breathing and shaken. On a wide page the lead stands before the sheet up to CLEAR of its
 *      width: neither the title nor the amount comes there. And on a desktop an amount has letters of about 220 px (SPEC, art/gate4);
 *   8. the wall is high enough for everything on it (cabinet, label, label once it is paid; the same over the tallest cabinet of TALLER
 *      THAN THE DOOR), over any reels. What names the maximum win always has a place, whatever stands
 *      on the wall, in all sixteen languages and in every window, pop-outs too: beside its label, or on the lower edge of the frame, over WIN.
 *      It is never written smaller than NOTE.least px, and lies on no label, no tag, no figure of the board and not on the bar;
 *   9. the amounts written over the board keep to the board, over every clearing of the dev books;
 *  10. a tall phone: the low wall is in front of the lead from its birch rail down to the foot of the page. Over it he is seen from the waist up,
 *      she from the lower edge of her board. Wherever the two may reach, and in every frame of her coming in, they are clear of the clock, the
 *      logo, the plate and the cabinet's labels. The numbers of the approved picture (art/s5/NOTES.md, 4) are the ones the page has.
 *      The room behind the wall is a tint darker by day, more so in the middle of the night, and not at all at dawn, TALLER THAN THE DOOR;
 *  11. a cabinet's parts add up to its height, on its feet from the frame's edge up. Its number is in the middle of its section, whatever its
 *      door does (game/cabinet.ts): always with its whole height on that door, clear of the knob, the screw holes and the dowels. And a door that
 *      hangs wrongly keeps to its place in every frame of its fall, its jolt back and the blow: no corner of it comes to the frame or to the door
 *      beside it, on long legs as on the short ones of TALLER THAN THE DOOR, and it lies under the dowels;
 *  12. the short lines stand on the wall, over what they are about, and can be read, in all 16 languages. Where one has no room beside a very
 *      long total is written down in TOO_LONG, with the languages and the windows, and printed every time. There is none now.
 *
 *   node design/check_page_layout.mjs [--report | --prove]
 */
import { readFileSync } from 'node:fs';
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
const { BEHIND, buildOf, FIGURE_INK, figureWidth, grownLabel, growthOf, hungWidth, labelOf, labelRoom, letters, LINE, lineBeside, lineLetters, lineOver, lineSize, lineWidth, LOW, maximumAt, NOTE, numberNarrow, pageLayout, seatOf, tagNarrow, tagOf, tagPaid } = await load('game/pageLayout.ts');
const { BLOW, CABINET, cornersOf, DOOR, doorAt, DOWEL, HINGED, HOLE, HUNG, KNOB, LABEL, NUMBER, OUTLINE, STOOL, TAG, TALL, WRONG } = await load('game/cabinet.ts');
const { DROP, offAt } = await load('game/timing/lake.ts');
const { slipsFor, SLIP_SIZE } = await load('game/groupSlips.ts');
const { BOARD_SIZES, VALUE_FIELD } = await load('game/constants.ts');
const { amountAt, amountSize, CLEAR, OVER_BAND, REACH, titleAt, titlePlates, widestOf } = await load('game/winTitle.ts');
const { fullPage } = await load('game/fullPage.ts');
const { LOW_ART, SHEET_ART } = await load('game/artMetrics.ts');
const { comesIn, COMES_IN } = await load('game/timing/features.ts');
const { twoLines } = await load('game/twoLines.ts');
const { FARTHER } = await load('game/palette.ts');
const { barBoost, barGroup, keepOutOf, winSpot } = await load('components/ui/mummyBarGeometry.ts');

const SIZES = [
	[1920, 1080], [1440, 900], [1280, 720], [1366, 768], [1024, 768], [1180, 820], [1112, 834], [2560, 1080], [3440, 1440], [1000, 452], [932, 430], [844, 390], [800, 450], [740, 360], [667, 375], [480, 320], [400, 225], [900, 900],
	[390, 844], [430, 932], [425, 812], [412, 915], [393, 852], [390, 745], [360, 740], [360, 640], [375, 667], [320, 568], [768, 1024], [820, 1180], [600, 800], [600, 960], [800, 900], [360, 840], [320, 800],
];
/** px: a plate's box; of ink: a figure on a door, on a label, on a stool's tag (in a pop-out) */
const LEAST = { plate: 21, number: 9, total: 9, tag: 7 };
/** px of ink a number on the wall has on every phone, tablet and desktop window; only pop-outs smaller than the smallest phone have less */
const PHONE = 19.9;
const NARROW = 16.9;
const SMALLEST_PHONE = [320, 568];
/** the largest a total gets over so many reels: their numbers never go past 21 */
const WIDEST = { 1: '1.8×', 2: '441×', 3: '9,261×', 4: '194,481×', 5: '398,034×', 6: '398,034×' };
const NUMBERS = ['8', '20', '21'];
/** what a big win has to have room for: usual ones, the longest an amount gets, signs before it and after it */
const AMOUNTS = ['$25.00', '$132.00', '$25,000.00', '$1,250,000.00', 'CA$11,111,111.11', 'NT$88,888,888.00', '¥123,456,789.00', '₩987,654,321.00', '123,456,789.00 GC', '25,000.00 SC', '123,456,789.00 CFA', '0.00001 BTC', '12,345.678901 TRUMP'];
/** letter sizes a glyph is wide: static/fonts/JosefinSans-700.ttf. One that is not there is written in another face: as wide as the widest */
const GLYPH = { 0: 0.628, 1: 0.344, 2: 0.583, 3: 0.527, 4: 0.553, 5: 0.518, 6: 0.561, 7: 0.503, 8: 0.532, 9: 0.546, ',': 0.205, '.': 0.172, ' ': 0.325, $: 0.567, '¥': 0.722, '₩': 1.023, N: 0.853, T: 0.586, C: 0.697, A: 0.696, S: 0.583, G: 0.762, F: 0.6, B: 0.647, U: 0.756, M: 0.948, P: 0.636, R: 0.686 };
const wideIs = (text) => [...text].reduce((sum, glyph) => sum + (GLYPH[glyph] ?? 1.03), 0);
/** ... on its way there: every place of it comes in with its narrowest figure, and with its widest */
const onItsWay = (text) => {
	const figures = text.replace(/[^\d.,]/g, '');
	const [whole, rest = ''] = figures.split('.');
	return whole.replaceAll(',', '').split('').flatMap((_, n, all) => ['1', '0'].map((figure) => {
		const short = `1${figure.repeat(all.length - 1 - n)}`.replace(/\B(?=(\d{3})+$)/g, ',');
		return text.replace(figures, rest ? `${short}.${rest.replace(/\d/g, figure)}` : short);
	}));
};
const TAGS = ['0.2×', '0.9×', '1.8×'];
/** degrees a stool hangs over at the most, when it leans to a gap (game/lakeShow.svelte.ts) */
const LEANS = STOOL.lean + Number(readFileSync(path.join(ROOT, 'src/game/lakeShow.svelte.ts'), 'utf8').match(/STOOL_LEANS = ([\d.]+)/)[1]);
/** the approved picture of a tall phone, px: [x0, x1, y0, y1], and how high the man would be if all of him were seen */
const APPROVED = {
	'390x844': { rail: [0, 390, 250.5, 259.4], man: [8, 125.9, 37.4, 250.5], whole: 373.2, logo: [157.2, 356.7, 112.5, 187.4] },
	'320x568': { rail: [0, 320, 117.3, 124.7], man: [8, 52.2, 37.4, 117.3], whole: 139.9, logo: [103.8, 266.4, 52.9, 113.9] },
};
const copy = JSON.parse(readFileSync(path.join(ROOT, 'src/game/lakeCopy.json'), 'utf8'));
/** the short lines, as the wall writes them (components/LakeRow.svelte) */
const linesOf = (key) => Object.entries(copy).map(([lang, texts]) => [lang, twoLines(texts[key]).join('\n')]);
/** what names the maximum win, as its two rows (components/LakeRow.svelte `maximum`) */
const maximumIn = readFileSync(path.join(ROOT, 'src/game/i18nText.ts'), 'utf8').match(/introMaxWin: \{([\s\S]*?)\}×',?\n\t\}/)[1];
const MAXIMUM = [...maximumIn.matchAll(/(\w\w): '(.+?) \{max/g)].map(([, lang, words]) => [lang, [words, '25,000×']]);
/** everything that can stand on the wall: the runs of reels that are open, for every way six of them can be open or not */
const WALLS = Array.from({ length: 64 }, (_, open) => {
	const runs = [];
	for (let reel = 0; reel < 6; reel++) if (open & (1 << reel)) runs.at(-1)?.to === reel - 1 ? (runs.at(-1).to = reel) : runs.push({ from: reel, to: reel });
	return runs;
}).filter((runs) => runs.some(({ from, to }) => to > from));
/** the box the bar is laid out in (packages/utils-layout createLayout, mainLayoutStandard) */
const standardBox = ({ width, height }) => {
	const [w, h] = width / height >= 1.3 ? [1920, 1080] : width / height <= 0.8 ? [1080, 1920] : [1920, 1920];
	return { width: w, height: h, scale: Math.min(width / w, height / h) };
};
/** the lowest ink of a number on a cell of the board, in cells from its top (components/SymbolValue.svelte) */
const VALUE_FOOT = Math.max(...Object.values(VALUE_FIELD).map(({ y, size }) => 0.5 + y + (size * FIGURE_INK) / 2));
/** px a line has to have on a phone */
const LINE_LEAST = 11.5;
/** cells: how far a corner of a door stays from the frame, over the usual legs and over those of TALLER THAN THE DOOR (art/s8/NOTES.md) */
const OVER_FRAME = { usual: 0.04, low: 0.0095 };
/** the longest totals a line stands beside: from 25,000× on the maximum win is named there instead (LakeRow `capped`) */
const BESIDE = { 2: '441×', 3: '9,261×', 4: '9,999×', 5: '9,999×', 6: '9,999×' };
const BESIDE_LONGEST = { 4: '24,999×', 5: '24,999×', 6: '24,999×' };
/**
 * "all one cabinet" in the languages where it is too long for the room beside a total, by phone (`fi: ['740x360']`): smaller than LINE_LEAST
 * there, or not written at all. `usual`: beside a total of four figures; `long`: of five. None: since the words were shortened all
 * sixteen have room everywhere. A `usual` one is made shorter; a `long` one may be written down here (it is not written then, and what it
 * says is seen without it: the stools have just turned into a cabinet). The letters are not made smaller for it.
 */
const TOO_LONG = { usual: {}, long: {} };
/** the numbers that make the cabinet of TALLER THAN THE DOOR as high as it gets */
const TALLEST = growthOf([1, 1, 1, 21, 1, 1]);
const rowSource = readFileSync(path.join(ROOT, 'src/components/LakeRow.svelte'), 'utf8');
const roomSource = readFileSync(path.join(ROOT, 'src/components/Background.svelte'), 'utf8');
const SCENES = ['mg', 'hold', 'big'];
const right = (box) => box.x + box.width;
const low = (box) => box.y + box.height;
const clearings = Object.entries(JSON.parse(readFileSync(path.join(ROOT, 'src/dev/devBooks.json'), 'utf8'))).flatMap(([name, books]) => books.flatMap(({ state }) => state.flatMap((event) => (event.type === 'winInfo' ? [[name, event.wins]] : []))));

const check = ({ layout = pageLayout, landing = titleAt, slips = slipsFor, note = maximumAt, label = labelOf, size = letters, tagAt = tagOf, plateOf = titlePlates, sizeOf = amountSize, widest = widestOf, sumAt = amountAt, source = rowSource, build = buildOf, narrowOf = numberNarrow, hang = doorAt, jolts = null, blow = BLOW, over = lineOver, near = lineBeside, low: lowWall = LOW_ART, enter = comesIn, joined = linesOf('row.joined'), exceptions = TOO_LONG, farther = FARTHER, room = roomSource } = {}) => {
	const problems = [];
	const [day, night, dawn] = ['mg', 'hold', 'big'].map((scene) => [16, 8, 0].reduce((sum, bits) => sum + ((farther[scene] >> bits) & 255) / 765, 0));
	if (dawn !== 1) problems.push(`TALLER THAN THE DOOR: the wall behind the low one is taken down to ${(dawn * 100).toFixed(0)} % of its light`);
	if (!(night < day && day < 1)) problems.push(`the wall behind the low one has ${(day * 100).toFixed(0)} % of its light by day and ${(night * 100).toFixed(0)} % at night`);
	const tints = [...room.matchAll(/\btint=\{([^}]*)\}/g)].map(([, how]) => how).sort();
	if (!/const tintOf = \(scene: Scene\) => \(behind \? FARTHER\[scene\] : 0xffffff\);/.test(room) || tints.join() !== "tintOf('big'),tintOf('big'),tintOf('big'),tintOf(scene),tintOf(scene)") problems.push(`components/Background.svelte: not every room has its own tint: ${tints.join(', ')}`);
	const report = [];
	/** `total language window` -> px, for all that did not come to LINE_LEAST */
	const misfits = new Map();
	/** px of the smallest name of the maximum win, and how often it stood on the wall (2 rows) and over WIN (1) */
	let told = '';
	const tightest = { note: Infinity, 1: 0, 2: 0 };
	const want = (ok, what) => ok || problems.push(what);
	const outlines = source.match(/\{#each props\.seats as seat, reel \(reel\)\}((?:(?!\{\/each\})[\s\S])*key="lkLake_outline"(?:(?!\{\/each\})[\s\S])*)\{\/each\}/)?.[1];
	want(outlines && !/\{#if|visible=/.test(outlines) && source.match(/lkLake_outline"/g).length === 1, 'components/LakeRow.svelte: the outlines are not one for every seat, always');
	for (const [name, parts, height] of [['a cabinet', build(), CABINET.height], ['the cabinet of TALLER THAN THE DOOR at 1', build(growthOf([1])), TALL.height], ['... at its tallest', build(TALLEST), TALLEST], ['... pressed down for its last total', build(CABINET.height), CABINET.height]]) {
		want(Math.abs(parts.height - height) < 1e-6 && Math.abs(parts.legs + parts.base + parts.stack + parts.frame + parts.top - height) < 1e-6, `${name}: its parts are ${(parts.legs + parts.base + parts.stack + parts.frame + parts.top).toFixed(3)} cells high, not ${height.toFixed(3)}`);
		want(parts.legs >= 0.079 && parts.stack >= -1e-6 && parts.stack <= TALL.full + 1e-6 && Math.abs(parts.number - parts.foot - parts.frame / 2) < 1e-6 && parts.frame >= DOOR.height, `${name}: its door, its number or its legs are not where they belong`);
	}
	want(source.indexOf('<LakeDoor') > 0 && source.indexOf('<LakeDoor') < source.indexOf('key="lkLake_dowel"') && source.indexOf('key="lkLake_dowel"') < source.indexOf("fontSize={letterOf('number')}"), 'components/LakeRow.svelte: the doors, the dowels and the numbers do not lie on each other in this order');
	for (const low of [false, true]) {
		const { number: middle, frame, top } = build(low ? TALL.height : null);
		/** how far the doors over these reels reach at the most, to either side of the middle of their sections */
		const reach = WRONG.map((wrong) => {
			const back = wrong === 'shut' ? 0 : (jolts ?? HUNG[wrong].jolts);
			const offs = wrong === 'shut' ? [0] : [0, 1 - back, ...[0, 1, 2].flatMap((tier) => Array.from({ length: 60 }, (_, n) => offAt((n / 59) * (DROP.fall[tier] + DROP.jolt[tier]), tier, back)))];
			const spots = offs.flatMap((off) => [0, 0.5, 1].flatMap((u) => cornersOf(hang(wrong, off, low), 1 + (off > 0 ? blow.wrong : blow.shut) * u)));
			const [least, most] = [Math.min(...spots.map(({ y }) => y)) - (wrong === 'shut' ? 0 : DOOR.thick), Math.max(...spots.map(({ y }) => y))];
			const it = `a door that hangs ${wrong}${low ? ' over short legs' : ''}`;
			want(middle + least >= (low ? OVER_FRAME.low : OVER_FRAME.usual), `${it} comes down to ${(middle + least).toFixed(3)} cells over the frame`);
			want(most <= frame / 2 + top - 0.005, `${it} reaches over the cabinet's top`);
			return [Math.min(...spots.map(({ x }) => x)), Math.max(...spots.map(({ x }) => x))];
		}).map(([a, b], reel) => (HINGED[reel] > 0 ? [a, b] : [-b, -a]));
		for (let reel = 0; reel < 5; reel++) want(reach[reel][1] <= reach[reel + 1][0] + 1 - 0.02 && reach[reel][1] < 0.6 && reach[reel + 1][0] > -0.6, `the doors over reels ${reel + 1} and ${reel + 2}${low ? ', short legs,' : ''} come to each other's place`);
		for (const wrong of new Set(WRONG)) {
			const { x, y, angle, size: s } = hang(wrong, 1, low);
			const [sin, cos] = [Math.sin((angle * Math.PI) / 180), Math.cos((angle * Math.PI) / 180)];
			const half = { x: (wrong === 'shut' ? NUMBER.wide : NUMBER.narrow) / 2, y: NUMBER.most / 2 };
			/** the ink of a number, seen from the door */
			const seen = [-1, 1].flatMap((u) => [-1, 1].map((v) => [u * half.x - x, v * half.y - y])).map(([a, b]) => [(a * cos + b * sin) / s, (b * cos - a * sin) / s]);
			const out = Math.max(...seen.map(([u, v]) => Math.max(Math.abs(u) - DOOR.width / 2, Math.abs(v) - DOOR.height / 2)));
			want(out <= 0.035, `a number does not stand on a door that hangs ${wrong}${low ? ' over short legs' : ''}: ${out.toFixed(3)} cells of it are beside that`);
			const { knob = KNOB, holes = [] } = HUNG[wrong] ?? {};
			for (const [what, u, v, r] of [['the knob', knob.x, knob.y, KNOB.radius], ...holes.map((hole) => ['a screw hole', HOLE.x, hole, HOLE.radius])]) {
				const at = { x: x + u * cos - v * sin, y: y + u * sin + v * cos };
				want(Math.hypot(Math.max(0, Math.abs(at.x) - half.x), Math.max(0, Math.abs(at.y) - NUMBER.high / 2)) >= r - 0.012, `a number lies on ${what} of a door that hangs ${wrong}${low ? ' over short legs' : ''}`);
			}
		}
	}
	want(NUMBER.wide / 2 + DOWEL.size / 2 <= 0.5, 'a number runs into the dowels beside it');
	/** px of ink that are left of `text` where only `room` px are for it */
	const inkOf = (text, letter, room) => letter * FIGURE_INK * Math.min(1, room / figureWidth(text, letter, 0));
	for (const [width, height] of SIZES) {
		const canvas = { width, height };
		const pages = Object.fromEntries(SCENES.map((scene) => [scene, layout(canvas, scene, barBoost(canvas))]));
		const base = pages.mg;
		for (const scene of SCENES) {
			const page = pages[scene];
			const where = `${width}x${height} ${scene}`;
			const things = Object.entries({ frame: page.frame, wall: page.lake, lead: page.behind?.shown ?? page.lead, logo: page.logo, spins: page.spins }).filter(([, box]) => box);
			const foot = page.barTop ?? height - 440 * Math.min(width / 1080, height / 1920);
			for (const [n, [name, box]] of things.entries()) {
				want(box.width > 0 && box.height > 0, `${where}: ${name} has no size`);
				want(box.x >= -0.5 && box.y >= -0.5 && right(box) <= width + 0.5, `${where}: ${name} leaves the page`);
				want(low(box) <= foot + 0.5, `${where}: ${name} reaches ${(low(box) - foot).toFixed(0)} px into the bet bar`);
				// the clock stands in the corner: 76 px wide at 24 px, with the game's name beside it 300
				const clock = { right: 20 + ((page.clock.name ? 300 : 76) * page.clock.font) / 24, bottom: page.clock.bottom };
				want(box.x >= clock.right - 0.5 || box.y >= clock.bottom - 0.5, `${where}: ${name} stands on the clock`);
				for (const [other, b] of things.slice(n + 1)) {
					const w = Math.min(right(box), right(b)) - Math.max(box.x, b.x);
					const h = Math.min(low(box), low(b)) - Math.max(box.y, b.y);
					want(w <= 0.5 || h <= 0.5, `${where}: ${name} and ${other} overlap by ${w.toFixed(0)}x${h.toFixed(0)}`);
				}
			}
			const { lake, reels, cell, frame } = page;
			want(Math.abs(low(lake) - frame.y) < 0.5 && Math.abs(lake.x - reels.x) < 0.5, `${where}: the wall does not stand on the board`);
			for (const reel of [0, 5]) want(Math.abs(seatOf(page, reel).x - (reels.x + reel * cell)) < 0.5 && Math.abs(seatOf(page, reel).width - cell) < 0.01, `${where}: the place over reel ${reel + 1} is not over it`);
			want(!!page.behind === (page.kind === 'column'), `${where}: there is a low wall, or none, where there should not be`);
			if (page.behind) {
				const { rail, shown, room, lift } = page.behind;
				const { lead } = page;
				const plate = page.logo ?? page.spins ?? { x: width };
				want(Math.abs(rail.x) < 0.01 && Math.abs(rail.width - width) < 0.01 && Math.abs(low(rail) - (lake.y - LOW.gap * cell)) < 0.01 && Math.abs(rail.height - LOW.rail * cell) < 0.01, `${where}: the rail is not right over the wall's own top, across the page`);
				const wallFoot = rail.y + (width * lowWall.h) / lowWall.w;
				want(wallFoot >= height - 0.01, `${where}: the low wall ends ${(height - wallFoot).toFixed(0)} px over the foot of the page`);
				want(Math.abs(low(shown) - rail.y) < 0.01 && low(lead) >= low(rail) && low(lead) <= wallFoot, `${where}: the lead's feet are not behind the low wall`);
				want(shown.height >= 70 && shown.height / lead.height >= (scene === 'mg' ? 0.57 : 0.71) && shown.height / lead.height <= (scene === 'mg' ? 0.573 : 0.73), `${where}: ${(shown.height / lead.height).toFixed(2)} of the lead's height are seen, ${shown.height.toFixed(0)} px`);
				const clear = (box) => box.x >= -0.01 && box.y >= page.clock.bottom + 3.9 && right(box) <= plate.x - 5.9 && low(box) <= rail.y + 0.01;
				want(clear(room), `${where}: the lead's room reaches to the clock, the ${page.logo ? 'logo' : 'plate'} or the labels`);
				// ... with as far as their clips reach, which design/check_cast_room.mjs holds them to
				const { acts } = BEHIND[scene === 'mg' ? 'host' : 'neighbour'];
				want(shown.x - lead.height * acts.left >= room.x - 0.01 && shown.y - lift >= room.y - 0.01 && right(shown) + lead.height * acts.right <= right(room), `${where}: the lead does not fit into its room`);
				want(scene === 'mg' ? lift === 0 : lift > 0, `${where}: the board has nowhere to come down from`);
				if (scene !== 'mg') for (const tier of [0, 1, 2]) {
					const ends = COMES_IN.walk[tier] + COMES_IN.down[tier] + COMES_IN.rests[tier];
					for (let at = 0; at <= ends + 0.1; at += 1 / 60) {
						const { away, up } = enter(at, tier);
						const now = { ...shown, x: shown.x - away * right(shown), y: shown.y - up * lift };
						want(now.y >= room.y - 0.01 && right(now) <= right(room) && low(now) <= rail.y + 0.01, `${where}: the neighbour is not in her room ${at.toFixed(2)} s after she sets out`);
					}
					const [first, last] = [enter(0, tier), enter(ends, tier)];
					want(first.away >= 1 && first.up === 1 && last.away === 0 && last.up === 0 && last.knock === 0, `${where}: the neighbour does not come in from outside, or does not come to rest`);
				}
				const approved = scene === 'mg' && APPROVED[`${width}x${height}`];
				if (approved) for (const [name, box] of [['rail', rail], ['man', shown], ['logo', page.logo]]) {
					const off = Math.max(...[box.x, right(box), box.y, low(box)].map((v, n) => Math.abs(v - approved[name][n])));
					want(off <= 0.1, `${where}: the ${name} is ${off.toFixed(1)} px from where the approved picture has it`);
				}
				want(!approved || Math.abs(lead.height - approved.whole) <= 0.2, `${where}: the man is ${lead.height.toFixed(1)} px high`);
			}
			want(Math.abs(cell - base.cell) < 1e-6 && ['x', 'y', 'width', 'height'].every((side) => Math.abs(frame[side] - base.frame[side]) < 1e-6 && Math.abs(lake[side] - base.lake[side]) < 1e-6), `${where}: the board moves when the feature starts`);
			want(!!page.spins === (scene !== 'mg'), `${where}: the spin count is not this scene's`);
			if (page.spins) want(page.spins.height >= LEAST.plate, `${where}: the spin count is ${page.spins.height.toFixed(0)} px high`);

			const phone = Math.min(width, height) >= SMALLEST_PHONE[0] && Math.max(width, height) >= SMALLEST_PHONE[1];
			const leastOf = (what) => (phone ? (width === SMALLEST_PHONE[0] ? NARROW : PHONE) : LEAST[what]);
			for (const number of NUMBERS) {
				const ink = size(page, 'number') * FIGURE_INK;
				want(ink >= Math.min(leastOf('number'), Math.max(NARROW, NUMBER.most * cell - 0.01)), `${where}: ${number} on a door is ${ink.toFixed(1)} px high`);
				want(ink <= NUMBER.most * cell + 0.01, `${where}: ${number} does not stand on its door`);
				for (let reel = 0; reel < 6; reel++) want(narrowOf(page, reel, number) >= (phone ? 0.64 : 0.5), `${where}: ${number} over reel ${reel + 1} is written ${narrowOf(page, reel, number).toFixed(2)} as wide as it is`);
			}
			const wordsAre = lineLetters(page);
			want(wordsAre >= (phone ? 11.9 : 6), `${where}: a line on the wall is written in ${wordsAre.toFixed(1)} px`);
			/** px the letters of a line have on their slip */
			const written = (box, words) => {
				const letter = lineSize(page, box);
				const air = LINE.air * letter;
				return letter * Math.min(1, (box.width - air) / (lineWidth(words, letter) - air));
			};
			for (const [key, stool] of [['row.again', false], ['row.stool', true]]) for (const [lang, words] of linesOf(key)) for (let reel = 0; reel < 6; reel++) for (const away of stool ? [-1, 0, 1] : [0]) {
				const box = over(page, reel, words, stool, away);
				const it = `${where}: "${words.replace('\n', ' ')}" (${lang}) over reel ${reel + 1}`;
				want(box.x >= lake.x - 0.5 && right(box) <= right(lake) + 0.5 && box.y >= lake.y - 0.5, `${it} leaves the wall`);
				want(low(box) <= low(lake) - CABINET.outline * cell + 0.5, `${it} lies on what stands under it`);
				want(!phone || written(box, words) >= LINE_LEAST, `${it} is written in ${written(box, words).toFixed(1)} px`);
				want(lineSize(page, box) >= (phone ? 11.9 : 6) && box.height >= lineSize(page, box) * LINE.low - 0.01, `${it} has paper for ${lineSize(page, box).toFixed(1)} px`);
				want(box.width <= cell * (stool ? 2.2 : 1.1) + 0.5, `${it} is ${box.width.toFixed(0)} px wide`);
			}
			for (const text of TAGS) for (const reel of [0, 3]) {
				const tag = tagAt(page, reel, text);
				const ink = size(page, 'tag') * FIGURE_INK;
				const narrow = tagNarrow(page, tag, text);
				want(ink >= (phone ? TAG.least - 0.05 : LEAST.tag), `${where}: a stool's tag is written in ${ink.toFixed(1)} px`);
				want(tag.height >= ink * 1.15 && narrow >= (phone ? 0.78 : 0.6), `${where}: ${text} on a stool's tag is written ${narrow.toFixed(2)} as wide as it is`);
				const wide = [['', hungWidth(tag, STOOL.lean)], [' once it is paid', hungWidth(tag, STOOL.lean) * tagPaid(page, tag)]];
				for (const [when, w] of wide) want(w <= OUTLINE.width * cell + 0.01, `${where}: a stool's tag is ${(w / cell).toFixed(3)} cells wide${when}, more than the outline of its place`);
				want(hungWidth(tag, LEANS) <= (OUTLINE.width + OUTLINE.lip * 2) * cell, `${where}: a stool's tag reaches out of its place when the stool leans to a gap`);
				// turned round its own middle, as the seat hangs over
				const high = tag.height * Math.cos((STOOL.lean * Math.PI) / 180) + tag.width * Math.sin((STOOL.lean * Math.PI) / 180);
				const lowest = low(lake) - (tag.y + tag.height / 2 + high / 2);
				want(Math.abs(tag.x + tag.width / 2 - (lake.x + (reel + 0.5) * cell)) < 0.01 && Math.abs(lowest - TAG.foot * cell) < 0.01 && TAG.foot < STOOL.height && lowest + high <= CABINET.outline * cell, `${where}: a stool's tag is not stuck on the seat of its stool`);
			}
			for (let from = 0; from < 5; from++) for (let to = from + 1; to < 6; to++) {
				const reelsAre = `${where}: the total of reels ${from + 1} to ${to + 1}`;
				const text = WIDEST[to - from + 1];
				const box = label(page, { from, to }, text);
				const paid = grownLabel(box, LABEL.paid);
				const ink = inkOf(text, size(page, 'total'), labelRoom(page, box));
				want(ink >= leastOf('total'), `${reelsAre} is written in ${ink.toFixed(1)} px`);
				want(paid.y >= lake.y - 0.5, `${reelsAre} is higher than the wall by ${(lake.y - paid.y).toFixed(1)} px`);
				want(paid.x >= -0.5 && right(paid) <= width + 0.5, `${reelsAre} is cut off by the edge of the page`);
				want(low(box) <= low(lake) - build().number * cell - (size(page, 'number') * FIGURE_INK) / 2, `${reelsAre} lies on the numbers`);
				// a cabinet that has just come together says so beside its label
				const span = to - from + 1;
				for (const [lang, words] of joined) for (const [what, total] of [['usual', BESIDE[span]], ['long', BESIDE_LONGEST[span]]]) {
					if (!total) continue;
					const beside = label(page, { from, to }, total);
					const grown = grownLabel(beside, LABEL.paid);
					const about = near(page, beside, words);
					want(!about || (about.y >= lake.y - 0.5 && about.height >= wordsAre * LINE.low - 0.01), `${reelsAre}: the paper of the line beside it is ${((about?.height ?? 0) / wordsAre).toFixed(2)} letters high`);
					want(!about || (about.x >= lake.x - 0.5 && right(about) <= right(lake) + 0.5 && (about.x >= right(grown) - 0.01 || right(about) <= grown.x + 0.01)), `${reelsAre}: the line beside it leaves the wall or lies on it`);
					const px = about ? written(about, words) : 0;
					const key = `${what} ${lang} ${width}x${height}`;
					if (phone && px < LINE_LEAST) misfits.set(key, Math.min(px, misfits.get(key) ?? Infinity));
				}
				for (const reel of [from - 2, to + 2]) {
					if (reel < 0 || reel > 5) continue;
					const beside = near(page, box, joined.find(([lang]) => lang === 'en')[1], { from: reel < from ? from - 1 : 0, to: reel > to ? to + 1 : 5 }, { from: 0, to: 5 });
					const tag = grownLabel(tagAt(page, reel, '0.9×'), TAG.paid);
					want(!phone || beside || text.length > 6 || width / height > 1.9, `${reelsAre} has no room for a line when a stool stands beside it`);
					want(!beside || (beside.y >= lake.y - 0.5 && beside.height >= wordsAre * LINE.low - 0.01 && (low(beside) <= tag.y + 0.5 || beside.x >= right(tag) - 0.5 || right(beside) <= tag.x + 0.5)), `${reelsAre}: the line beside it lies on a stool's tag or leaves the wall`);
				}
				want(paid.x >= lake.x + from * cell - cell * 0.12 && right(paid) <= lake.x + (to + 1) * cell + cell * 0.12, `${reelsAre} reaches over the next place`);
			}
			// what names the maximum win: beside any cabinet of any wall (a short total can be more than what is left as well), in every language
			const wins = [scene === 'mg' ? 'base' : 'fg', 'replay'].map((mode) => winSpot(canvas, standardBox(canvas), barGroup(canvas, standardBox(canvas), mode, mode === 'replay', keepOutOf(page, standardBox(canvas).scale))));
			const clash = (a, b) => a.x < right(b) - 0.01 && right(a) > b.x + 0.01 && a.y < low(b) - 0.01 && low(a) > b.y + 0.01;
			const heights = scene === 'big' ? [TALLEST, Math.min(TALLEST, CABINET.height)] : [CABINET.height];
			const same = told;
			told = JSON.stringify([lake, cell, page.lead, wins, heights]);
			// (a feature that has the wall and the bar of the main game: said already)
			for (const wall of same === told ? [] : scene === 'big' ? [[{ from: 0, to: 5 }]] : WALLS) for (const [n, own] of wall.entries()) {
				if (own.to === own.from) continue;
				const [before, after] = [wall[n - 1], wall[n + 1]];
				const [left, next] = [wall.slice(0, n).findLast(({ from, to }) => to > from), wall.slice(n + 1).find(({ from, to }) => to > from)];
				const free = { from: before ? before.to + 1 : 0, to: after ? after.from - 1 : 5 };
				const clear = { from: left ? left.to + 1 : 0, to: next ? next.from - 1 : 5 };
				for (const up of heights) for (const text of [WIDEST[own.to - own.from + 1], '4×']) {
					const total = label(page, own, text, up);
					const others = wall.filter((one) => one !== own).map(({ from, to }) => (to > from ? grownLabel(label(page, { from, to }, WIDEST[to - from + 1]), LABEL.paid) : grownLabel(tagAt(page, from, '0.9×'), TAG.paid)));
					const paid = grownLabel(total, LABEL.paid);
					const foot = low(lake) - build(up).number * cell - (size(page, 'number') * FIGURE_INK) / 2;
					for (const [lang, rows] of MAXIMUM) for (const win of wins) {
						const { box, rows: on, letter } = note(page, total, rows, win, free, clear);
						const hold = (ok, what) => ok || want(false, `${where}: what names the maximum win (${lang}) beside ${text} over reels ${own.from + 1} to ${own.to + 1}${others.length ? ` and ${others.length} more` : ''} ${what}`);
						const air = LINE.air * letter;
						const px = letter * Math.min(1, (box.width - air) / (lineWidth(rows.join(on === 2 ? '\n' : ' '), letter) - air));
						tightest.note = Math.min(tightest.note, px);
						tightest[on]++;
						hold(px >= NOTE.least - 0.01, `is written in ${px.toFixed(1)} px`);
						hold(box.height >= letter * (on === 2 ? LINE.low : NOTE.high) - 0.01, 'has paper for less than its letters');
						hold(!clash(box, paid), 'lies on their total');
						hold(!others.some((other) => clash(box, other)), 'lies on what stands beside them');
						if (on === 2) hold(box.x >= lake.x - 0.5 && right(box) <= right(lake) + 0.5 && box.y >= lake.y - 0.5 && low(box) <= foot, 'leaves the wall');
						else hold(box.x >= 0 && right(box) <= width && low(box) <= win.top && box.y >= low(reels) - (1 - VALUE_FOOT) * cell && !(page.lead && !page.behind && clash(box, page.lead)), "lies on the board's figures, on the bar or on the lead, or leaves the page");
					}
				}
			}
			if (scene === 'big') {
				// while it grows, and once it is paid: it has been pressed down by then
				for (const [what, box] of [['running', label(page, { from: 0, to: 5 }, WIDEST[6], TALLEST)], ['last', grownLabel(label(page, { from: 0, to: 5 }, WIDEST[6], Math.min(TALLEST, CABINET.height)), LABEL.paid)]])
					want(box.y >= lake.y - 0.5, `${where}: the ${what} total of the tallest cabinet is higher than the wall by ${(lake.y - box.y).toFixed(1)} px`);
			}
		}
		const show = (box) => (box ? `${box.width.toFixed(0)}x${box.height.toFixed(0)}` : '-');
		report.push(`${`${width}x${height}`.padEnd(10)} ${base.kind.padEnd(7)} cell ${base.cell.toFixed(1).padStart(5)}  wall ${show(base.lake).padEnd(9)} lead ${show(base.behind?.shown ?? base.lead).padEnd(8)} logo ${show(base.logo).padEnd(8)} spins ${show(pages.hold.spins).padEnd(8)} a number ${(letters(base, 'number') * FIGURE_INK).toFixed(1)} px, a tag ${(letters(base, 'tag') * FIGURE_INK).toFixed(1)} px`);
		if (base.behind) {
			const reach = (page) => ((right(page.behind.room) - right(page.behind.shown)) / page.lead.height).toFixed(3);
			report.push(`${''.padEnd(10)} rail at ${base.behind.rail.y.toFixed(1)}, of their heights free on the right: he ${reach(base)}, she ${reach(pages.hold)}; over them ${((base.behind.shown.y - base.behind.room.y) / base.lead.height).toFixed(3)}, ${(pages.hold.behind.lift / pages.hold.lead.height).toFixed(3)}`);
		}

		const plates = plateOf(fullPage(canvas));
		const { paper, print, from } = plates;
		const half = paper.height / 2;
		const band = plates.y + half * SHEET_ART.band;
		const { field } = SHEET_ART;
		const sheet = `${width}x${height}: a big win's`;
		want(paper.x >= -0.5 && paper.y >= -0.5 && right(paper) <= width + 0.5 && low(paper) <= height + 0.5, `${sheet} sheet leaves the page`);
		want(print.x >= paper.x + field.side * half - 0.5 && right(print) <= right(paper) - field.side * half + 0.5 && print.y >= paper.y + field.top * half - 0.5 && low(print) <= paper.y + field.foot * half + 0.5, `${sheet} print is not in its green field`);
		want(print.height >= height * 0.12, `${sheet} print is ${print.height.toFixed(0)} px high`);
		if (width > height) want(from >= width * CLEAR - 0.5, `${sheet} title may come to ${((from / width) * 100).toFixed(0)} % of the page, where the lead stands`);
		// at its largest, once it has landed: its marks under the fold, its letters over the amount
		const { capital, marked, amount: figures } = REACH;
		const large = plates.titleH * Math.max(...Array.from({ length: 200 }, (_, n) => landing(plates, canvas, { since: 9, power: 5, t: n / 50 }).scale));
		want(plates.titleY - marked.up * large >= 0, `${sheet} title is on the print, over the fold`);
		want(plates.width <= paper.width * 0.95, `${sheet} title is wider than its sheet`);
		const still = { x: 0, y: 0 };
		for (const text of AMOUNTS) {
			const letters = sizeOf(plates, wideIs(widest(text)), wideIs(text));
			const breath = Array.from({ length: 80 }, (_, n) => sumAt(plates, { t: n / 60, done: true, shake: still }));
			const [least, most] = [Math.min(...breath.map(({ scale }) => scale)), Math.max(...breath.map(({ scale }) => scale))];
			const it = `${sheet} amount, ${text},`;
			want(least >= 1, `${it} is smaller once it is all there than while it was counted`);
			for (const [on, scale] of [...onItsWay(text).map((on) => [on, 1]), [text, most]]) {
				const reach = (wideIs(on) * letters * scale) / 2;
				// the shake of the hardest landing
				for (const { x } of [still, landing(plates, canvas, { since: 0.02, power: 5, t: 1 }).shake]) {
					want(plates.x - Math.abs(x) - reach >= paper.x && plates.x + Math.abs(x) + reach <= right(paper), `${it} goes ${Math.max(paper.x - plates.x + Math.abs(x) + reach, plates.x + Math.abs(x) + reach - right(paper)).toFixed(0)} px over the sides of its sheet at ${on}`);
					if (width > height) want(plates.x - Math.abs(x) - reach >= width * CLEAR - 0.5, `${it} begins at ${(((plates.x - Math.abs(x) - reach) / width) * 100).toFixed(0)} % of the page at ${on}, where the lead stands`);
				}
			}
			for (const { scale, y } of breath) {
				want(plates.y + y + figures.down * letters * scale <= band - OVER_BAND + 0.01, `${it} is ${(band - plates.y - y - figures.down * letters * scale).toFixed(1)} px over the band at the sheet's foot`);
				want(y - figures.up * letters * scale >= plates.titleY + capital.down * large, `${it} is written on the title`);
			}
			for (let frame = 0; frame <= 45; frame++) {
				const { y, scale } = sumAt(plates, { t: 1, done: false, shake: landing(plates, canvas, { since: frame / 60, power: 5, t: 1 + frame / 60 }).shake });
				want(plates.y + y + figures.down * letters * scale <= band, `${it} is shaken onto the band`);
			}
			if (text === '$132.00') {
				report.push(`${''.padEnd(10)} a big win's title ${plates.titleH.toFixed(1)} px, an amount up to ${plates.amountH.toFixed(1)}: ${text} ${letters.toFixed(1)}, ¥123,456,789.00 ${sizeOf(plates, wideIs(widest('¥123,456,789.00')), 0).toFixed(1)}`);
				if (width === 1440 && height === 900) want(letters >= 205 && letters <= 235, `${it} has letters of ${letters.toFixed(0)} px, not about 220`);
			}
		}
		for (let power = 1; power <= 5; power++) for (let frame = 0; frame <= 90; frame++) {
			const at = landing(plates, canvas, { since: frame / 60, power, t: 3 + frame / 60 });
			const x = plates.x + at.shake.x + at.x;
			const y = plates.y + at.shake.y + plates.titleY + at.y;
			const box = { x: (plates.width * at.scale) / 2, y: (plates.titleH * at.scale) / 2 };
			const spare = Math.min(x - box.x - from, width - x - box.x, y - box.y, height - y - box.y);
			if (spare < -0.05) {
				problems.push(`${width}x${height}: title ${power} of a big win is ${(-spare).toFixed(0)} px off the page ${(frame / 60).toFixed(2)} s after it came`);
				break;
			}
		}
	}
	// what has no room is written down, and nothing else is
	const known = new Set(Object.entries(exceptions).flatMap(([what, langs]) => Object.entries(langs).flatMap(([lang, windows]) => windows.map((window) => `${what} ${lang} ${window}`))));
	for (const [key, px] of misfits) want(known.has(key), `"all one cabinet", ${key}: ${px ? `written in ${px.toFixed(1)} px` : 'no room for it'}, and not in TOO_LONG`);
	for (const key of known) want(misfits.has(key), `TOO_LONG: ${key} has room`);
	for (const [name, wins] of clearings) {
		const placed = slips(wins.filter(({ win }) => win > 0).map(({ positions, win }) => ({ cells: positions, text: `$${(win / 100).toFixed(2)}` })));
		placed.forEach((slip, n) => {
			want(slip.x - slip.width / 2 >= -1 && slip.x + slip.width / 2 <= BOARD_SIZES.width + 1 && slip.y - SLIP_SIZE / 2 >= -1 && slip.y + SLIP_SIZE / 2 <= BOARD_SIZES.height + 1, `${name}: an amount leaves the board`);
			for (const other of placed.slice(n + 1)) want(Math.abs(slip.x - other.x) >= (slip.width + other.width) / 2 - 1 || Math.abs(slip.y - other.y) >= SLIP_SIZE - 1, `${name}: two amounts on top of each other`);
		});
	}
	return { problems: [...new Set(problems)], report, misfits, tightest };
};

if (process.argv.includes('--prove')) {
	const changed = (change) => ({ layout: (...args) => {
		const page = structuredClone(pageLayout(...args));
		change(page, args[1]);
		return page;
	} });
	/** what named the maximum win before: as wide as the room up to the next thing on the wall, its letters as small as that made them */
	const beside = (page, box, free = { from: 0, to: 5 }, wide = page.cell * 1.7) => {
		const paid = grownLabel(box, LABEL.paid);
		const gap = page.cell * 0.04;
		const rooms = [paid.x - page.lake.x - free.from * page.cell, page.lake.x + (free.to + 1) * page.cell - right(paid)];
		const width = Math.min(wide, free.from || free.to < 5 ? Math.max(...rooms) - gap : wide);
		return { rows: 2, letter: box.height / LINE.low, box: { x: rooms[1] >= rooms[0] - 0.5 ? right(paid) + gap : paid.x - gap - width, y: box.y, width, height: box.height } };
	};
	const CASES = [
		['the wall stands a tenth of a cell higher', changed((page) => (page.lake.y -= page.cell * 0.1)), /does not stand on the board/],
		['the board a twentieth larger', changed(({ frame }) => ((frame.width *= 1.05), (frame.height *= 1.05))), /overlap|bet bar|leaves/],
		['the board gives way to the plates of a feature', changed((page, scene) => scene === 'big' && (page.frame.x -= 4)), /the board moves/],
		['a seat narrower than its reel', changed((page) => (page.lake.x += page.cell * 0.05)), /does not stand on|not over it/],
		['the lead a tenth higher than its place', changed(({ lead, behind }) => lead && !behind && ((lead.y -= lead.height * 0.4), (lead.height *= 1.4), (lead.width *= 1.4))), /lead/],
		['no spin count in a feature', changed((page) => (page.spins = null)), /not this scene's/],
		['a cell a sixth smaller, and the numbers with it', { size: (page, what) => letters(page, what) * 0.84 }, /on a door is/],
		['numbers larger than a door that has dropped', { size: (page, what) => letters(page, what) * (what === 'number' ? 1.15 : 1) }, /does not stand on its door/],
		["a stool's tag as small as it was", { size: (page, what) => (what === 'tag' ? (page.cell * 0.2) / FIGURE_INK : letters(page, what)) }, /a stool's tag is written/],
		['... and as wide as it likes', { tagAt: (page, reel, text) => { const tag = tagOf(page, reel, text); return { ...tag, x: tag.x - page.cell * 0.05, width: tag.width + page.cell * 0.1 }; } }, /cells wide, more than the outline/],
		['... so narrow that its figure is squeezed', { tagAt: (page, reel, text) => { const tag = tagOf(page, reel, text); return { ...tag, x: tag.x + tag.width * 0.1, width: tag.width * 0.8 }; } }, /as wide as it is/],
		['... in the middle of its place, where it was', { tagAt: (page, reel, text) => ({ ...tagOf(page, reel, text), y: tagOf(page, reel, text).y - page.cell * 0.3 }) }, /not stuck on the seat/],
		['20 px on every phone, the narrowest too, taken for 17', { size: (page, what) => Math.min(letters(page, what), 17 / FIGURE_INK) }, /390x844.* on a door is 17/],
		['the narrowest phone under its 17', { size: (page, what) => letters(page, what) * (page.least < 20 ? 0.97 : 1) }, /320x568.* on a door is/],
		['a wall as low as it was', changed((page) => ((page.lake.y += page.cell * 0.2), (page.lake.height -= page.cell * 0.2))), /higher than the wall/],
		['a last total over a cabinet that was not pressed down', { label: (page, span, text, up) => labelOf(page, span, text, up === CABINET.height && page.spins && span.to - span.from === 5 ? TALLEST : up) }, /the last total of the tallest cabinet is higher/],
		['a running total as large as a paid one', { label: (page, span, text, up) => (up === TALLEST ? grownLabel(labelOf(page, span, text, up), LABEL.paid) : labelOf(page, span, text, up)) }, /the running total of the tallest cabinet is higher/],
		['the rail a tenth of a cell lower', changed((page) => page.behind && (page.behind.rail.y += page.cell * 0.1)), /the rail is not right over/],
		['the logo of a tall phone as large as it was', changed((page) => page.behind && page.logo && ((page.logo.x -= page.logo.width * 0.125), (page.logo.width *= 1.25), (page.logo.y -= page.logo.height * 0.125), (page.logo.height *= 1.25))), /reaches to the clock, the logo/],
		['... or moved a little', changed((page) => page.behind && page.logo && (page.logo.y += 1)), /390x844.*the logo is 1.0 px from where/],
		['the neighbour as large as the man', changed((page) => page.behind && page.spins && ((page.behind.shown.width *= 1.33), (page.behind.shown.y -= page.behind.shown.height * 0.33), (page.behind.shown.height *= 1.33), (page.lead.height *= 1.33))), /does not fit into its room/],
		['the man out on the floor in front of the wall', changed((page) => page.behind && (page.lead.y -= page.lead.height * 0.429)), /feet are not behind the low wall/],
		['one tint for all the rooms behind the low wall', { farther: { mg: 0xd6d6d6, hold: 0xd6d6d6, big: 0xd6d6d6 } }, /TALLER THAN THE DOOR: the wall behind the low one is taken down to 84 %/],
		["... the night's for the things in the room at dawn", { room: roomSource.replace("tint={tintOf('big')} {down}", 'tint={FARTHER.hold} {down}') }, /not every room has its own tint/],
		['a low wall that ends under the board', { low: { ...LOW_ART, h: 1100 } }, /px over the foot of the page/],
		['the neighbour comes in with a leap', { enter: (at, tier) => ({ ...comesIn(at, tier), up: comesIn(at, tier).up * 2 }) }, /not in her room/],
		['... and stops half way', { enter: (at, tier) => ({ ...comesIn(at, tier), away: Math.max(0.5, comesIn(at, tier).away) }) }, /does not come to rest/],
		["a cabinet's legs under the frame's edge", { build: (height) => ({ ...buildOf(height), legs: 0 }) }, /its parts are|are not where they belong/],
		['a slice too many under the door', { build: (height) => (height === TALLEST ? { ...buildOf(height), stack: TALL.full + TALL.slice } : buildOf(height)) }, /its parts are/],
		['the maximum win squeezed in between two cabinets, as it was', { note: (page, box, rows, win, free) => beside(page, box, free) }, /what names the maximum win \(ru\).* is written in [5-9]\.\d px/],
		["... at its full size there, over the next one's label", { note: (page, box, rows) => ({ ...beside(page, box, undefined, lineWidth(rows.join('\n'), 12)), letter: 12 }) }, /lies on what stands beside them/],
		['... and over WIN a third of a cell too high, on the numbers of the board', { note: (page, box, rows, win, ...on) => { const slip = maximumAt(page, box, rows, win, ...on); return slip.rows === 1 ? { ...slip, box: { ...slip.box, y: slip.box.y - page.cell * 0.34 } } : slip; } }, /lies on the board's figures/],
		['... with the size a phone has in a pop-out too: none', { note: (page, box, rows, win, ...on) => { const slip = maximumAt(page, box, rows, win, ...on); return { ...slip, letter: Math.min(slip.letter, page.cell * 0.26) }; } }, /400x225.*is written in 7\.\d px/],
		['a label a fifth of a cell higher', { label: (page, ...at) => ({ ...labelOf(page, ...at), y: labelOf(page, ...at).y - page.cell * 0.2 }) }, /is higher than the wall/],
		['a label over the numbers', { label: (page, ...at) => ({ ...labelOf(page, ...at), y: labelOf(page, ...at).y + page.cell * 0.3 }) }, /lies on the numbers/],
		['the maximum win on its total', { note: (page, box, ...on) => { const slip = maximumAt(page, box, ...on); return { ...slip, rows: 2, box: { ...slip.box, x: box.x, y: box.y } }; } }, /lies on their total/],
		['... always on the right of it', { note: (page, box, rows) => ({ rows: 2, letter: 12, box: { x: right(grownLabel(box, LABEL.paid)) + 1, y: box.y, width: lineWidth(rows.join('\n'), 12), height: 12 * LINE.high } }) }, /leaves the wall/],
		['20 on a door that hangs, half as narrow', { narrowOf: (...at) => numberNarrow(...at) * 0.7 }, /as wide as it is/],
		['the third door turned round at its full size', { hang: (wrong, ...at) => ({ ...doorAt(wrong, ...at), size: 1 }) }, /hangs cross comes down to|come to each other's place/],
		['a door that is thrown back too far the other way as it lands', { hang: (wrong, off, low) => doorAt(wrong, off > 0.99 || off === 0 ? off : 2 - off, low) }, /comes down to/],
		['TALLER THAN THE DOOR with the doors of the main game', { hang: (wrong, off) => doorAt(wrong, off) }, /over short legs comes down to/],
		['a door that is knocked forward by the blow as far as its number', { blow: { shut: 0.16, wrong: 0.16 } }, /comes down to|come to each other's place/],
		['the fifth door turned back upright, as it was put in', { hang: (wrong, off, low) => (wrong === 'fell' ? { ...doorAt(wrong, off, low), y: doorAt(wrong, off, low).y - 0.08 } : doorAt(wrong, off, low)) }, /hangs fell.* (comes down|are beside)/],
		['the doors in front of the dowels', { source: rowSource.replace('key="lkLake_dowel"', '').replace('<LakeDoor', '<Sprite key="lkLake_dowel" /><LakeDoor') }, /do not lie on each other/],
		['a line on the wall a fifth of a cell lower', { over: (page, ...at) => ({ ...lineOver(page, ...at), y: lineOver(page, ...at).y + page.cell * 0.2 }) }, /lies on what stands under it/],
		['a line on paper as high as the label beside it', { near: (page, box, ...rest) => { const line = lineBeside(page, box, ...rest); return line && { ...line, y: box.y, height: box.height }; } }, /the paper of the line beside it/],
		['every letter as wide as a Latin capital: a Chinese line in half the room', { over: (page, reel, words, ...at) => lineOver(page, reel, /\p{Script=Han}/u.test(words) ? words.replace(/\p{Script=Han}/gu, 'I') : words, ...at) }, /\(zh\) over reel/],
		['a language too many in the list of those without room', { exceptions: { ...TOO_LONG, usual: { ...TOO_LONG.usual, zh: ['390x844'] } } }, /TOO_LONG: usual zh 390x844 has room/],
		['... and one too few: the Finnish words as they were', { joined: linesOf('row.joined').map(([lang, words]) => [lang, lang === 'fi' ? 'KAIKKI YHTÄ\nKAAPPIA' : words]) }, /usual fi 740x360: .*not in TOO_LONG/],
		['... on paper a fifth lower than its letters', { over: (page, ...at) => ({ ...lineOver(page, ...at), height: lineOver(page, ...at).height * 0.8 }) }, /has paper for/],
		['... and as wide as three places', { over: (page, ...at) => ({ ...lineOver(page, ...at), width: page.cell * 3 }) }, /leaves the wall|px wide/],
		['an outline that goes when something stands on it', { source: rowSource.replace('<Sprite key="lkLake_outline" ', '<Sprite key="lkLake_outline" visible={seat.value === 0} ') }, /one for every seat/],
		['a seventh outline', { source: `${rowSource}<Sprite key="lkLake_outline" />` }, /one for every seat/],
		["a big win's amount as small as it was", { plateOf: (page) => ({ ...titlePlates(page), amountH: titlePlates(page).amountH * 0.54 }) }, /1440x900: .*letters of 1\d\d px, not about 220/],
		['... and half as large again', { plateOf: (page) => ({ ...titlePlates(page), amountH: titlePlates(page).amountH * 1.5, amountW: Infinity }) }, /over the band|written on the title/],
		['every amount at its full size, however long it is', { sizeOf: ({ amountH }) => amountH }, /¥123,456,789\.00, goes \d+ px over the sides of its sheet/],
		['... or as large as its last figures leave room for: narrower ones than those on its way', { widest: (text) => text }, /CA\$11,111,111\.11, goes \d+ px over the sides of its sheet at CA\$10,000,000\.00/],
		['... with no room left for its breath', { sizeOf: ({ amountW, amountH }, ems) => Math.min(amountH, (amountW * 1.075) / ems) }, /goes \d+ px over the sides/],
		['the band under it forgotten: in the middle of all that is left of the sheet', { plateOf: (page) => { const plates = titlePlates(page); return { ...plates, amountY: (plates.titleY + plates.titleH / 2 + plates.paper.height / 2) / 2 }; }, sumAt: ({ amountY }, { t, done, shake }) => ({ scale: done ? 1.04 + 0.03 * Math.sin(t * 5) : 1, y: amountY + shake.y }) }, /over the band at the sheet's foot/],
		['the amount shaken as far down as the title', { sumAt: (plates, { t, done, shake }) => ({ ...amountAt(plates, { t, done, shake }), y: plates.amountY + shake.y * 1.2 }) }, /shaken onto the band/],
		["a big win's title on its print", { plateOf: (page) => ({ ...titlePlates(page), titleY: 0 }) }, /title is on the print/],
		['... and the print down on the title', { plateOf: (page) => { const plates = titlePlates(page); return { ...plates, print: { ...plates.print, y: plates.print.y + plates.titleH } }; } }, /print is not in its green field/],
		["a big win's title up to the lead's face", { plateOf: (page) => ({ ...titlePlates(page), from: page.words.x * 0.7 }) }, /title may come to/],
		["a big win's sheet over the whole page, and an amount as wide", { plateOf: (page) => { const plates = titlePlates(page); return { ...plates, amountW: page.words.width * 1.25, paper: { ...plates.paper, x: 0, width: page.words.x + page.words.width } }; } }, /begins at \d+ % of the page/],
		['a title that lands from twice its size where it stands', { landing: (plates, canvas, at) => ({ ...titleAt(plates, canvas, at), x: 0, y: 0, scale: 1 + Math.max(0, 1 - at.since / 0.4) }) }, /off the page/],
		['amounts in the middle of their cells, whoever else is there', { slips: (list) => slipsFor(list).map((slip) => ({ ...slip, x: BOARD_SIZES.width / 2, y: BOARD_SIZES.height / 2 })) }, /on top of each other/],
	];
	let missed = 0;
	for (const [name, how, by] of CASES) {
		const seen = check(how).problems.find((problem) => by.test(problem));
		console.log(`${seen ? 'noticed' : 'MISSED '}  ${name}: ${seen ?? '-'}`);
		if (!seen) missed++;
	}
	process.exit(missed ? 1 : 0);
}
const { problems, report, misfits, tightest } = check();
if (process.argv.includes('--report')) console.log(report.join('\n'));
console.log(`  the maximum win: ${tightest.note.toFixed(1)} px at the least; ${tightest[2]} times beside its total, ${tightest[1]} times over WIN`);
const listed = Map.groupBy([...misfits], ([key]) => key.split(' ').slice(0, 2).join(' '));
for (const [what, ones] of listed) console.log(`  no room for "all one cabinet" beside a total of ${what.startsWith('long') ? 'five' : 'four'} figures: ${what.split(' ')[1]}  ${ones.map(([key, px]) => `${key.split(' ')[2]} ${px ? `${px.toFixed(1)} px` : 'not written'}`).join(', ')}`);
if (process.argv.includes('--too-long')) {
	const table = {};
	for (const key of misfits.keys()) {
		const [what, lang, window] = key.split(' ');
		((table[what] ??= {})[lang] ??= []).push(window);
	}
	console.log(JSON.stringify(table));
}
if (problems.length) {
	console.error(`check_page_layout: ${problems.length} problem(s)\n  ${problems.slice(0, 40).join('\n  ')}`);
	process.exit(1);
}
console.log(`check_page_layout: ${SIZES.length} window sizes, three scenes each, ${clearings.length} clearings: nothing overlaps, the wall stands on its reels, every figure can be read, the board never moves. OK`);
