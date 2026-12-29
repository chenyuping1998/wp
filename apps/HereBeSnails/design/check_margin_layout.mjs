#!/usr/bin/env node
/**
 * Gate: the page's layout (src/game/marginLayout.ts) at every window shape and in every scene.
 *
 *   1. at the sizes the design was drawn for, cells and beasts are as large as it says;
 *   2. nothing overlaps: the frame, six beasts, the lead, the logo, the plates, GILT TRIP's ladder or strip. The strokes for
 *      the fallen may stand in the air over the two bosses' heads, inside the top fifth of their places;
 *   3. everything is on the canvas and over the bet bar;
 *   4. a beast, with all it ever does (design/cast_reach.json), never comes over the board, another beast, anybody's health or
 *      the edge of the page. Walking in is not counted;
 *   5. the lead, by sort of what it does (castRigs.ts `still`, `often`, `rare`; design/cast_rig.mjs SORTS says which clip is which):
 *      still   whole on the page, and 3 px or more clear of the board's frame;
 *      often   whole on the page; over no more than the outer 0.6 of the frame's band;
 *      rare    the same, but the edge of the window may cut 2 % of its height off it;
 *      never nearer to a symbol than 2 px. Upright a beast is at its right instead of the frame: nothing the lead does touches
 *      one that only breathes, and the edge may cut its work, too, by 2 %. And it is no smaller than LEAST says;
 *   6. what a boss holds out (three sizes of it) covers neither the logo, a plate, the board, anybody's health nor face, nor
 *      any other part of another beast (in a window where it could not be read otherwise: its side);
 *   7. the board stands still when a feature starts: same cell, same place in all three scenes;
 *   8. a figure beside a beast is at least 13 px, upright 12, or it is not there at all: what a boss's next mark pays, over its
 *      crown, and the health a beast has left, which stays within its own bar and off the health in it. The health a hit took is
 *      clear of what the fallen one owes, wherever there is room for both;
 *   9. while the quill strikes the whole hand and the end of its sleeve are on the page, and where the sleeve stops is not. STRUCK
 *      OUT is clear of the beast, of the number over it, of the board and of the last 8 px of the page, all the way down;
 *  10. a group of a real book draws together where no amount hides it;
 *  11. the plate of a big win is whole on the page in every frame of its landing, at every title, and off the lead's face;
 *  12. what is printed on the page that turns stands on its paper, clear of the vine down its edge, and is large enough to read.
 *
 *   node design/check_margin_layout.mjs [--report | --prove]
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
const { pageLayout, blastOf, bossSign, healthLine, nearOf, TALLY_SLIP } = await import(path.join(ROOT, 'src/game/marginLayout.ts'));
const { beastPlace, FLAG, placeOn, SLIP } = await import(path.join(ROOT, 'src/game/beastBox.ts'));
const quill = await import(path.join(ROOT, 'src/game/quillPlan.ts'));
const { titleAt, titlePlates } = await import(path.join(ROOT, 'src/game/winTitle.ts'));
const { fullPage } = await import(path.join(ROOT, 'src/game/fullPage.ts'));
const { printsOn } = await import(path.join(ROOT, 'src/game/leafShape.ts'));
const { HUD_ART, LEAF_ART } = await import(path.join(ROOT, 'src/game/artMetrics.ts'));
const { CAST_APART, CAST_BEASTS, CAST_RIGS } = await import(path.join(ROOT, 'src/game/castRigs.ts'));

/** [width, height, cell, beast width, beast height] */
const DRAWN = [
	[1920, 1080, 159, 163, 247], [1440, 900, 124, 113, 193], [1024, 768, 88, 80, 137], [844, 390, 57, 90, 89], [400, 225, 31, 37, 49],
	[390, 844, 51, 92, 95], [375, 667, 49, 61, 94], [320, 568, 42, 52, 80],
];
const MORE = [
	[1280, 720], [1000, 452], [800, 450], [425, 812], [390, 745], [932, 430], [667, 375], [740, 360], [1366, 768], [2560, 1080], [3440, 1440], [1180, 820], [1112, 834], [900, 900], [480, 320],
	[360, 740], [430, 932], [360, 640], [412, 915], [393, 852], [768, 1024], [820, 1180], [600, 800], [600, 960], [800, 900],
];
/** where they have their faces, by slot (units of the rig, as they stand) */
const FACES = [[-265, -850, -60, -570], [-186, -760, 55, -490], [-375, -800, -40, -500], [-535, -780, -235, -280], [-290, -800, -65, -500], [-300, -850, 30, -510]];
/** a plate as small as it can be read may go over a neighbour's side */
const SMALLEST = 21.7;
/** the lead's limits (5. above): px, parts of the frame's band, of its own height, px */
const CLEAR = 3;
const INTO = 0.6;
const EDGE = 0.02;
const SYMBOL = 2;
/** and how high it stands at the least, px. If this fails after a change to a clip: the four that decide are named at STAND in
 *  src/game/marginLayout.ts */
