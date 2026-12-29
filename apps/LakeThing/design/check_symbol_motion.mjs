// Gate (npm run check:art: it can only pass once the symbols are drawn and have motions of their own): the thirteen symbols must not animate the same, must be big enough to see, and must not be another game's.
//
// "Poor animations" has come back more often than any other tag, and twice the reason could be measured: every symbol ran
// one shared motion, and a reskin kept the motions written for the objects of the game it was cut from.
//
// TWO tables are checked, because the bug had two halves:
//
//   win   `src/game/symbolWinMotion.ts`  — what a symbol does while it is lit
//   land  `src/game/symbolLandMotion.ts` — what it does as it touches down
//
// Landing was the shared-squash half, and it is seen far more often: every
// symbol lands on every spin, only a few ever win.
//
// Each table is sampled over the window the player actually sees, the channels
// are z-scored against pooled statistics so no single channel dominates, and the
// pairwise RMS distance between traces is reported. A table fails if:
//
//   1. a symbol in SYMBOL_INFO_MAP has no motion entry (it would silently get
//      the bland fallback, which is the original bug for that symbol)
//   2. a symbol's motion is essentially static
//   3. any two symbols are too similar
//   4. an overlay names an asset key that does not exist
//   5. a transform is out of sane bounds
//   6. (landing only) the motion has not returned to rest when it ends
//   7. a symbol's motion block is still the SIBLING APP's block for that symbol
//
// (4) matters more than it looks. `check_sprite_keys.mjs` only scans `key="…"`
// in .svelte files, so keys living in a .ts table are invisible to it — and a
// bad key in Pixi draws nothing at all while logging one line to a console
// nobody is reading during review.
//
// (6) exists because landing is one-shot where winning loops: `ReelSymbol`
// flips the symbol to 'static' the moment the landing reports complete, so any
// residual lean or glow is a one-frame snap. It caught two of the shipped
// landings mid-lean.
//
// (7) compares each symbol's own source block with EVERY block of the app this one was cut from, whatever its symbols are called
// there: a wholesale copy passes (1)-(6), because its symbols differ from each other exactly as well as the original's did. A row that
// only names a motion written over the table (`H2: flap,`) counts as that motion's source.

//   8. a lit symbol stands still between the peak of its drawn act and the moment its group is thrown, however long that is

// Usage: node design/check_symbol_motion.mjs [--report | --prove]
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const { SYMBOL_WIN_MOTION, HOLD_MS, VISIBLE_FLOOR, afterglow } = await import(
	path.join(appRoot, 'src/game/symbolWinMotion.ts')
);
const { SYMBOL_LAND_MOTION, LAND_MS, LAND_FLOOR } = await import(
	path.join(appRoot, 'src/game/symbolLandMotion.ts')
);

const problems = [];
const fail = (msg) => {
	problems.push(msg);
	console.log(`  !! ${msg}`);
};

// ── thresholds ───────────────────────────────────────────────────────────────
//
// Correlation distance, in [0, 2]. 1.0 is the value for two motions sharing no
// linear structure at all; below about 0.8 they visibly rhyme. Set from the
// measured spread rather than picked in advance — see --report for where the
// shipped tables actually sit.
//
// If a future change pushes a pair under this, the answer is to give one of them
// a different AXIS of movement or a different TEMPORAL signature (a repeating
// beat against a continuous sway). Making an existing motion merely bigger does
// not help and, before the shape fix below, appeared to make things worse.
//
// Both tables are held to the same bar. The landing table was drafted expecting
// to need a lower one — every landing is the same event, a thing arriving and
// coming to rest inside 240ms, so they all share a decaying envelope — and it
// did, at first, with H1/H4/W clustered at 0.39-0.71. The fix was the motions,
// not the number: give one a single smooth lean instead of a ring-down, give one
// a second thud, give one a rebound past rest. It now sits at 0.95.
const MIN_PAIR_DISTANCE = { win: 0.9, land: 0.9 };
// A symbol whose trace barely varies is static, which passes a difference test
// trivially and fails the player completely.
const MIN_MOTION_ENERGY = 0.35;

