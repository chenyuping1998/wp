// Restricted-word guard for social play.
//
// Social jurisdictions forbid gambling terminology in anything the player can
// read. Certification has come back for this three times — "pay", then
// "buy"/"cost", then "funds" — because the words are scattered across prose
// nobody re-reads after editing, and the third one lived in a shared package
// this script did not even look at.
//
// The word list is Stake's published table, not a guess:
// https://stake-engine.com/docs/approval-guidelines/jurisdiction-requirements
// (the page is client-rendered, so it has to be read in a browser, not fetched).
//
// Three mechanical rules:
//
//   1. Literal text in a template shows in BOTH modes, so it must never contain
//      a restricted word. Anything mode-dependent has to come through a {…}
//      expression.
//   2. The social argument of pick(normal, social) must be clean.
//   3. The true branch of `social ? … : …` must be clean — that is the shape the
//      shared i18n files use.
//
// None of these can see a word that arrives from a variable, so this is a
// backstop, not a proof.
//
// Usage: node design/check_social_words.mjs
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

import { mathGameDir } from '../../../tools/math_game_dir.mjs';

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const repoRoot = path.resolve(appRoot, '../..');

// Stake's table: restricted phrase → their suggested replacement. The
// replacement is here for the reader, not the check — knowing what to write
// instead is most of the work when this fires.
const RESTRICTED = {
	'win feature': 'play feature',
	'pay out': 'win / won',
	'paid out': 'won',
	'pays out': 'won',
	'place your bets': 'come and play',
	'at the cost of': 'for',
	'cost of': 'can be played for',
	'buy bonus': 'get bonus',
	'bonus buy': 'bonus / feature',
	'total bet': 'total play',
	stake: 'play amount',
	betting: 'playing',
	bet: 'play',
	bets: 'plays',
	rebet: 'respin',
	cash: 'coins',
	payer: 'winner',
	pay: 'win',
	pays: 'wins',
	paid: 'won',
	money: 'coins',
	buy: 'play',
	bought: 'instantly triggered',
	purchase: 'play',
	credit: 'balance',
	gamble: 'play',
	wager: 'play',
	deposit: 'get coins',
	withdraw: 'redeem',
	currency: 'token',
	fund: 'balance',
	funds: 'balance',
	// not in the published table, but the same family and already flagged in
	// review prose
	cost: 'total',
	payout: 'win',
	payline: 'playline',
	paylines: 'playlines',
	paytable: 'play table',
	// THE OTHER FORMS OF THE SAME WORDS (2026-10-04). The match is whole-word, so
	// the table above never saw "buys": Boat's rules said "what a dearer round
	// buys is more crates" in both modes and certification flagged it with this
	// guard green. Every restricted verb/noun needs its inflections listed.
	buys: 'plays',
	buying: 'playing',
	purchases: 'plays',
	purchased: 'played',
	purchasing: 'playing',
	costs: 'totals',
	costing: 'totalling',
	paying: 'winning',
	payouts: 'wins',
	bettor: 'player',
	stakes: 'play amounts',
	staked: 'played',
	wagers: 'plays',
	wagered: 'played',
	wagering: 'playing',
	gambling: 'playing',
	deposits: 'get coins',
	withdrawal: 'redemption',
	credits: 'balance',
};

// longest first so "total bet" is reported rather than the bare "bet" inside it
const terms = Object.keys(RESTRICTED).sort((a, b) => b.length - a.length);
// A hyphen is a word boundary here (Stake review 2026-11-18): the old
// `(?<![\\w-])…(?![\\w-])` skipped hyphenated compounds, so the rules'
// "pay-anywhere" passed this guard and the reviewer underlined its "pay".
const pattern = new RegExp(`(?<!\\w)(${terms.map((t) => t.replace(/ /g, '\\s+')).join('|')})(?!\\w)`, 'gi');

// NOTHING is exempt any more. This used to drop "Stake Engine" before scanning,
// on the reasoning that the platform's own name is not a wagering term — and
// that reasoning is what let the disclaimer ship saying "Stake Engine" through
// several games. Certification asked for "Stake" out of the disclaimer outright,
// so the attribution line reads "TM and (c) 2026 Engine" and there is no longer
// any legitimate occurrence to exempt.
const dropProperNouns = (text) => text;