/** letters beside a beast, px */
const legible = (page) => (page.kind === 'spread' ? 13 : 12);
/** the page's edge, which the word keeps off, px */
const MARGIN = 8;
const LEAST = { '1440x900': 331, '1920x1080': 476, '390x844': 145 };
let problems = [];
let report = [];
/** how near they come to each other over all sizes: [px, where] */
let nearest = {};
/** what the window's own edge cuts off the lead at the most: per sort of clip [part of its height, where] */
let cut = {};
const near = (what, gap, where) => {
	if (!nearest[what] || gap < nearest[what][0]) nearest[what] = [gap, where];
	if (gap < -0.05) problems.push(`${where}: ${what}: ${(-gap).toFixed(1)} px too far`);
};
const around = ({ x, foot, k }, [left, top, right, bottom]) => ({ x: x + left * k, y: foot + top * k, width: (right - left) * k, height: (bottom - top) * k });
const barTop = (W, H, boost) => (W >= H ? H - 180 * Math.min(W / 1920, H / 1080) * boost : H - 440 * Math.min(W / 1080, H / 1920));

/** what stands where in a beast's place; the counter-examples change it */
let placeOf = placeOn;
let nearer = nearOf;
let blast = blastOf;
/** the big quill, and the word */
let plans = quill;
const struck = (page, { heart, body, lost }, W, where) => {
	const aim = { ...heart, size: body.size };
	const plan = plans.quillPlan(aim, { width: W }, page.kind);
	for (const phase of ['raised', 'start', 'stroke']) {
		const { x, y, turn } = plan[phase];
		const on = (points) => points.map((point) => quill.leant(point, turn)).map((point) => ({ x: x + point.x * plan.width, y: y + point.y * plan.width }));
		const hand = on(quill.HAND);
		near('the hand with the quill and the edge of the page', Math.min(...hand.map((point) => Math.min(point.x, W - point.x))), `${where} ${phase}`);
		near('the hand with the quill and the top of the page', Math.min(...hand.map((point) => point.y)), `${where} ${phase}`);
		// the picture ends there: both corners off the page, on the same side
		const end = on(quill.SLEEVE_END);
		near('the end of the sleeve, off the page', Math.max(Math.min(...end.map((point) => point.x - W)), Math.min(...end.map((point) => -point.y))), where);
	}
	const word = plans.struckWord(aim, lost.y - lost.rise - lost.size * 0.5, page.margin, { width: W }, page.kind === 'spread');
	for (const scale of [word.drop, (word.drop + 1) / 2, 1]) {
		const half = { x: (word.width * scale) / 2, y: word.width * scale * 0.136 };
		const at = { x: word.x(scale), y: word.y(scale) };
		near('STRUCK OUT and the last px of the page', Math.min(W - at.x - half.x, page.kind === 'spread' ? Infinity : at.x - half.x) - MARGIN, where);
		if (scale === 1) near('STRUCK OUT and the top of the page', at.y - half.y, where);
		if (page.kind === 'spread') near('STRUCK OUT and the board', at.x - half.x - page.frame.x - page.frame.width, where);
		near('STRUCK OUT and the number over the beast', lost.y - lost.rise - lost.size * 0.5 - at.y - half.y, where);
	}
	if (word.width < body.size * 1.2) problems.push(`${where}: STRUCK OUT is ${word.width.toFixed(0)} px wide over a beast of ${body.size.toFixed(0)}`);
};


