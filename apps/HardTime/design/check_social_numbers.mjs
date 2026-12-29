// The social screens draw their own inline English (`tx('key', `…`)`), the normal ones read i18nText's `en`.
// v32 shipped "1× to 250×" to normal play and "1× to 100×" to social play: the number was raised in one place only.
// The rules page draws some of the normal English in social play through gameTextEn('key'): those entries must be free of
// the restricted words (v32's inmates paragraph said "cost"; check_social_words only reads templates and literals).
// For every tx('key', …) literal this compares the numbers with the same key's English, in order. Any difference fails.
//   node design/check_social_numbers.mjs [app folder]
import { readdirSync, readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const app = path.resolve(process.argv[2] ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '..'));
const walk = (d) => readdirSync(d).flatMap((f) => { const p = path.join(d, f); return statSync(p).isDirectory() ? walk(p) : [p]; });
const files = walk(path.join(app, 'src'));
const STR = String.raw`(?:'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"|` + '`(?:[^`\\\\]|\\\\.)*`' + ')';
const numbers = (s) => (s.replace(/\$\{[^}]*\}|\{[a-zA-Z]+\}/g, ' ').replace(/&[a-z]+;|&#\d+;/g, ' ').match(/\d[\d,.]*\d|\d/g) ?? []).map((n) => n.replace(/,/g, ''));
const en = new Map();
for (const f of files.filter((f) => /i18n[^/]*\.ts$/.test(f)))
	for (const m of readFileSync(f, 'utf8').matchAll(new RegExp(String.raw`^\s*(\w+): \{(?:(?!^\t\},?$)[\s\S])*?\ben:\s*(${STR})`, 'gm'))) if (!en.has(m[1])) en.set(m[1], m[2]);
let seen = 0, bad = 0;
for (const f of files.filter((f) => f.endsWith('.svelte')))
	for (const m of readFileSync(f, 'utf8').matchAll(new RegExp(String.raw`\btx\(\s*'(\w+)',\s*(${STR})`, 'g'))) {
		const other = en.get(m[1]);
		if (other == null) { bad++; console.log(`FAIL ${path.relative(app, f)}: no English entry for '${m[1]}'`); continue; }
		seen++;
		const a = numbers(m[2]), b = numbers(other);
		if (a.join() !== b.join()) { bad++; console.log(`FAIL ${path.relative(app, f)} '${m[1]}': social says [${a}], normal says [${b}]`); }
	}
const words = readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), 'check_social_words.mjs'), 'utf8');
const list = [...words.slice(words.indexOf('const RESTRICTED = {'), words.indexOf('const terms =')).matchAll(/^\t(?:'([^']+)'|(\w+)):/gm)].map((m) => m[1] ?? m[2]).sort((a, b) => b.length - a.length);
if (list.length < 30) { bad++; console.log(`FAIL only ${list.length} restricted words read from check_social_words.mjs`); }
const banned = new RegExp(`(?<!\\w)(?:${list.join('|')})(?!\\w)`, 'gi');
let shared = 0;
for (const f of files.filter((f) => f.endsWith('.svelte')))
	for (const m of readFileSync(f, 'utf8').matchAll(/gameTextEn\(\s*'(\w+)'/g)) {
		shared++;
		const hits = (en.get(m[1]) ?? '').match(banned);
		if (!en.has(m[1]) || hits) { bad++; console.log(`FAIL ${path.relative(app, f)} '${m[1]}': ${hits ? `restricted in social play: ${[...new Set(hits)].join(', ')}` : 'no English entry'}`); }
	}
if (!seen) { bad++; console.log('FAIL no tx() literals found: the pattern changed, update this check'); }
console.log(`${bad ? 'FAIL' : 'PASS'} social numbers: ${seen} texts compared, ${shared} shared texts read, ${bad} wrong`);
process.exit(bad ? 1 : 0);
