#!/usr/bin/env node
/**
 * Does a lead ever touch what stands round it: the clock, the logo or the plate of a feature, the edge of the page, what is on the wall? Every
 * clip it has, every cue of the show from rest at the three speeds of the show and every cue in the middle of every other one, 60 frames a
 * second (but for the big win from the moment its page covers everything: --table says how far that goes), moved by the game's own player (castSpine43.ts, castActs.ts) with as much of its leaps and steps as the page gives it
 * (pageLayout.ts `travel`), in every window with a lead.
 *
 *   node design/check_cast_room.mjs [--table | --prove]     part of check:design; --table: the room and what is given of it, by window
 *
 * The rigs that are in the game are measured by the hulls of their drawings (design/build_game_cast.py); a lead without one by the stand-in
 * of design/cast_standin.mjs: that proves the room and the numbers of research/cast.md, not a rig that nobody has seen yet. Nothing here
 * says whether a clip can still be read when its leap is taken away: that has to be looked at.
 *
 * In the middle of the night nobody stands before the red door at the left edge of the room (sceneArt.ts NIGHT_DOOR, as painted: design/slots/win_sheet.py):
 * what a page shows of it is free from the floor to the ceiling, in every clip.
 *
 * And the nod that greets a feature is seen: whoever is told `ready` in the middle of a nod finishes it first, within NOD_FIRST, and is at rest
 * again when the board has come down, however soon that is.
 */
import { existsSync, readFileSync } from 'node:fs';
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
const { RigFigure, readRig } = await load('game/castSpine43.ts');
const { CLIPS, createActs, NOD_FIRST } = await load('game/castActs.ts');
const { BEHIND, pageLayout } = await load('game/pageLayout.ts');
const { nightDoor } = await load('game/sceneArt.ts');
const { besideBoard, fullPage, goesBack } = await load('game/fullPage.ts');
const { barBoost } = await load('components/ui/mummyBarGeometry.ts');
/** seconds until the page of a big win hides everything (components/Win.svelte) */
const COVERS = Number(readFileSync(path.join(ROOT, 'src/components/Win.svelte'), 'utf8').match(/const away = new Tween\(1, \{ duration: (\d+) \}\)/)[1]) / 1000;
const { Rectangle, Texture, TextureSource } = await import('pixi.js');
const { standIn } = await import('./cast_standin.mjs');

/** every kind of window in which one of them stands: upright behind the low wall, and beside the board */
const UPRIGHT = [[390, 844], [320, 568], [425, 812], [360, 740], [430, 932], [412, 915], [393, 852], [390, 745], [360, 800], [360, 640], [375, 667], [360, 840], [320, 800], [600, 960]];
const ACROSS = [[1920, 1080], [1440, 900], [1280, 720], [1366, 768], [2560, 1080], [3440, 1440], [1024, 768], [1180, 820], [900, 900], [1000, 452], [932, 430], [844, 390], [800, 450], [740, 360], [667, 375], [568, 320], [480, 320], [400, 225]];
/** and more that are nearly as high as they are wide: only for the sheets of a card, where there is not room for her as large as she is on the others */
const SQUARER = [[1350, 900], [1300, 900], [1280, 960], [1200, 900], [1112, 834], [1100, 900], [1000, 900], [600, 450], [500, 480]];
const WHOS = { mg: 'host', hold: 'neighbour' };
const STEP = 1 / 60;
/** the show's three speeds (showClock.ts) */
const PACES = [1, 1.2, 1.5];
/** height of a band, in units of the rig: about a pixel on a phone */
const BAND = 5;
const TOP = 2000;
const ALL = { left: 1, right: 1, up: 1, down: 1 };
const NONE = { left: 0, right: 0, up: 0, down: 0 };

/** the points of a hull in order, counterclockwise */
const hullOf = (points) => {
	const sorted = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
	const half = (all) => all.reduce((line, p) => {
		while (line.length > 1 && (line.at(-1)[0] - line.at(-2)[0]) * (p[1] - line.at(-2)[1]) - (line.at(-1)[1] - line.at(-2)[1]) * (p[0] - line.at(-2)[0]) <= 0) line.pop();
		return [...line, p];
	}, []);
	return [...half(sorted).slice(0, -1), ...half(sorted.reverse()).slice(0, -1)];
};
const blank = new Texture({ source: new TextureSource({ width: 16, height: 16 }), frame: new Rectangle(0, 0, 16, 16) });
const delivered = (who) => path.join(ROOT, `static/assets/castSpine43/${who}/cast.json`);
/** the rig of the game, or the stand-in */
const rigOf = (who, change) => {
	const real = !change && existsSync(delivered(who));
	const file = real ? JSON.parse(readFileSync(delivered(who), 'utf8')) : standIn(who, change);
	return { who, real, file, data: readRig(file), hulls: Object.fromEntries(Object.entries(file.hulls).map(([name, points]) => [name, hullOf(points)])) };
};