// ── the visibility floor ─────────────────────────────────────────────────────
//
// Distance and energy are both computed on z-scored traces, which is to say both
// are blind to amplitude on purpose. That blindness shipped three times: twelve
// motions, provably different from each other, and most of them under 4px on a
// 118px cell. The third `poor animation` came back after they had been made
// visible but not bold, and the instruction was 大破大立 — big or gone.
//
// So the floor is now a build failure rather than a report. A symbol clears it
// by reaching the floor on ANY ONE channel it uses: rotation, offset, scale or bloom. The tables raise
// themselves to it (boostToFloor in symbolWinMotion.ts), so this asserts the
// property rather than being the thing that enforces it — which is the point, a
// gate that can only be satisfied by the code it checks proves nothing.
const BLOOM_FLOOR = 0.5;
const floorFor = (label) => (label === 'win' ? VISIBLE_FLOOR : LAND_FLOOR);

const CHANNELS = ['scaleX', 'scaleY', 'rotation', 'dx', 'dy', 'bloomAlpha'];
const SAMPLE_MS = 10;

// The windows the player actually sees.
//
// The win window was 1400ms, "so no symbol is judged on a partial loop" — which
// had it backwards. `Board.svelte` holds a winning cell for WIN_HOLD_MS (480ms)
// and then flips it to postWinStatic, so a symbol built on a 1100ms loop shows
// its first 44% and nothing more. Scoring over 1400ms meant most of the score
// came from time no player has ever seen, and it hid the fact that four symbols
// had beats too long to fit. Judge the visible window; if a beat does not
// complete inside it, that is the bug, not the measurement.
// Taken from the table's own HOLD_MS rather than restated as 600, which is what
// it used to say: SymbolWinAnim holds a winning cell for HOLD_MS and the number
// has since moved (480 -> 620), so a literal here would have quietly gone back
// to scoring a window the player no longer sees.
const WINDOW_MS = { win: HOLD_MS, land: LAND_MS };

// ── 1. every symbol on the board has a motion, in BOTH tables ────────────────
const constants = fs.readFileSync(path.join(appRoot, 'src/game/constants.ts'), 'utf8');
const mapBlock = constants.match(/SYMBOL_INFO_MAP\s*=\s*\{([\s\S]*?)\n\}/);
const boardSymbols = mapBlock
	? [...mapBlock[1].matchAll(/^\s*([A-Z][A-Z0-9]*)\s*:/gm)].map((m) => m[1])
	: null;
if (!boardSymbols) fail('could not read SYMBOL_INFO_MAP from src/game/constants.ts');

