#!/usr/bin/env node
/**
 * Gate: something moves on every page, at every shape of window (house rule C2). It counts what can be SEEN moving behind the board in
 * each scene: a thing counts when it moves all the time, goes further than a px or two, and most of everything it reaches is on the
 * page and not behind the board, the logo, the plate, the lead, the clock or the bar. Two pictures of one thing (the clouds in one window) count once.
 * And at night there is a sky in the window, behind everything else that is seen through it: its openings are holes in the wall.
 *
 *   node design/check_scene_layout.mjs            the counts
 *   node design/check_scene_layout.mjs --prove    ruins the table in memory and wants to be told
 */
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
const src = path.resolve(import.meta.dirname, '../src');
const { pageLayout } = await import(path.join(src, 'game/pageLayout.ts'));
const { actorsOf, boxAt, reachOf, takenBy } = await import(path.join(src, 'game/sceneLayout.ts'));
const { barBoost, barOn } = await import(path.join(src, 'components/ui/mummyBarGeometry.ts'));

/** the shapes that are asked for, and how many things have to move there; the others are only told */
const ASKED = { '1440x900': '16:10', '1280x800': '16:10', '1920x1080': '16:9', '1366x768': '16:9', '1024x768': '4:3', '1180x820': '4:3', '390x844': 'tall phone', '360x740': 'tall phone', '430x932': 'tall phone', '768x1024': 'tablet upright', '820x1180': 'tablet upright', '375x667': 'short phone', '360x640': 'short phone', '320x568': 'short phone' };
const TOLD = ['2560x1080', '844x390', '740x360', '667x375', '400x225', '600x960'];
const LEAST = 3;
/** the share of all it reaches that has to be free, px it has to go, px it has to be */
const FREE = 0.55;
const GOES = 2;
const SMALL = 9;
/** between the leaves and the shade of the lamp on its head: 2 % of the picture, or they are one lump beside the board */
const APART = 0.02 * 1920;
const SCENES = ['mg', 'hold', 'big'];

const on = (size, scene) => {
	const [width, height] = size.split('x').map(Number);
	const canvas = { width, height };
	const page = pageLayout(canvas, scene, barBoost(canvas));
	return { scene, page, canvas, bar: barOn(canvas, page, scene === 'mg' ? 'base' : 'fg') };
};
const inside = ({ x, y, width, height }, px, py) => px >= x && px <= x + width && py >= y && py <= y + height;
/** the share of `box` that nothing is in front of */
const freeOf = (box, { canvas }, taken) => {
	const N = 24;
	let free = 0;
	for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
		const [x, y] = [box.x + (box.width * (i + 0.5)) / N, box.y + (box.height * (j + 0.5)) / N];
		if (x >= 0 && y >= 0 && x <= canvas.width && y <= canvas.height && !taken.some((one) => inside(one, x, y))) free++;
	}
	return free / N ** 2;
};
/** the part of a picture that is looked at: a lamp is its shade, not its cord; what is seen through a window is as large as the window */
const partOf = (actor, reach) => (actor.clip ? actor.clip : actor.thing === 'day_lamp' ? { ...reach, y: actor.y + actor.h * 0.7, height: actor.h * 0.3 } : reach);
const count = (where, change) => {
	const actors = change(actorsOf(where));
	const { 'low wall': wall, ...taken } = takenBy(where);
	const seen = new Map();
	const hidden = [];
	for (const actor of actors) {
		if (actor.moves !== 'always' || actor.sky) continue;
		const reach = reachOf(actor);
		const part = partOf(actor, reach);
		const free = freeOf(part, where, Object.values(taken).concat(wall && !actor.front ? [wall] : []));
		const fine = free >= FREE && reach.goes >= GOES && Math.min(actor.w, actor.h) >= SMALL;
		if (fine) seen.set(actor.as, Math.max(seen.get(actor.as) ?? 0, free));
		else hidden.push(`${actor.id} ${(free * 100).toFixed(0)} % free, goes ${reach.goes.toFixed(1)} px, ${Math.min(actor.w, actor.h).toFixed(0)} px`);
	}
	return { seen, hidden, actors };
};
const judge = (change = (actors) => actors) => {
	const problems = [];
	const rows = [];
	for (const size of [...Object.keys(ASKED), ...TOLD]) for (const scene of SCENES) {
		const where = on(size, scene);
		const { seen, hidden, actors } = count(where, change);
		if (size in ASKED && seen.size < LEAST) problems.push(`${size} (${ASKED[size]}) ${scene}: ${seen.size} of the ${LEAST} things that have to be seen moving (${[...seen.keys()].join(', ') || 'none'}; not counted: ${hidden.join('; ') || 'nothing'})`);
		rows.push({ size, scene, kind: ASKED[size] ?? 'not asked for', n: seen.size, names: [...seen.keys()], hidden, now: actors.filter(({ moves }) => moves === 'now').map(({ as }) => as) });
		const [leaves, stand] = ['leaves', 'standlamp'].map((id) => actors.find((actor) => actor.id === id));
		if (leaves && stand && where.canvas.width > where.canvas.height) {
			const [a, b] = [reachOf(leaves), reachOf(stand)];
			const apart = b.x - (a.x + a.width);
			const wanted = APART * (stand.h / 540);
			if (apart < wanted - 0.5) problems.push(`${size} ${scene}: only ${apart.toFixed(0)} px between the leaves and the lamp on its head, ${wanted.toFixed(0)} are wanted`);
		}
		const through = actors.filter(({ clip }) => clip);
		if (through.length) {
			const [{ clip, thing, x, y, w, h }] = through;
			if (thing !== 'patch_night' || x > clip.x || y > clip.y || x + w < clip.x + clip.width || y + h < clip.y + clip.height || actors.findIndex(({ id }) => id === 'window') < actors.indexOf(through[0])) problems.push(`${size} ${scene}: the room's own wall is seen through the window`);
		}
		const lamp = actors.find(({ id }) => id === 'lamp');
		if (lamp && size in ASKED && where.canvas.width > where.canvas.height) {
			const k = Math.max(where.canvas.width / 1920, where.canvas.height / 1080);
			const share = 0.5 + (lamp.x - where.canvas.width / 2) / (1920 * k);
			// 4:3 cuts an eighth off either side
			if (where.canvas.width / where.canvas.height < 1.45 && share < 0.16) problems.push(`${size} ${scene}: the lamp hangs at ${(share * 100).toFixed(1)} % of the picture, 4:3 cuts it off before 16`);
			if (boxAt(lamp, 0).x < 0) problems.push(`${size} ${scene}: the lamp is cut off by the edge of the page`);
		}
	}
	return { problems, rows };
};

