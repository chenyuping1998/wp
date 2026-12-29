#!/usr/bin/env node
/**
 * The three lines on a feature's opening card, in all sixteen languages, at every window the game is made for: how the card lays
 * them out (src/game/cardRules.ts), how large their letters and the numbers in the scenes are on the screen, and how far the
 * words stay from the painted frame. Exit 1 when a line is smaller than 12 px, does not fit its box or comes nearer to the frame
 * than 1.5 % of the paper, or when a number in a scene is smaller than 12 px (the pop-out S, 400 x 225 and 480 x 320, aside).
 *
 *   node design/qa_tools/card_text.mjs [--url http://localhost:3072] [--report]
 *
 * One headless Chrome, one page. Needs `pnpm dev`.
 */
import { spawn } from 'node:child_process';
import { rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const at = process.argv.indexOf('--url');
const base = at < 0 ? 'http://localhost:3072' : process.argv[at + 1];
const SIZES = [[1920, 1080], [1440, 900], [1280, 720], [1024, 768], [1000, 452], [844, 390], [800, 450], [480, 320], [400, 225], [390, 844], [425, 812], [390, 745], [375, 667], [360, 640], [320, 568], [768, 1024]];
const LEAST = 12;
/** the share of the paper's width that stays empty on either side of the rules */
const AIR = 0.015;

const port = 9700 + Math.floor(Math.random() * 100);
const profile = path.join(tmpdir(), `card-text-${process.pid}`);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check', '--mute-audio', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const bail = setTimeout(() => (chrome.kill('SIGKILL'), console.error('overall timeout'), process.exit(2)), 120_000);
let code = 1;
try {
	let url;
	for (let i = 0; i < 80 && !url; i++) {
		await sleep(250);
		url = await fetch(`http://127.0.0.1:${port}/json/version`).then((r) => r.json()).then((v) => v.webSocketDebuggerUrl, () => null);
	}
	const ws = new WebSocket(url);
	await new Promise((r) => (ws.onopen = r));
	let id = 0;
	const waiting = new Map();
	ws.onmessage = ({ data }) => {
		const message = JSON.parse(data);
		waiting.get(message.id)?.(message.result ?? message);
		waiting.delete(message.id);
	};
	const send = (method, params = {}, sessionId) => new Promise((r) => (waiting.set(++id, r), ws.send(JSON.stringify({ id, method, params, sessionId }))));
	const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
	const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
	const run = async (expression) => {
		const { result, exceptionDetails } = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }, sessionId);
		if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? 'evaluate failed');
		return result?.value;
	};
	await send('Page.navigate', { url: `${base}/?mock=1&sessionID=qa&rgs_url=mock.local&currency=USD&device=desktop&lakedebug=1&skipLoading=1` }, sessionId);
	for (let i = 0; i < 160; i++) {
		await sleep(300);
		if (await run('!!window.__ef?.stateApp?.loaded').catch(() => false)) break;
	}
	await sleep(1500);
	const found = await run(`(async () => {
		await document.fonts.ready;
		const { planRules, RULES_WIDE, SCENE_NUMBER } = await import('/src/game/cardRules.ts');
		const { fitLines } = await import('/src/game/fitText.ts');
		const { sayIn } = await import('/src/game/say.ts');
		const { HUD_ART } = await import('/src/game/artMetrics.ts');
		const out = [];
		for (const [width, height] of ${JSON.stringify(SIZES)}) for (const lang of ${JSON.stringify(['en', 'ar', 'de', 'es', 'fi', 'fr', 'hi', 'id', 'ja', 'ko', 'pl', 'pt', 'ru', 'tr', 'vi', 'zh'])}) for (const [feature, art] of [['hold', HUD_ART.introHold], ['big', HUD_ART.introBig]]) {
			const lines = [1, 2, 3].map((n) => sayIn(lang, 'feature.' + feature + '.' + n, { n: 10 }));
			const plan = planRules({ width, height }, art, lines);
			// what does not fit even at half the size is given back too large for its box
			const set = lines.map((line) => fitLines(line, { ...plan.room, size: plan.font }));
			const fits = set.every(({ style }) => Math.abs(style.fontSize - plan.font) < 0.01);
			// no line ends inside a word, and none is one figure or one letter
			const torn = set.filter(({ text, whole }) => !whole || text.split('\\n').some((line) => line.replace(/[\\u2066-\\u2069]/g, '').trim().length < 2)).map(({ text }) => text.replace(/\\n/g, ' | '));
			// on a single sheet: from the end of the widest line there can be to the edge of the paper, both sides alike (FeatureCard.svelte)
			const alone = !plan.sheets.beside && !plan.sheets.split;
			const wide = plan.way === 'rows' ? plan.room.width + plan.scene * 2 : (plan.room.width / 0.92) * 3;
			const end = plan.way === 'rows' ? wide / 2 : wide / 3 + plan.room.width / 2;
			const air = alone ? 0.5 - (end * RULES_WIDE) / wide : null;
			out.push({ size: width + 'x' + height, lang, feature, way: plan.way + (plan.sheets.beside ? ', beside' : plan.sheets.split ? ', half' : ''), px: plan.px, fits, torn, lines: set.map(({ text }) => text.replace(/\\n/g, ' | ')), air, number: (SCENE_NUMBER * plan.scene * plan.px) / plan.font });
		}
		return out;
	})()`);
	const wrong = ({ size, px, fits, torn, air, number }) => [torn.length && `a line ends in a word: ${torn.join(' // ')}`, px < LEAST && `${px.toFixed(1)} px`, !fits && 'does not fit', air !== null && air < AIR && `${(air * 100).toFixed(1)} % from the frame`, number < LEAST - 0.05 && !['400x225', '480x320'].includes(size) && `numbers of ${number.toFixed(1)} px`].filter(Boolean);
	const bad = found.filter((card) => wrong(card).length);
	for (const [width, height] of SIZES) {
		const here = found.filter(({ size }) => size === `${width}x${height}`);
		const least = here.reduce((a, b) => (b.px < a.px ? b : a));
		const ways = Object.entries(Object.groupBy(here, ({ way }) => way)).map(([way, all]) => `${way} ${all.length}`).join(' / ');
		console.log(`${least.size.padEnd(10)} ${ways.padEnd(44)} smallest ${least.px.toFixed(1)} px (${least.lang} ${least.feature}), numbers ${Math.min(...here.map(({ number }) => number)).toFixed(1)} px, nearest to the frame ${(Math.min(...here.map(({ air }) => air ?? 1)) * 100).toFixed(1)} %`);
		if (process.argv.includes('--report')) for (const { lang, feature, way, px, lines } of here) console.log(`   ${lang} ${feature} ${way} ${px.toFixed(1)}  ${lines.join(' // ')}`);
	}
	console.log(bad.length ? `FAIL: ${bad.length} of ${found.length} cards\n  ${bad.map((card) => `${card.size} ${card.lang} ${card.feature}: ${wrong(card).join(', ')}`).join('\n  ')}` : `OK: ${found.length} cards, every line is there and ${LEAST} px or more`);
	code = bad.length ? 1 : 0;
	ws.close();
} finally {
	clearTimeout(bail);
	chrome.kill('SIGKILL');
	await sleep(400);
	rmSync(profile, { recursive: true, force: true, maxRetries: 5 });
}
process.exit(code);