/** the two moments that have the whole page: a big win's plates, and the page that turns */
let landing = titleAt;
let prints = printsOn;
const wholePage = (canvas) => {
	const size = `${canvas.width}x${canvas.height}`;
	const plates = titlePlates(fullPage(canvas), HUD_ART.title, HUD_ART.headcount);
	for (let power = 1; power <= 5; power++) {
		let least = Infinity;
		let hit = 0;
		for (let frame = 0; frame <= 90; frame++) {
			const at = landing(plates, canvas, { since: frame / 60, power, t: 3 + frame / 60 });
			const x = plates.x + at.shake.x + at.x;
			const y = plates.y + at.shake.y + plates.titleY + at.y;
			const half = { x: (plates.width * at.scale) / 2, y: (plates.titleH * at.scale) / 2 };
			least = Math.min(least, x - half.x - plates.from, canvas.width - x - half.x, y - half.y, canvas.height - y - half.y);
			if (frame === 0) hit = at.scale - 1 - 0.03 * (power - 1) - (at.y / plates.titleH);
		}
		near('the plate of a big win and the edge of the page, or the face of the lead', least, `${size} title ${power}`);
		if (hit < 0.3) problems.push(`${size}: title ${power} comes down from only ${hit.toFixed(2)} of its size`);
	}
	const vine = canvas.width - (1 - LEAF_ART.clear) * LEAF_ART.w * Math.max(canvas.width / LEAF_ART.w, canvas.height / LEAF_ART.h);
	// a badge and a name, 6 to 1; the shell
	for (const [what, { emblem, name }] of [['a feature', prints(canvas, LEAF_ART, 1, 1024 / 170)], ['the shell', prints(canvas, LEAF_ART, 1.1, null)]])
		for (const box of name ? [emblem, name] : [emblem]) {
			near('what is printed on the page that turns and the vine', vine - (box.x + box.width) * canvas.width, `${size} ${what}`);
			near('what is printed on the page that turns and its edge', Math.min(box.x * canvas.width, box.y * canvas.height, (1 - box.y - box.height) * canvas.height), `${size} ${what}`);
			if (box.height * canvas.height < 20) problems.push(`${size}: ${what} is printed ${(box.height * canvas.height).toFixed(0)} px high on the page that turns`);
		}
};

