import config from '../game/config';

const API_AMOUNT_MULTIPLIER = 1_000_000;

type DevBook = { id: number; payoutMultiplier: number; state: unknown[];mode:string };

export const installMockRgs = async () => {
	if (!import.meta.env.DEV) return;
	const params = new URLSearchParams(window.location.search);
	if (!params.has('mock')) return;

	// Everything a console session needs, on one handle. Reaching these through
	// dynamic import from the devtools does not work: `state-shared` is a bare
	// specifier the browser cannot resolve, and importing by path would create a
	// second copy of every singleton rather than the ones the game is using.
	const [shared, game, emitter, utils, layout, app, actor] = await Promise.all([
		import('state-shared'),
		import('../game/stateGame.svelte'),
		import('../game/eventEmitter'),
		import('../game/utils'),
		import('../game/stateLayout'),
		import('../game/stateApp'),
		import('../game/stateXstate'),
	]);
	(window as unknown as Record<string, unknown>).__ef = {
		...shared,
		...game,
		...emitter,
		...utils,
		...layout,
		...app,
		...actor,
	};

	// The press-to-continue gate is a Pixi hit area, which cannot be driven from a
	// headless console session. Skip straight to the game — the opening flare is
	// not what any of this is here to look at.
	if (params.has('skipLoading')) {
		queueMicrotask(() => {
			layout.stateLayout.showLoadingScreen = false;
		});
	}

	// Headless clock.
	//
	// A hidden tab gets no animation frames at all, and this game is animation
	// frames all the way down — Svelte's tweens, every effect timeline, Pixi's
	// ticker. Without this the reels stop mid-fall and every round looks like it
	// has hung, which is indistinguishable from the bug being hunted. Driving the
	// callbacks off a timer instead is not accurate to real frame pacing, but it
	// is enough to tell a round that finishes from one that does not.
	if (params.has('headless')) {
		const pending = new Map<number, FrameRequestCallback>();
		let nextId = 1;
		window.requestAnimationFrame = (callback: FrameRequestCallback) => {
			const id = nextId++;
			pending.set(id, callback);
			return id;
		};
		window.cancelAnimationFrame = (id: number) => void pending.delete(id);
		setInterval(() => {
			const due = [...pending.values()];
			pending.clear();
			const now = performance.now();
			for (const callback of due) callback(now);
		}, 16);
		console.log('[mockRgs] headless clock driving requestAnimationFrame');
	}

	const forced = params.get('book');
	const fixed = (await import('./pulseBooks')).default;
	const generated = (await import('./mathBooks.json')).default;
	const books: Record<string, DevBook[]> = { ...fixed, ...generated };

	// Order matters: a base win first, so the very first spin exercises the path
	// that has been failing, then the feature shapes.
	const ORDER = ['pulse','quiet','free'];
	const sequence: DevBook[] = forced
		? (books[forced] ?? [])
		: ORDER.flatMap((key) => books[key] ?? []);

	if (sequence.length === 0) {
		console.error('[mockRgs] no books for', forced ?? ORDER);
		return;
	}

	const resume = params.get('resume');
	const firstBook = sequence[0];
	const punch = forced?.startsWith('punch-') ? forced.slice(6) : undefined;
	const punchIndex = punch === undefined ? -1 : firstBook.state.findIndex(event =>
		typeof event === 'object' && event !== null && 'punch' in event && event.punch === punch);
	const demoReveal = punchIndex < 0 ? 0 : firstBook.state.slice(0, punchIndex).findLastIndex(event =>
		typeof event === 'object' && event !== null && 'type' in event && event.type === 'reveal');
	const resumeIndex = resume === 'punch' ? Math.max(0, demoReveal) :
		resume === 'mid' ? Math.floor(firstBook.state.length*.55) : Number(resume) || 0;
	let index = 0;
	let balance = 1000;
	let pendingPayout=params.has('resume')?sequence[0].payoutMultiplier:0;

	const json = (body: unknown) =>
		new Response(JSON.stringify(body), {
			status: 200,
			headers: { 'content-type': 'application/json' },
		});

	const balanceBody = () => ({ amount: balance * API_AMOUNT_MULTIPLIER, currency: 'USD' });

	const realFetch = window.fetch.bind(window);

	window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
		const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;

		if (!url.includes('mock.local')) return realFetch(input as RequestInfo, init);

		if (url.endsWith('/wallet/authenticate')) {
			return json({
				balance: balanceBody(),
				config: {
					minBet: 0.1 * API_AMOUNT_MULTIPLIER,
					maxBet: 100 * API_AMOUNT_MULTIPLIER,
					stepBet: 0.1 * API_AMOUNT_MULTIPLIER,
					defaultBetLevel: 1 * API_AMOUNT_MULTIPLIER,
					betLevels: [0.1, 0.5, 1, 2, 5, 10, 20, 50, 100].map(
						(level) => level * API_AMOUNT_MULTIPLIER,
					),
					betModes: {},
					jurisdiction: {
						socialCasino: false,
						disabledFullscreen: false,
						disabledTurbo: false,
						disabledSuperTurbo: false,
						disabledAutoplay: false,
						disabledSlamstop: false,
						disabledSpacebar: false,
						disabledBuyFeature: false,
						displayNetPosition: false,
						displayRTP: false,
						displaySessionTimer: false,
						minimumRoundDuration: 0,
					},
				},
				round: params.has('resume') ? {
     betID:900,amount:API_AMOUNT_MULTIPLIER,payout:sequence[0].payoutMultiplier*API_AMOUNT_MULTIPLIER,payoutMultiplier:sequence[0].payoutMultiplier,
     active:true,state:sequence[0].state,mode:sequence[0].mode.toUpperCase(),event:String(resumeIndex)
    } : null,
			});
		}

		if (url.endsWith('/wallet/play')) {
			const body = init?.body ? JSON.parse(String(init.body)) : {};
			const amount = (body.amount ?? API_AMOUNT_MULTIPLIER) / API_AMOUNT_MULTIPLIER;
			const mode=String(body.mode??'base').toLowerCase();
			const settings=config.betModes[mode as keyof typeof config.betModes];
			if (!settings) return json({statusCode:'ERR_VAL',statusMessage:'Unknown mode'});
			const pool=sequence.filter(b=>b.mode===mode);
			const fallback=books['math-'+mode] ?? Object.values(fixed).flat().filter(b=>b.mode===mode);
			const available=pool.length?pool:fallback;
			const book = available[index % available.length];
			index += 1;
			balance -= amount * settings.cost;
			pendingPayout = amount * book.payoutMultiplier;
			console.log(
				`[mockRgs] serving book id=${book.id} payout=${book.payoutMultiplier}x (${index}/${sequence.length})`,
			);
			return json({
				balance: balanceBody(),
				round: {
					betID: 1000 + index,
					amount: amount * API_AMOUNT_MULTIPLIER,
					payout: amount * book.payoutMultiplier * API_AMOUNT_MULTIPLIER,
					payoutMultiplier: book.payoutMultiplier,
					active: true,
					state: book.state,
					mode: body.mode ?? 'base',
					event: null,
				},
			});
		}

		// Replay links (?replay=true). Authenticate calls this INSTEAD of
		// authenticate, so without it the replay path cannot be exercised at all
		// and ReplayIntro has nothing to hold.
		if (url.includes('/bet/replay/')) {
			const book = sequence[0];
			console.log(`[mockRgs] serving replay of book id=${book.id} (${book.payoutMultiplier}x)`);
			return json({ state: book.state, payoutMultiplier: book.payoutMultiplier });
		}

		if (url.endsWith('/wallet/end-round')) {
			balance += pendingPayout;
			pendingPayout = 0;
			return json({balance:balanceBody()});
		}
		if (url.includes('/bet/event')) return json({ event: null });

		console.warn('[mockRgs] unhandled endpoint', url);
		return json({});
	};

	console.log(`[mockRgs] installed — ${sequence.length} books queued`);
};