/** the leftmost and the rightmost point of all that is seen, in every band from the floor up, and the clip it was in */
const profile = () => ({ left: [], right: [], by: { left: [], right: [], top: '' }, top: -Infinity });
const add = (into, figure, hulls, clip) => {
	for (const { name, positions: p, alpha } of figure.drawn()) {
		if (alpha < 0.05) continue;
		// corners: lower left, upper left, upper right, lower right; y goes down
		const [ox, oy, ux, uy, vx, vy] = [p[2], p[3], p[4] - p[2], p[5] - p[3], p[0] - p[2], p[1] - p[3]];
		const points = hulls[name].map(([u, v]) => [ox + ux * u + vx * v, -(oy + uy * u + vy * v)]);
		points.forEach(([x0, y0], i) => {
			const [x1, y1] = points[(i + 1) % points.length];
			const [low, high] = y0 < y1 ? [y0, y1] : [y1, y0];
			if (high > into.top) [into.top, into.by.top] = [high, clip];
			for (let band = Math.max(0, Math.floor(low / BAND)); band <= high / BAND; band++) {
				// where the edge comes into the band and where it leaves it
				for (const y of [Math.max(low, band * BAND), Math.min(high, (band + 1) * BAND)]) {
					const x = y0 === y1 ? x0 : x0 + ((x1 - x0) * (y - y0)) / (y1 - y0);
					if (!(x >= into.left[band])) [into.left[band], into.by.left[band]] = [x, clip];
					if (!(x <= into.right[band])) [into.right[band], into.by.right[band]] = [x, clip];
				}
			}
		});
	}
};
/** what the show asks of the one on the page (the handlers in game/handlers); the rest is for the full-screen pages, which have room for all of it */
const cues = Object.keys(CLIPS).filter((cue) => !['cheer', 'cheerEnd'].includes(cue));
/** everything a figure does, with that much of its way */
const sweep = ({ who, data, hulls }, travel) => {
	const all = profile();
	const still = profile();
	/** the big win once its page is there */
	const covered = profile();
	const start = (rests = 'idle') => {
		const figure = new RigFigure(data, () => blank);
		figure.travel = travel;
		return { figure, acts: createActs(figure.state, who, () => rests) };
	};
	const run = ({ figure, acts }, seconds, name, into = [all]) => {
		for (let t = 0; t < seconds; t += STEP) {
			acts?.tick(STEP);
			figure.update(STEP);
			const now = figure.state.getTrack(0);
			// the frame it is through in is covered too: at that speed a frame falls right on it
			const hidden = now?.animation?.name === 'win_big' && now.getAnimationTime() / now.timeScale > COVERS - 1e-6;
			for (const one of hidden ? [covered] : into) add(one, figure, hulls, name(now?.animation?.name));
		}
	};
	const clip = (now) => now;
	for (const { name, duration } of data.animations) {
		const { figure } = start();
		figure.state.setAnimation(0, name, true);
		run({ figure }, duration + 0.2, clip, ['idle', 'doze', 'nod'].includes(name) ? [all, still] : [all]);
	}
	for (const rests of who === 'host' ? ['idle'] : ['idle', 'doze']) for (const cue of cues) for (const pace of PACES) {
		const own = start(rests);
		run(own, 0.3, clip);
		own.acts.cue(cue, pace);
		run(own, 1.9 / pace, clip);
	}
	// (nothing else is asked for before a big win's page has gone: the arms are up then)
	for (const cue of cues) for (const next of cues) for (const cut of cue === 'winBig' ? [1.1] : [0.1, 0.36]) {
		const own = start();
		own.acts.cue(cue, 1.2);
		run(own, cut, clip);
		own.acts.cue(next, 1.2);
		run(own, 0.45, (now) => `${cue} ${cut} s, then ${now}`);
	}
	return { all, still, covered };
};
/** how far it goes to a side between two heights, and what it does there */
const reach = (one, side, from = 0, to = TOP) => {
	let far = side === 'left' ? Infinity : -Infinity;
	let by = '';
	for (let band = Math.max(0, Math.floor(from / BAND)); band < Math.min(one[side].length, to / BAND); band++) {
		const x = one[side][band];
		if (x !== undefined && (side === 'left' ? x < far : x > far)) [far, by] = [x, one.by[side][band]];
	}
	return { far, by };
};
const topOf = (one) => ({ far: one.top, by: one.by.top });