/** the figures and all they do */
const figures = (page, scene, W, H, where) => {
	const right = (box) => box.x + box.width;
	const low = (box) => box.y + box.height;
	const { frame, bodies, beasts, lead } = page;
	if (lead) {
		const who = CAST_RIGS[scene === 'mg' ? 'knight' : 'scribe'];
		const place = { x: lead.foot, foot: low(lead), k: lead.height / -who.box[1] };
		const spread = page.kind === 'spread';
		for (const sort of ['still', 'often', 'rare']) {
			const box = around(place, who[sort]);
			const may = sort === 'still' || (sort === 'often' && spread) ? 0 : EDGE * lead.height;
			near(`lead (${sort}) and the edge of the page`, box.x + may, where);
			if (-box.x / lead.height > (cut[sort]?.[0] ?? 0)) cut[sort] = [-box.x / lead.height, where];
			if (spread) near(`lead (${sort}) and ${sort === 'still' ? 'the frame' : 'the inner part of the frame'}`, (sort === 'still' ? frame.x - CLEAR : frame.x + INTO * page.band.x) - right(box), where);
			else bodies.forEach((body, slot) => near(`lead (${sort}) and a beast that breathes`, around(body, CAST_RIGS[CAST_BEASTS[slot]].idle).x - right(box), where));
		}
		const all = around(place, who.reach);
		if (spread) near('lead and symbols', page.reels.x - SYMBOL - right(all), where);
		else near('lead and board, downwards', frame.y - low(all), where);
		const least = LEAST[`${W}x${H}`];
		if (least && Math.round(lead.height) < least) problems.push(`${where}: the lead is ${lead.height.toFixed(1)} px high, it was to be ${least}`);
	}
	const reach = bodies.map((body, slot) => around(body, CAST_RIGS[CAST_BEASTS[slot]].reach));
	const lines = beasts.map((box) => ({ x: box.x, y: low(box) - healthLine(box), width: box.width, height: healthLine(box) }));
	bodies.forEach((body, slot) => {
		const place = placeOf(page, slot);
		const { bar, badge, pip, token, marks, track, lost, prize, flag } = place;
		near('the bar, its marks and the badge inside their line', Math.min(bar.y - lines[slot].y, ...marks.map(({ y }) => y - pip / 2 - lines[slot].y), low(lines[slot]) - low(bar), badge.y - badge.size / 2 - lines[slot].y, right(lines[slot]) - right(bar)) + 0.1, where);
		near('what a fallen one owes and the health over it', token.y - token.size / 2 - beasts[slot].y, where);
		// the marks of a boss: clear of its health, of each other, and on the bar
		marks.forEach(({ x, y }, i) => {
			near('a mark and the health under it', track.y - y - pip / 2, where);
			near('a mark and the end of the bar', Math.min(right(bar) - x, x - bar.x) - pip / 2 + 1, where);
			if (i) near('two marks', marks[i - 1].x - x - pip, where);
		});
		// digits are 0.7 of their size high, and have an edge around them
		near('the health it loses and its face', around(body, FACES[slot]).y - lost.y - lost.size * 0.5, where);
		near('the health it loses and the health over it', lost.y - Math.max(lost.rise, lost.over) - lost.size * 0.5 - beasts[slot].y, where);
		if (slot < 4 && lost.over) near('the health it loses and what it owes', token.y - token.size / 2 - (lost.y - lost.over + lost.size * 0.5), where);
		if (prize) {
			const box = { x: prize.x - prize.width / 2, y: prize.y - (prize.size * SLIP) / 2, width: prize.width, height: prize.size * SLIP };
			near('letters: the prize of a mark, over what can be read', prize.size - legible(page), where);
			near('the prize of a mark and the crown under it', around(body, CAST_RIGS[CAST_BEASTS[slot]].idle).y + 2 - low(box), where);
			near('the prize of a mark and the top of its place', box.y - beasts[slot].y, where);
			near('the prize of a mark and the edge of the page', Math.min(box.x, W - right(box)), where);
			if (page.tally && box.x < right(page.tally) && right(box) > page.tally.x) near('the prize of a mark and the strokes for the fallen', Math.max(page.tally.y - low(box), box.y - low(page.tally) - (page.tally.height * (TALLY_SLIP - 1)) / 2), where);
		}
		if (flag) {
			const [w, h] = [0.975, 0.43].map((part) => part * flag.size * (1 + FLAG.swell));
			near('letters: the health that is left, over what can be read', flag.size * FLAG.text - legible(page), where);
			near('the health that is left and the ends of the bar', Math.min(flag.x - w / 2 - bar.x, right(bar) - flag.x - w / 2), where);
			near('the health that is left and the health in the bar', track.y - flag.y - h / 2, where);
		}
		// the quill never strikes a boss
		if (slot < 4) struck(page, place, W, where);
	});
	bodies.forEach((body, slot) => {
		const box = reach[slot];
		near('beast and the edge of the page', Math.min(box.x, box.y, W - right(box)), where);
		if (page.kind === 'spread') near('beast and board', box.x - right(frame), where);
		else near('beast and board', frame.y - low(box), where);
		near('beast and its own health', lines[slot].y - low(box), where);
		// it is thrown at: a step nearer it only breathes, and what bursts on it stays off the symbols
		const large = around({ ...body, k: body.k * nearer(page, slot, W) }, CAST_RIGS[CAST_BEASTS[slot]].idle);
		near('a beast a step nearer and the edge of the page', Math.min(large.x, large.y, W - right(large)), where);
		if (page.kind === 'spread') near('a beast a step nearer and the inner part of the frame', large.x - (right(frame) - INTO * page.band.x), where);
		lines.forEach((line) => low(line) < body.foot - 1 && near('a beast a step nearer and the health over it', large.y - low(line), where));
		const { heart } = placeOf(page, slot);
		const half = 0.49 * Math.min(960 * body.k * 1.9, blast(page, heart));
		near('what bursts on a beast and the symbols', page.kind === 'spread' ? heart.x - half - (right(frame) - page.band.x) : frame.y + page.band.y - heart.y - half, where);
		// the next one in its row, height by height
		const mate = bodies[slot + 1];
		if (mate && Math.abs(mate.foot - body.foot) < 1) near('beast and beast, side by side', Math.abs(mate.x - body.x) - CAST_APART[slot] * body.k, where);
		// the row over it: its health
		lines.forEach((line, other) => {
			if (low(line) < body.foot - 1) near('beast and the health over it', box.y - low(line), where);
			else if (other !== slot && line.y < body.foot - 1) near('beast and the health beside it', -1, where);
		});
	});
};

