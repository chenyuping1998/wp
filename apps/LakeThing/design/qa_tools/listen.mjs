#!/usr/bin/env node
/**
 * Plays rounds and writes down what the sound player did (window.__LAKE_AUDIO__, ?lakedebug=1): every sound with its time on
 * the audio clock, the music track, the duck, and how loud the output really was.
 *
 *   node design/qa_tools/listen.mjs --books base.stirHit,base.trigHold [--turbo 1|2] [--hide book] [--tap ms] [--at-once] [--no-music] [--out dir]
 *
 * Beside it, frame by frame, what the screen does: when each reel's last cell lands and when something goes up on the wall. Exit 1 when a
 * reel's stop or a landing is heard more than LATE ms from the cell that makes it, when a section goes up more than LATE ms from its sound,
 * when a one-shot sounds in an event it is not about, or when the output reaches full scale. It also says how many one-shots sound at
 * once at the most, and how much the limiter holds back.
 *
 * Every banner of the book has to be heard: a fanfare for each title it climbs through, max_win at the cap. The first book is the
 * first round after the page has loaded.
 * Every frame it also asks how loud it is: exit 1 when nothing at all is heard for longer than STILL ms from the first sound of the round until 1.8 s after it, when
 * two tracks are heard over one another (longer than the fade that is meant), when the music comes back from a banner or a card in less than BACK ms, or when it is
 * still turned down at the end.
 * `--tap <ms>`: a tap every so often while a banner or a feature's card is up. `--at-once`: the next round is asked for the moment the one before it is over.
 * `--no-music`: the player has turned the music off: a silence is none of ours then, and under a banner or a card there has to be one.
 * `--no-fanfares`: their files never arrive. Then the music has to go on as it is all through the banner.
 * `--hide <book>`: during that round the tab is hidden for 2 s and shown again (as switching tabs does). One Chrome, killed at the end.
 */
import { spawn } from 'node:child_process';
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

import { its } from './page.mjs';

const arg = (name, fallback) => (process.argv.includes(`--${name}`) ? process.argv[process.argv.indexOf(`--${name}`) + 1] : fallback);
const books = arg('books', 'base.stirHit').split(',');
const turbo = Number(arg('turbo', '0'));
const hide = arg('hide', '');
const out = path.resolve(arg('out', 'design/qa/listen'));
mkdirSync(out, { recursive: true });
/** ms between what is seen and what is heard: three frames */
const LATE = 50;
/** the longest that nothing may be heard, ms; the least that the music takes from under a banner's last sound to its own level, ms; how long two tracks may be heard over one another, s */
const STILL = 500, BACK = 900, OVER = 0.6;
/** a level under this is silence: 66 dB down */
const NOTHING = 0.0005;
const tap = Number(arg('tap', '0'));
const [atOnce, unscored] = ['at-once', 'no-music'].map((name) => process.argv.includes(`--${name}`));
/** what a one-shot is about: the events of the book it may sound in. One that is not in the list is wrong wherever it sounds */
const ANY = 'any';
const BELONGS = [
	[/^(ui_|spin_|buy_|autoplay_|board_drop)/, ANY],
	[/^(reel_stop|scatter_land|tease_miss)/, ['reveal']],
	[/^lake_rise/, ['reveal', 'tumbleBoard', 'lakeStir']],
	[/^(lake_sink|lake_join)/, ['lakeStir']],
	// the last reel can be the gap too: then it is waited for as it lands
	[/^lake_miss/, ['lakeStir', 'reveal']],
	// a door that comes to hang makes the same sound, and nothing waits for it (its moment is compared below): the wall may be paid by then
	[/^tumble_land_1/, ['reveal', 'tumbleBoard', 'lakeStir', 'lakePay']],
	[/^tumble_land/, ['reveal', 'tumbleBoard', 'lakeStir']],
	[/^chain/, ['winInfo']],
	[/^jam/, ['jamBurst']],
	[/^(big_grow|big_tally)/, ['reveal', 'tumbleBoard', 'lakeStir', 'jamBurst', 'backsGrow', 'lakePay']],
	[/^(pay_|final_|win_)/, ['winInfo', 'lakePay', 'updateTumbleWin', 'setWin']],
	[/^(bigwin|count|max_win)/, ['updateTumbleWin', 'setWin', 'freeSpinEnd', 'wincap']],
	[/^(scatter_win|fs_intro|cover)/, ['freeSpinTrigger', 'freeSpinEnd']],
	[/^fs_count/, ['updateFreeSpin']],
	[/^fs_outro/, ['freeSpinEnd']],
];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const port = 9400 + Math.floor(Math.random() * 400);
const profile = path.join(tmpdir(), `lake-listen-${process.pid}`);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', [
	'--headless', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check',
	'--window-size=1000,700', '--mute-audio', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', 'about:blank',
], { stdio: 'ignore' });
process.on('exit', () => { try { chrome.kill('SIGKILL'); rmSync(profile, { recursive: true, force: true }); } catch {} });
for (const signal of ['SIGINT', 'SIGTERM', 'SIGALRM']) process.on(signal, () => process.exit(130));
setTimeout(() => { console.error('overall timeout'); process.exit(2); }, (books.length * 170 + 60) * 1000);