/** what a figure does that is told to nod, `soon` seconds later `ready` and `then` seconds after that `settle`: [clip, since when] */
const greets = ({ who, data }, make, pace, soon, then) => {
	const figure = new RigFigure(data, () => blank);
	const acts = make(figure.state, who);
	const seen = [];
	for (let n = 0, asked = 0; n < 150; n++) {
		const t = n * STEP;
		if (n === 0) acts.cue('nod', pace);
		if (asked === 0 && t >= soon) (acts.cue('ready', pace), asked++);
		if (asked === 1 && t >= soon + then) (acts.cue('settle', pace), asked++);
		if (seen.at(-1)?.[0] !== acts.now()) seen.push([acts.now(), t]);
		acts.tick(STEP);
		figure.update(STEP);
	}
	return seen;
};

/** `layout`, `change` (clips by figure), `make` (the player of the cues), `door` (px of the night's door on a page), `sheet` (where she stands beside a card): the cases that --prove puts in */
const check = ({ layout = pageLayout, change = {}, make = createActs, door = nightDoor, sheet = besideBoard, windows = [...UPRIGHT, ...ACROSS], sheets = SQUARER } = {}) => {
	const problems = [];
	const rows = [];
	const want = (ok, text) => ok || problems.push(text);
	const rigs = Object.fromEntries(Object.values(WHOS).map((who) => [who, rigOf(who, change[who])]));
	for (const rig of Object.values(rigs)) for (const pace of PACES) for (const soon of [0.02, 0.04, 0.06, 0.2]) {
		const long = rig.data.findAnimation('nod').duration / pace;
		const it = `${rig.who}, told to be ready ${soon} s after a nod began, at ${pace} times the speed`;
		const [spun, stopped] = [greets(rig, make, pace, soon, 0.9), greets(rig, make, pace, soon, 0.1)];
		const readyAt = spun.find(([clip]) => clip === 'ready_in')?.[1];
		want(spun[0][0] === 'nod' && spun[1]?.[0] === 'ready_in' && readyAt >= Math.min(long, soon + NOD_FIRST) - 0.03, `${it}: the nod is cut off after ${(spun[1]?.[1] ?? 0).toFixed(2)} s of ${long.toFixed(2)}`);
		want(readyAt <= soon + NOD_FIRST + 0.03, `${it}: it takes ${(readyAt - soon).toFixed(2)} s`);
		want(spun.at(-1)[0] === 'idle' && stopped.at(-1)[0] === 'idle' && !stopped.some(([clip]) => clip === 'ready'), `${it}: the board has come down and it does not come to rest: ${stopped.map(([clip]) => clip).join(', ')}`);
	}
	const swept = new Map();
	const sweepOf = (who, travel) => {
		const key = who + Object.values(travel).map((share) => share.toFixed(3));
		if (!swept.has(key)) swept.set(key, sweep(rigs[who], travel));
		return swept.get(key);
	};
	// what the page counts with
	for (const [who, { file }] of Object.entries(rigs)) {
		const { acts, hop, wide, head, rail } = BEHIND[who];
		const { all } = sweepOf(who, NONE);
		const from = rail * file.height;
		const found = { left: -reach(all, 'left', from).far / file.height - wide / 2, right: reach(all, 'right', from).far / file.height - wide / 2, up: topOf(all).far / file.height - head };
		const who_ = { left: reach(all, 'left', from).by, right: reach(all, 'right', from).by, up: topOf(all).by };
		if (process.argv.includes('--table')) console.log(`${who}, its leaps taken away, beyond its outline: ${Object.entries(found).map(([side, by]) => `${side} ${by.toFixed(4)} (${who_[side]})`).join(', ')}`);
		for (const side of Object.keys(acts)) want(found[side] <= acts[side] + 0.0005, `${who}: without its leaps it goes ${found[side].toFixed(3)} of a man's height beyond its outline, ${side} (${who_[side]}); the page counts with ${acts[side]}`);
		for (const [clip, { bones }] of Object.entries(file.animations)) for (const { x = 0, y = 0 } of bones?.hop?.translate ?? []) for (const [side, by] of [['left', -x], ['right', x], ['up', y], ['down', -y]])
			want(by <= hop[side] * file.height + 0.5, `${who}: ${clip} takes the whole figure ${(by / file.height).toFixed(3)} of a man's height ${side}; the page counts with ${hop[side]}`);
	}
	/** beside the sheets a feature opens and closes with, in front of the same room (components/PagePanel.svelte), with all that any clip does; and on her way from there to her place beside the
	 *  board (components/Lead.svelte). px that are left */
	const besideSheet = ([width, height], page) => {
		const canvas = { width, height };
		const home = { x: page.lead.foot, y: page.lead.y + page.lead.height, height: page.lead.height };
		const card = sheet(canvas, page.frame.x);
		const every = sweepOf('neighbour', ALL).all;
		const red = door(canvas);
		const gaps = {};
		for (const [when, left] of [['beside a sheet', 1], ['on her way from a sheet', 0.7], ['on her way from a sheet', 0.4], ['on her way from a sheet', 0.1]]) {
			const at = goesBack(card, home, left);
			const [from, to] = ['left', 'right'].map((side) => reach(every, side)).map(({ far, by }) => ({ at: at.x + (far * at.height) / rigs.neighbour.file.height, by }));
			for (const [what, gap, by] of [['the edge of the page', from.at, from.by], ...(red ? [['the red door', from.at - red, from.by]] : []), ['the board', page.frame.x - to.at, to.by]]) {
				const it = `${what}, ${when}`;
				gaps[it] = Math.min(gaps[it] ?? Infinity, gap);
				want(gap >= 0, `${width}x${height} neighbour: ${by} goes ${(-gap).toFixed(1)} px into ${it}`);
			}
		}
		want(card.y === fullPage(canvas).lead.y && card.y <= height, `${width}x${height} neighbour: beside a sheet she stands at ${card.y.toFixed(0)} px, not on the floor of its page`);
		return gaps;
	};
	for (const [width, height] of sheets) besideSheet([width, height], layout({ width, height }, 'hold', barBoost({ width, height })));
	for (const [width, height] of windows) for (const [scene, who] of Object.entries(WHOS)) {
		const canvas = { width, height };
		const page = layout(canvas, scene, barBoost(canvas));
		const { lead, behind, travel, clock, lake, frame } = page;
		if (!lead) {
			want(false, `${width}x${height}: nobody stands there`);
			continue;
		}
		const where = `${width}x${height} ${who}`;
		const k = lead.height / rigs[who].file.height;
		const floor = lead.y + lead.height;
		const { all, still, covered } = sweepOf(who, travel);
		/** canvas y -> units over the floor */
		const up = (y) => (floor - y) / k;
		const seen = behind ? up(behind.rail.y) : 0;
		const px = (far) => lead.foot + far * k;
		const gaps = {};
		const clear = (what, gap, by) => {
			gaps[what] = gap;
			want(gap >= 0, `${where}: ${by} goes ${(-gap).toFixed(1)} px into ${what}`);
		};
		const left = reach(all, 'left', seen);
		clear('the edge of the page', px(left.far), left.by);
		const red = scene === 'hold' ? door(canvas) : 0;
		if (red) clear("the red door of the night's room", px(left.far) - red, left.by);
		if (who === 'neighbour' && !behind) for (const [what, gap] of Object.entries(besideSheet([width, height], page))) gaps[what] = gap;
		// under the clock's line, or beside it
		const clockRight = 20 + ((clock.name ? 300 : 76) * clock.font) / 24;
		const top = topOf(all);
		const beside = reach(all, 'left', up(clock.bottom));
		clear('the clock', Math.max(floor - top.far * k - clock.bottom, px(beside.far) - clockRight), beside.by || top.by);
		clear('the upper edge of the page', floor - top.far * k, top.by);
		const plate = page.logo ?? page.spins;
		if (behind) {
			const by = reach(all, 'right', Math.max(seen, up(plate.y + plate.height)), up(plate.y));
			clear(scene === 'mg' ? 'the logo' : "the feature's plate", plate.x - px(by.far), by.by);
			// what is on the wall stands under its upper edge, the note on the maximum win too (check_page_layout.mjs): she is hidden from the rail down
			clear('what is on the wall', lake.y - behind.rail.y - behind.rail.height, 'all');
			if (who === 'neighbour') {
				want(travel.down === 0, `${where}: the board she holds stands on the rail, and she is let down behind it`);
				clear('the clock, on her way in', floor - behind.lift - topOf(still).far * k - clock.bottom, 'her entrance');
			}
		} else {
			const side = reach(all, 'right');
			clear('the board', Math.min(frame.x, lake.x) - px(side.far), side.by);
			want(Object.values(travel).every((share) => share === 1), `${where}: there is room for all of it`);
		}
		const { height: tall } = lead;
		const half = BEHIND[who].wide * tall / 2;
		rows.push({
			size: `${width}x${height}`, who, behind: !!behind, tall, travel, gaps,
			covered: { up: floor - topOf(covered).far * k - clock.bottom, right: (behind ? plate.x : Math.min(frame.x, lake.x)) - px(reach(covered, 'right', seen).far) },
			room: { up: (floor - BEHIND[who].head * tall - clock.bottom) / tall, left: (lead.foot - half) / tall, right: ((behind ? plate.x : Math.min(frame.x, lake.x)) - lead.foot - half) / tall },
		});
	}
	return { problems: [...new Set(problems)], rows, rigs };
};

