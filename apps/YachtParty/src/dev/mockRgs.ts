/**
 * Dev-only fake RGS (?mock=1), so a round can be played and replayed locally
 * without Stake Engine. Production builds drop this module: it is only imported
 * behind `import.meta.env.DEV` (routes/+layout.ts).
 *
 *   http://localhost:3067/?mock=1&sessionID=dev&rgs_url=mock.local&currency=USD&lang=en
 *     &book=<catalogue name>    serve that book every spin (src/dev/devBooks.json,
 *                               written by design/build_playtest_stub_data.py, plus the hand-made
 *                               QA books in src/dev/devBooksExtra.json, which that script leaves alone)
 *     &skipLoading=1            straight past the loading screen
 *
 * A QA driver (CDP) can also queue any book: window.__tt.queue.push(book) - the
 * next /wallet/play serves it. window.__tt exposes the game's state singletons
 * and window.__TT_TRACE__ collects one row per played book event.
 */
import config from '../game/config';

const API = 1_000_000;
type Book = { id: number; payoutMultiplier: number; events: unknown[] };

export const installMockRgs = async () => {
	if (!import.meta.env.DEV) return;
	const params = new URLSearchParams(window.location.search);
	if (!params.has('mock')) return;

	const [shared, game, fx, emitter, layout, app, xstate] = await Promise.all([
		import('state-shared'),
		import('../game/stateGame.svelte'),
		import('../game/stateFx.svelte'),
		import('../game/eventEmitter'),
		import('../game/stateLayout'),
		import('../game/stateApp'),
		import('../game/stateXstate'),
	]);
	const queue: Book[] = [];
	const w = window as unknown as Record<string, unknown>;
	w.__TT_TRACE__ = [];
	w.__tt = { ...shared, ...game, ...fx, ...emitter, ...layout, ...app, ...xstate, queue };

	if (params.has('skipLoading')) {
		const started = Date.now();
		const timer = setInterval(() => {
			if (app.stateApp.loaded && layout.stateLayout.showLoadingScreen) layout.stateLayout.showLoadingScreen = false;
			if (Date.now() - started > 90_000) clearInterval(timer);
		}, 100);
	}

	const catalogue = {
		...((await import('./devBooks.json')).default as Record<string, Book>),
		...((await import('./devBooksExtra.json')).default as Record<string, Book>),
	};
	const resumeBook = params.get('resume') ? catalogue[params.get('resume')!] : undefined;
	const resumedAmount = Number(params.get('ramt') ?? '0.2');
	const levels = (params.get('qaLadder') ?? '0.1,0.2,0.5,1,2,5,10,20,50,100').split(',').map(Number).filter((n) => Number.isFinite(n) && n > 0);
	const defaultAmount = Number(params.get('qaDefault') ?? '1');
	const disabled = new Set((params.get('qaDisabled') ?? '').split(','));
	const forced = params.get('book');
	const order = Object.keys(catalogue);
	let index = 0;
	let balance = Number(params.get('bal') ?? '1000');
	let pending = resumeBook && params.get('roundActive') !== 'false' ? resumedAmount * resumeBook.payoutMultiplier / 100 : 0;
	const network: { url: string; body: unknown }[] = [];
	w.__TT_NETWORK__ = network;

	const json = (body: unknown) => new Response(JSON.stringify(body), { status: 200, headers: { 'content-type': 'application/json' } });
	const balanceBody = () => ({ amount: Math.round(balance * API), currency: params.get('currency') ?? 'USD' });
	const realFetch = window.fetch.bind(window);

	window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
		const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
		if (!url.includes('mock.local')) return realFetch(input as RequestInfo, init);
		network.push({ url, body: init?.body ? JSON.parse(String(init.body)) : null });

		if (url.endsWith('/wallet/authenticate')) {
			return json({
				balance: balanceBody(),
				config: {
					minBet: Math.min(...levels) * API,
					maxBet: Math.max(...levels) * API,
					stepBet: levels[0] * API,
					defaultBetLevel: defaultAmount * API,
					betLevels: levels.map((v) => v * API),
					betModes: {},
					jurisdiction: {
						socialCasino: params.get('jurSocial') === '1',
						disabledFullscreen: false,
						disabledTurbo: disabled.has('all') || disabled.has('turbo'),
						disabledSuperTurbo: false,
						disabledAutoplay: disabled.has('all') || disabled.has('auto'),
						disabledSlamstop: disabled.has('all') || disabled.has('stop'),
						disabledSpacebar: disabled.has('all') || disabled.has('space'),
						disabledBuyFeature: disabled.has('all') || disabled.has('buy'),
						displayNetPosition: false,
						displayRTP: false,
						displaySessionTimer: false,
						minimumRoundDuration: 0,
					},
				},
				round: resumeBook ? {
					betID: 777,
					amount: resumedAmount * API,
					payout: resumedAmount * resumeBook.payoutMultiplier / 100 * API,
					payoutMultiplier: resumeBook.payoutMultiplier / 100,
					active: params.get('roundActive') !== 'false',
					state: resumeBook.events,
					mode: String((resumeBook as Book & { mode?: string }).mode ?? 'base').toUpperCase(),
					event: params.get('resumeAt') ?? '0',
				} : null,
			});
		}
		if (url.endsWith('/wallet/play')) {
			const body = init?.body ? JSON.parse(String(init.body)) : {};
			const amount = (body.amount ?? API) / API;
			const mode = String(body.mode ?? 'BASE').toUpperCase();
			const cost = (config.betModes as Record<string, { cost: number }>)[mode.toLowerCase()]?.cost ?? 1;
			// queued (QA) > ?book= > this mode's own catalogue books in turn
			const own = order.filter((k) => (catalogue[k] as Book & { mode?: string }).mode === mode.toLowerCase());
			const pickOwn = own.length ? catalogue[own[index++ % own.length]] : catalogue[order[index++ % order.length]];
			const book = queue.shift() ?? (forced ? catalogue[forced] : pickOwn);
			if (!book) return json({ error: { code: 'ERR_VAL', message: `no book ${forced}` } });
			const ratio = book.payoutMultiplier / 100;
			balance -= amount * cost;
			pending = amount * ratio;
			console.log(`[mockRgs] book ${book.id} ${ratio}x (${mode})`);
			return json({
				balance: balanceBody(),
				round: { betID: Date.now(), amount: amount * API, payout: pending * API, payoutMultiplier: ratio, active: true, state: book.events, mode, event: null },
			});
		}
		if (url.includes('/bet/replay/')) {
			const book = queue[0] ?? (forced ? catalogue[forced] : catalogue[order[0]]);
			const mode = String((book as Book & { mode?: string }).mode ?? 'base');
			return json({ state: book.events, payoutMultiplier: book.payoutMultiplier / 100, costMultiplier: (config.betModes as Record<string, { cost: number }>)[mode]?.cost ?? 1 });
		}
		if (url.endsWith('/wallet/end-round')) {
			balance += pending;
			pending = 0;
			return json({ balance: balanceBody() });
		}
		if (url.includes('/bet/event')) return json({ event: null });
		console.warn('[mockRgs] unhandled endpoint', url);
		return json({});
	};
	console.log(`[mockRgs] installed: ${order.length} catalogue books${forced ? `, forcing ${forced}` : ''}`);
};
