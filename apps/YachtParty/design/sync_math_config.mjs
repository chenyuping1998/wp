/**
 * Regenerate src/game/config.ts from the Yacht Party maths.
 *
 *   node design/sync_math_config.mjs
 *
 * Source of truth: math-sdk/games/YachtParty
 *   library/configs/config_fe_YachtParty.json    board, paylines, paytable, modes, padding reels
 *   game_config.py                               the feature rules and ranges the client prints
 *
 * Every player-facing number (rows, reels, line count, paytable, prices, max
 * win, FREE GAME spins per letter count, guest multipliers, the host level
 * ladder, the BONUS seat multipliers and RESPINS, the balloon prizes, win-level
 * thresholds) is read here, so the rules page, the buy menu and the board can
 * never describe a different game from the one the maths plays. Re-run after
 * every math change; the build runs it first.
 *
 * Written as compact JSON: nothing reads the generated file by eye.
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const appRoot = path.resolve(here, '..');
const GAME_ID = 'YachtParty';
const MATH_DIR = path.resolve(appRoot, `../../../math-sdk/games/${GAME_ID}`);
const MATH_CONFIG = path.join(MATH_DIR, `library/configs/config_fe_${GAME_ID}.json`);
const OUT = path.join(appRoot, 'src/game/config.ts');

const EXPECTED_REELS = 5;
const EXPECTED_ROWS = 3;
const EXPECTED_LINES = 10;
// EVENTS.md: F the guest (valued in the FREE GAME), S1 the love letter (FREE
// GAME scatter), S2 the VIP invitation (BONUS scatter), W the host (FREE GAME
// wild). BOOTH / EMPTY are BONUS-board cells, not reel symbols; if the maths
// lists them in config_fe, add them here deliberately rather than loosening this.
const EXPECTED_SYMBOLS = ['H1', 'H2', 'H3', 'H4', 'F', 'L1', 'L2', 'L3', 'L4', 'L5', 'S1', 'S2', 'W'];
const EXPECTED_MODES = ['base', 'ante', 'buy_fg', 'buy_bonus', 'buy_fg_deluxe'];

const fail = (lines) => {
	console.error('Math config failed validation:');
	for (const line of lines) console.error(`  - ${line}`);
	process.exit(1);
};

if (!fs.existsSync(MATH_CONFIG)) fail([`not found: ${MATH_CONFIG} (the ${GAME_ID} maths has not been generated yet: run games/${GAME_ID}/run.py first)`]);

const raw = JSON.parse(fs.readFileSync(MATH_CONFIG, 'utf8'));
const problems = [];

if (raw.gameID !== GAME_ID) problems.push(`gameID is "${raw.gameID}", expected "${GAME_ID}"`);
if (raw.numReels !== EXPECTED_REELS) problems.push(`numReels ${raw.numReels}, expected ${EXPECTED_REELS}`);
if (!Array.isArray(raw.numRows) || raw.numRows.some((n) => n !== EXPECTED_ROWS))
	problems.push(`numRows ${JSON.stringify(raw.numRows)}, expected ${EXPECTED_REELS} x ${EXPECTED_ROWS}`);

const paylines = raw.paylines ?? {};
const lineKeys = Object.keys(paylines);
if (lineKeys.length !== EXPECTED_LINES) problems.push(`${lineKeys.length} paylines, expected ${EXPECTED_LINES}`);
for (const key of lineKeys) {
	const line = paylines[key];
	if (!Array.isArray(line) || line.length !== EXPECTED_REELS || line.some((r) => r < 0 || r >= EXPECTED_ROWS))
		problems.push(`payline ${key} is not ${EXPECTED_REELS} rows in 0..${EXPECTED_ROWS - 1}`);
}

const strips = raw.paddingReels?.basegame;
if (!Array.isArray(strips) || strips.length !== EXPECTED_REELS) problems.push('paddingReels.basegame missing or wrong reel count');

const symbols = {};
for (const entry of raw.symbols ?? []) for (const [name, info] of Object.entries(entry)) symbols[name] = info;
const missing = EXPECTED_SYMBOLS.filter((name) => !(name in symbols));
const extra = Object.keys(symbols).filter((name) => !EXPECTED_SYMBOLS.includes(name));
if (missing.length) problems.push(`symbols missing from math config: ${missing.join(', ')}`);
if (extra.length) problems.push(`symbols the client has no placeholder for: ${extra.join(', ')}`);
for (const strip of strips ?? [])
	for (const cell of strip)
		if (!EXPECTED_SYMBOLS.includes(cell.name)) problems.push(`padding reel symbol ${cell.name} has no placeholder`);

const modesMissing = EXPECTED_MODES.filter((m) => !(m in (raw.betModes ?? {})));
const modesExtra = Object.keys(raw.betModes ?? {}).filter((m) => !EXPECTED_MODES.includes(m));
if (modesMissing.length) problems.push(`bet modes missing: ${modesMissing.join(', ')}`);
if (modesExtra.length) problems.push(`bet modes with no client meta: ${modesExtra.join(', ')}`);

// Every payout is a whole number of 0.10x units (the RGS rejects anything else).
const paytable = {};
for (const [name, info] of Object.entries(symbols)) {
	if (!info.paytable) continue;
	paytable[name] = {};
	for (const entry of info.paytable)
		for (const [kind, value] of Object.entries(entry)) {
			paytable[name][kind] = value;
			if (Math.abs(Math.round(value * 10) - value * 10) > 1e-9)
				problems.push(`${name} ${kind}-of-a-kind pays ${value}, not a multiple of 0.10`);
		}
}
if (problems.length) fail(problems);

// --- figures that only exist in game_config.py ----------------------------
const src = fs.readFileSync(path.join(MATH_DIR, 'game_config.py'), 'utf8');
const need = (value, what) => {
	if (value === undefined || value === null || (typeof value === 'number' && Number.isNaN(value))) fail([`could not read ${what} from game_config.py`]);
	return value;
};
const constNumber = (name) => need(Number(src.match(new RegExp(`^${name}\\s*=\\s*([\\d.]+)`, 'm'))?.[1]), name);
/** NAME = (1, 2, 3) -> [1, 2, 3] */
const constNumberTuple = (name) =>
	need(src.match(new RegExp(`^${name}\\s*=\\s*\\(([^)]*)\\)`, 'm'))?.[1], name)
		.split(',')
		.map((v) => v.trim())
		.filter(Boolean)
		.map(Number);