if (process.argv.includes('--prove')) {
	const given = (travel) => (...args) => ({ ...pageLayout(...args), travel });
	const bent = { seconds: 0.3, bones: { neck: { rotate: [[0, 0], [0.3, -32]], translate: [[0, 0, 0], [0.3, 0, 0.018]] } } };
	const big = (rotate) => ({ seconds: 1.2, bones: { neck: { rotate, translate: [[0, 0, 0], [1.2, 0, 0]] } } });
	/** a clip with a leap that can be seen: the big win's own is under its page by then */
	const leap = { host: { cheer_s: { seconds: 0.9, bones: { hop: { translate: [[0, 0, 0], [0.4, 0, 0.06], [0.9, 0, 0]] } } } } };
	const PHONES = [[390, 844], [320, 568], [425, 812], [360, 740]];
	const CASES = [
		['a leap on a phone that has no room for it, all of it given', { layout: given(ALL), change: leap, windows: PHONES }, /390x844 host: .*cheer.* px into the clock/i],
		['the same leap, and the page gives what it has: nothing to notice', { change: leap, windows: PHONES }, null],
		['... and the whole step back', { layout: given(ALL), windows: [[390, 844]] }, /390x844 host: .*step_back.* px into the edge of the page/],
		['the neighbour let down behind the rail', { layout: given(ALL), windows: [[390, 844]] }, /neighbour: the board she holds stands on the rail/],
		['the man bends half as far again to the board', { change: { host: { lean_hold: bent } }, windows: [[390, 844]] }, /host: without its leaps .*right \(.*lean_hold\)/],
		['... on a phone where the logo is that near', { change: { host: { lean_hold: bent } }, windows: [[390, 844]] }, /390x844 host: .*lean_hold.* px into the logo/],
		['a leap twice as high as the page counts with', { change: { host: { cheer_s: { seconds: 0.9, bones: { hop: { translate: [[0, 0, 0], [0.4, 0, 0.12], [0.9, 0, 0]] } } } } }, windows: [[360, 640]] }, /cheer_s takes the whole figure 0\.120/],
		['the big win leans out a frame before its page is there', { change: { host: { win_big: big([[0, 0], [0.18, 0], [0.181, -32], [1.2, 0]]) } }, windows: [[390, 844]] }, /host: without its leaps .*right \(win_big\)/],
		['... and as soon as it is: nobody sees it', { change: { host: { win_big: big([[0, 0], [0.299, 0], [0.3, -32], [1.2, 0]]) } }, windows: [[390, 844]] }, null],
		['told to be ready, it leaves the nod at once', { make: (state, who) => { const acts = createActs(state, who); return { ...acts, cue: (cue, pace) => (cue === 'ready' && acts.now() === 'nod' ? (state.setAnimation(0, 'ready_in', false), state.addAnimation(0, 'ready', true, 0)) : acts.cue(cue, pace)) }; }, windows: [[390, 844]] }, /the nod is cut off/],
		['... or it never hears that the board has come down', { make: (state, who) => { const acts = createActs(state, who); return { ...acts, cue: (cue, pace) => cue === 'settle' || acts.cue(cue, pace) }; }, windows: [[390, 844]] }, /does not come to rest/],
		['the neighbour in the middle of her margin, as she was', { layout: (canvas, scene, boost) => {
			const page = pageLayout(canvas, scene, boost);
			const { lead } = pageLayout(canvas, 'big', boost);
			return { ...page, lead };
		}, windows: [[1920, 1080], [1366, 768]] }, /1920x1080 neighbour: .* goes [\d.]+ px into the red door/],
		["a clip in which she leans to the door further than the page counts with", { change: { neighbour: { nod: { seconds: 0.5, bones: { hop: { translate: [[0, 0, 0], [0.25, -0.05, 0], [0.5, 0, 0]] } } } } }, windows: [[1920, 1080]] }, /1920x1080 neighbour: nod goes [\d.]+ px into the red door/],
		['a door on the upright picture too, as wide as on the other', { door: (canvas) => nightDoor(canvas, { wide: 0.0413, tall: 0.0413 }), windows: [[320, 568]] }, /320x568 neighbour: .* px into the red door/],
		['beside a sheet as beside a big win, whose page hides the board', { sheet: (canvas) => fullPage(canvas).lead, windows: [[1440, 900]] }, /1440x900 neighbour: .* px into the board, beside a sheet/],
		['... and as far out as the board lets her, whatever is there', { sheet: (canvas, board) => ({ ...fullPage(canvas).lead, x: besideBoard(canvas, board).x - 60 }), windows: [[1920, 1080]] }, /1920x1080 neighbour: .* px into the red door, beside a sheet/],
		['on a window nearly as high as it is wide, as large as on the others', { sheet: (canvas, board) => { const { lead } = fullPage(canvas); return { ...lead, x: Math.max(besideBoard(canvas, board).x, 0.265 * lead.height + 1) }; }, windows: [[1024, 768]], sheets: [] }, /1024x768 neighbour: .* px into the board, beside a sheet/],
		['... that is only looked at for its sheets', { sheet: (canvas) => fullPage(canvas).lead, windows: [], sheets: SQUARER }, /1200x900 neighbour: .* px into the board, beside a sheet/],
		['smaller, but let down under the foot of the page', { sheet: (canvas, board) => ({ ...besideBoard(canvas, board), y: canvas.height * 1.02 }), windows: [[1180, 820]], sheets: [] }, /1180x820 neighbour: beside a sheet she stands at \d+ px, not on the floor/],
		['no room given where there is plenty', { layout: given(NONE), windows: [[1440, 900]] }, /1440x900 host: there is room for all of it/],
	];
	let missed = 0;
	for (const [what, wrong, says] of CASES) {
		const { problems } = check(wrong);
		const found = problems.find((text) => !says || says.test(text));
		const good = !!found === !!says;
		if (!good) missed++;
		console.log(`${good ? (says ? 'noticed' : 'quiet  ') : 'MISSED '}  ${what}${found ? `: ${found}` : ''}`);
	}
	console.log(`${CASES.length - missed} of ${CASES.length} as they should be`);
	process.exit(missed ? 1 : 0);
}

