// Audio cue guard for Starboard Sweetheart.
//
// The sound set does not go through the pixi asset registry: Sound.svelte
// fetches `${base}/assets/audio/<file>` at runtime from a plain string map, and
// the presentation names its moments with cue strings (cue('…') in the book
// handlers, soundOnce in stateGame). A cue with no file, or a file that is not
// on disk, fails the only way audio fails: silently, in front of the player.
//
// This reads both sides and fails the build when they disagree:
//
//   1. every cue the source raises — cue('x'), cue(a ? 'x' : 'y'),
//      { type: 'soundOnce', name: 'x' }, and the templated families
//      reel_stop_${…}, letter_land_${…}, invite_land_${…}, level_up_${…},
//      guest_collect_${…}, big_win_${…} expanded to their
//      members — is a key of CUES in Sound.svelte;
//   2. every cue the game's contract lists (the game's SPEC §5 and EVENTS.md, outside this repo) is
//      raised somewhere and mapped;
//   3. every file FILES / MUSIC points at exists under static/assets/audio,
//      and every file in static/assets/audio/yacht is one of them (no dead
//      payload);
//   4. every name Sound.svelte plays itself — play('x'), playLoop('x'),
//      stopLoop('x'), and CUES' values — is a key of FILES;
//   5. a templated cue whose prefix this check does not know fails, rather
//      than being skipped.
//
// Usage: node design/check_audio.mjs
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

const SOUND = path.join(appRoot, 'src/components/Sound.svelte');
const AUDIO = path.join(appRoot, 'static/assets/audio');
const SRC = path.join(appRoot, 'src');

let failures = 0;
const fail = (message) => {
	console.error(`check_audio: ${message}`);
	failures++;
};

// The cue families raised from a template literal, and their members (reels 1-5; one to three of a
// scatter kind, the letter S1 and the invitation S2; the FREE GAME level-ups x2 / x3 / x10; a guest's
// reply by her tier 1-4; win levels 2-5 = BIG / SUPER / MEGA / EPIC; a ladder dot's place in its group
// 1-4; the booth's three cards).
const FAMILIES = {
	reel_stop_: [1, 2, 3, 4, 5],
	letter_land_: [1, 2, 3],
	invite_land_: [1, 2, 3],
	level_up_: [2, 3, 10],
	guest_collect_: [1, 2, 3, 4],
	big_win_: [2, 3, 4, 5],
	dot_light_: [1, 2, 3, 4],
	booth_card_: [1, 2, 3],
};

// The contract: every moment the game scores (the game's SPEC §5 and EVENTS.md, outside this repo).
const CONTRACT = [
	...Object.entries(FAMILIES).flatMap(([prefix, members]) => members.map((n) => `${prefix}${n}`)),
	'host_land', 'guest_land', 'scatter_move', 'card_hook', 'card_fly', 'card_hit', 'line_win', 'bonus_trigger',
	'panel_bonus_in', 'panel_settle_in', 'transition_in', 'transition_out', 'balloons_in', 'balloon_pop',
	'balloon_end', 'retrigger', 'cork_pop', 'reel_in', 'spotlight', 'fireworks', 'cell_turn', 'spotlight_hold',
	'collect_multiply', 'collect_land', 'respins_reset', 'bonus_spin', 'seat_drop', 'tower_build', 'tower_pour',
	'tower_fall', 'booth_collect', 'bonus_end_flash', 'max_win',
	'respins_last', 'respin_close', 'tease_miss', 'plaque_miss', 'seat_suspense', 'level_charge', 'level_stamp',
	'ui_press', 'ui_press_spin', 'ui_hover',
];

const sound = fs.readFileSync(SOUND, 'utf8');