const audit = (pageLayout, bossSign) => {
	problems = [];
	report = [];
	nearest = {};
	cut = {};
for (const [W, H, ...want] of [...DRAWN, ...MORE]) {
	const boost = W >= H && H < 360 ? 1.25 : 1;
	const scenes = ['mg', 'headcount', 'gilt'].map((scene) => [scene, pageLayout({ width: W, height: H }, scene, boost)]);
	const size = `${W}x${H}`;
	const [[, base]] = scenes;
	if (want.length) {
		const have = [base.cell, base.beasts[0].width, base.beasts[0].height];
		// the drawn beasts may be larger, never clearly smaller
		have.forEach((value, i) => (value < want[i] * 0.97 - 0.5 ? problems.push(`${size}: ${['cell', 'beast width', 'beast height'][i]} is ${value.toFixed(1)}, drawn ${want[i]}`) : 0));
	}
	for (const [scene, page] of scenes) {
		const things = Object.entries({ frame: page.frame, lead: page.lead, logo: page.logo, multiplier: page.multiplier, spins: page.spins, ladder: page.ladder, strip: page.strip, tally: page.tally, ...Object.fromEntries(page.beasts.map((beast, slot) => [`beast ${slot}`, beast])) }).filter(([, box]) => box);
		things.forEach(([name, a], i) => {
			if (!(a.width > 0 && a.height > 0)) problems.push(`${size} ${scene}: ${name} has no size`);
			if (a.x < -0.5 || a.y < -0.5 || a.x + a.width > W + 0.5) problems.push(`${size} ${scene}: ${name} leaves the canvas`);
			const bar = barTop(W, H, boost);
			if (a.y + a.height > bar + 0.5) problems.push(`${size} ${scene}: ${name} ends at ${(a.y + a.height).toFixed(0)}, the bar starts at ${bar.toFixed(0)}`);
			for (const [other, b] of things.slice(i + 1)) {
				const w = Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x);
				const h = Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y);
				if (name === 'tally' && ['beast 4', 'beast 5'].includes(other) && h <= b.height * 0.21) continue;
				if (w > 0.5 && h > 0.5) problems.push(`${size} ${scene}: ${name} and ${other} overlap by ${w.toFixed(0)}x${h.toFixed(0)}`);
			}
		});
		figures(page, scene, W, H, `${size} ${scene}`);
		if (scene !== 'gilt') for (const slot of [4, 5]) for (const stage of [1, 2, 3]) {
			const sign = bossSign(page, slot, stage, 760 / 300, W);
			const health = page.beasts.map((box) => ({ ...box, y: box.y + box.height - healthLine(box), height: healthLine(box) }));
			for (const [name, box] of Object.entries({ frame: page.frame, logo: page.logo, multiplier: page.multiplier, spins: page.spins, ...Object.fromEntries(page.bodies.map((body, i) => [`the face of ${i === slot ? 'the boss itself' : CAST_BEASTS[i]}`, around(body, FACES[i])])), ...Object.fromEntries(health.map((line, i) => [`health ${i}`, line])), ...Object.fromEntries(page.bodies.flatMap((body, i) => (i === slot || sign.height < SMALLEST ? [] : [[CAST_BEASTS[i], around(body, CAST_RIGS[CAST_BEASTS[i]].reach)]]))) })) {
				if (!box) continue;
				const w = Math.min(sign.x + sign.width, box.x + box.width) - Math.max(sign.x, box.x);
				const h = Math.min(sign.y + sign.height, box.y + box.height) - Math.max(sign.y, box.y);
				if (w > 0.5 && h > 0.5) problems.push(`${size} ${scene}: the prize of boss ${slot} (mark ${stage}) covers ${name} by ${w.toFixed(0)}x${h.toFixed(0)}`);
			}
			if (sign.height < 21) problems.push(`${size} ${scene}: the prize of boss ${slot} is ${sign.height.toFixed(0)} px high, too small to read`);
		}
		if (page.clock.bottom > Math.min(...things.filter(([, box]) => box.x < 60).map(([, box]) => box.y), H) + 1 && page.kind !== 'spread') problems.push(`${size} ${scene}: the clock runs into the page`);
		if (JSON.stringify([page.cell, page.frame]) !== JSON.stringify([base.cell, base.frame])) problems.push(`${size}: the board moves when ${scene} starts`);
		for (const plate of ['multiplier', 'spins']) if (page[plate] && page[plate].height < 21) problems.push(`${size} ${scene}: the ${plate} plate is ${page[plate].height.toFixed(0)} px high, too small to read`);
	}
	const show = (box) => (box ? `${box.width.toFixed(0)}x${box.height.toFixed(0)}` : '-');
	report.push(`${size.padEnd(10)} ${base.kind.padEnd(7)} cell ${base.cell.toFixed(0).padStart(3)}  frame ${show(base.frame).padEnd(9)} beast ${show(base.beasts[0]).padEnd(8)} body ${(base.bodies[4].k * 960).toFixed(0).padStart(3)}  sign ${show(bossSign(base, 4, 1, 760 / 300, W))} ${show(bossSign(base, 4, 3, 760 / 300, W))}  lead ${show(base.lead).padEnd(8)} logo ${show(base.logo).padEnd(8)} head count: x ${show(scenes[1][1].multiplier)} spins ${show(scenes[1][1].spins)}  gilt: x ${show(scenes[2][1].multiplier)} spins ${show(scenes[2][1].spins)} ladder ${show(scenes[2][1].ladder)} strip ${show(scenes[2][1].strip)}`);
}
};

