/**
 * Regenerate src/game/config.ts from the math SDK's generated frontend config.
 *
 * The math build writes library/configs/config_fe_HotLap.json; this
 * copies it across so the two can never drift by hand-editing. Re-run after
 * every math change:
 *
 *   node design/sync_math_config.mjs
 *
 * Written as compact JSON rather than pretty-printed: the padding reels alone
 * are 5 x 320 symbols, and one object per line would make the file thousands of
 * lines for no benefit — nothing reads this by eye.
 *
 * Figures the math config does NOT carry, which the client needs and which are
 * therefore lifted out of game_config.py below (module constants, 2026-12-20 math):
 *
 *   BUY_SPINS        spins each hostess's bought feature plays (roxy 15, jade 10)
 *   SCATTER_SPINS    3/4/5 scatters -> free spins
 *   POTION_VALUE     the potion multipliers (2x/3x/5x)
 *   BURN_VALUE       Full Burn multipliers of a reel with five Wilds
 *   OVERHEAT_AT / OVERHEAT_SPILL   the cell value that vents, and what it adds next door
 *   STICKY_LIMIT     most sticky Wilds Roxy's free spins hold
 *   POTION_LIMIT     highest multiplier one cell can hold in Jade's free spins
 *
 * Reading them from the Python rather than restating them here is the point: the
 * rules page and the buy cards print these numbers, and a copy that drifts from
 * the maths is exactly the kind of thing certification sends back.
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { mathGameDir } from '../../../tools/math_game_dir.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const appRoot = path.resolve(here, '..');
// the folder may carry a suffix after the id: no junction needed (wp/tools/math_game_dir.mjs)
const MATH_DIR = mathGameDir('HotLap');
const MATH_CONFIG = path.join(MATH_DIR, 'library/configs/config_fe_HotLap.json');
const OUT = path.join(appRoot, 'src/game/config.ts');

const EXPECTED_REELS = 5;
const EXPECTED_ROWS = 5;
// X and P belong to hold and spin (blank and coin). A symbol the maths emits
// that the client cannot draw is a blank cell in play.
const EXPECTED_SYMBOLS = [
	'H1', 'H2', 'H3', 'H4',
	'L1', 'L2', 'L3', 'L4', 'L5',
	'W', 'S',
];
// Each frontend choice maps to a separate mode for each hostess.
const EXPECTED_MODES = ['base', 'bonus', 'bonus300', 'bonus500', 'nitro5', 'nitro10', 'boost'].flatMap((m) => [`${m}_roxy`, `${m}_jade`]);

if (!fs.existsSync(MATH_CONFIG)) {
	console.error(`Math config not found: ${MATH_CONFIG}`);
	console.error('Run the math pipeline first (games/HotLap/run.py).');
	process.exit(1);
}

const raw = JSON.parse(fs.readFileSync(MATH_CONFIG, 'utf8'));
const publishDir = path.join(MATH_DIR, 'library/publish_files');
const { modes: publishedModes } = JSON.parse(fs.readFileSync(path.join(publishDir, 'index.json'), 'utf8'));
const published = new Map(publishedModes.map((mode) => [mode.name, mode]));
const problems = [];
if (publishedModes.length !== EXPECTED_MODES.length || published.size !== publishedModes.length) {
	problems.push('Official publish index has missing, extra, or duplicate modes');
}
for (const key of EXPECTED_MODES) {
	const mode = published.get(key);
	if (!mode || mode.cost !== raw.betModes?.[key]?.cost) {
		problems.push(`Official publish cost does not match the frontend config for ${key}`);
	} else if (!['events', 'weights'].every((field) => fs.existsSync(path.join(publishDir, mode[field])))) {
		problems.push(`Missing official books or lookup for ${key}`);
	}
}

if (raw.gameID !== 'HotLap') {
	problems.push(`gameID is "${raw.gameID}", expected "HotLap"`);
}
if (raw.numReels !== EXPECTED_REELS) {
	problems.push(`numReels is ${raw.numReels}, expected ${EXPECTED_REELS}`);
}
if (!Array.isArray(raw.numRows) || raw.numRows.some((n) => n !== EXPECTED_ROWS)) {
	problems.push(
		`numRows is ${JSON.stringify(raw.numRows)}, expected ${EXPECTED_REELS} x ${EXPECTED_ROWS}`,
	);
}
for (const gameType of ['basegame', 'freegame']) {
	const strips = raw.paddingReels?.[gameType];
	if (!Array.isArray(strips) || strips.length !== raw.numReels) {
		problems.push(`paddingReels.${gameType} missing or wrong reel count`);
	}
}

// The math writes symbols as a list of single-key objects in arbitrary order.
// Flatten to a map so the paytable modal can look a symbol up directly.
const symbols = {};
for (const entry of raw.symbols) {
	for (const [name, info] of Object.entries(entry)) symbols[name] = info;
}
const missing = EXPECTED_SYMBOLS.filter((name) => !(name in symbols));
const extra = Object.keys(symbols).filter((name) => !EXPECTED_SYMBOLS.includes(name));
if (missing.length) problems.push(`symbols missing from math config: ${missing.join(', ')}`);
if (extra.length) problems.push(`symbols the client has no art for: ${extra.join(', ')}`);

const modesMissing = EXPECTED_MODES.filter((m) => !(m in (raw.betModes ?? {})));
const modesExtra = Object.keys(raw.betModes ?? {}).filter((m) => !EXPECTED_MODES.includes(m));
if (modesMissing.length) problems.push(`bet modes missing: ${modesMissing.join(', ')}`);
if (modesExtra.length) problems.push(`bet modes with no client meta: ${modesExtra.join(', ')}`);

// Every payout the RGS accepts is a whole number of 0.10x units; a line win is
// paytable x an integer multiplier, so an off-grid paytable entry fails books. Checked here as well as in the maths
// because this is the file the client actually prints from.
for (const [name, info] of Object.entries(symbols)) {
	for (const entry of info.paytable ?? []) {
		for (const [kind, value] of Object.entries(entry)) {
			if (kind === '99') continue; // registration-only rows
			if (Math.abs(Math.round(value * 10) - value * 10) > 1e-9) {
				problems.push(`${name} ${kind}-of-a-kind pays ${value}, not a multiple of 0.10`);
			}
		}
	}
}

if (problems.length) {
	console.error('Math config failed validation:');
	for (const p of problems) console.error(`  - ${p}`);
	process.exit(1);
}

// --- figures that only exist in game_config.py ---------------------------
const mathSource = fs.readFileSync(path.join(MATH_DIR, 'game_config.py'), 'utf8');

const readConst = (name) => {
	const m = mathSource.match(new RegExp(`^${name}\\s*=\\s*(\\{[^}]*\\}|\\d+)`, 'm'));
	if (!m) {
		console.error(`could not read ${name} from game_config.py`);
		process.exit(1);
	}
	if (/^\d+$/.test(m[1])) return Number(m[1]);
	const out = {};
	for (const [, key, value] of m[1].matchAll(/"?(\w+)"?\s*:\s*(\d+)/g)) out[key] = Number(value);
	return out;
};

const buySpinsSource = mathSource.match(/^BUY_SPINS[ 	]*=[ 	]*(\{[\s\S]*?^\})/m);
if (!buySpinsSource) throw new Error('Missing BUY_SPINS in game_config.py');
const buySpins = JSON.parse(buySpinsSource[1].replace(/,\s*}/g, '}'));
const startingWilds = readConst('STARTING_WILDS');
const vineSpreadInterval = readConst('VINE_SPREAD_INTERVAL');
const minPotionDrops = readConst('MIN_POTION_DROPS');
for (const [key, mode] of Object.entries(raw.betModes)) {
	if (!mode.buyBonus) continue;
	const [kind, hostess] = key.split('_');
	const spins = buySpins[kind]?.[hostess];
	if (!Number.isInteger(spins) || spins <= 0) throw new Error(`Missing BUY_SPINS for ${key}`);
	mode.spins = spins;
	if (kind === 'bonus') continue;
	if (hostess === 'roxy') {
		if (!startingWilds[kind] || !vineSpreadInterval[kind]) throw new Error(`Missing Wild rules for ${key}`);
		mode.startingWilds = startingWilds[kind];
		mode.vineSpreadInterval = vineSpreadInterval[kind];
	} else {
		if (!minPotionDrops[kind]) throw new Error(`Missing Potion rules for ${key}`);
		mode.minPotionDrops = minPotionDrops[kind];
	}
}
const scatterSpins = readConst('SCATTER_SPINS');
const potionValues = Object.keys(readConst('POTION_VALUE')).map(Number).sort((a, b) => a - b);
const stickyLimit = readConst('STICKY_LIMIT');
const potionLimit = readConst('POTION_LIMIT');
const burnValues = Object.keys(readConst('BURN_VALUE')).map(Number).sort((a, b) => a - b);
const overheatAt = readConst('OVERHEAT_AT');
const overheatSpill = readConst('OVERHEAT_SPILL');

const config = { ...raw, symbols, scatterSpins, potionValues, stickyLimit, potionLimit, burnValues, overheatAt, overheatSpill };

const header = `// GENERATED FILE - do not edit by hand.
// Source: math-sdk/games/HotLap/library/configs/config_fe_HotLap.json
// Regenerate with: node design/sync_math_config.mjs
`;

fs.writeFileSync(OUT, `${header}export default ${JSON.stringify(config)};\n`, 'utf8');

const kb = (fs.statSync(OUT).size / 1024).toFixed(1);
console.log(`Wrote ${path.relative(appRoot, OUT)} (${kb} KB)`);
console.log(`  board ${config.numRows[0]} x ${config.numReels}, ${Object.keys(config.paylines ?? {}).length} lines`);
console.log(`  symbols: ${Object.keys(symbols).sort().join(', ')}`);
console.log(`  scatters -> spins: ${JSON.stringify(scatterSpins)}`);
console.log(`  potions ${potionValues.join('/')}x, cell cap ${potionLimit}x, sticky Wilds cap ${stickyLimit}`);
for (const [mode, info] of Object.entries(config.betModes)) {
	const extra = info.spins ? `, ${info.spins} spins` : '';
	console.log(`  ${mode}: ${info.cost}x cost, max win ${info.max_win}x${extra}`);
}
console.log(`  rtp ${config.rtp}`);