const assets = ['assets.ts', 'lakeAssets.ts'].map((name) => fs.readFileSync(path.join(appRoot, 'src/game', name), 'utf8')).join('\n');
const knownAssetKeys = new Set(
	[...assets.matchAll(/^\s{1,2}([A-Za-z][A-Za-z0-9_]*)\s*:\s*\{/gm)].map((m) => m[1]),
);

/**
 * Sample one table, run every check against it, and return its pair distances.
 * Both tables go through the same code deliberately: the win table's own review
 * showed the measurement is easier to get wrong than the animation, so there is
 * only one measurement.
 */
const analyse = (label, table, windowMs, { mustEndAtRest = false } = {}) => {
	const names = Object.keys(table);
	const times = Array.from({ length: Math.floor(windowMs / SAMPLE_MS) + 1 }, (_, i) => i * SAMPLE_MS);

	if (boardSymbols) {
		for (const symbol of boardSymbols) {
			if (!table[symbol]) {
				fail(
					`[${label}] symbol ${symbol} is on the board but has no motion entry — it would fall back to the generic one`,
				);
			}
		}
		for (const symbol of names) {
			if (!boardSymbols.includes(symbol)) fail(`[${label}] table has ${symbol}, which is not a board symbol`);
		}
	}

	// ── sample ─────────────────────────────────────────────────────────────────
	const traces = {};
	const overlayKeysUsed = new Set();
	for (const name of names) {
		traces[name] = times.map((t) => {
			const frame = table[name].frame(t);
			for (const overlay of frame.overlays) overlayKeysUsed.add(overlay.key);

			// ── 5. sane bounds ──
			if (!(frame.scaleX > 0.5 && frame.scaleX < 1.8) || !(frame.scaleY > 0.5 && frame.scaleY < 1.8)) {
				fail(`[${label}] ${name} at t=${t}ms: scale (${frame.scaleX.toFixed(2)}, ${frame.scaleY.toFixed(2)}) is outside 0.5-1.8`);
			}
			if (Math.abs(frame.dx) > 0.25 || Math.abs(frame.dy) > 0.25) {
				fail(`[${label}] ${name} at t=${t}ms: offset (${frame.dx.toFixed(3)}, ${frame.dy.toFixed(3)}) leaves the cell`);
			}
			// Spinners are exempt by declaration. Everything else leaning past ~34
			// degrees is a bug, not a style: at this cell size the art starts
			// clipping its neighbours and reads as the sprite having come loose.
			if (!table[name].spins && Math.abs(frame.rotation) > 0.6) {
				fail(`[${label}] ${name} at t=${t}ms: rotation ${frame.rotation.toFixed(2)} rad is a tumble, not a lean — set spins:true if that is intended`);
			}
			if (frame.bloomAlpha < 0 || frame.bloomAlpha > 1) fail(`[${label}] ${name} at t=${t}ms: bloomAlpha ${frame.bloomAlpha} is outside 0-1`);

			return [...CHANNELS.map((c) => frame[c]), frame.overlays.reduce((sum, o) => sum + o.alpha, 0)];
		});

		// ── 5b. bold enough to be seen at all ──
		const floor = floorFor(label);
		const peak = { rotation: 0, offset: 0, scale: 0, bloom: 0 };
		for (const t of times) {
			const frame = table[name].frame(t);
			peak.rotation = Math.max(peak.rotation, Math.abs(frame.rotation));
			peak.offset = Math.max(peak.offset, Math.abs(frame.dx), Math.abs(frame.dy));
			peak.scale = Math.max(peak.scale, Math.abs(frame.scaleX - 1), Math.abs(frame.scaleY - 1));
			peak.bloom = Math.max(peak.bloom, frame.bloomAlpha);
		}
		const clears =
			peak.rotation >= floor.rotation - 1e-6 ||
			peak.offset >= floor.offset - 1e-6 ||
			peak.scale >= floor.scale - 1e-6 ||
			peak.bloom >= BLOOM_FLOOR;
		if (!clears) {
			fail(
				`[${label}] ${name} never clears the visibility floor: peaks are ` +
					`${(peak.rotation * 57.3).toFixed(1)}deg / ${(peak.offset * 118).toFixed(1)}px / ` +
					`${(peak.scale * 100).toFixed(0)}% / bloom ${peak.bloom.toFixed(2)}, floor is ` +
					`${(floor.rotation * 57.3).toFixed(0)}deg / ${(floor.offset * 118).toFixed(0)}px / ` +
					`${(floor.scale * 100).toFixed(0)}% / bloom ${BLOOM_FLOOR} — make it bigger or take it out`,
			);
		}

		// ── 6. one-shot motions must finish at rest ──
		//
		// Checked past the end as well as at it: a motion that only happens to
		// cross zero at t=LAND_MS is still leaning at t=LAND_MS+16ms, and a frame
		// can land either side of the boundary.
		if (mustEndAtRest) {
			for (const t of [windowMs, windowMs * 1.25]) {
				const frame = table[name].frame(t);
				const off = [
					['scaleX', frame.scaleX - 1, 0.02],
					['scaleY', frame.scaleY - 1, 0.02],
					['rotation', frame.rotation, 0.02],
					['dx', frame.dx, 0.01],
					['dy', frame.dy, 0.01],
					['bloomAlpha', frame.bloomAlpha, 0.05],
					['overlays', frame.overlays.reduce((s, o) => s + o.alpha, 0), 0.05],
				].filter(([, v, limit]) => Math.abs(v) > limit);
				if (off.length) {
					fail(
						`[${label}] ${name} has not settled at t=${Math.round(t)}ms: ` +
							off.map(([c, v]) => `${c}=${v.toFixed(3)}`).join(', ') +
							' — it will snap to rest in one frame when the symbol goes static',
					);
				}
			}
		}
	}

	// ── 4. overlay keys exist ──────────────────────────────────────────────────
	for (const key of overlayKeysUsed) {
		if (!knownAssetKeys.has(key)) {
			fail(`[${label}] overlay uses asset key "${key}", which is not in src/game/assets.ts — Pixi would draw nothing`);
		}
	}

	// ── z-score against pooled stats ───────────────────────────────────────────
	const channelCount = CHANNELS.length + 1;
	const mean = [];
	const stdev = [];
	for (let c = 0; c < channelCount; c++) {
		const values = names.flatMap((n) => traces[n].map((row) => row[c]));
		const m = values.reduce((a, b) => a + b, 0) / values.length;
		mean.push(m);
		stdev.push(Math.sqrt(values.reduce((a, b) => a + (b - m) ** 2, 0) / values.length) || 1);
	}
	const z = {};
	for (const name of names) z[name] = traces[name].map((row) => row.map((v, c) => (v - mean[c]) / stdev[c]));

	// ── 2. each symbol actually moves ──────────────────────────────────────────
	const energy = {};
	for (const name of names) {
		let total = 0;
		for (let c = 0; c < channelCount; c++) {
			const column = z[name].map((row) => row[c]);
			const m = column.reduce((a, b) => a + b, 0) / column.length;
			total += column.reduce((a, b) => a + (b - m) ** 2, 0) / column.length;
		}
		energy[name] = Math.sqrt(total);
		if (energy[name] < MIN_MOTION_ENERGY) {
			fail(`[${label}] ${name} barely moves (energy ${energy[name].toFixed(2)} < ${MIN_MOTION_ENERGY}) — it is effectively a static sprite`);
		}
	}

	// ── 3. no two symbols are alike ────────────────────────────────────────────
	//
	// Distance is measured on SHAPE, not amplitude, and that distinction was a bug
	// in the first version of this file. Comparing raw traces, two quiet motions
	// scored as similar however differently shaped they were — H1 was given a
	// sharper, more distinctive beat and its score against H2 got WORSE, purely
	// because the new motion was smaller. That is the metric answering the wrong
	// question.
	//
	// "Do these two animate the same way?" is a question about shape. So each
	// symbol's trace is centred and scaled to unit length first, and the distance
	// between the unit vectors is what is thresholded — a correlation distance in
	// [0, 2], where 0 means identical motion at any amplitude and 2 means exactly
	// opposed. Whether a motion is big enough to see is a separate question, and it
	// has its own separate check above.
	//
	// It is also why this table can describe shape alone and leave weight to
	// `ReelSymbol`'s per-tier amplitude: scaling a whole motion up or down does
	// not move it in this metric at all.
	const unit = (name) => {
		const flat = [];
		for (let c = 0; c < channelCount; c++) {
			const column = z[name].map((row) => row[c]);
			const m = column.reduce((a, b) => a + b, 0) / column.length;
			for (const v of column) flat.push(v - m);
		}
		const norm = Math.sqrt(flat.reduce((a, b) => a + b * b, 0)) || 1;
		return flat.map((v) => v / norm);
	};
	const shapes = {};
	for (const name of names) shapes[name] = unit(name);

	const pairs = [];
	for (let i = 0; i < names.length; i++) {
		for (let j = i + 1; j < names.length; j++) {
			const a = shapes[names[i]];
			const b = shapes[names[j]];
			let sum = 0;
			for (let k = 0; k < a.length; k++) sum += (a[k] - b[k]) ** 2;
			pairs.push([Math.sqrt(sum), names[i], names[j]]);
		}
	}
	pairs.sort((a, b) => a[0] - b[0]);
	for (const [distance, a, b] of pairs) {
		if (distance < MIN_PAIR_DISTANCE[label]) {
			fail(`[${label}] ${a} and ${b} animate too alike (${distance.toFixed(2)} < ${MIN_PAIR_DISTANCE[label]}) — give one of them a different axis of movement`);
		}
	}

	if (process.argv.includes('--report')) {
		console.log(`\n  [${label}] motion energy per symbol:`);
		console.log('   ' + names.map((n) => `${n}=${energy[n].toFixed(2)}`).join('  '));
		console.log(`  [${label}] closest pairs:`);
		for (const [d, a, b] of pairs.slice(0, 6)) console.log(`    ${d.toFixed(2)}  ${a} / ${b}`);
		console.log(`  [${label}] furthest: ${pairs.at(-1)[0].toFixed(2)}  ${pairs.at(-1)[1]} / ${pairs.at(-1)[2]}`);
	}

	return { names, pairs };
};

const win = analyse('win', SYMBOL_WIN_MOTION, WINDOW_MS.win);
const land = analyse('land', SYMBOL_LAND_MOTION, WINDOW_MS.land, { mustEndAtRest: true });

// ── 8. what is lit never stands still ────────────────────────────────────────
//
// In any 0.2 s from a tenth of a second after the peak on, one corner of the picture or another moves by STIRS of the cell or more (2.4 px of 118), and never leaves its place by more than STAYS_IN.
const STIRS = 0.02;
const STAYS_IN = 0.1;
const DRAWN = ['SymbolWinAnim'].map((name) => [name, fs.readFileSync(path.join(appRoot, `src/components/${name}.svelte`), 'utf8')]);
const stands = (glow, drawn) => {
	const seen = [];
	const corners = (name, t) => {
		const { rotation, x, y, scale } = glow(name, t);
		return [[-0.4, -0.4], [0.4, -0.4], [-0.4, 0.4], [0.4, 0.4]].map(([cx, cy]) => {
			const [sx, sy] = [cx * scale.x, cy * scale.y];
			return [sx * Math.cos(rotation) - sy * Math.sin(rotation) + x - cx, sx * Math.sin(rotation) + sy * Math.cos(rotation) + y - cy];
		});
	};
	for (const name of boardSymbols ?? []) {
		if (corners(name, 0).some(([x, y]) => Math.hypot(x, y) > 1e-6)) seen.push(`[glow] ${name} jumps at the peak of its act`);
		for (let from = 0.1; from < 3; from += 0.05) {
			const frames = Array.from({ length: 13 }, (_, i) => corners(name, from + i / 60));
			const most = Math.max(...[0, 1, 2, 3].flatMap((c) => frames.flatMap((a) => frames.map((b) => Math.hypot(a[c][0] - b[c][0], a[c][1] - b[c][1])))));
			if (most < STIRS) {
				seen.push(`[glow] ${name} stands still ${from.toFixed(2)} s after its peak (${(most * 118).toFixed(1)} px in 0.2 s)`);
				break;
			}
			if (frames.some((four) => four.some(([x, y]) => Math.hypot(x, y) > STAYS_IN))) {
				seen.push(`[glow] ${name} leaves its place ${from.toFixed(2)} s after its peak`);
				break;
			}
		}
	}
	for (const [name, code] of drawn) if (!/afterglow\(/.test(code)) seen.push(`[glow] ${name}.svelte leaves what is lit standing at its peak`);
	// the clock of a paying cell runs for as long as the cell is there
	const clock = drawn.find(([name]) => name === 'SymbolWinAnim')[1].match(/const tick = \(now: number\) => \{([\s\S]*?)\n\t\t\};/)?.[1];
	if (!clock) seen.push('[glow] SymbolWinAnim.svelte has no tick where this check looks');
	else if (!/^\t\t\traf = requestAnimationFrame\(tick\);$/m.test(clock)) seen.push('[glow] SymbolWinAnim stops its clock while the cell is still lit');
	return seen;
};
/** --prove: how many counterexamples nobody noticed so far */
let unnoticed = null;
if (process.argv.includes('--prove')) {
	const part = (change) => (...args) => {
		const now = afterglow(...args);
		return { ...now, ...change(now, ...args) };
	};
	const patched = (from, to) => DRAWN.map(([name, code]) => [name, code.includes(from) ? code.replace(from, to) : code]);
	const CASES = {
		'it stands at its peak, as it did': [() => ({ rotation: 0, x: 0, y: 0, scale: { x: 1, y: 1 } }), DRAWN],
		'it goes on for half a second': [(name, t) => afterglow(name, t < 0.5 ? t : 0), DRAWN],
		'it goes on, too little to see': [part(({ rotation, x, y, scale }) => ({ rotation: rotation * 0.2, x: x * 0.2, y: y * 0.2, scale: { x: 1 + (scale.x - 1) * 0.2, y: 1 + (scale.y - 1) * 0.2 } })), DRAWN],
		'it begins in the middle of a swing': [(name, t) => afterglow(name, t + 0.3), DRAWN],
		'the clock of a cell stops when its burst is over': [afterglow, patched('\t\t\traf = requestAnimationFrame(tick);\n\t\t};', '\t\t\tif (elapsed < 90 + BURST_MS) raf = requestAnimationFrame(tick);\n\t\t};')],
	};
	let missed = 0;
	for (const [name, [glow, drawn]] of Object.entries(CASES)) {
		const seen = stands(glow, drawn);
		console.log(`${seen.length ? 'noticed' : 'MISSED '}  ${name}: ${seen[0] ?? '-'}`);
		if (!seen.length) missed++;
	}
	unnoticed = missed;
}
stands(afterglow, DRAWN).forEach(fail);

// ── 7. a symbol's landing must not be its win motion ─────────────────────────
//
// The two tables are checked against each other as well as within themselves.
// Landing and winning are different events and a player sees both within a
// second of each other on a winning spin; if a symbol arrives and pays with the
// same gesture, the win reads as a second landing rather than as a payout.
//
// Compared over the WIN window, not the landing window, and that choice is the
// whole validity of this check. Over 240ms both events are an impulse decaying
// away — so is every landing, that is what landing IS — and the first version,
// which compared over 240ms, scored W at 0.25 and would have failed a Wild whose
// two motions genuinely differ: its win re-punches on a beat at 300ms and 600ms,
// entirely outside the window it was being judged in. Comparing over 600ms, with
// the landing (correctly) at rest after 240ms, asks the question a player asks:
// across everything I can see of each event, are these the same gesture?
const CROSS_MIN = 0.75;
{
	const times = Array.from({ length: Math.floor(WINDOW_MS.win / SAMPLE_MS) + 1 }, (_, i) => i * SAMPLE_MS);
	const shapeOf = (motion) => {
		const rows = times.map((t) => {
			const f = motion.frame(t);
			return [...CHANNELS.map((c) => f[c]), f.overlays.reduce((s, o) => s + o.alpha, 0)];
		});
		const flat = [];
		for (let c = 0; c < CHANNELS.length + 1; c++) {
			const column = rows.map((r) => r[c]);
			const m = column.reduce((a, b) => a + b, 0) / column.length;
			for (const v of column) flat.push(v - m);
		}
		const norm = Math.sqrt(flat.reduce((a, b) => a + b * b, 0)) || 1;
		return flat.map((v) => v / norm);
	};
	const crossed = [];
	for (const name of land.names) {
		if (!SYMBOL_WIN_MOTION[name]) continue;
		const a = shapeOf(SYMBOL_LAND_MOTION[name]);
		const b = shapeOf(SYMBOL_WIN_MOTION[name]);
		let sum = 0;
		for (let k = 0; k < a.length; k++) sum += (a[k] - b[k]) ** 2;
		const d = Math.sqrt(sum);
		crossed.push([d, name]);
		if (d < CROSS_MIN) {
			fail(`[cross] ${name} lands the same way it wins (${d.toFixed(2)} < ${CROSS_MIN}) — the win would read as a second landing`);
		}
	}
	crossed.sort((a, b) => a[0] - b[0]);
	if (process.argv.includes('--report')) {
		console.log('\n  [cross] land vs win, closest:');
		for (const [d, n] of crossed.slice(0, 4)) console.log(`    ${d.toFixed(2)}  ${n}`);
	}
}

// ── 7. no symbol may still be wearing the sibling app's motion ───────────────
//
// Compared on SOURCE, not on sampled traces, and deliberately so. A trace
// comparison would need the sibling app's tables to be loadable and would then
// only tell us the two curves match — which is the symptom. The disease is that
// the block was never rewritten, and the block includes its design comment,
// which is where the mismatch is loudest and most damaging: a comment that
// describes the old object tells the next person to preserve its move.
//
// The similarity is a multiset overlap of normalised source lines: 1.00 is
// byte-identical once whitespace is collapsed, and a genuine rewrite that keeps
// the same helpers and the same field names lands well under 0.4. The bar is
// set at 0.60 — high enough that renaming a variable and reflowing a comment
// does not clear it, low enough that two symbols legitimately built from the
// same helper are not accused.
// the app this one was cut from (read only; not there on a machine without that worktree)
const SIBLING_APP = path.resolve(appRoot, '../../../wp-snails/apps/HereBeSnails');
const MAX_INHERITED = 0.6;

// Blocks that ARE still the sibling's, knowingly, with the reason and the date.
//
// This list is not an escape hatch, it is a to-do with a name on it: every
// entry prints on every build, so it cannot go quiet. Empty is the goal.
const KNOWN_INHERITED = {};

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

/** a row that is only the name of a motion: the motion, with the comment over it */
const resolved = (block, source) => {
	const named = block.map((line) => line.match(/^\t[A-Z][A-Z0-9]*\s*:\s*([a-z]\w*),\s*$/)?.[1]).find(Boolean);
	if (!named) return block;
	const lines = source.split('\n');
	const at = lines.findIndex((line) => new RegExp(`^const ${named}\\b.*= \\{$`).test(line));
	if (at < 0) return block;
	const end = lines.findIndex((line, n) => n > at && /^\};$/.test(line));
	let from = at;
	while (from && /^(\/\*\*| \*|\/\/)/.test(lines[from - 1])) from--;
	return lines.slice(from, end + 1);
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
 *    comment describing the old object tells the next person to preserve its move.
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
	// the lines every block has say nothing about whose it is
	const FRAME = /^(\},?|\}\),?;?|frame: \(t\) => \{|const u = (p\(t\)|Math\.min\(1, t \/ \w+\)|clamp\(t \/ \w+\));|hitScale: [\d.]+,|spins: true,|return rest\(\{|[A-Z]\w?: \{)$/;
	const lines = (block) => block.map((line) => line.trim().replace(/\s+/g, ' ')).filter((line) => line && !FRAME.test(line));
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

if (unnoticed !== null) {
	// the base app's bucket, moved out of the table under another name, with its comment rewritten
	const theirs = ['// BUCKET: set down on the edge of its foot, and it wobbles.', '\tL2: {', '\t\tframe: (t) => {', '\t\t\tconst u = p(t);', '\t\t\tconst lean = ring(u, 4.6, 1.1);', '\t\t\treturn rest({ rotation: 0.21 * lean, dx: 0.095 * lean, scaleY: 1 - 0.06 * hump(u, 0.22) });', '\t\t},', '\t},'];
	const ours = ['/** the part: it rocks on its corner */', 'const rocks: SymbolLandMotion = {', ...theirs.slice(2, -1).map((line) => line.slice(1).replaceAll('lean', 'tilt')), '};', 'const BASE_LAND_MOTION: Record<string, SymbolLandMotion> = {', '\tB: rocks,', '};'].join('\n');
	const is = sourceSimilarity(resolved(extractBlocks(ours, 'BASE_LAND_MOTION').B, ours), theirs);
	console.log(`${is >= MAX_INHERITED ? 'noticed' : 'MISSED '}  a motion of the base app under another name, written over the table: ${(is * 100).toFixed(0)}% the same source`);
	process.exit(unnoticed + (is >= MAX_INHERITED ? 0 : 1) ? 1 : 0);
}

{
	const tables = [
		['win', 'src/game/symbolWinMotion.ts', 'BASE_WIN_MOTION'],
		['land', 'src/game/symbolLandMotion.ts', 'BASE_LAND_MOTION'],
	];
	const scores = [];
	for (const [label, relative, tableName] of tables) {
		const siblingPath = path.join(SIBLING_APP, relative);
		if (!fs.existsSync(siblingPath)) {
			// Not a failure: the sibling app is a sibling, not a dependency, and it
			// may not be checked out. Say so rather than passing silently, because a
			// gate that quietly does nothing is worse than no gate.
			console.log(`  -- [inherited] ${siblingPath} not present, skipping the ${label} comparison`);
			continue;
		}
		const [mine, base] = [path.join(appRoot, relative), siblingPath].map((file) => fs.readFileSync(file, 'utf8'));
		const [ours, theirs] = [mine, base].map((source) => {
			const blocks = extractBlocks(source, tableName);
			return blocks && Object.fromEntries(Object.entries(blocks).map(([symbol, block]) => [symbol, resolved(block, source)]));
		});
		if (!ours || !theirs) {
			fail(`[inherited] could not read ${tableName} out of ${relative} in one of the two apps`);
			continue;
		}
		for (const symbol of Object.keys(ours)) {
			const [similarity, other] = Object.keys(theirs).map((name) => [sourceSimilarity(ours[symbol], theirs[name]), name]).sort((x, y) => y[0] - x[0])[0];
			scores.push([similarity, `${label}:${symbol} / ${other}`]);
			const excuse = KNOWN_INHERITED[`${label}:${symbol}`];
			if (similarity < MAX_INHERITED) continue;
			if (excuse) {
				console.log(`  ~~ [inherited] ${label} ${symbol} is still the base app's ${other} (${similarity.toFixed(2)}) — ALLOWLISTED: ${excuse}`);
			} else {
				fail(
					`[inherited] ${label} motion for ${symbol} is ${(similarity * 100).toFixed(0)}% the same source as ` +
						`the base app's ${other} — it was reskinned, not redesigned. Read what ${symbol} actually ` +
						`draws now and give it a motion that fits that object`,
				);
			}
		}
	}
	scores.sort((a, b) => b[0] - a[0]);
	if (process.argv.includes('--report')) {
		console.log('\n  [inherited] source similarity to the app this one was cut from, highest first:');
		for (const [s, name] of scores.slice(0, 26)) console.log(`    ${s.toFixed(2)}  ${name}`);
	}
}

console.log(
	problems.length === 0
		? `OK: ${win.names.length} win motions (closest ${win.pairs[0][0].toFixed(2)}/${MIN_PAIR_DISTANCE.win}), ` +
				`${land.names.length} land motions (closest ${land.pairs[0][0].toFixed(2)}/${MIN_PAIR_DISTANCE.land}), none of them the base app's`
		: `${problems.length} symbol-motion problem(s) found`,
);
process.exit(problems.length === 0 ? 0 : 1);