let target;
for (let i = 0; i < 80 && !target; i++) {
	try { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === 'page'); } catch { await sleep(250); }
}
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener('open', r));
let id = 0;
const pending = new Map();
ws.addEventListener('message', (ev) => { const m = JSON.parse(ev.data); if (pending.has(m.id)) { pending.get(m.id)(m.result); pending.delete(m.id); } });
const send = (method, params = {}) => new Promise((r) => { pending.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
const evaluate = async (expression) => (await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })).result?.value;
await send('Page.enable'); await send('Runtime.enable');
const withheld = process.argv.includes('--no-fanfares');
if (withheld) await send('Network.enable'), await send('Network.setBlockedURLs', { urls: ['*bigwin_start*', '*max_win*'] });
await send('Page.navigate', { url: `http://localhost:3072/?mock=1&sessionID=dev&rgs_url=mock.local&currency=USD&device=desktop&lakedebug=1&skipLoading=1&book=${books.join(',')}` });
for (let i = 0; i < 240 && !(await evaluate('!!(window.__LAKE_AUDIO__ && window.__ef && window.__LAKE_AUDIO__().ready)')); i++) await sleep(250);
const click = async (x, y) => { for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }); };
const before = await evaluate('window.__LAKE_AUDIO__().context');
await click(500, 350); await sleep(900); await click(500, 350); await sleep(900);
console.log(`context before the first tap: ${before}, after: ${await evaluate('window.__LAKE_AUDIO__().context')}`);
if (turbo) await evaluate(`window.__LAKE_TURBO__ ? window.__LAKE_TURBO__(${turbo}) : null`);
await evaluate("document.querySelector('.lake-intro')?.click(), window.__LAKE_TRACE__ = [], 1");
await sleep(2200);
const report = {};
const devBooks = JSON.parse(readFileSync(path.resolve(import.meta.dirname, '../../src/dev/devBooks.json'), 'utf8'));
const { CUES } = await import(path.resolve(import.meta.dirname, '../../src/game/soundCues.ts'));
// every frame: which cells of a reel have come down and how many of it are still in the air, and what stands on the wall
await evaluate(`(async () => {
	const { board } = await import(${its('/src/game/stateGame.svelte.ts')});
	const { lakeShow } = await import(${its('/src/game/lakeShow.svelte.ts')});
	const { showTime } = await import(${its('/src/game/showTime.svelte.ts')});
	const { showTier } = await import(${its('/src/game/showClock.ts')});
	const { DROP, dropsAt } = await import(${its('/src/game/showTiming.ts')});
	const { WRONG } = await import(${its('/src/game/cabinet.ts')});
	const seen = (window.__SEEN__ = { lands: [], ups: [], doors: [] });
	let shown = showTime.t;
	const high = board.reels.map(() => []);
	const look = () => {
		const t = performance.now();
		board.reels.forEach((reel, r) => {
			const now = reel.reelState.symbols.map(({ offset }) => offset < -0.02);
			if (now.some((up, row) => high[r][row] && !up)) seen.lands.push({ t, reel: r, left: now.filter(Boolean).length });
			high[r] = now;
		});
		// it goes up, or another number goes on one that stands
		lakeShow.seats.forEach(({ value, upAt, pulse }, r) => {
			if (value > 0 && [upAt, pulse?.at].some((at) => typeof at === 'number' && shown < at && showTime.t >= at)) seen.ups.push({ t, reel: r });
		});
		// a door that hangs wrongly has dropped (LakeRow.svelte)
		lakeShow.seats.forEach((seat, r) => {
			if (WRONG[r] === 'shut' || seat.part === 'log' || seat.part === 'none') return;
			const hangs = dropsAt(seat, showTier()) + DROP.fall[showTier()];
			if (shown < hangs && showTime.t >= hangs) seen.doors.push({ t, reel: r });
		});
		shown = showTime.t;
		requestAnimationFrame(look);
	};
	look();
	return true;
})()`);
await evaluate(`(async () => {
	const { stateSound } = await import(${its('/packages/state-shared/src/stateSound.svelte.ts')});
	if (${unscored}) stateSound.volumeValueMusic = 0;
	const { stateGame } = await import(${its('/src/game/stateGame.svelte.ts')});
	window.__HEARD__ = [];
	const listen = () => {
		const { level, duck, now, music, startsAt } = window.__LAKE_AUDIO__();
		window.__HEARD__.push({ t: performance.now(), now, level, duck, music: music && startsAt <= now ? music : null, up: stateGame.winCelebrationShow || stateGame.featureSplashShow });
		requestAnimationFrame(listen);
	};
	listen();
	return 1;
})()`);
let deaf = 0;
for (const book of books) {
	const from = await evaluate('window.__LAKE_AUDIO__().played.length');
	const traced = await evaluate('(window.__LAKE_TRACE__||[]).length');
	await evaluate("window.__LAKE_EMIT__({ type: 'bet' }), 1");
	const samples = [];
	let hidden = 0, tapped = 0;
	for (let i = 0; i < 1600; i++) {
		const s = JSON.parse(await evaluate('JSON.stringify((({played,...rest})=>({ ...rest, t: performance.now() }))(window.__LAKE_AUDIO__()))'));
		samples.push(s);
		if (tap && s.t - tapped >= tap && (await evaluate('window.__HEARD__.at(-1)?.up'))) await click(500, 350), (tapped = s.t);
		if (book === hide && i === 25) {
			const set = (v) => evaluate(`Object.defineProperty(document,'hidden',{configurable:true,get:()=>${v}}), document.dispatchEvent(new Event('visibilitychange')), 1`);
			await set(true); await sleep(1200); hidden = JSON.parse(await evaluate('JSON.stringify(window.__LAKE_AUDIO__().context)')); await sleep(800); await set(false);
		}
		if (await evaluate(`(window.__LAKE_TRACE__||[]).slice(${traced}).some((r) => r.type==='finalWin' && r.phase==='exit')`)) break;
		await sleep(90);
	}
	const over = await evaluate('performance.now()');
	await sleep(atOnce && book !== books.at(-1) ? 0 : 1800);
	samples.push(JSON.parse(await evaluate('JSON.stringify((({played,...rest})=>rest)(window.__LAKE_AUDIO__()))')));
	const played = JSON.parse(await evaluate(`JSON.stringify(window.__LAKE_AUDIO__().played.slice(${from}))`));
	const seen = JSON.parse(await evaluate(`JSON.stringify({ ...window.__SEEN__, events: window.__LAKE_TRACE__.slice(${traced}) })`));
	report[book] = { played, samples, seen };
	const start = played[0]?.at ?? 0;
	console.log(`\n== ${book}: ${played.length} sounds, loudest output ${Math.max(...samples.map((s) => s.level))}, silent samples ${samples.filter((s) => s.level < 0.0005).length}/${samples.length}, decoded ${samples.at(-1).decodedMB} MB, music after: ${samples.at(-1).music} (${samples.at(-1).context})${hidden ? `, while hidden: ${hidden}` : ''}`);
	console.log(played.map((p) => `${(p.at - start).toFixed(2)} ${p.what === 'play' ? '' : p.what + ' '}${p.name}${p.from ? `@${p.from.toFixed(3)}` : ''}`).join(' | '));
	// the two clocks, off by as much as the quickest look says
	const running = samples.filter(({ context, t }) => context === 'running' && t);
	const off = Math.min(...running.map(({ t, now }) => t - now * 1000));
	const shots = played.filter(({ what }) => what === 'play').map((p) => ({ ...p, t: p.at * 1000 + off, long: (CUES[p.name].seconds - p.from) * 1000, hit: p.at * 1000 + off + Math.max(0, (CUES[p.name].hit ?? 0) - p.from) * 1000 }));
	const wrong = [];
	const begins = seen.events.filter(({ phase }) => phase === 'enter');
	const nearest = (list, t) => list.reduce((best, x) => (Math.abs(x.t - t) < Math.abs(best) ? t - x.t : best), Infinity);
	let worst = 0;
	for (const shot of shots) {
		const stop = /^reel_stop_(\d)$/.exec(shot.name);
		// a stop, a thud: the reel's last cell. The softer thud is also the last but one of a reel that is filled again, and a door that comes to hang
		const down = seen.lands.filter(({ left }) => left === 0);
		const lands = stop ? down.filter(({ reel }) => reel === stop[1] - 1) : shot.name === 'tumble_land_1' ? [...seen.lands.filter(({ left }) => left < 2), ...seen.doors] : /^(reel_stop_all|tumble_land_)/.test(shot.name) ? down : null;
		const by = lands ? nearest(lands, shot.hit) : /^lake_rise/.test(shot.name) ? nearest(seen.ups, shot.t) : null;
		if (by !== null) {
			worst = Math.max(worst, Math.abs(by));
			if (Math.abs(by) > LATE) wrong.push(`${shot.name} ${Math.round(by)} ms off`);
		}
		// from an event's beginning to the next one's, and a little on either side: what is between two of them belongs to the first
		const during = begins.filter(({ t }, i) => shot.t >= t - LATE && shot.t <= (begins[i + 1]?.t ?? Infinity) + LATE).map(({ type }) => type);
		const belongs = BELONGS.find(([names]) => names.test(shot.name))?.[1] ?? [];
		if (belongs !== ANY && !during.some((type) => belongs.includes(type))) wrong.push(`${shot.name} during ${during.join(' / ') || 'nothing'}`);
	}
	const heardAll = JSON.parse(await evaluate(`JSON.stringify(window.__HEARD__.splice(0))`));
	const first = shots[0]?.t ?? 0;
	const looks = heardAll.filter(({ t }) => t >= first);
	let [longest, since] = [{ ms: 0 }, null];
	for (const { t, level } of looks) {
		if (level >= NOTHING) { since = null; continue; }
		since ??= t;
		if (t - since > longest.ms) longest = { ms: t - since, at: since };
	}
	const eventAt = (t) => begins.filter((e) => e.t <= t).at(-1)?.type ?? 'the start';
	// from the first look at which it is no longer all but out until it is there again
	const returns = [];
	let low = null;
	for (const { t, duck, up } of looks) {
		if (duck < -20) low = { t, up };
		else if (low && duck > -1) returns.push({ ms: t - low.t, at: low.t }), (low = null);
	}
	const both = played.flatMap((p, i) => {
		if (p.what !== 'music off') return [];
		const after = played.slice(i).find(({ what }) => what === 'music');
		return after && after.at < p.at + OVER && after.name !== p.name ? [{ over: p.at + OVER - after.at, ...p }] : [];
	});
	if (!unscored && longest.ms > STILL) wrong.push(`nothing is heard for ${Math.round(longest.ms)} ms in ${eventAt(longest.at)}`);
	if (unscored && looks.some(({ up }) => up) && longest.ms <= STILL) wrong.push('the music is off, and it is never silent');
	for (const { name, over } of both) wrong.push(`${name} is still heard for ${over.toFixed(2)} s under the next track`);
	for (const { ms, at } of returns) if (ms < BACK) wrong.push(`the music is back in ${Math.round(ms)} ms in ${eventAt(at)}`);
	if (looks.at(-1).duck < -1 && !atOnce) wrong.push(`the music is left at ${looks.at(-1).duck} dB`);
	console.log(`every frame (${looks.length}): the longest silence ${Math.round(longest.ms)} ms${longest.at ? ` (${eventAt(longest.at)}, ${((longest.at - first) / 1000).toFixed(2)} s after the first sound)` : ''}; back from under a banner or a card in ${returns.map(({ ms }) => Math.round(ms)).join(', ') || '-'} ms; tracks ${played.filter(({ what }) => /^music/.test(what)).map((p) => `${(p.at - start).toFixed(2)} ${p.what} ${p.name}`).join(', ') || 'as before'}${both.length ? `; over one another: ${both.map(({ name, over }) => `${name} ${over.toFixed(2)} s`).join(', ')}` : ''}; the round was over at ${((over - first) / 1000).toFixed(2)} s, the music then at ${looks.filter(({ t }) => t <= over).at(-1)?.duck} dB`);
	const crowd = shots.map(({ t }) => shots.filter((other) => other.t <= t && t < other.t + other.long).map(({ name }) => name)).sort((a, b) => b.length - a.length)[0] ?? [];
	const peak = Math.max(...samples.map((s) => s.peak)), held = Math.min(...samples.map((s) => s.held));
	if (peak >= 1) wrong.push(`the output reaches ${peak}`);
	console.log(`peak ${peak}, limiter holds ${held} dB at the most, more than 6 dB in ${samples.filter((s) => s.held < -6).length} of ${samples.length} looks; at most ${crowd.length} one-shots at once (${crowd.join(' ')}); landings and sections heard within ${Math.round(worst)} ms${wrong.length ? '\nWRONG ' + [...new Set(wrong)].join(', ') : ''}`);
	if (wrong.length) deaf++;
	const wants = [];
	for (const e of devBooks[book][0].state) {
		const level = e.type === 'wincap' ? 5 : e.type === 'setWin' && !wants.includes('max_win') ? e.winLevel : 0;
		for (let n = 1; n < level; n++) wants.push(`bigwin_start_${n}`);
		if (e.type === 'wincap') wants.push('max_win');
	}
	const heard = played.filter((p) => /^(bigwin_start_|max_win)/.test(p.name)).map((p) => p.name);
	// a tap goes past the titles between the first one and the last
	const all = tap ? heard.at(-1) === wants.at(-1) && heard.every((name) => wants.includes(name)) : heard.join() === wants.join();
	if (withheld) {
		const quietest = Math.min(...samples.filter((s) => s.loops.includes('count_loop')).map((s) => s.duck));
		if (heard.length || !wants.length || quietest < -20) deaf++;
		console.log(`no fanfare has arrived: the music is at ${quietest} dB at the least while the banner counts`);
	} else if (!all) deaf++;
	if (!withheld && wants.length || heard.length) console.log(`fanfares: ${all ? (tap ? 'as tapped' : 'all') : 'WRONG'}, heard ${heard.join(' ') || 'none'}${all ? '' : `, the book has ${wants.join(' ')}`}`);
}
writeFileSync(path.join(out, 'listen.json'), JSON.stringify(report));
process.exit(deaf ? 1 : 0);
