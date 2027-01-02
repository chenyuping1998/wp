// Gate: every symbol lands and wins with a motion of its own.
//
//   node design/check_symbol_motion.mjs [--report]
//
// Reviewers rejected a game of this family three times for "poor animation": all its symbols ran one shared motion with
// different art inside. The two tables are pure functions, so that can be measured:
//
//   win   src/game/symbolWinMotion.ts   what a paying symbol does (on top of winSwell, the same for all)
//   land  src/game/symbolLandMotion.ts  what a feature symbol does as it lands
//
// 2027-01-01: the nine paying symbols land with the whole motion in their drawings (design/build_symbol_stops.py), so their
// landings are measured there: every drawing is in the atlas, no two in a row are the same for long, the object travels far
// enough to be seen, and no two symbols' landings have the same outline through time.
//
// Fails when: 1. a board symbol has no entry; 2. two symbols of a table move alike (correlation distance of their
// traces, blind to size on purpose); 3. a motion is too small to see, or a landing is not smaller than the win;
// 4. it leaves sane bounds; 5. it does not start and end at rest (it would jump); 6. it jumps between two display
// frames; 7. a symbol wins the way it lands; 8. its source is still the game's this one was copied from.
import fs from 'fs';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url'; // file URL: a bare E:\ path is not a valid ESM specifier on Windows

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const load = (file) => import(pathToFileURL(path.join(appRoot, 'src/game', file)).href);
const { SYMBOL_WIN_MOTION, HOLD_MS, winSwell } = await load('symbolWinMotion.ts');
const { SYMBOL_LAND_MOTION, LAND_MS, landMotionMs } = await load('symbolLandMotion.ts');
const { ACTS } = await load('symbolFrameAct.ts');

const problems = [];
const fail = (msg) => {
	problems.push(msg);
	console.log(`  !! ${msg}`);
};

/** correlation distance, 0 (the same motion at any size) to 2 (opposite); about 1 for two that share nothing */
const MIN_PAIR_DISTANCE = 0.9;
const CROSS_MIN = 0.75;
/** the loudest channel of a motion reaches at least this: cells of the board, radians, share of the size */
const FLOOR = { win: { offset: 0.14, rotation: 0.2, scale: 0.2 }, land: { offset: 0.08, rotation: 0.12, scale: 0.13 } };
/** W and CAR have their quarter of a second, not a drawn act; the knight's ride draws those cells itself */
const SHORT = new Set(['W', 'CAR']);
const BOUNDS = { offset: 0.3, rotation: 0.45, scaleMin: 0.6, scaleMax: 1.45 };
/** most a drawing may move from one display frame to the next (a blow may: it is over in four) */
const STEP = { offset: 0.075, rotation: 0.09, scale: 0.17 };
const CHANNELS = ['scaleX', 'scaleY', 'rotation', 'dx', 'dy'];
const SAMPLE_MS = 10;
const FRAME_MS = 1000 / 60;

const constants = fs.readFileSync(path.join(appRoot, 'src/game/constants.ts'), 'utf8');
const mapBlock = constants.match(/SYMBOL_INFO_MAP\s*=\s*\{([\s\S]*?)\n\}/);
const boardSymbols = [...mapBlock[1].matchAll(/^\s*([A-Z][A-Z0-9]*)\s*:/gm)].map((m) => m[1]);

/** how loud a motion is: its biggest channel, each against the win's floor */
const loudness = (motion, ms) => {
	const peak = { offset: 0, rotation: 0, scale: 0 };
	for (let t = 0; t <= ms; t += 5) {
		const f = motion.frame(t);
		peak.offset = Math.max(peak.offset, Math.abs(f.dx), Math.abs(f.dy));
		peak.rotation = Math.max(peak.rotation, Math.abs(f.rotation));
		peak.scale = Math.max(peak.scale, Math.abs(f.scaleX - 1), Math.abs(f.scaleY - 1));
	}
	return peak;
};
const share = (peak, floor) => Math.max(peak.offset / floor.offset, peak.rotation / floor.rotation, peak.scale / floor.scale);

