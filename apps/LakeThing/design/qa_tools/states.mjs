#!/usr/bin/env node
/**
 * Pictures of every state of the page, for whoever looks at them: it judges nothing.
 *
 *   node design/qa_tools/states.mjs --out <folder> [--only scenes,bar,menus,panels,cards,fold,wins,wall] [--sizes 1440x900,390x844] [--lang en]
 *        [--url http://localhost:3072]
 *
 *   scenes   the three rooms with a wall under way, in every size
 *   bar      the bet bar: at rest, each button under the pointer and held down, a round under way, autoplay, both turbos, a short balance
 *   menus    its menu, its autoplay panel, the stake list
 *   panels   the feature menu, a confirm card, a boost that is on, rules and pay table page by page, settings, a notice
 *   cards    loading screen, opening card, the cards before and after either feature
 *   fold     the cover on its way in and out, a picture for every fold
 *   wins     the four titles and the cap, once they are counted
 *   wall     TALLER THAN THE DOOR from the first number to the open roof
 *
 * One headless Chrome, a phone's px two to one. Needs `pnpm dev`. Single moments of a round: play.mjs --on.
 */
import { mkdirSync } from 'node:fs';
import path from 'node:path';

import { arg, its, openPage, sizesOf, sleep } from './page.mjs';

const out = path.resolve(arg('out', 'design/qa/states'));
mkdirSync(out, { recursive: true });
const ALL = ['scenes', 'bar', 'menus', 'panels', 'cards', 'fold', 'wins', 'wall'];
const only = arg('only', ALL.join()).split(',');
const lang = arg('lang', 'en');
const base = arg('url', 'http://localhost:3072');
const sizes = sizesOf(arg('sizes', '1440x900,390x844'));
const page = await openPage({ seconds: 120 + sizes.length * only.length * 100, base });
const shape = ([width, height]) => page.cdp('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: Math.min(width, height) < 600 ? 2 : 1, mobile: false });
const shot = async (name) => {
	await page.shot(path.join(out, `${name}.jpg`));
	console.log(name);
};
const emit = (event) => page.run(`(void window.__LAKE_EMIT__(${JSON.stringify(event)}), 1)`);
const mouse = (type, x, y) => page.cdp('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' ? 'none' : 'left', clickCount: type === 'mouseMoved' ? 0 : 1 });
/** the middle of everything on the bar that carries this name, px of the window */
const at = (label) => page.run(`(() => {
	const app = window.__ef.stateApp.pixiApplication, k = app.canvas.getBoundingClientRect().width / app.screen.width, found = [];
	const walk = (n) => { if (!n.visible) return; if (n.label === 'bar:${label}') { const b = n.getBounds(); found.push([(b.x + b.width / 2) * k, (b.y + b.height / 2) * k]); } (n.children ?? []).forEach(walk); };
	walk(app.stage);
	return found[0] ?? null;
})()`);
const click = async ([x, y]) => {
	await mouse('mouseMoved', x, y);
	await mouse('mousePressed', x, y);
	await sleep(60);
	await mouse('mouseReleased', x, y);
};
const away = () => mouse('mouseMoved', 4, 200);
const panel = (modal) => page.run(`(window.__LAKE_PANEL__(${JSON.stringify(modal)}), 1)`);
const view = async (what) => {
	await page.run(`(window.__LAKE_FEATURE__.page(${JSON.stringify(what)}), 1)`);
	await sleep(1100);
};
const VIEWS = {
	day: { gameType: 'basegame', lake: [0, 2, 0, 3, 2, 0] },
	night: { feature: 'hold', lake: [2, 3, 0, 4, 1, 0], spin: 4, spins: 10 },
	dawn: { feature: 'big', lake: [2, 1, 2, 1, 1, 3], spin: 4, spins: 10, product: 12 },
};
/** a panel that is longer than its window, from page to page */
const pages = async (name, box) => {
	const count = await page.run(`(() => { const e = [...document.querySelectorAll('${box}, ${box} *')].filter((e) => e.scrollHeight > e.clientHeight + 30 && /auto|scroll/.test(getComputedStyle(e).overflowY)).at(-1); window.__E__ = e; return e ? Math.ceil((e.scrollHeight - e.clientHeight) / (e.clientHeight * 0.9)) + 1 : 1; })()`);
	for (let n = 0; n < Math.min(count, 14); n++) {
		if (n) await page.run(`(window.__E__.scrollTop = ${n} * window.__E__.clientHeight * 0.9, 1)`);
		await sleep(260);
		await shot(`${name}-${String(n + 1).padStart(2, '0')}`);
	}
};