// Files whose social branches must be clean. Reaches into packages/ on purpose:
// the shared i18n is where the "funds" string lived, and no game's build was
// looking at it.
const SOCIAL_BRANCH_SOURCES = [
	path.join(appRoot, 'src/game/socialTerms.ts'),
	path.join(appRoot, 'src/game/betModeMeta.ts'),
	path.join(appRoot, 'src/components/ui/ReplayIntro.svelte'),
	path.join(repoRoot, 'packages/components-ui-html/src/i18n/i18nDerived.ts'),
	path.join(repoRoot, 'packages/components-ui-pixi/src/i18n/i18nDerived.ts'),
];

let problems = 0;

// 2026-12-18: a restricted word left in ON PURPOSE so the game fails review (Engine approves one game per
// 7 days). Listed here so the build still runs; printed as a warning every time. Empty this list (and put
// the original line back in src/game/socialTerms.ts) before the real submission.
const DECOY = [];
const report = (file, kind, text, hits) => {
	if (DECOY.includes(text.trim())) {
		console.log(`  ~~ DELIBERATE restricted word (DECOY, game will fail review): ${path.relative(repoRoot, file)}: "${text.trim()}"`);
		return;
	}
	const words = [...new Set(hits.map((h) => h.toLowerCase().replace(/\s+/g, ' ')))];
	const advice = words.map((w) => `${w} → ${RESTRICTED[w] ?? '?'}`).join(', ');
	console.log(
		`  !! ${path.relative(repoRoot, file)}: ${kind}\n     ${text.trim().replace(/\s+/g, ' ').slice(0, 110)}\n     ${advice}`,
	);
	problems++;
};

// ── rule 1: literal text in every template ───────────────────────────────────
const svelteFiles = (dir) =>
	fs.existsSync(dir)
		? fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
				const full = path.join(dir, e.name);
				if (e.isDirectory()) return svelteFiles(full);
				return e.name.endsWith('.svelte') ? [full] : [];
			})
		: [];

for (const file of svelteFiles(path.join(appRoot, 'src'))) {
	let markup = fs
		.readFileSync(file, 'utf8')
		.replace(/<script[\s\S]*?<\/script>/g, '')
		.replace(/<style[\s\S]*?<\/style>/g, '')
		.replace(/<!--[\s\S]*?-->/g, '');

	// remove balanced {…} regions at any depth — what is left is literal text
	let stripped = '';
	for (let i = 0; i < markup.length; i++) {
		if (markup[i] !== '{') {
			stripped += markup[i];
			continue;
		}
		let depth = 0;
		for (let j = i; j < markup.length; j++) {
			if (markup[j] === '{') depth++;
			else if (markup[j] === '}' && --depth === 0) {
				i = j;
				break;
			}
		}
	}

	const text = dropProperNouns(stripped.replace(/<[^>]*>/g, '\n'));
	for (const line of text.split('\n')) {
		const hits = line.match(pattern);
		if (hits) report(file, 'literal template text', line, hits);
	}

	// pixi <Text text="…"> puts its copy in an ATTRIBUTE, which the tag strip
	// above throws away. DinerOrderBoard's text="PAYOUT" sat on screen in social
	// play with this gate green (2026-10-16); ported here 2026-10-17.
	for (const m of markup.matchAll(/\btext="([^"{]*)"/g)) {
		const hits = m[1].match(pattern);
		if (hits) report(file, 'literal text= attribute', m[1], hits);
	}
}

// ── rules 2 and 3: social branches ───────────────────────────────────────────
// BACKTICKS COUNT. The quote class was ['"] only, so every pick() whose
// arguments were template literals matched nothing and was skipped in silence
// — and those are the longest strings in the game, the feature dialogs, because
// they interpolate spin counts out of the maths config. 8 of this game's 23
// pick() calls went unchecked while the gate reported a clean pass.
const STRING = `(['"\`])((?:\\\\.|(?!\\1)[\\s\\S])*)\\1`;

// A ${…} expression is code, not copy. Its identifiers are full of the very
// words being looked for — config.betModes, mode.cost — and none of them reach
// the screen. Stripped at any depth before the text is tested.
const stripInterpolations = (text) => {
	let out = '';
	for (let i = 0; i < text.length; i++) {
		if (text[i] !== '$' || text[i + 1] !== '{') {
			out += text[i];
			continue;
		}
		let depth = 0;
		for (let j = i + 1; j < text.length; j++) {
			if (text[j] === '{') depth++;
			else if (text[j] === '}' && --depth === 0) {
				i = j;
				break;
			}
		}
	}
	return out;
};