/** a motion's shape: its channels, scaled by what they are worth on the board, centred, as one unit vector */
const shapeOf = (motion, windowMs, scale) => {
	const flat = [];
	for (const [c, channel] of CHANNELS.entries()) {
		const column = [];
		for (let t = 0; t <= windowMs; t += SAMPLE_MS) column.push(motion.frame(t)[channel] / scale[c]);
		const mean = column.reduce((a, b) => a + b, 0) / column.length;
		for (const v of column) flat.push(v - mean);
	}
	const norm = Math.hypot(...flat) || 1;
	return flat.map((v) => v / norm);
};
const distance = (a, b) => Math.sqrt(a.reduce((sum, v, i) => sum + (v - b[i]) ** 2, 0));
/** pooled spread of each channel over a table */
const spread = (table, windowMs) => CHANNELS.map((channel) => {
	const values = Object.values(table).flatMap((motion) => {
		const column = [];
		for (let t = 0; t <= windowMs; t += SAMPLE_MS) column.push(motion.frame(t)[channel]);
		return column;
	});
	const mean = values.reduce((a, b) => a + b, 0) / values.length;
	return Math.sqrt(values.reduce((a, b) => a + (b - mean) ** 2, 0) / values.length) || 1;
});

const isPaying = (symbol) => /^[HL]\d$/.test(symbol);
{
	const atlas = JSON.parse(fs.readFileSync(path.join(appRoot, 'static/assets/sprites/lootKnight/symbolFrames/stop_frames.json'), 'utf8')).frames;
	const traces = {};
	for (const symbol of boardSymbols.filter(isPaying)) for (const kind of ['stop', 'win']) {
		const act = ACTS[kind][symbol];
		const boxes = act.keys.map((key) => atlas[key]?.spriteSourceSize);
		const missing = act.keys.filter((key) => !atlas[key]);
		if (missing.length) { fail(`[${kind}] ${symbol}: not in stop_frames.json: ${missing.join(' ')}`); continue; }
		if (Math.max(...act.holds) > 2) fail(`[${kind}] ${symbol} holds a drawing for ${Math.max(...act.holds)} frames`);
		const tops = boxes.map((b) => b.y);
		const travel = Math.max(...tops) - Math.min(...tops);
		if (travel < 14) fail(`[${kind}] ${symbol} travels ${travel} dots, too little to see`);
		// (the outline standing still is the book's hovering, never more than a few drawings)
		let still = 0, longest = 0;
		for (let i = 1; i < boxes.length - 4; i++) { still = JSON.stringify(boxes[i]) === JSON.stringify(boxes[i - 1]) ? still + 1 : 0; longest = Math.max(longest, still); }
		if (longest > 7) fail(`[${kind}] ${symbol} keeps one outline for ${longest} drawings`);
		traces[`${kind}:${symbol}`] = boxes.flatMap((b) => [b.x, b.y, b.w, b.h]);
		if (process.argv.includes('--report')) console.log(`    ${kind.padEnd(4)} ${symbol}: ${act.keys.length} drawings, ${travel} dots, still for ${longest}`);
	}
	// (only their outlines: the drop's tumble and the emerald's slicing leap much alike, 1.8 dots apart)
	for (const [i, [a, A]] of Object.entries(traces).entries()) for (const [b, B] of Object.entries(traces).slice(i + 1)) {
		if (a.split(':')[0] !== b.split(':')[0] && a.split(':')[1] !== b.split(':')[1]) continue;
		const n = Math.min(A.length, B.length);
		const mean = A.slice(0, n).reduce((sum, v, k) => sum + Math.abs(v - B[k]), 0) / n;
		if (mean < 1.5) fail(`[drawn] ${a} and ${b} move too much alike (${mean.toFixed(1)} dots apart)`);
	}
}

