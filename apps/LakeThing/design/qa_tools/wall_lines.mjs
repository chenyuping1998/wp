#!/usr/bin/env node
/**
 * The short lines on the wall and what names the maximum win in all sixteen languages, as the browser really sets them, against what the page's layout took them for
 * (src/game/wordWidth.ts): design/check_page_layout.mjs reckons with that and never sees a browser. A line may be narrower than it was
 * taken for, never wider. The figures on the stools' tags and on the doors as well.
 *
 *   node design/qa_tools/wall_lines.mjs [--url http://localhost:3072] [--report]
 *
 * One headless Chrome, one page. Needs `pnpm dev`. The scripts Josefin Sans does not have are set in what this machine has for them.
 */
import { readFileSync } from 'node:fs';
import path from 'node:path';

import { arg, LANGS, openPage } from './page.mjs';

/** what names the maximum win: on two rows beside a total, on one over WIN */
const texts = readFileSync(path.join(import.meta.dirname, '../../src/game/i18nText.ts'), 'utf8').match(/introMaxWin: \{([\s\S]*?)\}×',?\n\t\}/)[1];
const MAXIMUM = Object.fromEntries([...texts.matchAll(/(\w\w): '(.+?) \{max/g)].map(([, lang, words]) => [lang, words]));
if (Object.keys(MAXIMUM).length !== LANGS.length) throw new Error('introMaxWin was not read out of i18nText.ts');

const page = await openPage({ seconds: 90, base: arg('url', 'http://localhost:3072') });
await page.shape([1280, 800]);
await page.boot('en');
const { lines, figures } = await page.run(`(async () => {
	await document.fonts.ready;
	// the game's own copy of pixi
	const from = (await (await fetch('/src/game/fitText.ts')).text()).match(/from "([^"]*pixi[^"]*)"/)[1];
	const { CanvasTextMetrics, TextStyle } = await import(from);
	const { lineWidth, LINE, figureWidth } = await import('/src/game/pageLayout.ts');
	const { twoLines } = await import('/src/game/twoLines.ts');
	const { GAME_FONT, GAME_FONT_WEIGHT } = await import('/src/game/fonts.ts');
	const { sayIn } = await import('/src/game/say.ts');
	/** components/InkText.svelte */
	const wide = (text, size, tracking) => CanvasTextMetrics.measureText(text, new TextStyle({ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: size, align: 'center', letterSpacing: tracking, stroke: { width: Math.max(1, size * 0.06), color: 0 } })).width;
	const lines = [];
	for (const lang of ${JSON.stringify(LANGS)}) for (const key of ['row.again', 'row.joined', 'row.stool', 'maximum', 'over WIN']) for (const size of [12, 20]) {
		const name = ${JSON.stringify(MAXIMUM)}[lang];
		const rows = key === 'maximum' ? [name, '25,000×'] : key === 'over WIN' ? [name + ' 25,000×'] : twoLines(sayIn(lang, key));
		// an Arabic row is isolated by itself, scripts that are joined or square have no px between two letters (game/i18nText.ts)
		const words = rows.map((row) => (lang === 'ar' ? '\\u2067' + row + '\\u2069' : row)).join('\\n');
		lines.push({ lang, key, size, words: rows.join(' / '), is: wide(words, size, ['ar', 'hi', 'ja', 'ko', 'zh'].includes(lang) ? 0 : 1), taken: lineWidth(words, size) - LINE.air * size });
	}
	const figures = [];
	for (const [text, size, tracking] of [['0.2×', 21, 0], ['1.8×', 21, 0], ['0.9×', 30, 0], ['20', 30, 1], ['21', 30, 1], ['16', 50, 1], ['441×', 30, 1], ['9,261×', 30, 1], ['24,999×', 30, 1], ['398,034×', 30, 1]]) figures.push({ text, size, is: wide(text, size, tracking), taken: figureWidth(text, size, tracking) });
	return { lines, figures };
})()`);
const wrong = [...lines, ...figures].filter(({ is, taken }) => is > taken + 0.5);
if (process.argv.includes('--report')) for (const { lang, key, size, text, words, is, taken } of [...lines, ...figures]) console.log(`${(lang ?? text).padEnd(9)} ${(key ?? '').padEnd(11)} ${size} px: ${is.toFixed(1).padStart(6)} px wide, taken for ${taken.toFixed(1).padStart(6)} (${(taken / is).toFixed(2)})  ${words ?? ''}`);
const spare = Object.entries(Object.groupBy(lines, ({ lang }) => lang)).map(([lang, all]) => `${lang} ${Math.min(...all.map(({ is, taken }) => taken / is)).toFixed(2)}-${Math.max(...all.map(({ is, taken }) => taken / is)).toFixed(2)}`);
console.log(`taken for / is:  ${spare.join('  ')}`);
if (wrong.length) console.error(`FAIL: wider than the layout takes them for\n  ${wrong.map(({ lang, key, text, size, is, taken }) => `${lang ?? text} ${key ?? ''} at ${size} px: ${is.toFixed(1)} px, taken for ${taken.toFixed(1)}`).join('\n  ')}`);
else console.log(`OK: ${lines.length / 2} lines and ${figures.length} figures, none wider than the layout takes it for`);
process.exit(wrong.length ? 1 : 0);
