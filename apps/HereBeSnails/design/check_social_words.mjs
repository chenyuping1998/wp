// What no player may read.
//
//   node design/check_social_words.mjs            the check
//   node design/check_social_words.mjs --prove    plants one bad word for every rule and wants each of them found
//        [--also <file>]                          more forbidden words, one a line, from a list outside this repository
//
// Social play forbids the vocabulary of gambling in everything a player can read. The list is the platform's own table
// (docs, approval guidelines, jurisdiction requirements; the page is rendered in the browser, so it has to be read there).
//
//   1. Literal text in a template shows in both modes, so it never holds a restricted word.
//   2. The social argument of pick(normal, social) is clean.
//   3. The true branch of `social ? ... : ...` is clean, and what `if (social()) return ...` returns.
//   4. Files that are nothing but player-facing prose are clean.
//   5. The tables of words (snailCopy.json, i18nText.ts) are clean once socialWords() has been over them.
//   6. A substitute a reviewer has refused before stays out (WIN TABLE, never PLAY TABLE).
//
// And for every player, in every language:
//
//   7. No word of worship, no name of a film or of another slot, nothing the platform reads as another product,
//      no volatility.
//   8. Nothing is left of the game this one was built from: no word of its theme in src or in a file name.
//
// A word that arrives in a variable is seen by none of these. The running game is read by design/qa_tools/copy_audit.mjs
// --social (rules, pay table, buy menu, confirm and bet cards, replay) and panel_audit.mjs social (every other panel).
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

import { RESTRICTED, restricted } from './restricted_words.mjs';

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const repoRoot = path.resolve(appRoot, '../..');
const inApp = (file) => path.join(appRoot, file);
const inRepo = (file) => path.join(repoRoot, file);

