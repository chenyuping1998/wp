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
	// 2026-12-11 review (Fjord Saga, ACTIVE SPINS rules): "Each spin costs the
	// mode's price times the amount" came back with "costs" underlined. Every
	// inflection of cost, and "price" with it, is treated as restricted.
	costs: 'is played for',
	costing: 'played for',
	price: 'multiple',
	prices: 'multiples',
	priced: 'played at',
	payout: 'win',
	payline: 'playline',
	paylines: 'playlines',
	paytable: 'play table',
};

// longest first so "total bet" is reported rather than the bare "bet" inside it
const terms = Object.keys(RESTRICTED).sort((a, b) => b.length - a.length);
const pattern = new RegExp(`(?<![\\w-])(${terms.map((t) => t.replace(/ /g, '\\s+')).join('|')})(?![\\w-])`, 'gi');

// "Stake Engine" is the platform's own name and appears in the attribution line.
// Only the standalone word is a wagering term.
const dropProperNouns = (text) => text.replace(/Stake\s+Engine/gi, 'Platform');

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
}

// ── rules 2 and 3: social branches ───────────────────────────────────────────
const STRING = `(['"])((?:\\\\.|(?!\\1)[\\s\\S])*)\\1`;

for (const file of SOCIAL_BRANCH_SOURCES) {
	if (!fs.existsSync(file)) continue;
	const source = dropProperNouns(fs.readFileSync(file, 'utf8'));

	// pick(normal, social) — the second argument is what social play shows
	for (const m of source.matchAll(new RegExp(`pick\\(\\s*${STRING}\\s*,\\s*${STRING}\\s*,?\\s*\\)`, 'g'))) {
		const hits = m[4].match(pattern);
		if (hits) report(file, 'social branch of pick()', m[4], hits);
	}

	// social ? 'social text' : … — the true branch is the social one
	for (const m of source.matchAll(new RegExp(`social(?:\\(\\))?\\s*\\?\\s*${STRING}`, 'g'))) {
		const hits = m[2].match(pattern);
		if (hits) report(file, 'social branch of ternary', m[2], hits);
	}
}

// ── rule 4: player copy that lives in a plain .ts data table ─────────────────
//
// Rule 1 only reads .svelte MARKUP (it strips <script>), and rules 2/3 only look
// at mode-branched expressions. Copy that is neither — a table of English
// strings in a .ts module, rendered verbatim — was scanned by nothing, and that
// is how `ONE CASH FRAME IS ALREADY ON THE GRID.` reached the free-spin splash
// after the mechanic was renamed away from "Cash Frames" precisely because
// `cash` is restricted.
//
// These strings are not mode-dependent, so every one of them shows in social
// play and every string literal in the file has to be clean.
const LITERAL_COPY_SOURCES = [path.join(appRoot, 'src/game/featureTiers.ts')];

for (const file of LITERAL_COPY_SOURCES) {
	if (!fs.existsSync(file)) continue;
	const source = dropProperNouns(
		fs.readFileSync(file, 'utf8').replace(/\/\/[^\n]*/g, '').replace(/\/\*[\s\S]*?\*\//g, ''),
	);
	for (const m of source.matchAll(new RegExp(STRING, 'g'))) {
		const hits = m[2].match(pattern);
		if (hits) report(file, 'literal player copy', m[2], hits);
	}
}

// ── rule 5: English copy that social play reads through gameTextEn() ─────────
//
// Social play is English-only, and several panels show it by calling
// gameTextEn(key) on the real-money table. Nothing above looked at those en
// entries, and the rules page's ACTIVE SPINS paragraph shipped "costs the
// mode's price" that way (2026-12-11 review) — patched at the call site with
// .replace('times the bet', …), which hid it from rules 2/3 as well. Every key
// that can reach gameTextEn in social play must have a clean en entry.
{
	const i18nFile = path.join(appRoot, 'src/game/i18nText.ts');
	const i18n = fs.existsSync(i18nFile) ? fs.readFileSync(i18nFile, 'utf8') : '';
	const keys = new Set(['activeSum', 'activeSumBig', 'activeSumWin', 'activeSumBigWin']); // betModeMeta picks these by variable
	for (const file of svelteFiles(path.join(appRoot, 'src')).concat(
		fs.readdirSync(path.join(appRoot, 'src/game')).filter((f) => f.endsWith('.ts')).map((f) => path.join(appRoot, 'src/game', f)),
	)) {
		const src = fs.readFileSync(file, 'utf8');
		for (const m of src.matchAll(/(?:gameTextEn|activeText)\(\s*'(\w+)'/g)) keys.add(m[1]);
		if (/gameTextEn\([^)]*\)\s*\.replace\(/.test(src))
			report(file, 'gameTextEn(...).replace(...) — word the social sentence in socialTerms instead', 'gameTextEn().replace', ['bet']);
	}
	for (const key of keys) {
		const m = i18n.match(new RegExp(`\\n\\t${key}: \\{[\\s\\S]*?\\ben:\\s*${STRING}`));
		if (!m) continue;
		const hits = dropProperNouns(m[2].replace(/\{\w+\}/g, '')).match(pattern);
		if (hits) report(i18nFile, `en entry "${key}" (shown in social play via gameTextEn)`, m[2], hits);
	}
}

console.log(
	problems === 0
		? 'OK: no restricted words in social-facing copy'
		: `${problems} restricted-word problem(s) found`,
);
process.exit(problems === 0 ? 0 : 1);
