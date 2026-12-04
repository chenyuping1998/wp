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

const report = (file, kind, text, hits) => {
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
	const source = dropProperNouns(fs.readFileSync(file, 'utf8'));

	// pick(normal, social) — the second argument is what social play shows
	for (const m of source.matchAll(new RegExp(`pick\\(\\s*${STRING}\\s*,\\s*${STRING}\\s*,?\\s*\\)`, 'g'))) {
		const social = stripInterpolations(m[4]);
		const hits = social.match(pattern);
		if (hits) report(file, 'social branch of pick()', social, hits);
	}

	// pick(copy('normalKey'), copy('socialKey')) — the social key's English copy is what social play shows
	// (2026-12-04: these were skipped, so a restricted word in a social copy key passed the gate)
	const enCopy = JSON.parse(fs.readFileSync(path.join(appRoot, 'src/game/locales/en.json'), 'utf8'));
	for (const m of source.matchAll(/pick\(\s*copy\(\s*['"](\w+)['"]\s*\)\s*,\s*copy\(\s*['"](\w+)['"]\s*\)\s*\)/g)) {
		const social = enCopy[m[2]];
		if (social === undefined) {
			console.error(`${path.relative(repoRoot, file)}: social copy key "${m[2]}" not in en.json`);
			problems++;
			continue;
		}
		const hits = social.match(pattern);
		if (hits) report(file, `social copy key ${m[2]}`, social, hits);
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

// ── rule 6: the game's own copy (src/game/locales/en.json) ──────────────────
// copy('key') shows the same English in both modes unless the key is the NORMAL side
// of a pick(copy('a'), copy('b')) or the false branch of `social ? copy('x') : copy('y')`.
// Rules 1-5 only look at social branches, so a banned word in plain copy (a panel line,
// a rule paragraph) shipped to social players with this gate green: reverse-tested
// 2026-12-04 with "pay-anywhere" in panelBonus, which passed before this rule existed.
// Only English is checked - social play forces English.
{
	const enCopy = JSON.parse(fs.readFileSync(path.join(appRoot, 'src/game/locales/en.json'), 'utf8'));
	const walk = (dir) =>
		fs.existsSync(dir)
			? fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
					const full = path.join(dir, e.name);
					if (e.isDirectory()) return e.name === 'locales' || e.name === 'vendor' ? [] : walk(full);
					return /\.(ts|svelte)$/.test(e.name) ? [full] : [];
				})
			: [];
	const normalOnly = new Set();
	for (const file of walk(path.join(appRoot, 'src'))) {
		const source = fs.readFileSync(file, 'utf8');
		for (const m of source.matchAll(/pick\(\s*copy\(\s*['"](\w+)['"]\s*\)\s*,\s*copy\(/g)) normalOnly.add(m[1]);
		for (const m of source.matchAll(/social(?:\(\))?\s*\?\s*copy\(\s*['"]\w+['"]\s*\)\s*:\s*copy\(\s*['"](\w+)['"]\s*\)/g)) normalOnly.add(m[1]);
	}
	for (const [key, value] of Object.entries(enCopy)) {
		if (normalOnly.has(key)) continue;
		// {placeholders} are filled by code (the bet word itself comes through socialTerms)
		const text = String(value).replace(/\{[^}]*\}/g, '');
		const hits = text.match(pattern);
		if (hits) report(path.join(appRoot, 'src/game/locales/en.json'), `copy "${key}" (shown in social play)`, text, hits);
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
