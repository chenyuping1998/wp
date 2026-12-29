/**
 * A fake RGS, for playing real books locally: `pnpm dev` on its own dies at authenticate and never mounts the game.
 *
 * It answers the endpoints the client calls out of src/dev/devBooks.json, which design/pick_dev_books.py picks out
 * of the maths' published files. Nothing is synthesised; these are books the RGS really serves.
 *
 * Only in dev and only with ?mock=1. In a production build `import.meta.env.DEV` is statically false, so the branch, this
 * module and the book data are all dropped.
 *
 *   http://localhost:3072/?mock=1&sessionID=dev&rgs_url=mock.local&currency=USD&device=desktop
 *
 *   &book=stirHit            one shape, every spin (a scenario name, or <mode>.<scenario>)
 *   &book=smallWin,trigHold  those shapes in turn
 *   &resume=7                the first of them is handed back as an unfinished round recorded at event 7
 *   &ended=1                 with &resume: that round is finished, it is only the last one played
 *   &social=true             sweepstakes jurisdiction
 *   &nospace=1               a jurisdiction without the space bar
 *   window.__refuse = 'ERR_IPB'   the next play is refused with that code (design/qa_tools/flows.mjs)
 *   window.__line = { play: ['hang'], end: ['fail', 'hang'] }   what the next bets and round ends meet: no answer at all, or
 *                            an error (the last of a list stays); window.__plays and window.__ends count what was asked for
 *
 * Without &book the main game cycles through ORDER, and a buy or a switch plays the books of its own mode.
 */

const API_AMOUNT_MULTIPLIER = 1_000_000;

type DevBook = { id: number; payoutMultiplier: number; state: unknown[] };

