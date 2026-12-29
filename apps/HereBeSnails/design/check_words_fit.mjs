#!/usr/bin/env node
/**
 * Gate: every word a player reads is large enough and has room (the panels that are HTML, the bet bar, a feature's card).
 *
 *   1. in the panels nothing is set under the least there is, --marg-least (src/app.html: 13 px, upright 12, the pop-out S 10.5);
 *   2. what the player is told to scroll for is gone at the end of the list, and MAX WIN is not in what scrolls;
 *   3. an amount of money keeps to one line in the stake list, however long;
 *   4. the bar's captions and figures at every window, by the limits of house-rules D10 (capital letters, px), and the rows a replay
 *      has in their place, by the same limits, with a line's height between two;
 *   5. the menu is as wide as its longest line;
 *   6. a feature's rules keep clear of the painted frame, and the numbers in its scenes are read on the smallest phone;
 *   7. less stands left and more right in every language, on the panels as on the bar;
 *   8. a panel's title is in the face of its language (the English one has no accents), with room over it for the marks on its
 *      capitals (Ö, İ, Ã); design/qa_tools/copy_audit.mjs measures that in every panel.
 *
 *   node design/check_words_fit.mjs [--prove]
 *
 * What only a browser can measure: design/qa_tools/bar_words.mjs (bar and menu), card_text.mjs (the cards), copy_audit.mjs (the panels).
 */
