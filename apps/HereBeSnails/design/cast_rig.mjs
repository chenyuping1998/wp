#!/usr/bin/env node
/**
 * The cast without a browser: the rigs that are in the game, moved by the game's own code (castSpine43.ts, castActs.ts,
 * beastActs.ts), and the outline of what is on show (design/cast_hulls.json).
 *
 *   node design/cast_rig.mjs             measures how far every figure reaches and writes design/cast_reach.json
 *   node design/cast_rig.mjs --report    ... and lists it clip by clip, in % of the standing figure's height
 *   ... --pose < asked.json              where every drawing is: [{ who, clip, at: [s, ...], look }] (design/build_cast_stills.py)
 *   import { figure, outline, ... }      for the checks (check_cast.mjs)
 */
import { readFileSync, writeFileSync } from 'node:fs';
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
const { RigFigure, readRig } = await import(path.join(ROOT, 'src/game/castSpine43.ts'));
const { createActs } = await import(path.join(ROOT, 'src/game/castActs.ts'));
const { createBeastActs } = await import(path.join(ROOT, 'src/game/beastActs.ts'));
const { Rectangle, Texture, TextureSource } = await import('pixi.js');

export const LEADS = ['knight', 'scribe'];
export const BEASTS = ['dragon', 'hare', 'cat', 'snail', 'lion', 'owl'];
export const REACH_FILE = path.join(ROOT, 'design/cast_reach.json');
const json = (file) => JSON.parse(readFileSync(path.join(ROOT, file), 'utf8'));
const hulls = json('design/cast_hulls.json');
const rigs = {};
/** the file as it is delivered, and what the player reads out of it */
export const rigOf = (who) => (rigs[who] ??= (() => {
	const file = json(`static/assets/castSpine43/${who}/cast.json`);
	return { file, data: readRig(file) };
})());
const page = new TextureSource({ width: 16, height: 16 });
const blank = new Texture({ source: page, frame: new Rectangle(0, 0, 16, 16) });

/** a figure with the players of the game */
export const figure = (who) => {
	const { file, data } = rigOf(who);
	const rig = new RigFigure(data, () => blank);
	const said = [];
	rig.onEvent = (name) => said.push(name);
	if (LEADS.includes(who)) return { who, rig, file, said, acts: createActs(rig.state, who) };
	const acts = createBeastActs(rig, file.looks);
	rig.onEvent = (name) => {
		said.push(name);
		acts.heard(name);
	};
	return { who, rig, file, said, acts };
};
export const lengthOf = (who, clip) => rigOf(who).data.findAnimation(clip)?.duration ?? 0;

/** a boss's crown, and the bits knocked off it at a mark, fly up in front of whatever is there: no share in how high it reaches */
const loose = ({ rig }) => (rig.state.getTrack(0)?.animation?.name.startsWith('stage_up') ? /^(crown|bit)/ : /^(crown_loose|bit)/);
/** [left, top, right, bottom] of all that is on show, and which drawing it is that reaches furthest */
export const outline = ({ who, rig }) => {
	const flies = loose({ rig });
	const box = [Infinity, Infinity, -Infinity, -Infinity];
	const by = ['', '', '', ''];
	for (const { name, positions: p, alpha } of rig.drawn()) {
		if (alpha < 0.05 || flies.test(name)) continue;
		// corners: lower left, upper left, upper right, lower right
		const [ox, oy] = [p[2], p[3]];
		const [ux, uy, vx, vy] = [p[4] - ox, p[5] - oy, p[0] - ox, p[1] - oy];
		for (const [u, v] of hulls[who][name]) {
			const x = ox + ux * u + vx * v;
			const y = oy + uy * u + vy * v;
			if (x < box[0]) [box[0], by[0]] = [x, name];
			if (y < box[1]) [box[1], by[1]] = [y, name];
			if (x > box[2]) [box[2], by[2]] = [x, name];
			if (y > box[3]) [box[3], by[3]] = [y, name];
		}
	}
	return { box, by };
};
/** how far it reaches to the left and to the right at every height: bands of BAND units from the floor up (the first one
 *  is under the floor) */