for (const file of SOCIAL_BRANCH_SOURCES) {
	if (!fs.existsSync(file)) continue;
	// whole-line // comments dropped first: a comment between `pick(` and its first argument hid that
	// pick from the regex below (2026-12-18, socialTerms featureMenuLede was never checked)
	const source = dropProperNouns(fs.readFileSync(file, 'utf8').replace(/^[ \t]*\/\/.*$/gm, ''));

	// pick(normal, social) — the second argument is what social play shows
	for (const m of source.matchAll(new RegExp(`pick\\(\\s*${STRING}\\s*,\\s*${STRING}\\s*,?\\s*\\)`, 'g'))) {
		const social = stripInterpolations(m[4]);
		const hits = social.match(pattern);
		if (hits) report(file, 'social branch of pick()', social, hits);
	}

	// social ? 'social text' : … — the true branch is the social one
	for (const m of source.matchAll(new RegExp(`social(?:\\(\\))?\\s*\\?\\s*${STRING}`, 'g'))) {
		const social = stripInterpolations(m[2]);
		const hits = social.match(pattern);
		if (hits) report(file, 'social branch of ternary', social, hits);
	}
}

// ── rule 4: plain copy constants ─────────────────────────────────────────────
// Files that are nothing but player-facing prose. Rules 1-3 all miss these:
// rule 1 walks .svelte only, and rules 2-3 look for pick() and social ternaries,
// so a bare `export const X = '...'` is matched by nothing at all.
//
// This gap was created and caught in the same session. The legal notice was
// moved out of ModalGameRules.svelte (covered by rule 1) into a shared .ts
// constant, and the guard silently stopped guarding it — the checker still
// reported a clean pass with "Stake Engine" sitting in the file. A guard is only
// worth having if it has been SEEN to fail.
const PLAIN_COPY_SOURCES = [path.join(repoRoot, 'packages/state-shared/src/legal.ts')];

