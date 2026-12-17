/**
 * Regenerate src/game/config.ts from the Tanuki Tally maths.
 *
 *   node design/sync_math_config.mjs
 *
 * Source of truth: math-sdk/games/TanukiTally狸貸帳房 (found by its id, wp/tools/math_game_dir.mjs)
 *   library/configs/config_fe_TanukiTally.json  board, paylines, paytable, modes, padding reels
 *   game_config.py                               the BONUS rules and ranges the client prints
 *
 * Every player-facing number (rows, reels, line count, paytable, prices, max
 * win, coin and pile multiplier ranges, RESPINS, unlock sizes, win-level
 * thresholds) is read here, so the rules page, the buy menu and the board can
 * never describe a different game from the one the maths plays. Re-run after
 * every math change; the build runs it first.
 *
 * Written as compact JSON: nothing reads the generated file by eye.
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { mathGameDir } from '../../../tools/math_game_dir.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const appRoot = path.resolve(here, '..');
const GAME_ID = 'TanukiTally';
const MATH_DIR = mathGameDir(GAME_ID);
const MATH_CONFIG = path.join(MATH_DIR, `library/configs/config_fe_${GAME_ID}.json`);
const OUT = path.join(appRoot, 'src/game/config.ts');

const EXPECTED_REELS = 5;
const EXPECTED_ROWS = 3;
const EXPECTED_LINES = 50;
// C is the unflipped ore (flips to W or a prize ore), POT the sack WILD, S the
// dynamite. W only ever appears in wins (a flipped ore), never on a reveal.
const EXPECTED_SYMBOLS = ['H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'C', 'POT', 'W', 'S'];
const EXPECTED_MODES = ['base', 'buy_coin', 'bonus', 'bonus_plus'];

const fail = (lines) => {
	console.error('Math config failed validation:');
	for (const line of lines) console.error(`  - ${line}`);
	process.exit(1);
};

if (!fs.existsSync(MATH_CONFIG)) fail([`not found: ${MATH_CONFIG} (run the game's run.py first)`]);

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
const constNumber = (name) => {
	const single = src.match(new RegExp(`^${name}\\s*=\\s*([\\d.]+)`, 'm'))?.[1];
	if (single !== undefined) return need(Number(single), name);
	// `A, B = 6, 4` (tuple assignment)
	for (const m of src.matchAll(/^([A-Z_]+(?:\s*,\s*[A-Z_]+)+)\s*=\s*([\d.]+(?:\s*,\s*[\d.]+)+)/gm)) {
		const names = m[1].split(',').map((v) => v.trim());
		const values = m[2].split(',').map((v) => Number(v.trim()));
		if (names.includes(name)) return need(values[names.indexOf(name)], name);
	}
	return need(undefined, name);
};
const constIntTuple = (name) =>
	need(src.match(new RegExp(`^${name}\\s*=\\s*\\(([^)]*)\\)`, 'm'))?.[1], name)
		.split(',')
		.map((v) => v.trim())
		.filter(Boolean)
		.map(Number);
// {int: weight, ...} -> sorted keys (the weights stay in the maths)
const constDictKeys = (name) =>
	[...need(src.match(new RegExp(`^${name}\\s*=\\s*\\{([^}]*)\\}`, 'm'))?.[1], name).matchAll(/(\d+)\s*:/g)]
		.map((m) => Number(m[1]))
		.sort((a, b) => a - b);
// {"NAME": weight, ...} -> names
const constDictNames = (name) =>
	[...need(src.match(new RegExp(`^${name}\\s*=\\s*\\{([^}]*)\\}`, 'm'))?.[1], name).matchAll(/"(\w+)"\s*:/g)].map((m) => m[1]);

const coinMults = constDictKeys('COIN_MULTS');
const buyCoinMults = constDictKeys('BUY_COIN_MULTS');
const bonus = {
	respins: constNumber('RESPINS'),
	reels: constNumber('BONUS_REELS'),
	rows: constNumber('BONUS_ROWS'),
	openRows: constNumber('OPEN_ROWS'),
	coinsMults: constDictKeys('COINS_MULTS'),
	goldsMults: constDictKeys('GOLDS_MULTS'),
	bullionMult: constNumber('BULLION_MULT'),
	unlockSizes: constDictKeys('UNLOCK'),
	upperSymbols: constDictNames('UPPER_BASE'),
	plusDoubled: need(src.match(/^GOOD_ITEMS\s*=\s*\(([^)]*)\)/m)?.[1], 'GOOD_ITEMS')
		.split(',')
		.map((v) => v.trim().replace(/"/g, ''))
		.filter(Boolean),
};
const winLevelsMatch = need(src.match(/self\.win_levels\s*=\s*\(([^)]*)\)/)?.[1], 'self.win_levels');
const winLevels = winLevelsMatch.split(',').map((v) => Number(v.trim())).filter((v) => !Number.isNaN(v));
const potReels = constIntTuple('POT_REELS');
// scatters that open the BONUS: the smallest key of the base game's freespin_triggers
const triggerLine = need(src.match(/self\.freespin_triggers\s*=\s*\{\s*self\.basegame_type:\s*\{([^}]*)\}/)?.[1], 'freespin_triggers');
const bonusTrigger = Math.min(...[...triggerLine.matchAll(/(\d+)\s*:/g)].map((m) => Number(m[1])));
const buyCoinMinPrize = constNumber('BUY_COIN_MIN_PRIZE');

const sanity = [];
if (coinMults[0] !== 2 || coinMults[coinMults.length - 1] !== 30) sanity.push(`coin multipliers ${coinMults[0]}-${coinMults.at(-1)}`);
if (bonus.reels !== 6 || bonus.rows !== 4 || bonus.openRows !== 2) sanity.push(`BONUS grid ${bonus.reels}x${bonus.rows}, ${bonus.openRows} open`);
if (winLevels.length !== 4) sanity.push(`win levels ${winLevels}`);
for (const name of ['COINS', 'GOLDS', 'BULLION', 'POT', 'KEY', 'TELLER'])
	if (!bonus.upperSymbols.includes(name)) sanity.push(`upper-row symbol ${name} missing`);
if (sanity.length) fail(sanity.map((s) => `unexpected ${s}: the client draws a different board`));

const maxWin = raw.betModes.base.max_win;
for (const [mode, info] of Object.entries(raw.betModes))
	if (info.max_win !== maxWin) fail([`${mode} max win ${info.max_win} differs from base ${maxWin}`]);

const config = {
	gameID: raw.gameID,
	numReels: raw.numReels,
	numRows: raw.numRows,
	betModes: raw.betModes,
	paylines,
	paytable,
	symbols,
	paddingReels: { basegame: strips },
	maxWin,
	winLevels,
	potReels,
	bonusTrigger,
	coinMults: { min: coinMults[0], max: coinMults[coinMults.length - 1] },
	buyCoin: { minPrize: buyCoinMinPrize, mults: { min: buyCoinMults[0], max: buyCoinMults[buyCoinMults.length - 1] } },
	bonus,
};

const header = `// GENERATED FILE - do not edit by hand.
// Source: math-sdk/games/TanukiTally狸貸帳房 (library/configs/config_fe_TanukiTally.json + game_config.py)
// Regenerate with: node design/sync_math_config.mjs
`;
fs.writeFileSync(OUT, `${header}export default ${JSON.stringify(config)};\n`, 'utf8');

const kb = (fs.statSync(OUT).size / 1024).toFixed(1);
console.log(`Wrote ${path.relative(appRoot, OUT)} (${kb} KB)`);
console.log(`  board ${raw.numReels} x ${raw.numRows[0]}, ${lineKeys.length} lines; symbols ${Object.keys(symbols).sort().join(', ')}`);
console.log(`  coin ${config.coinMults.min}-${config.coinMults.max}x; sack WILD on reels ${potReels.map((r) => r + 1).join(', ')}`);
console.log(`  BONUS ${bonus.reels}x${bonus.rows} (${bonus.openRows} open), RESPINS ${bonus.respins}, piles ${bonus.coinsMults.join('/')} | ${bonus.goldsMults.join('/')} | ${bonus.bullionMult}, keys open ${bonus.unlockSizes.join('/')}`);
console.log(`  win levels ${winLevels.join('/')}x, max win ${maxWin}x; ${bonusTrigger} dynamite open the BONUS`);
for (const [mode, info] of Object.entries(raw.betModes)) console.log(`  ${mode}: ${info.cost}x, rtp ${info.rtp}`);