export const BAND = 40;
export const widen = (sides, { who, rig }) => {
	const flies = loose({ rig });
	for (const { name, positions: p, alpha } of rig.drawn()) {
		if (alpha < 0.05 || flies.test(name)) continue;
		const [ox, oy] = [p[2], p[3]];
		const [ux, uy, vx, vy] = [p[4] - ox, p[5] - oy, p[0] - ox, p[1] - oy];
		const points = hulls[who][name].map(([u, v]) => [ox + ux * u + vx * v, oy + uy * u + vy * v]);
		points.forEach(([x0, y0], i) => {
			const [x1, y1] = points[(i + 1) % points.length];
			const steps = Math.max(1, Math.ceil(Math.abs(y1 - y0) / (BAND / 4)));
			for (let n = 0; n < steps; n++) {
				const x = x0 + ((x1 - x0) * n) / steps;
				const band = Math.max(0, Math.floor(-(y0 + ((y1 - y0) * n) / steps) / BAND) + 1);
				const side = (sides[band] ??= [0, 0]);
				side[0] = Math.max(side[0], -x);
				side[1] = Math.max(side[1], x);
			}
		});
	}
	return sides;
};
/** units between the middles of two that stand side by side, so that whatever both of them do they never touch */
export const apart = (left, right) => Math.max(...left.map((side, band) => (side && right[band] ? side[1] + right[band][0] : 0)));

export const STEP = 1 / 60;
/** the outline of `seconds` of it, frame by frame */
export const sweep = (own, seconds, { step = STEP, before = () => {}, box = [Infinity, Infinity, -Infinity, -Infinity], by = [], sides = null } = {}) => {
	for (let t = 0; t <= seconds + 1e-6; t += step) {
		before(t);
		own.rig.update(t ? step : 0);
		const now = outline(own);
		if (sides) widen(sides, own);
		for (let i = 0; i < 4; i++) if (i < 2 ? now.box[i] < box[i] : now.box[i] > box[i]) [box[i], by[i]] = [now.box[i], `${now.by[i]}@${t.toFixed(2)}`];
	}
	return { box, by };
};
export const unite = (a, b) => [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])];

// ── what the show makes them do ──────────────────────────────────────────────────────────────────────────────────
/** in the margin, and on a full-screen page (its card, its total, a big win) */
export const LEAD_CUES = {
	knight: { show: ['ready', 'settle', 'throw', 'throw', 'fallen', 'dud', 'scared', 'trigger', 'winBig'], page: ['cheer', 'cheerEnd', 'trigger', 'dud', 'fallen'] },
	scribe: { show: ['ready', 'settle', 'throw', 'fallen', 'strike', 'stamp', 'gild', 'dud', 'trigger', 'winBig'], page: ['cheer', 'cheerEnd', 'trigger', 'dud', 'fallen'] },
};
const SMALL = { stages: null, looks: ['whole', 'cracked', 'worn'], acts: ['enter', 'shake_off', 'brace', 'hit', 'taunt'] };
const BOSS = { looks: ['whole', 's1', 's2', 's3'], acts: ['enter', 'shake_off', 'brace', 'hit', 'taunt', 'stage_up', 'yield', 'yield_end'] };
const isBoss = (who) => who === 'lion' || who === 'owl';
const nextLook = { whole: 's1', s1: 's2', s2: 's3', s3: 's4' };