// Rule 7. \p{L} around a word instead of \b: the list is in sixteen languages. Scripts without spaces are matched anywhere.
const FORBIDDEN = [
	// worship: the book is a royal one, its scribe a clerk
	'psalter', 'gospels?', 'monks?', 'nuns?', 'saints?', 'crusades?', 'crusaders?', 'pilgrims?', 'pilgrimage', 'tithes?', 'books? of hours', 'priests?', 'bishops?', 'monaster(?:y|ies)', 'abbots?', 'abbey', 'bible', 'holy', 'prayers?', 'gods?',
	'mönch\\p{L}*', 'nonnen?', 'heilig\\p{L}*', 'kloster', 'monjes?', 'monjas?', 'sant[oa]s?', 'moines?', 'monges?', 'mnich\\p{L}*', 'święt\\p{L}*', 'монах\\p{L}*', 'свят\\p{L}*', 'keşiş\\p{L}*', 'munk(?:ki|it|in)', 'biksu', 'tu sĩ', 'راهب', 'भिक्षु', '修道士', '修士', '僧侶', '聖書', '聖經', '수도사', '성경',
	// a film
	'lion king', 'rey león', 'roi lion', 'könig der löwen', 'rei leão', 'król lew', 'король лев', 'aslan kral', 'leijonakuningas', 'raja singa', 'vua sư tử', 'الأسد الملك', 'लायन किंग', 'ライオン・?キング', '라이온 ?킹', '獅子王', '獅王',
	// names other slots already have
	'open season', 'gold leaf', 'knight shift', 'tally ho',
	// what the platform or a reviewer would read as something else
	'jackpots?', 'джекпот\\p{L}*', 'ジャックポット', '잭팟', '彩金', 'ante', 'stake',
	// no volatility meter and no word of it
	'volatil\\p{L}*', 'волатильн\\p{L}*', 'zmienność', 'ボラティリティ', '변동성', '波動度',
];
// --also <file>: more words that must not show, one a line, kept outside this repository
const also = process.argv.includes('--also') ? fs.readFileSync(process.argv[process.argv.indexOf('--also') + 1], 'utf8').split('\n').map((line) => line.trim()).filter((line) => line && !line.startsWith('#')) : [];
FORBIDDEN.push(...also);
const forbidden = new RegExp(`(?<!\\p{L})(?:${FORBIDDEN.join('|')})(?!\\p{L})|${FORBIDDEN.filter((word) => /[\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]/.test(word)).join('|')}`, 'giu');
// Rule 8: whole words and the parts of a camelCase name
const OLD_THEME = /(?<![a-z])(?:swans?|cygnets?|paddles?|gavels?|auctions?|auctioneers?|bidders?|bids?|reserves?|hammer price)(?![a-z])/gi;
// "lot" is an everyday word: the auction's is a numbered one
const OLD_LOT = /\blots?[ _-]?(?:no\.?|number|\d)|\blots?\b(?=\s*[:#])/gi;

const SOCIAL_BRANCH_SOURCES = [
	inApp('src/game/socialTerms.ts'),
	inApp('src/game/betModeMeta.ts'),
	inApp('src/components/ui/ReplayIntro.svelte'),
	inRepo('packages/components-ui-html/src/i18n/i18nDerived.ts'),
	inRepo('packages/components-ui-pixi/src/i18n/i18nDerived.ts'),
];
const PLAIN_COPY_SOURCES = [inRepo('packages/state-shared/src/legal.ts')];
const COPY = inApp('src/game/snailCopy.json');
const I18N = inApp('src/game/i18nText.ts');
const RULES = inApp('src/game/rulesCommon.ts');
const SOCIAL_RULES = inApp('src/game/socialCopy.json');
const SOCIAL_TERMS = inApp('src/game/socialTerms.ts');
// i18nText keys whose callers show a social line of their own (rules 2 and 3)
const REAL_MONEY_ONLY = new Set([
	'buyMenuTitle', 'buyMenuLede', 'buyButton', 'buyDialog', 'buyTotal', 'anteDialog', 'betBase',
	'replayTitle', 'replayBaseBet', 'replayCostMult', 'replayTotalCost', 'replayPayoutMult', 'replayFoot',
]);

const REFUSED = { 'play table': 'win table' };

/** --prove: files as they would be with one bad word in them */
const planted = new Map();
const read = (file) => planted.get(file) ?? fs.readFileSync(file, 'utf8');
const walk = (dir) => fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => (entry.isDirectory() ? walk(path.join(dir, entry.name)) : [path.join(dir, entry.name)]));
const noComments = (source) => source.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:'"`])\/\/.*/g, '$1');

// Backticks count: the longest strings of the game are template literals. A ${...} in one is code, not copy, and is dropped.
const STRING = `(['"\`])((?:\\\\.|(?!\\1)[\\s\\S])*)\\1`;
const dropBraces = (text, open) => {
	let out = '';
	for (let i = 0; i < text.length; i++) {
		if (!text.startsWith(open, i)) {
			out += text[i];
			continue;
		}
		let depth = 0;
		for (let j = i + open.length - 1; j < text.length; j++) {
			if (text[j] === '{') depth++;
			else if (text[j] === '}' && --depth === 0) {
				i = j;
				break;
			}
		}
	}
	return out;
};
const copyOf = (text) => dropBraces(text, '${');

const check = (say) => {
	let problems = 0;
	const report = (rule, file, text, hits) => {
		const words = [...new Set(hits.map((hit) => hit.toLowerCase().replace(/\s+/g, ' ')))];
		say(`  !! rule ${rule}, ${path.relative(repoRoot, file)}\n     ${text.trim().replace(/\s+/g, ' ').slice(0, 110)}\n     ${words.map((word) => (RESTRICTED[word] ? `${word} -> ${RESTRICTED[word]}` : word)).join(', ')}`);
		problems++;
	};
	const look = (rule, file, text, pattern = restricted) => {
		const hits = text.match(pattern);
		if (hits) report(rule, file, text, hits);
	};

	// 1 (and 7): what is left of a template once its scripts, styles, comments and {expressions} are gone
	for (const file of walk(inApp('src')).filter((name) => name.endsWith('.svelte'))) {
		const markup = read(file).replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>|<!--[\s\S]*?-->/g, '');
		const lines = dropBraces(markup, '{').replace(/<[^>]*>/g, '\n').split('\n');
		// pixi's <Text text="..."> has its words in an attribute
		for (const [, text] of markup.matchAll(/\btext="([^"{]*)"/g)) lines.push(text);
		for (const line of lines) {
			look(1, file, line);
			look(7, file, line, forbidden);
		}
	}

	// 2 and 3
	for (const file of SOCIAL_BRANCH_SOURCES) {
		const source = read(file);
		for (const match of source.matchAll(new RegExp(`pick\\(\\s*${STRING}\\s*,\\s*(?:\\/\\/[^\\n]*\\n\\s*)?${STRING.replace('\\1', '\\3').replace('\\1', '\\3')}\\s*,?\\s*\\)`, 'g'))) look(2, file, copyOf(match[4]));
		for (const match of source.matchAll(new RegExp(`social(?:\\(\\))?\\s*\\?\\s*${STRING}`, 'g'))) look(3, file, copyOf(match[2]));
		for (const match of source.matchAll(new RegExp(`social\\(\\)\\) (?:\\{\\s*)?return ${STRING}`, 'g'))) look(3, file, copyOf(match[2]));
	}

	// 4
	for (const file of PLAIN_COPY_SOURCES) for (const match of noComments(read(file)).matchAll(new RegExp(STRING, 'g'))) look(4, file, copyOf(match[2]));

	// 5 and 7. Social play is English; rule 7 is for every language.
	const social = JSON.parse(read(SOCIAL_RULES)).map(([from, to]) => [new RegExp(from, 'gi'), to]);
	const socialWords = (text) => social.reduce((line, [from, to]) => line.replace(from, to), text);
	for (const [lang, texts] of Object.entries(JSON.parse(read(COPY)))) for (const text of Object.values(texts)) {
		if (lang === 'en') look(5, COPY, socialWords(text));
		look(7, COPY, text, forbidden);
	}
	for (const [, key, texts] of read(I18N).matchAll(/\n\t([A-Za-z]\w*): \{([\s\S]*?)\n\t\}/g)) {
		const english = texts.match(/\ben: (['"])(.*?)\1/);
		if (english && !REAL_MONEY_ONLY.has(key)) look(5, I18N, socialWords(english[2]));
	}
	for (const file of [I18N, RULES, SOCIAL_TERMS]) for (const match of noComments(read(file)).matchAll(new RegExp(STRING, 'g'))) look(7, file, copyOf(match[2]), forbidden);

	// 6
	for (const [bad, good] of Object.entries(REFUSED)) if (new RegExp(bad.replace(/ /g, '\\s+'), 'i').test(noComments(read(SOCIAL_TERMS)))) report(6, SOCIAL_TERMS, `${bad}: use ${good}`, [bad]);

	// 8: comments and names too, camelCase split into its words
	for (const file of [...walk(inApp('src')), ...walk(inApp('static')), ...planted.keys()].filter((name) => !name.endsWith('devBooks.json') && !name.includes(`${path.sep}vendor${path.sep}`))) {
		look(8, file, path.basename(file).replace(/([a-z])([A-Z])/g, '$1 $2').replace(/_/g, ' '), OLD_THEME);
		if (!/\.(ts|js|mjs|svelte|json|html|css|scss|txt|md)$/.test(file)) continue;
		for (const line of read(file).split('\n')) {
			const words = line.replace(/([a-z])([A-Z])/g, '$1 $2').replace(/_/g, ' ');
			look(8, file, words, OLD_THEME);
			look(8, file, words, OLD_LOT);
		}
	}
	return problems;
};

if (process.argv.includes('--prove')) {
	const clean = check(() => {});
	if (clean) {
		console.error(`FAIL the check has to be clean before it can be proven: ${clean} problem(s)`);
		process.exit(1);
	}
	/** rule, file, a text in it, the same with a bad word */
	const CASES = [
		[1, 'src/components/ui/ModalPayTable.svelte', '<h3>{wild.label}</h3>', '<h3>{wild.label}</h3><p>It pays well</p>'],
		[1, 'src/components/ui/ModalPayTable.svelte', '<h3>{wild.label}</h3>', '<Text text="PAYOUT" />'],
		[2, 'src/game/socialTerms.ts', "pick('bet', 'amount')", "pick('bet', 'wager')"],
		[3, 'src/game/betModeMeta.ts', 'return `Total amount: ', 'return `Total cost: '],
		[3, 'src/game/betModeMeta.ts', 'social() ? `PLAY ', 'social() ? `BUY '],
		[5, 'src/game/snailCopy.json', '"Every symbol in a win deals', '"Every symbol in a win pays'],
		[5, 'src/game/snailCopy.json', '{n}× the base bet', '{n}× the bet'],
		[5, 'src/game/socialCopy.json', 'base amount', 'base wager'],
		[5, 'src/game/i18nText.ts', "en: 'TAP TO CONTINUE'", "en: 'TAP TO BET'"],
		[6, 'src/game/socialTerms.ts', "'WIN TABLE'", "'PLAY TABLE'"],
		[7, 'src/game/snailCopy.json', '"The Lion"', '"The Lion King"'],
		[7, 'src/game/snailCopy.json', '"獅子"', '"獅子王"'],
		[7, 'src/game/snailCopy.json', '"Der Löwe"', '"Der König der Löwen"'],
		[7, 'src/game/snailCopy.json', 'the great quill', "the monk's quill"],
		[7, 'src/game/rulesCommon.ts', "entryTitle: 'Feature Entry'", "entryTitle: 'Jackpot Entry'"],
		[7, 'src/components/ui/IntroFeatures.svelte', '<span>SILVERSTARS STUDIO</span>', '<span>VOLATILITY</span>'],
		[8, 'src/game/constants.ts', 'export const', '// the swan\nexport const'],
		[8, 'src/game/constants.ts', 'export const', 'const studioReserve = 1;\nexport const'],
		[8, 'src/game/constants.ts', 'export const', '// Lot 7\nexport const'],
	];
	if (also.length) CASES.push([7, 'src/game/snailCopy.json', '"The Lion"', `"${also[0]}"`]);
	let missed = 0;
	for (const [rule, name, from, to] of CASES) {
		const file = inApp(name);
		const source = fs.readFileSync(file, 'utf8');
		if (!source.includes(from)) {
			console.log(`FAIL rule ${rule}: "${from}" is not in ${name} any more, the case proves nothing`);
			missed++;
			continue;
		}
		planted.set(file, source.replace(from, to));
		const found = [];
		check((line) => found.push(line));
		planted.clear();
		const ok = found.some((line) => line.includes(`rule ${rule},`));
		if (!ok) missed++;
		console.log(`${ok ? 'found ' : 'MISSED'} rule ${rule}: ${to.replace(/\s+/g, ' ')}`);
	}
	// rule 4 has a file of its own shape
	planted.set(PLAIN_COPY_SOURCES[0], "export const NOTICE = 'Malfunction voids all pays';");
	const four = check(() => {});
	planted.clear();
	console.log(`${four ? 'found ' : 'MISSED'} rule 4: Malfunction voids all pays`);
	if (!four) missed++;
	console.log(missed ? `${missed} planted word(s) got through` : `every one of ${CASES.length + 1} planted words was found`);
	process.exit(missed ? 1 : 0);
}

const problems = check((line) => console.log(line));
console.log(problems ? `${problems} forbidden word(s) found` : 'OK: no restricted, forbidden or left-over words in what a player reads');
process.exit(problems ? 1 : 0);