const { problems, rows, rigs } = check();
if (process.argv.includes('--table')) {
	const n = (value) => value.toFixed(3).replace(/^(-?)0/, '$1');
	for (const { size, who, behind, tall, travel, room, gaps, covered } of rows)
		console.log(`${size.padEnd(9)} ${who.padEnd(9)} ${behind ? 'behind the wall ' : 'beside the board'} H ${tall.toFixed(0).padStart(4)} px | room up ${n(room.up)} left ${n(room.left)} right ${n(room.right)} | given up ${travel.up.toFixed(2)} left ${travel.left.toFixed(2)} down ${travel.down} | px left over: ${Object.entries(gaps).map(([what, gap]) => `${what} ${gap.toFixed(1)}`).join(', ')} | under a big win's page: clock ${covered.up.toFixed(1)}, right ${covered.right.toFixed(1)}`);
}
if (problems.length) {
	console.error(`check_cast_room: ${problems.length} problem(s)\n  ${problems.join('\n  ')}`);
	process.exit(1);
}
const least = rows.filter(({ behind }) => behind).flatMap(({ size, who, gaps }) => Object.entries(gaps).map(([what, gap]) => ({ size, who, what, gap }))).sort((a, b) => a.gap - b.gap)[0];
console.log(`check_cast_room: ${Object.entries(rigs).map(([who, { real }]) => `${who} ${real ? 'as in the game' : 'as a stand-in'}`).join(', ')}; ${rows.length} places, every clip and every cue: nothing is touched, the nearest is ${least.what} (${least.size} ${least.who}, ${least.gap.toFixed(1)} px). OK`);