/** every act from every look, then on into its idle; and every act cut short by a blow */
const beastBoxes = (who, sides) => {
	const boxes = {};
	const add = (name, found) => {
		const old = boxes[name];
		if (!old) boxes[name] = found;
		else for (let i = 0; i < 4; i++) if (i < 2 ? found.box[i] < old.box[i] : found.box[i] > old.box[i]) [old.box[i], old.by[i]] = [found.box[i], found.by[i]];
	};
	const { looks, acts } = isBoss(who) ? BOSS : SMALL;
	const play = (own, clip, { look, lying = false, strength = 1, seconds, cut }) => {
		const real = clip === 'stage_up' && strength === 3 ? 'stage_up3' : clip;
		const length = seconds ?? (lengthOf(who, real) || 0.5);
		const act = { clip, at: 0, seconds: length, strength };
		return sweep(own, cut ?? length, { sides: clip === 'enter' ? null : sides, before: () => own.acts.follow({ act, begun: true, look, lying }) });
	};
	const rest = (own, look, lying, seconds) => sweep(own, seconds, { sides, before: () => own.acts.follow({ act: null, begun: false, look, lying }) });
	for (const look of looks) {
		const own = () => {
			const one = figure(who);
			one.acts.follow({ act: null, begun: false, look, lying: false });
			one.rig.update(0);
			return one;
		};
		add('idle', rest(own(), look, false, 3.2));
		for (const clip of acts) {
			const after = clip === 'stage_up' ? nextLook[look] : clip === 'enter' ? 'whole' : look;
			if (clip === 'stage_up' && after === 's4') continue;
			const one = own();
			add(clip, play(one, clip, { look: after, strength: clip === 'stage_up' ? Number(after[1]) : 3 }));
			if (clip === 'enter') continue;
			add(`${clip} to rest`, rest(one, after, false, 0.6));
			// a second blow lands in the middle of it
			const two = own();
			const length = lengthOf(who, clip) || 0.5;
			play(two, clip, { look: after, strength: clip === 'stage_up' ? Number(after[1]) : 3, cut: length * 0.4 });
			add(`${clip} cut by a blow`, play(two, 'hit', { look: after, strength: 3 }));
		}
		// it falls, out of the blow that fells it, and what comes after
		const down = isBoss(who) ? 's4' : 'worn';
		const one = own();
		play(one, 'hit', { look: down, strength: 3, cut: 0.05 });
		add('ko', play(one, 'ko', { look: down, lying: true, strength: 4 }));
		if (isBoss(who)) {
			add('ko_idle', rest(one, down, true, 3.2));
			add('ko_yield', play(one, 'ko_yield', { look: down, lying: true, seconds: 1 }));
		}
		if (who === 'snail') for (const clip of ['shell_in', 'shell_shake', 'shell_crack']) add(clip, play(one, clip, { look: down, lying: true }));
	}
	return boxes;
};
const downOf = (who) => {
	const own = figure(who);
	const look = isBoss(who) ? 's4' : 'worn';
	const before = () => own.acts.follow({ act: null, begun: false, look, lying: true });
	return sweep(own, isBoss(who) ? 3.2 : 0, { before }).box;
};

/**
 * How a lead's clips are held to its margin (marginLayout.ts leadIn): `still`, what it does while nothing happens, or while the
 * player waits for the board, stays clear of the frame and on the page; `often`, a round's own work; `rare`, the great moments.
 */
export const SORTS = {
	still: ['idle', 'idle_fidget', 'ready_in', 'ready', 'ready_up'],
	often: ['throw', 'toss', 'flick', 'stamp', 'gild', 'dud', 'slash'],
	rare: ['scared', 'win_big', 'win_big_loop', 'win_big_end', 'feature_start', 'cheer_ko'],
};
const RANK = ['still', 'often', 'rare'];
const sortOf = (clip) => {
	const rank = RANK.findIndex((sort) => SORTS[sort].includes(clip));
	if (rank < 0) throw new Error(`${clip} is of no sort: put it into SORTS (design/cast_rig.mjs)`);
	return rank;
};
/**
 * What the show can ask for after what (game/handlers). `settle` has come after `ready`, `cheered` is the `settle` after a big
 * win's banner, `alone` the figure that has had nothing to do for a while.
 */
const AFTER = {
	knight: {
		alone: ['ready', 'trigger'],
		ready: ['settle'],
		settle: ['throw', 'scared', 'trigger', 'ready'],
		throw: ['throw', 'fallen', 'strike', 'dud', 'winBig', 'ready', 'trigger'],
		fallen: ['throw', 'fallen', 'strike', 'dud', 'winBig', 'ready', 'trigger'],
		strike: ['fallen'],
		dud: ['throw', 'winBig', 'ready', 'trigger'],
		scared: ['ready'],
		trigger: ['settle'],
		winBig: ['settle'],
		cheered: ['ready', 'trigger'],
	},
	scribe: {
		alone: ['ready'],
		ready: ['settle'],
		settle: ['throw', 'gild', 'ready'],
		throw: ['throw', 'fallen', 'strike', 'dud', 'winBig', 'ready'],
		fallen: ['stamp', 'fallen'],
		strike: ['fallen'],
		stamp: ['stamp', 'throw', 'fallen', 'strike', 'dud', 'winBig', 'ready'],
		gild: ['winBig', 'ready'],
		dud: ['throw', 'winBig', 'ready'],
		winBig: ['settle'],
		cheered: ['ready'],
	},
};
/**
 * Seconds of a clip of the round's own work that are always seen before another one may cut it (check_cast.mjs holds it against
 * the show's beats). What the player can cut short by a press is cut anywhere; only the big win not before BANNER: a hand that
 * puts the banner away within half a second does so behind its opaque sheet (Win.svelte COVERED).
 */