for (const file of PLAIN_COPY_SOURCES) {
	if (!fs.existsSync(file)) continue;
	const source = fs
		.readFileSync(file, 'utf8')
		// comments in these files explain the restrictions, so they name the very
		// words being looked for
		.replace(/\/\*[\s\S]*?\*\//g, '')
		.replace(/\/\/.*/g, '');
	for (const m of source.matchAll(new RegExp(STRING, 'g'))) {
		const text = stripInterpolations(m[2]);
		const hits = text.match(pattern);
		if (hits) report(file, 'plain copy constant', text, hits);
	}
}

// ── rule 5: the bet bar's status line (src/game/barText.ts) ─────────────────
// BarMessage.svelte shows these in BOTH modes, except `placeBet`, which it swaps
// for `comePlay` in social play. The table is keyed by phrase, so rules 1-4 see
// none of it: a banned word in the English of any other key would ship to social
// players with this guard reporting clean (seen: 'PLACE YOUR BET NOW' injected
// into comePlay passed before this rule existed). Only English is checked — social
// play forces English.
const BAR_TEXT = path.join(appRoot, 'src/game/barText.ts');
const BAR_NORMAL_ONLY = new Set(['placeBet']);
if (fs.existsSync(BAR_TEXT)) {
	const source = fs.readFileSync(BAR_TEXT, 'utf8').replace(/\/\/.*/g, '');
	for (const m of source.matchAll(/\n\t([A-Za-z]+): \{([\s\S]*?)\n\t\}/g)) {
		if (BAR_NORMAL_ONLY.has(m[1])) continue;
		const en = m[2].match(/\ben: (['"])(.*?)\1/);
		if (!en) continue;
		const hits = en[2].match(pattern);
		if (hits) report(BAR_TEXT, `status line "${m[1]}" (shown in social play)`, en[2], hits);
	}
}

// ── rule 6: this game's own copy tables, English (social play forces English) ──
// Hairpin Heat 1123E. The rules copy (src/game/rulesText.ts COPY.en and
// SYMBOL_NAMES.en) and the pixi texts of src/game/i18nText.ts are plain data
// tables: rules 1-5 above never read them, and social play renders their
// English entries verbatim (the rules page, the pay table, the feature cards,
// the loading tips, the feature panels). The one i18nText key family that is
// only ever read behind a social guard is listed in SOCIAL_GUARDED; any new key
// is scanned by default.
const tableEnglish = (file, constName) => {
	if (!fs.existsSync(file)) return null;
	const src = fs.readFileSync(file, 'utf8');
	const at = src.indexOf(`const ${constName}`);
	if (at < 0) return null;
	const open = src.indexOf('= {', at) + 2;
	const ends = [src.indexOf('\n};', open), src.indexOf('\n} as const;', open)].filter((i) => i >= 0);
	const close = Math.min(...ends) + 2;
	// the tables are plain string literals: evaluate the object, comments and all
	return Function(`"use strict"; return (${src.slice(open, close)});`)();
};
const RULES_TEXT = path.join(appRoot, 'src/game/rulesText.ts');
for (const name of ['COPY', 'SYMBOL_NAMES']) {
	const table = tableEnglish(RULES_TEXT, name);
	if (!table) {
		console.log(`  !! ${path.relative(repoRoot, RULES_TEXT)}: ${name} not found — rule 6 cannot see the rules copy`);
		problems++;
		continue;
	}
	for (const text of Object.values(table.en)) {
		const hits = String(text).match(pattern);
		if (hits) report(RULES_TEXT, `rules copy ${name}.en (social play reads it)`, String(text), hits);
	}
}
const I18N_TEXT = path.join(appRoot, 'src/game/i18nText.ts');
// read only behind `social ? … :` / pick() / tx() — their social wording is checked by rules 2-3
const SOCIAL_GUARDED = new Set([
	'buyMenuTitle', 'buyMenuLede', 'buyShort', 'buyButton',
	'replayBadge', 'replayTitle', 'replayMode', 'replayBaseBet', 'replayCostMult', 'replayTotalCost',
	'replayPayoutMult', 'replayTotalWin', 'replayStart', 'replayFoot', 'modeBase',
	'introVolatility', 'introPaylines', 'introTap', 'introLoading', 'introBuyTitle',
	'betBase', 'betTotal',
]);
{
	const table = tableEnglish(I18N_TEXT, 'TEXTS');
	if (!table) {
		console.log(`  !! ${path.relative(repoRoot, I18N_TEXT)}: TEXTS not found — rule 6 cannot see the pixi texts`);
		problems++;
	} else {
		for (const [key, langs] of Object.entries(table)) {
			if (SOCIAL_GUARDED.has(key)) continue;
			const hits = String(langs.en ?? '').match(pattern);
			if (hits) report(I18N_TEXT, `i18nText "${key}".en (shown in social play)`, String(langs.en), hits);
		}
	}
}

// ── rule 7: maths mode names (Engine review 2026-12-21, "Game mode names contain restricted terminology") ──
// The mode key is public: Engine lists index.json's modes, and a replay link carries it as ?mode=. `buy_hero`
// shipped because rules 1-6 only read on-screen copy. Names are split on _ so buy_hero reads as "buy hero".
{
	const configSource = fs.readFileSync(path.join(appRoot, 'src/game/config.ts'), 'utf8');
	const block = configSource.slice(configSource.indexOf('"betModes"'), configSource.indexOf('"paylines"'));
	const frontModes = [...block.matchAll(/"(\w+)": \{\s*"cost"/g)].map((m) => m[1]);
	const indexFile = path.join(mathGameDir('HeroSquad'), 'library/publish_files/index.json');
	const mathModes = fs.existsSync(indexFile) ? JSON.parse(fs.readFileSync(indexFile, 'utf8')).modes : null;
	const names = [...frontModes, ...(mathModes ?? []).flatMap((m) => [m.name, m.events, m.weights])];
	for (const name of new Set(names)) {
		const hits = name.replace(/[_.]/g, ' ').match(pattern);
		if (hits) report(indexFile, 'maths mode name', name, hits);
	}
	if (!frontModes.length || (mathModes && frontModes.join() !== mathModes.map((m) => m.name).join())) {
		console.log(`  !! mode names differ: config.ts [${frontModes}] vs index.json [${mathModes?.map((m) => m.name)}]`);
		problems++;
	}
}

// Wrong replacements. A banned word can be gone and the substitute still be
// one certification rejects — "PLAY TABLE" passed every check above and was
// sent back by Wild Party's review, which named WIN TABLE. These are the
// substitutes a reviewer has already refused, matched anywhere in the social
// vocabulary (code comments stripped, so the history note does not trip it).
const REJECTED_SUBSTITUTES = { 'play table': 'win table' };
for (const file of [path.join(appRoot, 'src/game/socialTerms.ts')]) {
	const source = fs
		.readFileSync(file, 'utf8')
		.replace(/\/\*[\s\S]*?\*\//g, '')
		.replace(/\/\/.*/g, '');
	for (const [bad, good] of Object.entries(REJECTED_SUBSTITUTES)) {
		if (new RegExp(bad.replace(/ /g, '\\s+'), 'i').test(source)) {
			console.error(`${path.relative(appRoot, file)}: rejected substitute "${bad}" → use "${good}"`);
			problems++;
		}
	}
}

console.log(
	problems === 0
		? 'OK: no restricted words in social-facing copy'
		: `${problems} restricted-word problem(s) found`,
);
process.exit(problems === 0 ? 0 : 1);