import { readdirSync, readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import path from 'node:path';

registerHooks({
	resolve: (specifier, context, next) => {
		try {
			return next(specifier, context);
		} catch (error) {
			if (!specifier.startsWith('.')) throw error;
			return next(`${specifier}.ts`, context);
		}
	},
});
const ROOT = path.resolve(import.meta.dirname, '..');
const UI = 'src/components/ui';
const read = (file) => readFileSync(path.join(ROOT, file), 'utf8');
const strip = (code) => code.replace(/<!--[\s\S]*?-->/g, '').replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
const { barLayout, fieldOf, isTiny, isTinyLandscape, plateK } = await import(path.join(ROOT, UI, 'mummyBarGeometry.ts'));
const { BAR_KIT } = await import(path.join(ROOT, 'src/game/barKit.ts'));

/** what the bar's captions and figures have to be, px of a capital letter: house-rules D10, preflight B17 */
const CAPITAL = 0.7;
const SIZES = [[1920, 1080, 19], [1440, 900, 8], [1280, 800, 8], [1280, 720, 8], [1024, 768, 8], [1000, 452, 8], [844, 390, 8], [800, 450, 8], [667, 375, 8], [390, 844, 8.5], [425, 812, 8.5], [390, 745, 8.5], [375, 667, 8.5], [320, 568, 8.5], [768, 1024, 8.5]];
const SPIN_BAR = 1.0;

const check = ({ files, layout }) => {
	const problems = [];
	const want = (what, ok) => ok || problems.push(what);
	const css = (file) => strip(files[file].slice(files[file].indexOf('<style')));

	// 1
	const least = /:root \{\s*--marg-least: 13px;\s*\}\s*@media \(orientation: portrait\) \{\s*:root \{\s*--marg-least: 12px;/;
	want('src/app.html: --marg-least is not 13 px, upright 12', least.test(strip(files['src/app.html'])));
	for (const file of Object.keys(files).filter((name) => name.startsWith(UI) && files[name].includes('<style'))) {
		// the pop-out S (300 px high at the most) has sizes of its own
		const code = css(file).replace(/@media[^{]*\(max-height: (?:260|300)px\)[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}/g, '').replace(/:global\(html\) \{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}/g, '');
		for (const [, value] of code.matchAll(/font(?:-size)?:\s*([^;]+);/g)) {
			const size = value.replace(' !important', '');
			// the opening card has one size for all it says (--body), a mark is as large as the word it stands by
			if (/var\(--marg-least\)|var\(--body\)|[\d.]em$|^0$|^inherit$/.test(size)) continue;
			// on a phone a rem is 12 px: a size without the floor has to reach it on its own
			const px = /^([\d.]+)rem$/.test(size) ? parseFloat(size) * 12 : /^min\(([\d.]+)rem/.test(size) ? parseFloat(size.slice(4)) * 12 : Number(size.match(/(?:^|\s)([\d.]+)px/)?.[1] ?? NaN);
			want(`${file}: font-size ${size} can come out smaller than the least`, px >= 12);
		}
	}
	const intro = css(`${UI}/IntroFeatures.svelte`);
	for (const [, value] of intro.matchAll(/--body: clamp\((\d+)px/g)) want(`the opening card's words can be ${value} px`, value >= 13);

	// 2
	const buy = strip(files[`${UI}/ModalBuyBonus.svelte`]);
	const bets = strip(files[`${UI}/InlineBetMenu.svelte`]);
	const ends = /scrollHeight - \w+\.clientHeight - \w+\.scrollTop > \d+/;
	want('the feature menu: its hint does not know the end of the list', ends.test(buy) && /onscroll=\{look\}/.test(buy) && /&:not\(\.more\) span \{\s*visibility: hidden;/.test(buy));
	want('the stake list: its hint does not know the end of the list', ends.test(bets) && /onscroll=\{look\}/.test(bets) && (bets.match(/class:gone=\{!more\}/g) ?? []).length === 2);
	const scrolls = buy.slice(buy.indexOf('<div class="page"'), buy.indexOf('<footer'));
	want('MAX WIN is in what scrolls: a low window cuts it in half', scrolls && !scrolls.includes('introMaxWin') && /<footer[\s\S]*introMaxWin[\s\S]*<\/footer>/.test(buy) && /\.page \{[^}]*overflow: hidden auto;/.test(buy));

	// 3
	const rule = (code, selector) => code.match(new RegExp(`\\n\\t${selector.replace(/[.\s]/g, (c) => (c === '.' ? '\\.' : '\\s+'))} \\{([^}]*)\\}`))?.[1] ?? '';
	for (const selector of ['.bet-current', '.bet-total span', '.bet-amount-grid button']) want(`the stake list: ${selector} may break an amount in two`, /white-space: nowrap;/.test(rule(bets, selector)));
	want('the stake list: the stake over it does not give way to its room', /style:font-size=\{`\$\{stakeFont\}px`\}/.test(bets) && /flex-wrap: wrap;/.test(rule(bets, '.bet-current')));

	// 4: a unit of the bar is this many px (mummyBarGeometry.ts barGroup, without what the page asks it to give way)
	for (const [width, height, wide] of SIZES) {
		const portrait = height > width;
		const box = portrait ? [1080, 1920] : [1920, 1080];
		const G = layout(portrait, 'base', false, isTinyLandscape({ width, height }));
		const unit = Math.min(width / box[0], height / box[1]) * Math.min(SPIN_BAR, (box[0] - 32) / G.W);
		for (const [what, size] of [['captions', G.CAPTION], ['figures', G.AMOUNT]]) want(`the bar at ${width}x${height}: ${what} ${(size * unit * CAPITAL).toFixed(1)} px, wanted ${wide}`, size * unit * CAPITAL >= wide - 0.05);
	}
	const bar = strip(files[`${UI}/MummyBar.svelte`]);
	const lines = bar.match(/if \(!portrait\) return \{ cap: (\d+), val: (\d+),[^}]*\};\s*const size = Math\.floor\(sumPitch \* ([\d.]+)\);\s*return \{ cap: size, val: size,/)?.slice(1).map(Number) ?? [];
	want('a replay: a caption and its value are not on one line', lines.length === 3 && /const SUM_COLS = \$derived\(portrait \? 1 : 2\);/.test(bar) && /const sumAir = \$derived\(portrait \? 2 : 0\);/.test(bar) && !/captionY|valueY/.test(bar));
	for (const [width, height] of SIZES) {
		const portrait = height > width;
		const box = portrait ? [1080, 1920] : [1920, 1080];
		const G = layout(portrait, 'replay', true, isTiny({ width, height }));
		const unit = Math.min(width / box[0], height / box[1]) * Math.min(SPIN_BAR, (box[0] - 32) / layout(portrait, 'base', false).W);
		const field = fieldOf(G.SUM, BAR_KIT.plate, plateK(BAR_KIT.plate, G.BAL.h)).h;
		const pitch = portrait ? (field - 4) / 6 : field / 3;
		const [size, value] = portrait ? [Math.floor(pitch * lines[2]), Math.floor(pitch * lines[2])] : lines;
		const least = portrait ? 8.5 : 8;
		want(`a replay at ${width}x${height}: captions ${(size * unit * CAPITAL).toFixed(1)} px, wanted ${least}`, size * unit * CAPITAL >= least - 0.05);
		want(`a replay at ${width}x${height}: its lines touch`, value <= pitch * 0.88);
		want(`a replay at ${width}x${height}: the bar is ${Math.round(16 - G.TOP)} high, over the board`, !portrait || 16 - G.TOP <= (isTiny({ width, height }) ? 472 : 436));
	}

	// 5
	want('the menu is not as wide as its longest line', /const longest = \$derived\(Math\.max\(\.\.\.menuRows\.map\(\(\{ label \}\) => inkOf\(label, LINE_AT\.size\)\.w\)\)\);/.test(bar) && /w: Math\.min\(\d+, Math\.max\(\d+, Math\.ceil\(LINE_AT\.x \+ longest \+ LINE_AT\.after\)\)\)/.test(bar) && /style=\{text\(menuFont,/.test(bar));

	// 6
	const rules = strip(files['src/game/cardRules.ts']);
	const value = (name) => Number(rules.match(new RegExp(`export const ${name} = ([\\d.]+);`))?.[1]);
	want('a feature\'s rules reach the painted frame', value('RULES_WIDE') <= 0.94 && /width: field\.width \* RULES_WIDE,/.test(rules) && /rules\(t, width \* RULES_WIDE, rulesHeight\(height, k\)/.test(files['src/components/FeatureCard.svelte']));
	const sketch = strip(files['src/components/FeatureSketch.svelte']);
	want('a number in a feature\'s scene is not of the one size', value('SCENE_NUMBER') >= 0.46 && (sketch.match(/<InkText/g) ?? []).length === 1 && /<InkText \{text\} fontSize=\{s \* SCENE_NUMBER\}/.test(sketch));

	// 7
	want('the stepper turns round in Arabic', /<div class="bet-stepper" dir="ltr">/.test(files[`${UI}/BetStepper.svelte`]));

	// 8
	want('every language has the English title face: the address of the page is not known yet', !files['src/game/fonts.ts'].includes('--marg-heading-font') && /\$effect\(\(\) => \{[\s\S]*setProperty\('--marg-heading-font', headingFont\('A'\)\);/.test(strip(files['src/routes/+layout.svelte'])));
	want('the feature menu: the marks over its title\'s capitals are cut off', /\.page \{[^}]*overflow: hidden auto;[^}]*margin-top: -0\.5rem;\s*padding: 0\.5rem 0 4px;/.test(strip(files[`${UI}/ModalBuyBonus.svelte`])));
	return problems;
};

const NAMES = ['src/app.html', 'src/game/fonts.ts', 'src/routes/+layout.svelte', 'src/game/cardRules.ts', 'src/components/FeatureCard.svelte', 'src/components/FeatureSketch.svelte', ...readdirSync(path.join(ROOT, UI)).filter((file) => file.endsWith('.svelte')).map((file) => `${UI}/${file}`)];
const source = { files: Object.fromEntries(NAMES.map((file) => [file, read(file)])), layout: barLayout };

if (process.argv.includes('--prove')) {
	const swap = (file, was, becomes) => () => {
		if (!source.files[file].includes(was)) throw new Error(`${file} has no "${was}" any more`);
		return { ...source, files: { ...source.files, [file]: source.files[file].replace(was, () => becomes) } };
	};
	const captions = (portrait, size) => () => ({ ...source, layout: (upright, ...rest) => ({ ...barLayout(upright, ...rest), ...(upright === portrait ? { CAPTION: size } : {}) }) });
	const FAULTS = [
		['the price of a feature at 11.5 px', swap(`${UI}/ModalBuyBonus.svelte`, 'font-size: max(0.74rem, var(--marg-least));', 'font-size: max(0.74rem, 11.5px);')],
		['a notice at 0.95rem, 11.4 px on a phone', swap(`${UI}/ModalMessage.svelte`, 'font-size: 1.02rem;\n		}\n', 'font-size: 0.95rem;\n		}\n')],
		['the least there is is 11 px', swap('src/app.html', '--marg-least: 13px;', '--marg-least: 11px;')],
		['SCROLL FOR MORE at the end of the stake list', swap(`${UI}/InlineBetMenu.svelte`, '<span class:gone={!more}>{L.scroll}</span>\n					<button', '<span>{L.scroll}</span>\n					<button')],
		['the feature menu does not look when it is scrolled', swap(`${UI}/ModalBuyBonus.svelte`, ' onscroll={look}', '')],
		['MAX WIN scrolls with the cards', swap(`${UI}/ModalBuyBonus.svelte`, '<h4>{L.boost}</h4>', "<h4>{L.boost}</h4>{gameText('introMaxWin')}")],
		['25,000,000.00 on two lines', swap(`${UI}/InlineBetMenu.svelte`, '		font-size: 13px;\n		white-space: nowrap;\n', '		font-size: 13px;\n')],
		['captions of 30 on a phone on its side', captions(false, 30)],
		['captions of 36 on 320x568', captions(true, 36)],
		['a replay\'s six rows at two thirds of their size', swap(`${UI}/MummyBar.svelte`, 'sumPitch * 0.875', 'sumPitch * 0.6')],
		['a replay\'s plate too low for its rows', () => ({ ...source, layout: (...all) => ({ ...barLayout(...all), SUM: { ...barLayout(...all).SUM, h: 230 } }) })],
		['a replay on the smallest phone as on the others', () => ({ ...source, layout: (upright, mode, spin, tiny) => barLayout(upright, mode, spin, tiny && !upright) })],
		['a replay\'s plate as high as it likes', () => ({ ...source, layout: (upright, mode, ...rest) => { const G = barLayout(upright, mode, ...rest); return mode === 'replay' && upright ? { ...G, TOP: G.TOP - 60 } : G; } })],
		['the feature menu\'s title at the very top of what scrolls', swap(`${UI}/ModalBuyBonus.svelte`, 'padding: 0.5rem 0 4px;', 'padding: 0 0 4px;')],
		['the titles\' face read before the address', swap('src/game/fonts.ts', "	root.setProperty('--marg-name-font'", "	root.setProperty('--marg-heading-font', headingFont('A'));\n	root.setProperty('--marg-name-font'")],
		['the menu is 380 wide', swap(`${UI}/MummyBar.svelte`, 'Math.max(380, Math.ceil(LINE_AT.x + longest + LINE_AT.after))', '380')],
		['the rules have the whole sheet', swap('src/components/FeatureCard.svelte', 'width * RULES_WIDE', 'width')],
		['a number of its own size in a scene', swap('src/components/FeatureSketch.svelte', 's * SCENE_NUMBER', 's * 0.27')],
		['the stepper turns round in Arabic', swap(`${UI}/BetStepper.svelte`, ' dir="ltr"', '')],
	];
	const known = check(source);
	let missed = 0;
	for (const [fault, broken] of FAULTS) {
		const [found] = check(broken()).filter((problem) => !known.includes(problem));
		console.log(`${found ? 'caught' : 'MISSED'}  ${fault}${found ? `: ${found}` : ''}`);
		if (!found) missed++;
	}
	process.exit(missed ? 1 : 0);
}
const problems = check(source);
if (problems.length) {
	console.error(`FAIL: ${problems.length}\n  ${problems.join('\n  ')}`);
	process.exit(1);
}
console.log(`OK: the panels, the bar at ${SIZES.length} windows and the feature cards: every word is large enough and has room`);
