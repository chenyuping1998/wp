/**
 * One headless Chrome with the game in it (dev server, mock server), for tools that look at the same page at many window sizes and
 * in many languages: `boot` loads the game in a language and turns the opening card over, `shape` changes the window under it.
 * Used by bar_words.mjs, buy_menu.mjs and copy_audit.mjs. Whoever opens it closes it; past `seconds` it closes itself.
 */
import { spawn } from 'node:child_process';
import { rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

export const LANGS = ['en', 'ar', 'de', 'es', 'fi', 'fr', 'hi', 'id', 'ja', 'ko', 'pl', 'pt', 'ru', 'tr', 'vi', 'zh'];
export const arg = (name, fallback) => {
	const i = process.argv.indexOf(`--${name}`);
	return i >= 0 ? process.argv[i + 1] : fallback;
};
export const sizesOf = (text) => text.split(',').map((size) => size.split('x').map(Number));
export const langsOf = (text) => (text === 'all' ? LANGS : text.split(','));
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export const openPage = async ({ seconds, base = 'http://localhost:3071' }) => {
	const port = 9600 + Math.floor(Math.random() * 90);
	const profile = path.join(tmpdir(), `snails-page-${process.pid}`);
	const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check', '--mute-audio', 'about:blank'], { stdio: 'ignore' });
	process.on('exit', () => {
		chrome.kill('SIGKILL');
		rmSync(profile, { recursive: true, force: true, maxRetries: 8, retryDelay: 100 });
	});
	for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(signal, () => process.exit(130));
	setTimeout(() => (console.error('overall timeout'), process.exit(2)), seconds * 1000).unref();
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
	const cdp = (method, params) => send(method, params, sessionId);
	const run = async (expression) => {
		const { result, exceptionDetails } = await cdp('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
		if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? 'evaluate failed');
		return result?.value;
	};
	const until = async (expression, what) => {
		for (let i = 0; i < 160; i++) {
			if (await run(`!!(${expression})`).catch(() => false)) return;
			await sleep(250);
		}
		throw new Error(`waited 40 s for ${what}`);
	};
	await cdp('Page.enable');
	return {
		cdp,
		run,
		shape: ([width, height]) => cdp('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false }),
		shot: async (file) => writeFileSync(file, Buffer.from((await cdp('Page.captureScreenshot', { format: 'jpeg', quality: 80 })).data, 'base64')),
		boot: async (lang, link = {}) => {
			await cdp('Page.navigate', { url: `${base}/?${new URLSearchParams({ mock: '1', sessionID: 'qa', rgs_url: 'mock.local', currency: 'USD', device: 'desktop', hmdebug: '1', skipLoading: '1', lang, ...link })}` });
			// a replay has its own card in the place of the opening one
			const card = link.replay ? '.replay-card' : '.marg-intro.armed';
			await until(`window.__ef?.stateApp?.loaded && document.querySelector('${card}') && !document.querySelector('.marg-cta.waiting')`, 'the opening card');
			await run(`(document.querySelector('.marg-intro')?.click(), 1)`);
			await until(`!document.querySelector('.marg-intro')`, 'the card to go');
			await sleep(1300);
		},
	};
};