const closest = {};
for (const [label, table, windowMs, lengthOf] of [
	['win', SYMBOL_WIN_MOTION, HOLD_MS, () => HOLD_MS],
	['land', SYMBOL_LAND_MOTION, LAND_MS, landMotionMs],
]) {
	const names = Object.keys(table);
	for (const symbol of boardSymbols) if (!table[symbol] && !(label === 'land' && isPaying(symbol))) fail(`[${label}] ${symbol} is on the board but has no motion`);
	for (const symbol of names) if (!boardSymbols.includes(symbol)) fail(`[${label}] ${symbol} is not a board symbol`);
	for (const name of names) {
		const motion = table[name];
		const ms = lengthOf(name);
		const peak = loudness(motion, ms);
		if (!SHORT.has(name) && share(peak, FLOOR[label]) < 1)
			fail(`[${label}] ${name} is too small to see: ${peak.offset.toFixed(3)} cells, ${peak.rotation.toFixed(3)} rad, ${(peak.scale * 100).toFixed(0)}%`);
		for (const t of [0, ms, ms * 1.25]) {
			const f = motion.frame(t);
			if (Math.max(Math.abs(f.dx), Math.abs(f.dy), Math.abs(f.rotation), Math.abs(f.scaleX - 1), Math.abs(f.scaleY - 1)) > 0.004)
				fail(`[${label}] ${name} is not at rest at ${Math.round(t)} of ${Math.round(ms)} ms`);
		}
		let last = motion.frame(0);
		for (let t = FRAME_MS; t <= ms + FRAME_MS; t += FRAME_MS) {
			const f = motion.frame(t);
			if (Math.max(Math.abs(f.dx), Math.abs(f.dy)) > BOUNDS.offset || Math.abs(f.rotation) > BOUNDS.rotation || Math.min(f.scaleX, f.scaleY) < BOUNDS.scaleMin || Math.max(f.scaleX, f.scaleY) > BOUNDS.scaleMax)
				fail(`[${label}] ${name} is out of bounds at ${Math.round(t)} ms: ${JSON.stringify(f)}`);
			const step = { offset: Math.hypot(f.dx - last.dx, f.dy - last.dy), rotation: Math.abs(f.rotation - last.rotation), scale: Math.max(Math.abs(f.scaleX - last.scaleX), Math.abs(f.scaleY - last.scaleY)) };
			for (const [key, limit] of Object.entries(STEP)) if (step[key] > limit) fail(`[${label}] ${name} jumps at ${Math.round(t)} ms: ${key} ${step[key].toFixed(3)} in one frame (limit ${limit})`);
			last = f;
		}
	}
	const scale = spread(table, windowMs);
	const shapes = Object.fromEntries(names.map((name) => [name, shapeOf(table[name], windowMs, scale)]));
	const pairs = names.flatMap((a, i) => names.slice(i + 1).map((b) => [distance(shapes[a], shapes[b]), a, b])).sort((a, b) => a[0] - b[0]);
	for (const [d, a, b] of pairs) if (d < MIN_PAIR_DISTANCE) fail(`[${label}] ${a} and ${b} move too much alike (${d.toFixed(2)} < ${MIN_PAIR_DISTANCE})`);
	closest[label] = pairs[0][0];
	if (process.argv.includes('--report')) {
		console.log(`\n  [${label}] closest pairs: ${pairs.slice(0, 6).map(([d, a, b]) => `${a}/${b} ${d.toFixed(2)}`).join('  ')}`);
		for (const name of names) {
			const peak = loudness(table[name], lengthOf(name));
			console.log(`    ${name.padEnd(4)} ${(peak.offset * 147).toFixed(0).padStart(3)} units  ${((peak.rotation * 180) / Math.PI).toFixed(0).padStart(2)} deg  ${(peak.scale * 100).toFixed(0).padStart(2)}%`);
		}
	}
}

