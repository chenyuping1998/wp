#!/usr/bin/env node
/**
 * The pictures of the wall for the layout sheet (research/layout/ of the game's own folder): the same six walls in every window, their
 * numbers put there by hand, and the loading screen and the opening card of the sizes in FRONT.
 *
 *   node design/qa_tools/wall_shots.mjs --out <folder> [--sizes 1440x900,390x844] [--walls 4,6] [--lang en] [--url http://localhost:3072]
 *
 * It only takes pictures; what is right about them check_page_layout.mjs says, and whoever looks at them. Needs `pnpm dev`.
 */
import { mkdirSync } from 'node:fs';
import path from 'node:path';

import { arg, openPage, sizesOf, sleep } from './page.mjs';

const out = path.resolve(arg('out', 'design/qa/wall'));
mkdirSync(out, { recursive: true });
const sizes = sizesOf(arg('sizes', '1440x900,1920x1080,1280x800,390x844,844x390,320x568'));
const FRONT = ['1440x900', '390x844', '320x568'];
const free = (feature, lake, spin, more = {}) => ({ feature, lake, spin, spins: 12, ...more });
const WALLS = {
	'1-tallest': free('big', [1, 14, 12, 9, 11, 10], 12, { product: 166_320, over: true }),
	'2-two-cabinets': { gameType: 'basegame', lake: [3, 8, 0, 10, 2, 6] },
	'3-stools': { gameType: 'basegame', lake: [2, 0, 18, 0, 9, 0] },
	'4-six': { gameType: 'basegame', lake: [7, 9, 9, 13, 9, 6], over: true },
	'5-leave-it-up': free('hold', [1, 0, 3, 1, 6, 1], 5),
	'6-cap-two': { gameType: 'basegame', lake: [21, 20, 0, 19, 17, 20], over: true },
};
/** by their first figure, and the front pictures too when nothing is chosen */
const only = arg('walls', '').split(',').filter(Boolean);
const lang = arg('lang', 'en');
const page = await openPage({ seconds: 60 + sizes.length * 60, base: arg('url', 'http://localhost:3072') });
/** a phone's own px, two to one: the letters are looked at */
const shape = ([width, height]) => page.cdp('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: Math.min(width, height) < 600 ? 2 : 1, mobile: false });
for (const size of sizes) {
	const name = size.join('x');
	await shape(size);
	const front = FRONT.includes(name) && !only.length;
	if (front) {
		await page.cdp('Page.navigate', { url: `${arg('url', 'http://localhost:3072')}/?mock=1&sessionID=qa&rgs_url=mock.local&currency=USD&device=desktop` });
		await page.until(`window.__ef?.stateApp?.loaded && document.querySelector('.lake-intro.armed') && !document.querySelector('.lake-cta.waiting')`, 'the opening card');
		await sleep(900);
		await page.shot(path.join(out, `${name}-7-opening.jpg`));
	}
	// with the loading screen: it ends with a tap of its own
	await page.boot(lang, front ? { skipLoading: null } : {});
	if (front) {
		await page.run(`(window.__ef.stateLayout.showLoadingScreen = true, 1)`);
		// until its bar is full and it says how it goes on
		await sleep(2600);
		await page.shot(path.join(out, `${name}-8-loading.jpg`));
		await page.run(`(window.__ef.stateLayout.showLoadingScreen = false, 1)`);
		await sleep(600);
	}
	for (const [wall, view] of Object.entries(WALLS)) {
		if (only.length && !only.includes(wall[0])) continue;
		await page.run(`(async () => {
			window.__LAKE_FEATURE__.page(${JSON.stringify(view)});
			await new Promise((r) => setTimeout(r, 250));
		})()`);
		await sleep(700);
		await page.shot(path.join(out, `${name}-${wall}.jpg`));
	}
	console.log(`${name} done`);
}
process.exit(0);