const DO = {
	scenes: async (size) => {
		for (const [name, what] of Object.entries(VIEWS)) {
			await view(what);
			await shot(`scene-${name}-${size}`);
		}
	},
	wall: async (size) => {
		for (const product of [1, 4, 12, 25, 50, 100, 400, 3200]) {
			await view({ ...VIEWS.dawn, product });
			await shot(`wall-${String(product).padStart(4, '0')}-${size}`);
		}
	},
	bar: async (size) => {
		await view(VIEWS.day);
		await shot(`bar-rest-${size}`);
		for (const label of ['buy', 'menu', 'spin', 'auto', 'turbo', 'bet']) {
			const spot = await at(label);
			if (!spot) continue;
			await mouse('mouseMoved', ...spot);
			await sleep(260);
			await shot(`bar-over-${label}-${size}`);
			if (label === 'bet' || label === 'spin') continue;
			await mouse('mousePressed', ...spot);
			await sleep(160);
			await shot(`bar-held-${label}-${size}`);
			// let go somewhere else: nothing is pressed
			await away();
			await mouse('mouseReleased', 4, 200);
			await sleep(200);
			await page.run(`(window.__LAKE_PANEL__(null), window.__ef.stateUi && (window.__ef.stateUi.menuOpen = false), 1)`);
		}
		await away();
		for (const tier of [1, 2]) {
			await page.run(`(window.__LAKE_TURBO__(${tier}), 1)`);
			await sleep(300);
			await shot(`bar-turbo${tier}-${size}`);
		}
		await page.run(`(window.__LAKE_TURBO__(0), 1)`);
		await page.run(`(window.__ef.stateBet.balanceAmount = 0.05, 1)`);
		await sleep(400);
		await shot(`bar-short-${size}`);
		await page.run(`(window.__ef.stateBet.balanceAmount = 1000, 1)`);
		await emit({ type: 'bet' });
		await sleep(700);
		await shot(`bar-round-${size}`);
		await page.until('window.__LAKE_IDLE__()', 'the round to end');
		await click(await at('auto'));
		await sleep(500);
		await click(await at('spin'));
		await sleep(1500);
		await shot(`bar-auto-${size}`);
		await mouse('mouseMoved', ...(await at('auto')));
		await sleep(250);
		await shot(`bar-auto-over-${size}`);
		await click(await at('auto'));
		await away();
		await page.until('window.__LAKE_IDLE__()', 'autoplay to end');
	},
	menus: async (size) => {
		await click(await at('menu'));
		await away();
		await sleep(500);
		await shot(`menu-${size}`);
		const [x, y] = await at('menuPanel');
		await mouse('mouseMoved', x, y - 20);
		await sleep(300);
		await shot(`menu-over-${size}`);
		await away();
		await click(await at('menu'));
		await sleep(400);
		await click(await at('auto'));
		await away();
		await sleep(500);
		await shot(`autopanel-${size}`);
		await click([5, 220]);
		await sleep(400);
		// by its plate, as a player does: the list opens beside what was pressed
		await click(await at('bet'));
		await away();
		await sleep(700);
		await shot(`stakes-${size}`);
		await panel(null);
		await sleep(400);
	},
	panels: async (size) => {
		await panel({ name: 'buyBonus' });
		await sleep(900);
		await pages(`buy-${size}`, '.lake-buy');
		await page.run(`(document.querySelector('.lake-buy .page').scrollTop = 0, [...document.querySelectorAll('.ticket button')].at(1).click(), 1)`);
		await sleep(800);
		await shot(`confirm-${size}`);
		await panel(null);
		await sleep(500);
		await page.run(`(window.__LAKE_BETMODE__('TWOLOGS'), 1)`);
		await sleep(500);
		await shot(`boost-on-${size}`);
		await panel({ name: 'buyBonus' });
		await sleep(800);
		await page.run(`(document.querySelector('.lake-buy .page').scrollTop = 9999, 1)`);
		await sleep(300);
		await shot(`buy-boost-on-${size}`);
		await panel(null);
		await page.run(`(window.__LAKE_BETMODE__('BASE'), 1)`);
		for (const [name, modal, box] of [['rules', { name: 'gameRules' }, '.pop-up-wrap'], ['pays', { name: 'payTable' }, '.pop-up-wrap'], ['settings', { name: 'settings' }, '.pop-up-wrap'], ['notice', { name: 'message', message: 'insufficientFunds' }, '.pop-up-wrap']]) {
			await panel(modal);
			await sleep(900);
			await pages(`${name}-${size}`, box);
			await panel(null);
			await sleep(400);
		}
	},
	cards: async (size) => {
		for (const [name, feature] of [['hold', 'hold'], ['big', 'big']]) {
			await view(VIEWS[name === 'hold' ? 'night' : 'dawn']);
			// what the handler of a round does before either card: the lead beside the board leaves the page to the one on the card
			const alone = (card) => page.run(`(async () => ((await import(${its('/src/game/stateGame.svelte.ts')})).stateGame.featureSplashShow = ${card}, 1))()`);
			await alone(true);
			await emit({ type: 'featureCardShow', feature, spins: 10, open: 0 });
			await emit({ type: 'featureCardWait', ms: 60_000 });
			await sleep(2600);
			await shot(`card-${name}-${size}`);
			await emit({ type: 'featureCardHide' });
			await emit({ type: 'featureTotalShow', feature });
			await emit({ type: 'featureTotalCount', amount: 1_440_000, won: 1_440_000, from: 0, winLevelData: null, covers: true, spins: 10, of: 10 });
			await sleep(2300);
			await shot(`total-${name}-${size}`);
			await emit({ type: 'featureTotalHide' });
			await alone(false);
		}
		// without skipLoading, which puts the loading screen away at once
		await page.boot(lang, { skipLoading: null });
		await page.run(`(window.__ef.stateLayout.showLoadingScreen = true, 1)`);
		await sleep(700);
		await shot(`loading-begun-${size}`);
		await sleep(2600);
		await shot(`loading-${size}`);
		await page.run(`(window.__ef.stateLayout.showLoadingScreen = false, 1)`);
		await sleep(500);
		await page.cdp('Page.navigate', { url: `${base}/?${new URLSearchParams({ mock: '1', sessionID: 'qa', rgs_url: 'mock.local', currency: 'USD', device: 'desktop', lang })}` });
		await page.until(`window.__ef?.stateApp?.loaded && document.querySelector('.lake-intro.armed') && !document.querySelector('.lake-cta.waiting')`, 'the opening card');
		await sleep(1200);
		await shot(`opening-${size}`);
		await page.boot(lang);
	},
	fold: async (size) => {
		await view(VIEWS.day);
		const set = (part) => page.run(`(async () => (Object.assign((await import(${its('/src/game/sceneCover.svelte.ts')})).sceneCover, ${JSON.stringify(part)}), 1))()`);
		// four beats, one after another, each half open and open
		const [beat, gap] = [0.4, 0.2];
		for (const leaving of [false, true]) for (const share of [0.12, 0.28, 0.42, 0.56, 0.7, 0.84, 0.94, 1]) {
			await set({ shut: share, leaving, beat, gap });
			await sleep(120);
			await shot(`fold-${leaving ? 'out' : 'in'}-${String(Math.round(share * 100)).padStart(3, '0')}-${size}`);
		}
		await set({ shut: 0, leaving: false });
	},
	wins: async (size) => {
		await view(VIEWS.day);
		for (const [level, amount] of [[2, 4050], [3, 7200], [4, 14400], [5, 60000], [6, 2_500_000]]) {
			await page.run(`(async () => { const { winLevelMap } = await import('/src/game/winLevelMap.ts'); window.__LAKE_EMIT__({ type: 'winShow' }); void window.__LAKE_EMIT__({ type: 'winUpdate', amount: ${amount}, winLevelData: winLevelMap[${level}], counted: true }); return 1; })()`);
			// every page of the cap goes by, once a second at the slowest
			await sleep(level === 6 ? 5200 : 1200 + level * 700);
			await shot(`win-${level}-${size}`);
			await emit({ type: 'winHide' });
			await sleep(500);
		}
	},
};
for (const [n, size] of sizes.entries()) {
	await shape(size);
	if (!n) await page.boot(lang);
	await sleep(500);
	for (const what of only) {
		try {
			await DO[what](size.join('x'));
		} catch (error) {
			console.error(`FAIL ${what} ${size.join('x')}: ${error.message}`);
			process.exitCode = 1;
			await page.boot(lang);
		}
	}
}
process.exit();