// the shared swell: at rest at both ends, no jump, and the biggest moment on the payoff
if (Math.abs(winSwell(0) - 1) > 1e-6 || Math.abs(winSwell(HOLD_MS) - 1) > 1e-6) fail('[win] the swell does not start and end at 1');
for (let t = 0; t < HOLD_MS; t += FRAME_MS) if (Math.abs(winSwell(t + FRAME_MS) - winSwell(t)) > 0.11) fail(`[win] the swell jumps at ${Math.round(t)} ms`);

// a landing is the small version of the symbol, and not the same gesture as its win
for (const name of Object.keys(SYMBOL_LAND_MOTION)) {
	if (SHORT.has(name)) continue;
	const [land, win] = [loudness(SYMBOL_LAND_MOTION[name], landMotionMs(name)), loudness(SYMBOL_WIN_MOTION[name], HOLD_MS)];
	if (share(land, FLOOR.win) >= share(win, FLOOR.win)) fail(`[cross] ${name} lands louder than it wins`);
	const both = { land: SYMBOL_LAND_MOTION[name], win: SYMBOL_WIN_MOTION[name] };
	const scale = spread(both, LAND_MS);
	const d = distance(shapeOf(both.land, LAND_MS, scale), shapeOf(both.win, LAND_MS, scale));
	if (d < CROSS_MIN) fail(`[cross] ${name} lands the way it wins (${d.toFixed(2)} < ${CROSS_MIN})`);
}

// ── still the other game's? ──────────────────────────────────────────────────────────────────────────────────────
// Loot Knight was copied from Hairpin Heat (front v9), which lives in the bounty-blade worktree. Compared on source,
// symbol by symbol, comments included: 1.00 is a copy, a rewrite with the same helpers lands well under 0.4.
const SIBLING_NAME = 'HairpinHeat';
const SIBLING_APP = [
	path.resolve(appRoot, `../${SIBLING_NAME}`),
	path.resolve(appRoot, `../../../wp-bounty-blade/apps/${SIBLING_NAME}`),
].find((dir) => fs.existsSync(dir)) ?? path.resolve(appRoot, `../${SIBLING_NAME}`);
const MAX_INHERITED = 0.6;

/**
 * Split a motion table into its per-symbol source blocks, each including the
 * design comment that sits above it — that comment is half of what this check
 * is looking for.
 */
const extractBlocks = (source, tableName) => {
	const declaration = source.indexOf(`const ${tableName}`);
	if (declaration < 0) return null;
	const open = source.indexOf('{', source.indexOf('=', declaration));
	if (open < 0) return null;
	const lines = source.slice(open + 1).split('\n');
	const blocks = {};
	let depth = 0;
	let current = null;
	let pending = [];
	for (const line of lines) {
		const trimmed = line.trim();
		if (depth === 0 && /^\};?$/.test(trimmed)) break;
		if (depth === 0) {
			const key = line.match(/^\t([A-Z][A-Z0-9]*)\s*:/);
			if (key) {
				current = key[1];
				blocks[current] = [...pending, line];
				pending = [];
			} else if (current === null || trimmed.startsWith('//')) {
				pending.push(line);
			} else {
				blocks[current].push(line);
			}
		} else if (current) {
			blocks[current].push(line);
		}
		for (const c of line) {
			if (c === '{' || c === '(' || c === '[') depth++;
			else if (c === '}' || c === ')' || c === ']') depth--;
		}
	}
	return blocks;
};

/** Multiset overlap of two lists, in [0, 1]. */
const overlap = (left, right) => {
	if (!left.length || !right.length) return 0;
	const counts = new Map();
	for (const item of left) counts.set(item, (counts.get(item) ?? 0) + 1);
	let shared = 0;
	for (const item of right) {
		const n = counts.get(item) ?? 0;
		if (n > 0) {
			shared++;
			counts.set(item, n - 1);
		}
	}
	return (2 * shared) / (left.length + right.length);
};

const commentLine = (line) => line.startsWith('//') || line.startsWith('*') || line.startsWith('/*');