// ── Sound.svelte's maps ─────────────────────────────────────────────────────
const block = (re, what) => {
	const m = sound.match(re);
	if (!m) {
		fail(`could not find ${what} in Sound.svelte — has it been restructured?`);
		return '';
	}
	return m[1];
};
const pairs = (body) => {
	const out = new Map();
	for (const line of body.split('\n')) {
		const m = line.match(/^\s*(\w+):\s*'([^']+)'/);
		if (m) out.set(m[1], m[2]);
	}
	return out;
};
const FILES = pairs(block(/const FILES = \{([\s\S]*?)\n\t\} as const;/, 'the FILES map'));
const CUES = pairs(block(/const CUES: Record<string, FileName> = \{([\s\S]*?)\n\t\};/, 'the CUES map'));
const MUSIC = [...block(/const MUSIC = \{([\s\S]*?)\n\t\} as const;/, 'the MUSIC map').matchAll(/file:\s*'([^']+)'/g)].map((m) => m[1]);
if (!FILES.size) fail('FILES parsed as empty');
if (!CUES.size) fail('CUES parsed as empty');
if (MUSIC.length !== 3) fail(`MUSIC should hold the three loops (bgm_base, bgm_fg, bgm_bonus), found ${MUSIC.length}`);

// 3. files on disk, and nothing on disk that the maps do not name
// the scenes' sound beds ride on the MUSIC entries (ambFile, 12-04)
const AMB = [...block(/const MUSIC = \{([\s\S]*?)\n\t\} as const;/, 'the MUSIC map').matchAll(/ambFile:\s*'([^']+)'/g)].map((m) => m[1]);
for (const file of AMB) if (!fs.existsSync(path.join(AUDIO, file))) fail(`ambience assets/audio/${file} does not exist`);
const named = new Set([...FILES.values(), ...MUSIC, ...AMB]);
for (const [key, file] of FILES) if (!fs.existsSync(path.join(AUDIO, file))) fail(`FILES.${key} -> assets/audio/${file} does not exist`);
for (const file of MUSIC) if (!fs.existsSync(path.join(AUDIO, file))) fail(`music assets/audio/${file} does not exist`);
const shipped = fs.existsSync(path.join(AUDIO, 'yacht')) ? fs.readdirSync(path.join(AUDIO, 'yacht')) : [];
for (const f of shipped) if (!named.has(`yacht/${f}`)) fail(`static/assets/audio/yacht/${f} is shipped but no map names it`);
for (const f of fs.existsSync(AUDIO) ? fs.readdirSync(AUDIO) : []) {
	if (f !== 'yacht') fail(`static/assets/audio/${f}: only the yacht/ folder belongs here`);
}
for (const file of named) if (!file.startsWith('yacht/')) fail(`Sound.svelte names ${file}: every file lives in yacht/`);

// 4. every name Sound.svelte plays is a file
for (const [cue, file] of CUES) if (!FILES.has(file)) fail(`CUES.${cue} -> '${file}' is not a key of FILES`);
const played = new Set();
for (const m of sound.matchAll(/\b(?:play|playLoop|stopLoop)\(\s*'([^']+)'/g)) played.add(m[1]);
for (const name of played) if (!FILES.has(name)) fail(`Sound.svelte plays '${name}', which is not a key of FILES`);
for (const m of sound.matchAll(/\b(?:play|playLoop|stopLoop)\(\s*`([^`$]*)\$\{/g)) {
	const prefix = m[1];
	if (![...FILES.keys()].some((k) => k.startsWith(prefix))) fail(`Sound.svelte plays \`${prefix}\${…}\` but no FILES key starts with it`);
}

// ── 1. the cues the source raises ───────────────────────────────────────────
const scan = (dir) =>
	fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
		e.isDirectory() ? scan(path.join(dir, e.name)) : /\.(ts|svelte)$/.test(e.name) ? [path.join(dir, e.name)] : [],
	);