if (process.argv.includes('--prove')) {
	const CASES = {
		'nothing moves': (actors) => actors.map((actor) => ({ ...actor, how: { kind: 'still' } })),
		'everything stands behind the board': (actors) => actors.map((actor) => ({ ...actor, x: actor.x + 1e4 })),
		'the lamp is where 16:9 has it': (actors) => actors.map((actor) => (actor.id === 'lamp' ? { ...actor, x: 2 } : actor)),
		'leaves and lamp in one place': (actors) => actors.map((actor) => (actor.id === 'standlamp' ? { ...actor, x: actor.x - 90 } : actor)),
		'no sky in the window': (actors) => actors.filter(({ id }) => id !== 'night'),
		'... or it lies over the moon': (actors) => [...actors.filter(({ id }) => id === 'moon'), ...actors.filter(({ id }) => id !== 'moon')],
		'only the lamp is left': (actors) => actors.filter(({ id }) => id === 'lamp'),
	};
	let missed = 0;
	for (const [name, change] of Object.entries(CASES)) {
		const { problems } = judge(change);
		if (!problems.length) missed++;
		console.log(`${problems.length ? 'noticed' : 'MISSED '} ${name}: ${problems[0] ?? ''}`);
	}
	process.exit(missed ? 1 : 0);
}
const { problems, rows } = judge();
for (const { size, scene, kind, n, names, now, hidden } of rows) console.log(`${size.padEnd(10)} ${kind.padEnd(15)} ${scene.padEnd(5)} ${n}${n < LEAST ? ` (${LEAST} are wanted)` : ''}  ${names.join(', ')}${now.length ? `  | now and then: ${now.join(', ')}` : ''}${process.argv.includes('--report') && hidden.length ? `\n      not counted: ${hidden.join('; ')}` : ''}`);
if (problems.length) {
	console.error(`check_scene_layout: ${problems.length} problem(s)\n  ${problems.join('\n  ')}`);
	process.exit(1);
}
const asked = rows.filter(({ size }) => size in ASKED);
console.log(`OK: ${asked.length} pages, at least ${Math.min(...asked.map(({ n }) => n))} things to be seen moving on every one`);