/**
 * How much of this block is still the other block, in [0, 1].
 *
 * TWO measures, and the answer is the larger of them, because they each miss
 * something the other catches:
 *
 *  - LINES, comments included. Catches the wholesale copy, and catches the
 *    stale design comment, which is the part that does the ongoing damage: a
 *    comment describing a flamingo tells the next person to preserve a peck.
 *  - NUMBERS, comments excluded. Catches the LAUNDERED copy — rename `dip` to
 *    `pop`, rewrite the comment to say "briefcase", change nothing that moves.
 *    Verified: that edit dropped the line score to 0.55 and sailed through,
 *    while the numeric score stayed at 1.00. The numbers ARE the motion.
 *
 * 0 and 1 are dropped from the numeric side (every block is full of `1 +` and
 * `* 0`), and a block with fewer than four remaining constants does not get a
 * numeric score at all — there is not enough there to be evidence.
 */
const sourceSimilarity = (a, b) => {
	const lines = (block) => block.map((line) => line.trim().replace(/\s+/g, ' ')).filter(Boolean);
	const numbers = (block) =>
		lines(block)
			.filter((line) => !commentLine(line))
			.flatMap((line) => line.match(/-?\d+(?:\.\d+)?/g) ?? [])
			.filter((n) => n !== '0' && n !== '1');
	const byLine = overlap(lines(a), lines(b));
	const left = numbers(a);
	const right = numbers(b);
	const byNumber = left.length >= 4 && right.length >= 4 ? overlap(left, right) : 0;
	return Math.max(byLine, byNumber);
};

{
	const tables = [
		['win', 'src/game/symbolWinMotion.ts', 'SYMBOL_WIN_MOTION', 'BASE_WIN_MOTION'],
		['land', 'src/game/symbolLandMotion.ts', 'SYMBOL_LAND_MOTION', 'BASE_LAND_MOTION'],
	];
	const scores = [];
	for (const [label, relative, tableName, siblingTable] of tables) {
		const siblingPath = path.join(SIBLING_APP, relative);
		if (!fs.existsSync(siblingPath)) {
			// Hairpin Heat: Bounty Blade sits in the same worktree, so a missing table means the path is
			// wrong, not that the sibling is checked out elsewhere. The old "skip" is how this gate stayed
			// green for a whole fork; fail instead.
			fail(`[inherited] ${siblingPath} not present — rule 7 cannot compare the ${label} table`);
			continue;
		}
		const ours = extractBlocks(fs.readFileSync(path.join(appRoot, relative), 'utf8'), tableName);
		const theirs = extractBlocks(fs.readFileSync(siblingPath, 'utf8'), siblingTable);
		if (!ours || !theirs) {
			fail(`[inherited] could not read ${tableName} out of ${relative} in one of the two apps`);
			continue;
		}
		for (const symbol of Object.keys(ours)) {
			if (!theirs[symbol]) continue;
			const similarity = sourceSimilarity(ours[symbol], theirs[symbol]);
			scores.push([similarity, `${label}:${symbol}`]);
			if (similarity < MAX_INHERITED) continue;
			fail(`[inherited] ${label} motion for ${symbol} is ${(similarity * 100).toFixed(0)}% the same source as ${SIBLING_NAME}'s: give it a motion that fits what ${symbol} draws here`);
		}
	}
	scores.sort((a, b) => b[0] - a[0]);
	if (process.argv.includes('--report')) {
		console.log(`\n  [inherited] source similarity to apps/${SIBLING_NAME}, highest first:`);
		for (const [s, name] of scores.slice(0, 8)) console.log(`    ${s.toFixed(2)}  ${name}`);
	}
}

console.log(
	problems.length === 0
		? `OK: ${boardSymbols.length} symbols, no two winning alike (closest ${closest.win.toFixed(2)}) or landing alike (closest ${closest.land.toFixed(2)}), all seen, smooth and at rest at both ends`
		: `${problems.length} symbol-motion problem(s) found`,
);
process.exit(problems.length === 0 ? 0 : 1);