export const installMockRgs = async () => {
	if (!import.meta.env.DEV) return;
	const params = new URLSearchParams(window.location.search);
	if (!params.has('mock')) return;

	// Everything a console session needs, on one handle. Reaching these through
	// dynamic import from the devtools does not work: `state-shared` is a bare
	// specifier the browser cannot resolve, and importing by path would create a
	// second copy of every singleton rather than the ones the game is using.
	const [shared, game, emitter, utils, layout, app, xstate] = await Promise.all([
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
		...xstate,
	};

	// The press-to-continue gate is a Pixi hit area, which cannot be driven from a
	// headless console session. Skip straight to the game — the opening flare is
	// not what any of this is here to look at.
	if (params.has('skipLoading')) {
		// Game.svelte shows the loading screen again when it mounts, and the
		// screen itself only becomes tappable once the asset bundle is in, so a
		// single early clear is lost on a cold load. Keep clearing it once the
		// assets are loaded until the game is on screen (gives up after 90 s).
		const started = Date.now();
		const timer = setInterval(() => {
			if (app.stateApp.loaded && layout.stateLayout.showLoadingScreen) {
				layout.stateLayout.showLoadingScreen = false;
			}
			if (Date.now() - started > 90_000) clearInterval(timer);
		}, 100);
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

	const books = (await import('./devBooks.json')).default as Record<string, DevBook[]>;

	const ORDER = ['smallWin', 'log', 'dead', 'stirMiss', 'longTumble', 'stirHit', 'jam', 'teaseMiss', 'logAndCreature', 'big25', 'trigHold', 'trigBig'];
	const forced = params.get('book');
	const wanted = forced ? forced.split(',') : ORDER;
	const sequence: DevBook[] = wanted.flatMap((key) => books[key] ?? []);
	const unknown = wanted.filter((key) => !(key in books));
	if (unknown.length) console.warn('[mockRgs] no such books:', unknown.join(', '));
	const resumeAt = params.has('resume') ? Number(params.get('resume')) : null;
	const modeOf = (key: string) => (key.includes('.') ? key.split('.')[0] : 'base');

	if (sequence.length === 0) {
		console.error('[mockRgs] nothing to play for', wanted.join(', '));
		return;
	}

	let index = 0;
	const modeIndex: Record<string, number> = {};
	let balance = 1000;
	let owed = resumeAt === null ? 0 : sequence[0].payoutMultiplier / 100;
	const config = (await import('../game/config')).default as { betModes: Record<string, { cost: number }> };

	const json = (body: unknown) =>
		new Response(JSON.stringify(body), {
			status: 200,
			headers: { 'content-type': 'application/json' },
		});

	const balanceBody = () => ({ amount: balance * API_AMOUNT_MULTIPLIER, currency: params.get('currency') || 'USD' });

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
						socialCasino: params.get('social') === 'true',
						disabledFullscreen: false,
						disabledTurbo: params.get('noturbo') === '1',
						disabledSuperTurbo: false,
						disabledAutoplay: false,
						disabledSlamstop: false,
						disabledSpacebar: params.get('nospace') === '1',
						disabledBuyFeature: params.get('nobuy') === '1',
						displayNetPosition: false,
						displayRTP: false,
						displaySessionTimer: false,
						minimumRoundDuration: Number(params.get('minround') ?? 0),
					},
				},
				round:
					resumeAt === null
						? null
						: {
								betID: 999,
								amount: Number(params.get('stake') ?? 1) * API_AMOUNT_MULTIPLIER,
								payout: (sequence[0].payoutMultiplier / 100) * API_AMOUNT_MULTIPLIER,
								payoutMultiplier: sequence[0].payoutMultiplier / 100,
								active: params.get('ended') !== '1',
								state: sequence[0].state,
								mode: modeOf(wanted[0]).toUpperCase(),
								event: String(resumeAt),
							},
			});
		}

		const line = window as unknown as { __line?: Record<string, ('hang' | 'fail')[]>; __ends?: number };
		const meets = async (kind: 'play' | 'end') => {
			const list = line.__line?.[kind];
			const what = list && (list.length > 1 ? list.shift() : list[0]);
			if (what === 'hang') await new Promise(() => undefined);
			return what === 'fail' && new Response(JSON.stringify({ error: 'ERR_UE', message: 'ERR_UE' }), { status: 500, headers: { 'content-type': 'application/json' } });
		};

		if (url.endsWith('/wallet/play')) {
			const refusal = window as unknown as { __refuse?: string; __plays?: number };
			refusal.__plays = (refusal.__plays ?? 0) + 1;
			const broken = await meets('play');
			if (broken) return broken;
			if (refusal.__refuse) {
				const code = refusal.__refuse;
				refusal.__refuse = undefined;
				return new Response(JSON.stringify({ error: code, message: code }), { status: 400, headers: { 'content-type': 'application/json' } });
			}
			const body = init?.body ? JSON.parse(String(init.body)) : {};
			const amount = (body.amount ?? API_AMOUNT_MULTIPLIER) / API_AMOUNT_MULTIPLIER;
			const mode = `${body.mode ?? 'base'}`.toLowerCase();
			// a round in another mode plays that mode's own books unless a book is forced
			const own = !forced && mode !== 'base' ? books[`mode_${mode}`] : undefined;
			let book: DevBook;
			if (own?.length) {
				const at = modeIndex[mode] ?? 0;
				book = own[at % own.length];
				modeIndex[mode] = at + 1;
			} else {
				book = sequence[index % sequence.length];
				index += 1;
			}
			// Math books quote wins in hundredths of the BASE stake (40 = 0.40x).
			// The client posts the base stake (createPrimaryMachines: stateBet.betAmount); the RGS debits it × the
			// mode's cost and pays the multiplier on the base stake.
			const payoutRatio = book.payoutMultiplier / 100;
			const baseStake = amount;
			const cost = baseStake * (config.betModes[mode]?.cost ?? 1);
			balance -= cost;
			owed = baseStake * payoutRatio;
			console.log(`[mockRgs] ${mode}: serving book id=${book.id} payout=${payoutRatio}x`);
			return json({
				balance: balanceBody(),
				round: {
					betID: 1000 + index,
					amount: amount * API_AMOUNT_MULTIPLIER,
					payout: baseStake * payoutRatio * API_AMOUNT_MULTIPLIER,
					payoutMultiplier: payoutRatio,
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
			console.log(`[mockRgs] serving replay of book id=${book.id} (${book.payoutMultiplier / 100}x)`);
			return json({ state: book.state, payoutMultiplier: book.payoutMultiplier / 100 });
		}

		if (url.endsWith('/wallet/end-round')) {
			line.__ends = (line.__ends ?? 0) + 1;
			const broken = await meets('end');
			if (broken) return broken;
			// paid out when the round is closed, as the real server does
			balance += owed;
			owed = 0;
			return json({ balance: balanceBody() });
		}
		if (url.includes('/bet/event')) return json({ event: null });

		console.warn('[mockRgs] unhandled endpoint', url);
		return json({});
	};

	console.log(`[mockRgs] installed — ${sequence.length} books queued`);
};