const raised = new Map(); // cue -> where
const raise = (name, where) => {
	if (!raised.has(name)) raised.set(name, where);
};
const expandTemplate = (tpl, where) => {
	const prefix = tpl.split('${')[0];
	const members = FAMILIES[prefix];
	if (!members) {
		fail(`${where}: cue \`${tpl}\` is built from a template this check does not know — add its family to FAMILIES`);
		return;
	}
	for (const n of members) raise(`${prefix}${n}`, where);
};
// the argument of a call, balanced over parentheses
const argOf = (text, open) => {
	let depth = 0;
	for (let i = open; i < text.length; i++) {
		if (text[i] === '(') depth++;
		else if (text[i] === ')' && --depth === 0) return text.slice(open + 1, i);
	}
	return '';
};
for (const file of scan(SRC)) {
	if (file === SOUND) continue;
	const text = fs.readFileSync(file, 'utf8');
	const rel = path.relative(appRoot, file);
	for (const m of text.matchAll(/\bcue\(/g)) {
		const arg = argOf(text, m.index + m[0].length - 1);
		if (!arg.trim() || /^\s*name\s*:\s*string\s*$/.test(arg)) continue; // the helper's own definition
		// cue(a === 'x' ? 'y' : 'z'): only the branches are names, not the condition's literals
		const named = arg.includes('?') ? arg.slice(arg.indexOf('?') + 1) : arg;
		const literals = [...named.matchAll(/'([^']+)'/g)].map((x) => x[1]);
		const templates = [...named.matchAll(/`([^`]*)`/g)].map((x) => x[1]);
		if (!literals.length && !templates.length) {
			fail(`${rel}: cue(${arg.trim()}) — a cue name this check cannot read; use a literal or a known family`);
			continue;
		}
		for (const l of literals) raise(l, rel);
		for (const t of templates) (t.includes('${') ? expandTemplate(t, rel) : raise(t, rel));
	}
	for (const m of text.matchAll(/type:\s*'soundOnce',\s*name\b\s*(:\s*(`[^`]*`|'[^']*'|[^,}\s]+))?/g)) {
		const raw = m[2];
		if (!raw) {
			// shorthand `name`: only the cue helper itself may forward a variable (its callers are read above)
			const line = text.slice(text.lastIndexOf('\n', m.index) + 1, text.indexOf('\n', m.index));
			if (!/const cue = \(name: string\) =>/.test(line)) fail(`${rel}: soundOnce with a name this check cannot read: ${line.trim()}`);
			continue;
		}
		if (raw.startsWith('`') && raw.includes('${')) expandTemplate(raw.slice(1, -1), rel);
		else if (raw.startsWith('`') || raw.startsWith("'")) raise(raw.slice(1, -1), rel);
		else fail(`${rel}: soundOnce with a name this check cannot read (name: ${raw}) — use a literal or a known family`);
	}
}
// the UI's own events, handled in Sound.svelte (soundPressGeneral / soundPressBet / soundUiHover)
for (const [event, cue] of [['soundPressGeneral', 'ui_press'], ['soundPressBet', 'ui_press_spin'], ['soundUiHover', 'ui_hover']]) {
	if (!new RegExp(`${event}:[^\\n]*onCue\\('${cue}'\\)`).test(sound) && !new RegExp(`${event}:[\\s\\S]{0,200}onCue\\('${cue}'\\)`).test(sound)) {
		fail(`Sound.svelte does not route ${event} to the '${cue}' cue`);
	}
	raise(cue, `Sound.svelte (${event})`);
}
for (const [name, where] of raised) if (!CUES.has(name)) fail(`${where} raises cue '${name}', which has no entry in Sound.svelte CUES`);

// 2. the contract
for (const name of CONTRACT) {
	if (!raised.has(name)) fail(`contract cue '${name}' (SPEC §5) is never raised by the source`);
	if (!CUES.has(name)) fail(`contract cue '${name}' has no entry in Sound.svelte CUES`);
}
const extra = [...CUES.keys()].filter((k) => !raised.has(k));
if (extra.length) console.warn(`check_audio: CUES entries nothing raises (harmless, but dead): ${extra.join(', ')}`);

if (failures) {
	console.error(`check_audio: ${failures} problem(s)`);
	process.exit(1);
}
const bytes = shipped.reduce((s, f) => s + fs.statSync(path.join(AUDIO, 'yacht', f)).size, 0);
console.log(
	`OK: ${raised.size} cues raised, all mapped; ${FILES.size} effect files + ${MUSIC.length} music loops + ${AMB.length} ambience beds on disk ` +
		`(${(bytes / 1e6).toFixed(2)} MB); ${played.size} names played directly`,
);