export const CUT_FROM = 0.34;
const BANNER = 0.6;

/**
 * The lead in its margin: every cue the show can give, and every one of them cut short, from CUT_FROM on, by every one that can
 * come next. A clip that runs into another one belongs to the less strict sort of the two while the old pose dies away.
 */
const leadShow = (who) => {
	const boxes = {};
	const sorts = {};
	const add = (into, name, box, by) => {
		const old = (into[name] ??= { box: [...box], by: [...by] });
		for (let i = 0; i < 4; i++) if (i < 2 ? box[i] < old.box[i] : box[i] > old.box[i]) [old.box[i], old.by[i]] = [box[i], by[i]];
	};
	const begin = () => {
		const own = figure(who);
		let clip = own.acts.now();
		let before = null;
		let since = 0;
		const run = (seconds) => {
			for (let t = 0; t < seconds; t += STEP) {
				own.acts.tick(STEP);
				own.rig.update(STEP);
				const now = own.acts.now();
				if (now !== clip) [before, clip, since] = [clip, now, 0];
				else since += STEP * Math.max(1, own.rig.state.getTrack(0).timeScale);
				const mixed = before && since < own.rig.blend;
				const { box, by } = outline(own);
				const told = by.map((part) => `${part}@${own.acts.time().toFixed(2)}`);
				add(boxes, mixed ? `${before} into ${clip}` : clip, box, told);
				add(sorts, RANK[Math.max(sortOf(clip), mixed ? sortOf(before) : 0)], box, told);
			}
		};
		return { cue: own.acts.cue, run };
	};
	const first = {
		alone: ({ run }) => run(8.05),
		settle: ({ cue, run }) => (cue('ready'), run(0.5), cue('settle')),
		cheered: ({ cue, run }) => (cue('winBig'), run(2.5), cue('settle')),
	};
	// the knight's second throw of two is another one than the first
	for (const turn of who === 'knight' ? [0, 1] : [0]) for (const [cue, next] of Object.entries(AFTER[who])) {
		const open = () => {
			const own = begin();
			if (turn) (own.cue('throw'), own.run(1.2));
			(first[cue] ?? (({ cue: give }) => give(cue)))(own);
			return own;
		};
		open().run(cue === 'alone' ? 12 : 3);
		const free = ['alone', 'ready', 'settle', 'scared', 'cheered'].includes(cue) ? STEP : cue === 'winBig' ? BANNER : CUT_FROM;
		for (const other of next) for (let at = free; at < (cue === 'alone' ? 3.2 : cue === 'winBig' ? 2.6 : 1.7); at += STEP) {
			const own = open();
			own.run(at);
			own.cue(other);
			own.run(0.25);
		}
	}
	return { boxes, sorts };
};
/** ... and on a full-screen page, whose cues come in any order */
const leadPage = (who) => {
	const boxes = {};
	const run = (own, seconds, sort) => {
		for (let t = 0; t <= seconds; t += STEP) {
			own.acts.tick(STEP);
			own.rig.update(STEP);
			const { box, by } = outline(own);
			const name = sort ?? own.acts.now();
			const old = (boxes[name] ??= { box: [...box], by: [...by] });
			for (let i = 0; i < 4; i++) if (i < 2 ? box[i] < old.box[i] : box[i] > old.box[i]) [old.box[i], old.by[i]] = [box[i], `${by[i]}@${own.acts.time().toFixed(2)}`];
		}
	};
	const cues = LEAD_CUES[who].page;
	for (const cue of cues) {
		const own = figure(who);
		own.acts.cue(cue);
		run(own, 2.4);
		for (const other of new Set(cues)) for (const at of [0.1, 0.25, 0.4, 0.55]) {
			const two = figure(who);
			two.acts.cue(cue);
			for (let t = 0; t < at; t += STEP) { two.acts.tick(STEP); two.rig.update(STEP); }
			two.acts.cue(other);
			run(two, 0.3, 'one cue into another');
		}
	}
	return boxes;
};