audit(pageLayout, bossSign);
for (const [width, height] of [...DRAWN, ...MORE]) wholePage({ width, height });
if (process.argv.includes('--prove')) {
	const real = pageLayout;
	const broken = (change) => (...args) => {
		const page = real(...args);
		change(page);
		return page;
	};
	const CASES = {
		'a beast a twentieth larger': [broken((page) => page.bodies.forEach((body) => (body.k *= 1.05))), bossSign],
		'one beast a little to the left': [broken((page) => page.bodies[1] && (page.bodies[1].x -= page.cell * 0.1)), bossSign],
		'a lead a hundredth larger': [broken(({ lead }) => lead && ((lead.y -= lead.height * 0.01), (lead.height *= 1.01))), bossSign, /lead \((still|often|rare)\)/],
		'a lead a hundredth smaller': [broken(({ lead }) => lead && ((lead.y += lead.height * 0.01), (lead.height *= 0.99))), bossSign, /it was to be/],
		'a lead with its feet a little further out': [broken(({ lead }) => lead && ((lead.x -= lead.height * 0.03), (lead.foot -= lead.height * 0.03))), bossSign, /edge of the page/],
		'a lead with its feet a little further in': [broken(({ lead }) => lead && ((lead.x += lead.height * 0.03), (lead.foot += lead.height * 0.03))), bossSign, /and the frame/],
		'a board whose symbols begin at the outer edge of its frame': [broken((page) => page.kind === 'spread' && (page.reels.x -= page.band.x)), bossSign, /lead and symbols/],
		...Object.fromEntries([['knight', 'still', 2, 'holds a hand out further while he waits'], ['knight', 'often', 2, 'throws further over the frame'], ['knight', 'rare', 0, 'leans further back when he is scared'], ['scribe', 'still', 0, 'lets her veil fly while she waits'], ['scribe', 'often', 0, 'swings her veil further when she writes']].map(([who, sort, side, what]) => [`the ${who} ${what}, and nobody made ${who === 'knight' ? 'him' : 'her'} smaller`, [real, bossSign, new RegExp(`lead \\(${sort}\\)`), () => {
			const was = CAST_RIGS[who];
			const places = new Map();
			const kept = (size, scene, boost) => places.get(JSON.stringify([size, scene])) ?? real(size, scene, boost);
			for (const [width, height] of [...DRAWN, ...MORE]) for (const scene of ['mg', 'headcount', 'gilt']) places.set(JSON.stringify([{ width, height }, scene]), real({ width, height }, scene, width >= height && height < 360 ? 1.25 : 1));
			CAST_RIGS[who] = { ...was, [sort]: was[sort].map((value, i) => (i === side ? value * 1.25 : value)) };
			audit(kept, bossSign);
			CAST_RIGS[who] = was;
		}]])),
		'the prize over the row under the boss, as large as it was': [real, (page, slot, stage, ratio) => {
			const box = page.beasts[slot];
			const w = Math.min(page.cell * (1.7 + stage * 0.35), page.margin.width);
			return { x: Math.min(Math.max(box.x + (box.width - w) / 2, page.margin.x), page.margin.x + page.margin.width - w), y: box.y + box.height + 8, width: w, height: w / ratio };
		}],
	};
	/** a health line that is laid out another way */
	for (const [name, change, by] of [
		['marks as large as they were, in the middle of the edge of the bar', (place) => {
			place.pip = Math.max(9, place.bar.height * 0.62);
			place.marks.forEach((mark) => (mark.y = place.bar.y));
		}, /a mark and the health under it/],
		['marks of 9 px, each at its own stage', (place) => {
			place.pip = Math.max(9, place.pip);
			const { x, width } = place.track;
			place.marks.forEach((mark, i) => (mark.x = x + width * [0.7, 0.5, 0.25, 0][i]));
		}, /two marks/],
		['the health it loses where it was written before', (place) => (place.lost.y = place.body.foot - place.body.size * 0.98), /the health it loses and its face/],
	])
		CASES[name] = [real, bossSign, by, () => {
			placeOf = (...args) => {
				const place = structuredClone(placeOn(...args));
				change(place);
				return place;
			};
			audit(real, bossSign);
			placeOf = placeOn;
		}];
	const other = (change) => () => {
		plans = { ...quill, ...change };
		audit(real, bossSign);
		plans = quill;
	};
	const place = (change) => () => {
		placeOf = (...args) => {
			const now = structuredClone(placeOn(...args));
			change(now);
			return now;
		};
		audit(real, bossSign);
		placeOf = placeOn;
	};
	Object.assign(CASES, {
		'the prize of a mark in letters of 11 px': [real, bossSign, /the prize of a mark, over/, place(({ prize }) => prize && (prize.size = 11))],
		'the prize of a mark on the health bar, as it was': [real, bossSign, /the prize of a mark and the crown/, place(({ prize, track }) => prize && (prize.y = track.y + track.height / 2))],
		'the strip with the health where it was': [real, bossSign, /the health that is left and/, place(({ flag, bar, badge }) => flag && Object.assign(flag, { size: Math.max(badge.size * 1.1, 22), x: bar.x + bar.width - Math.max(badge.size * 1.1, 22) * 0.36 }))],
		'the number stays where it is when the beast falls': [real, bossSign, /the health it loses and what it owes/, place(({ lost }) => (lost.over = 0.01))],
		'a quill that leans the same way over every beast': [real, bossSign, /the hand with the quill/, other({ quillPlan: (...args) => {
			const plan = quill.quillPlan(...args);
			return { ...plan, raised: { ...plan.raised, turn: 0.2 }, stroke: { ...plan.stroke, turn: -0.12 } };
		} })],
		'STRUCK OUT across the beast, as it was': [real, bossSign, /STRUCK OUT and the number/, other({ struckWord: (aim, ...rest) => ({ ...quill.struckWord(aim, ...rest), y: () => aim.y }) })],
		'STRUCK OUT that falls from twice its size': [real, bossSign, /STRUCK OUT and the (last|board)/, other({ struckWord: (...args) => ({ ...quill.struckWord(...args), x: () => args[0].x, drop: 1.7 }) })],
	});
	const fullPages = (name, by, set, reset) => {
		CASES[name] = [real, bossSign, by, () => {
			problems = [];
			set();
			for (const [width, height] of [...DRAWN, ...MORE]) wholePage({ width, height });
			reset();
		}];
	};
	fullPages('a title that lands from 1.86 times its size where it stands, as it did', /the plate of a big win/, () => (landing = (plates, canvas, at) => {
		const now = titleAt(plates, canvas, at);
		return { ...now, x: 0, y: 0, scale: now.scale * (1 + (0.22 + 0.16 * at.power) * Math.max(0, 1 - at.since / 0.4)) };
	}), () => (landing = titleAt));
	fullPages('a title that is kept on the page by coming in no larger than it stays', /comes down from only/, () => (landing = (...args) => ({ ...titleAt(...args), scale: 1, x: 0, y: 0 })), () => (landing = titleAt));
	fullPages('a name in the middle of the page, across the vine', /and the vine/, () => (prints = (canvas, art, ...rest) => printsOn(canvas, { ...art, clear: 1 }, ...rest)), () => (prints = printsOn));
	const thrownAt = (name, by, set) => {
		CASES[name] = [real, bossSign, by, () => {
			set();
			audit(real, bossSign);
			nearer = nearOf;
			blast = blastOf;
		}];
	};
	thrownAt('every beast a quarter larger a step nearer, as it was', /a step nearer and the health over it/, () => (nearer = () => 1.26));
	thrownAt('a burst of twice the beast, as it was', /what bursts on a beast/, () => (blast = () => Infinity));
	let missed = 0;
	for (const [name, [layout, sign, by, run]] of Object.entries(CASES)) {
		if (run) run();
		else audit(layout, sign);
		const seen = problems.find((problem) => !by || by.test(problem));
		console.log(`${seen ? 'noticed' : 'MISSED '}  ${name}: ${seen ?? ''}`);
		if (!seen) missed++;
	}
	process.exit(missed ? 1 : 0);
}
if (process.argv.includes('--report')) console.log(report.join('\n'));
if (problems.length) {
	console.error(`check_margin_layout: ${problems.length} problem(s)\n  ${problems.slice(0, process.env.ALL ? 999 : 40).join('\n  ')}`);
	process.exit(1);
}
console.log(`OK: ${DRAWN.length + MORE.length} window sizes, three scenes each: nothing overlaps, the board never moves, the lead keeps to its margin`);
console.log(`   the lead's work is cut by the edge of the window by up to: ${Object.entries(cut).map(([sort, [part, where]]) => `${sort} ${(part * 100).toFixed(1)} % of its height (${where})`).join(', ') || 'nothing'}`);
console.log(`   at the nearest: ${Object.entries(nearest).map(([what, [gap, where]]) => `${what} ${gap.toFixed(1)} px (${where})`).join('; ')}`);