/** NAME = ("a", "b") -> ['a', 'b'] */
const constNameTuple = (name) =>
	[...need(src.match(new RegExp(`^${name}\\s*=\\s*\\(([^)]*)\\)`, 'm'))?.[1], name).matchAll(/"(\w+)"/g)].map((m) => m[1]);
/** NAME = {3: 10, 4: 15} -> { 3: 10, 4: 15 } */
const constIntDict = (name) => {
	const body = need(src.match(new RegExp(`^${name}\\s*=\\s*\\{([^}]*)\\}`, 'm'))?.[1], name);
	return Object.fromEntries([...body.matchAll(/(\d+)\s*:\s*([\d.]+)/g)].map((m) => [Number(m[1]), Number(m[2])]));
};

const winLevels = need(src.match(/self\.win_levels\s*=\s*\(([^)]*)\)/)?.[1], 'self.win_levels')
	.split(',')
	.map((v) => Number(v.trim()))
	.filter((v) => !Number.isNaN(v));
const fgSpins = constIntDict('FG_SPINS');
const levels = constIntDict('LEVELS');
const fgMults = constNumberTuple('FG_MULT_VALUES');
const bonusMults = constNumberTuple('BONUS_MULT_VALUES');
const bonusRespins = constNumber('BONUS_RESPINS');
const balloonPrizes = constNameTuple('BALLOON_PRIZES');
/** how many cells the spotlight / the fireworks turn into guests (the keys of the count tables) */
const range = (name) => {
	const keys = Object.keys(constIntDict(name)).map(Number);
	return { min: Math.min(...keys), max: Math.max(...keys) };
};
const specials = { spotlight: range('SPOTLIGHT_CELLS'), fireworks: range('FIREWORKS_CELLS') };
// scatters on the first board that open a feature: the smallest key of the base game's freespin_triggers
const triggerLine = need(src.match(/self\.freespin_triggers\s*=\s*\{\s*self\.basegame_type:\s*dict\((\w+)\)/)?.[1], 'freespin_triggers');
if (triggerLine !== 'FG_SPINS') fail([`freespin_triggers reads ${triggerLine}, expected FG_SPINS`]);
const scatterTrigger = Math.min(...Object.keys(fgSpins).map(Number));

const sanity = [];
if (winLevels.length !== 4) sanity.push(`win levels ${winLevels}`);
if (JSON.stringify(Object.keys(levels).map(Number)) !== '[0,4,8,12]') sanity.push(`host level steps ${Object.keys(levels)}`);
if (fgMults[0] !== 2 || fgMults.at(-1) !== 5000) sanity.push(`guest multipliers ${fgMults[0]}-${fgMults.at(-1)}`);
if (bonusMults[0] !== 1 || bonusMults.at(-1) !== 50) sanity.push(`BONUS seat multipliers ${bonusMults[0]}-${bonusMults.at(-1)}`);
const knownPrizes = ['wildPlus', 'guestPlus', 'freeSpinsPlus2', 'level2', 'reelIn'];
if (balloonPrizes.some((p) => !knownPrizes.includes(p)) || balloonPrizes.length !== knownPrizes.length)
	sanity.push(`balloon prizes ${balloonPrizes.join(', ')}`);
if (sanity.length) fail(sanity.map((s) => `unexpected ${s}: the client draws a different game`));

const maxWin = raw.betModes.base.max_win;
for (const [mode, info] of Object.entries(raw.betModes))
	if (info.max_win !== maxWin) fail([`${mode} max win ${info.max_win} differs from base ${maxWin}`]);
// config_fe comes from the last maths run, game_config.py may be newer: the prices must agree
for (const [mode, name] of [['buy_fg', 'BUY_FG_COST'], ['buy_bonus', 'BUY_BONUS_COST'], ['buy_fg_deluxe', 'BUY_FG_DELUXE_COST']])
	if (raw.betModes[mode].cost !== constNumber(name))
		fail([`${mode} costs ${raw.betModes[mode].cost}x in config_fe but ${name} is ${constNumber(name)} in game_config.py: re-run the maths`]);
const freeStrips = raw.paddingReels?.freegame;
if (!Array.isArray(freeStrips) || freeStrips.length !== EXPECTED_REELS) fail(['paddingReels.freegame missing or wrong reel count']);

/** guest looks: four tiers by multiplier (EVENTS.md), FREE GAME and BONUS ranges */
const tiers = (values, firsts) => firsts.map((from, i) => values.filter((v) => v >= from && (i === firsts.length - 1 || v < firsts[i + 1])));
const fgTiers = tiers(fgMults, [2, 15, 50, 500]);
const bonusTiers = tiers(bonusMults, [1, 3, 8, 20]);
if (fgTiers.some((t) => !t.length) || bonusTiers.some((t) => !t.length)) fail(['a guest tier has no multiplier in it']);

const config = {
	gameID: raw.gameID,
	numReels: raw.numReels,
	numRows: raw.numRows,
	betModes: raw.betModes,
	paylines,
	paytable,
	symbols,
	paddingReels: { basegame: strips, freegame: freeStrips },
	maxWin,
	winLevels,
	scatterTrigger,
	fgSpins,
	/** host count collected before the spin -> collect multiplier */
	levels,
	fgMults,
	fgTiers,
	/** BONUS board: every reel, three seat rows and the booth row under them (EVENTS.md) */
	bonus: { reels: raw.numReels, seats: 3, respins: bonusRespins, mults: bonusMults, tiers: bonusTiers },
	balloonPrizes,
	specials,
};

const header = `// GENERATED FILE - do not edit by hand.
// Source: math-sdk/games/${GAME_ID} (library/configs/config_fe_${GAME_ID}.json + game_config.py)
// Regenerate with: node design/sync_math_config.mjs
`;
fs.writeFileSync(OUT, `${header}export default ${JSON.stringify(config)};\n`, 'utf8');

const kb = (fs.statSync(OUT).size / 1024).toFixed(1);
console.log(`Wrote ${path.relative(appRoot, OUT)} (${kb} KB)`);
console.log(`  board ${raw.numReels} x ${raw.numRows[0]}, ${lineKeys.length} lines; symbols ${Object.keys(symbols).sort().join(', ')}`);
console.log(`  FREE GAME ${Object.entries(fgSpins).map(([k, v]) => `${k}->${v}`).join(' ')}; guests ${fgMults.join('/')}; levels ${Object.entries(levels).map(([k, v]) => `${k}:x${v}`).join(' ')}`);
console.log(`  BONUS ${raw.numReels} reels x 3 seats + booth, RESPINS ${bonusRespins}, seats ${bonusMults.join('/')}`);
console.log(`  balloons ${balloonPrizes.join(', ')}; win levels ${winLevels.join('/')}x, max win ${maxWin}x`);
for (const [mode, info] of Object.entries(raw.betModes)) console.log(`  ${mode}: ${info.cost}x, rtp ${info.rtp}`);