const round = (box) => box.map((value) => Math.round(value * 10) / 10);
export const measure = (who) => {
	const lead = LEADS.includes(who);
	const sides = [];
	const { boxes, sorts } = lead ? leadShow(who) : { boxes: beastBoxes(who, sides), sorts: null };
	const all = (them) => Object.entries(them).filter(([name]) => name !== 'enter').map(([, { box }]) => box).reduce(unite);
	const more = lead ? leadPage(who) : null;
	return { reach: round(all(boxes)), ...(lead ? { page: round(all(more)), ...Object.fromEntries(RANK.map((sort) => [sort, round(sorts[sort].box)])) } : { idle: round(unite(rigOf(who).file.box, boxes.idle.box)), enter: round(boxes.enter.box), down: round(downOf(who)) }), clips: Object.fromEntries(Object.entries(boxes).map(([name, { box }]) => [name, round(box)])), by: boxes, sorts, more, sides };
};

/** one clip by itself, at these seconds: per time the drawings back to front with their corners, and the bones asked for */
export const poses = ({ who, clip, at, look = 'whole', bones = [] }) => {
	const own = figure(who);
	own.rig.blend = 0;
	if (own.file.looks) own.rig.dress = own.file.looks[look] ?? {};
	own.rig.state.setAnimation(0, clip, false);
	let t = 0;
	return at.map((time) => {
		own.rig.update(time - t);
		t = time;
		return { t, drawn: own.rig.drawn().map(({ name, positions, alpha }) => ({ name, alpha, p: [...positions] })), bones: Object.fromEntries(bones.map((name) => [name, own.rig.bone(name)])) };
	});
};

if (process.argv[1] === import.meta.filename && process.argv.includes('--pose')) {
	console.log(JSON.stringify(JSON.parse(readFileSync(0, 'utf8')).map(poses)));
} else if (process.argv[1] === import.meta.filename) {
	const out = {};
	const sides = {};
	for (const who of [...LEADS, ...BEASTS]) {
		const { by, sorts, more, sides: own, ...found } = measure(who);
		out[who] = found;
		if (own.length) sides[who] = own;
		const { box } = rigOf(who).file;
		const height = -box[1];
		console.log(`${who.padEnd(7)} stands ${box.map((v) => v.toFixed(0)).join(' ')}  reaches ${found.reach.map((v) => v.toFixed(0)).join(' ')}  in heights: left ${(-found.reach[0] / height).toFixed(3)} right ${(found.reach[2] / height).toFixed(3)} up ${(-found.reach[1] / height).toFixed(3)}`);
		if (sorts) for (const sort of RANK) console.log(`   ${sort.padEnd(6)} in heights: left ${(-sorts[sort].box[0] / height).toFixed(4)} ${sorts[sort].by[0]}  right ${(sorts[sort].box[2] / height).toFixed(4)} ${sorts[sort].by[2]}`);
		if (process.argv.includes('--report')) for (const [name, { box: b, by: parts }] of [...Object.entries(by), ...Object.entries(more ?? {}).map(([name, found]) => [`page: ${name}`, found])]) console.log(`   ${name.padEnd(24)} ${['left', 'up', 'right', 'down'].map((side, i) => `${side} ${(((i < 2 ? box[i] - b[i] : b[i] - box[i]) / height) * 100).toFixed(1)} ${parts[i]}`).join('  |  ')}`);
	}
	// as they stand in every shape of the page: slot by slot (src/game/marginLayout.ts)
	out.apart = BEASTS.slice(1).map((who, i) => Math.ceil(apart(sides[BEASTS[i]], sides[who])));
	console.log(`side by side, from middle to middle: ${out.apart.join(' ')}`);
	writeFileSync(REACH_FILE, `{\n${Object.entries(out).map(([who, found]) => `"${who}": ${JSON.stringify(found)}`).join(',\n')}\n}\n`);
}
