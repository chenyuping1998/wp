<script lang="ts" module>
	import type { WildTransferPosition } from '../game/typesBookEvent';

	export type EmitterEventWildTransfer =
		/**
		 * Fog spreads from `centre` over every person cell (590 ref-px/s) and
		 * churns; resolves once every cell is covered and the hold is over, which
		 * is when the caller may swap the hidden cells to their converted art.
		 */
		| { type: 'wildTransferCover'; positions: WildTransferPosition[]; centre: { reel: number; row: number } }
		/**
		 * The fog opens ONE cell at a time, nearest the centre first: each cell
		 * charges (the reference's per-cell "In", 0.45 s) and then shows a WILD
		 * with the gold flame ring, or the person with the red seal. Resolves
		 * once the last cell's outcome has had a moment to read.
		 */
		| { type: 'wildTransferReveal' }
		| { type: 'wildTransferClear' };
</script>

<script lang="ts">
	import { onDestroy, onMount } from 'svelte';
	import { Container, Rectangle, Sprite } from 'pixi-svelte';
	import { waitForTimeout } from 'utils-shared/wait';

	import BoardContainer from './BoardContainer.svelte';
	import CastStream from './CastStream.svelte';
	import CardFlip, { loadFlip } from './CardFlip.svelte';
	import FxSheet, { loadSheet } from './FxSheet.svelte';
	import SymbolArt from './SymbolArt.svelte';
	import UnveilLight from './UnveilLight.svelte';
	import { getSymbolInfo } from '../game/utils';
	import { conversionRhythm } from '../game/conversionRhythm';
	import { moment, musicClock } from '../game/musicClock';
	import { flyProbes } from '../game/winFly.svelte';
	import symbolManifest from '../game/artBriefSymbols.json';
	import type { RawSymbol } from '../game/types';
	import BoardMask from './BoardMask.svelte';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';
	import { REF_TIMING, refCellDistance } from '../game/refTiming';
	import { featureScaled } from '../game/timeScale';
	import { kickFrom, kickLand, kickPull, kickSkip, kickClear, flashScene } from '../game/boardKick.svelte';
	import { waveBoard } from '../game/boardWave.svelte';
	import { pulseCell } from '../game/symbolPulse.svelte';
	import type { LightBox } from '../game/unveilLight';
	import type { SoundEffectName } from '../game/sound';

	const context = getContext();

	/**
	 * One cell at a time (Stone 2026-11-11: 「施法變wild要像星城那樣一格一格揭曉才有
	 * 期待感」). The reference clears its fog outward at 295 px/s, so cells the same
	 * distance from the centre open together and a full board resolves in ~1.7 s;
	 * here the same outward order is kept but every cell gets its own turn, at
	 * least STEP apart, and its own charge before the outcome. The whole sequence
	 * is capped so a free-game board full of persons still moves.
	 */
	const REVEAL = {
		/** seconds between one cell's charge and the next */
		step: { basegame: 0.42, freegame: 0.32 },
		minStep: 0.2,
		/** the charge-to-charge spread never exceeds this many seconds */
		spreadCap: { basegame: 4.0, freegame: 3.2 },
		/** the reference's per-cell In clip */
		charge: REF_TIMING.reveal.in,
		/** covered and churning before the first cell charges (reference 1.1 s; the per-cell charge now carries the suspense) */
		hold: 0.6,
		/** after the last outcome, before the line pays start */
		settle: 0.35,
		success: 0.4,
		fail: 0.5,
		/** the seal stays this long after it lands, then fades */
		sealHold: 0.6,
		ringHold: 0.9,
	};
	/** a person holds: the curtains part this long before the beat, and the seal is stamped on it (s into the fail) */
	const STAMP_S = 0.16;

	type Phase = 'cover' | 'charge' | 'success' | 'fail' | 'done';
	type Cell = {
		key: string;
		reel: number;
		row: number;
		size: number;
		/** the person on the card (its WILD is `W` from it) */
		symbol: string;
		success: boolean;
		phase: Phase;
		/** performance.now() when its outcome showed (the card's own pop runs from it) */
		shownAt: number;
		/** performance.now() when the current phase started */
		at: number;
		/** performance.now() when the fog reached it */
		coveredAt: number;
		/** per-cell swirl offset so neighbouring patches do not turn in step */
		spin: number;
	};

	let cells = $state<Cell[]>([]);
	let now = $state(performance.now());
	let tint = 0;
	let raf = 0;
	let tintRaf = 0;
	let generation = 0;

	const tick = (t: number) => {
		now = t;
		raf = requestAnimationFrame(tick);
	};
	const startTicker = () => {
		cancelAnimationFrame(raf);
		raf = requestAnimationFrame(tick);
	};
	// 12-25: the curtains are fetched on entering the game, not at the first conversion: on a slow line that one played without
	onMount(() => void loadSheet('drape_open', 16, 256).catch(() => {}));
	onDestroy(() => {
		cancelAnimationFrame(raf);
		cancelAnimationFrame(tintRaf);
	});

	const visibleRows = (row: number, size: number) => {
		const top = Math.max(0, row);
		const bottom = Math.min(BOARD_DIMENSIONS.y, row + size);
		return { top, height: Math.max(0, bottom - top) };
	};

	const pause = (seconds: number) => waitForTimeout(featureScaled(seconds * 1000));
	const sound = (name: SoundEffectName, delay = 0, gain = 1) => context.eventEmitter.broadcast({ type: 'soundOnce', name, delay, gain });

	const animateTint = (to: number, seconds: number) =>
		new Promise<void>((resolve) => {
			const from = tint;
			const start = performance.now();
			const ms = featureScaled(seconds * 1000);
			cancelAnimationFrame(tintRaf);
			const step = (t: number) => {
				const p = Math.min(1, (t - start) / ms);
				tint = from + (to - from) * p;
				// drawn by Game.svelte in screen space: this component lives inside the
				// board's MainContainer, where a canvas-sized rectangle lands skewed
				context.stateGame.fogTint = tint;
				if (p < 1) tintRaf = requestAnimationFrame(step);
				else resolve();
			};
			tintRaf = requestAnimationFrame(step);
		});

	const setPhase = (cell: Cell, phase: Phase) => {
		cell.phase = phase;
		cell.at = performance.now();
	};

	const centreOf = (c: { reel: number; row: number; size: number }) => ({
		reel: c.reel + (c.size - 1) / 2,
		row: c.row + (c.size - 1) / 2,
	});

	/**
	 * 12-25 (user: strengthen the conversion with the effects library): the lamp's light caught behind the velvet, breaking
	 * out as gold (game/unveilLight.ts). It took over from the magic circle and the glow on every card and from the smoke
	 * round a landing; it is told each moment here, on the times the reveal runs on.
	 */
	let unveil = $state<ReturnType<typeof UnveilLight>>();
	const boxOf = (c: { reel: number; row: number; size: number }): LightBox | null => {
		const v = visibleRows(c.row, c.size);
		if (v.height <= 0) return null;
		return { x: (c.reel + c.size / 2) * SYMBOL_SIZE, y: (v.top + v.height / 2) * SYMBOL_SIZE, w: c.size * SYMBOL_SIZE, h: v.height * SYMBOL_SIZE };
	};

	let revealOrder: number[] = [];
	/** this reveal's gathering time (three quarters of a beat, conversionRhythm): the velvet swells over it */
	let chargeS: number = REVEAL.charge;

	// ── drawing helpers (all in seconds since a phase began) ─────────────────
	const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
	const easeOut = (p: number) => 1 - (1 - p) ** 3;
	const since = (cell: Cell) => Math.max(0, (now - cell.at) / 1000);
	const coverP = (cell: Cell) => (cell.coveredAt > 0 ? clamp01((now - cell.coveredAt) / 1000 / 0.3) : 0);

	/** 0..1 how much fog is left on the cell */
	const fogOf = (cell: Cell) => {
		const s = since(cell);
		if (cell.phase === 'cover' || cell.phase === 'charge') return coverP(cell);
		if (cell.phase === 'success') return 1 - clamp01(s / 0.22);
		if (cell.phase === 'fail') return 1 - clamp01(s / 0.3);
		return 0;
	};
	const ringOf = (cell: Cell) => {
		if (!cell.success || (cell.phase !== 'success' && cell.phase !== 'done')) return null;
		const s = cell.phase === 'success' ? since(cell) : since(cell) + REVEAL.success;
		const inP = easeOut(clamp01(s / 0.2));
		const out = clamp01((s - REVEAL.ringHold) / 0.35);
		return { scale: 1.3 - 0.3 * inP, alpha: inP * (1 - out) };
	};
	/**
	 * The card itself answers its outcome (11-23): a WILD bursts out of the fog
	 * (scale from 0.62 through 1.2, settling) and plays its own win act — the
	 * statue wakes; a failed person flinches as the seal slams. Drawn over the
	 * real card for the length of the win act, identical to it at rest, so
	 * removing it shows nothing.
	 */
	const CARD_MS = 970;
	const seg = (s: number, pts: number[][]) => {
		if (s <= pts[0][0]) return pts[0][1];
		for (let i = 1; i < pts.length; i++) {
			const [a, x] = pts[i - 1], [b, y] = pts[i];
			if (s <= b) { const v = (s - a) / (b - a); return x + (y - x) * v * v * (3 - 2 * v); }
		}
		return pts[pts.length - 1][1];
	};
	/**
	 * 11-23 (second pass): a success no longer pops a WILD out of nowhere. The
	 * person card TURNS OVER in 3-D and comes up WILD (CardFlip, Blender renders
	 * of this game's own two cards, flipS), then the WILD gives a small pop and
	 * plays its win act. The under-fog stays opaque through the turn so the
	 * already-swapped card beneath never shows edge-on; it drops the instant the
	 * turn lands face-on, where the overlay is identical to that card.
	 */
	// 0.4 → 0.7 s with the colour change (it has to be read: the gold spreads out from the chest). 12-25: a beat of the
	// base tune, a beat and a quarter of the free games' (wildTransferReveal), so the card comes down on the music.
	let flipS = $state(0.7);
	const cardOf = (cell: Cell) => {
		if (!cell.shownAt) return null;
		const s = (now - cell.shownAt) / 1000;
		if (cell.success) {
			const after = s - flipS;
			if (after * 1000 > CARD_MS) return null;
			if (after < 0) return { flip: s / flipS, scale: 1, dx: 0, t: 0, win: true, show: false };
			return { flip: null, scale: seg(after, [[0, 1], [0.1, 1.12], [0.24, 0.97], [0.36, 1.02], [0.5, 1]]), dx: 0, t: after * 1000, win: true, show: true };
		}
		if (s * 1000 > CARD_MS) return null;
		// 12-25: it flinches from the stamp, not before it
		const hit = s - STAMP_S;
		const shake = hit > 0 && hit < 0.32 ? 3 * Math.sin(hit * 60) * (1 - hit / 0.32) : 0;
		return { flip: null, scale: seg(hit, [[0, 1], [0.05, 0.9], [0.15, 1.03], [0.27, 1]]), dx: shake, t: s * 1000, win: false, show: true };
	};
	/** the opaque backing under the fog: covered cells, a success until its turn lands, a failure as the fog lifts */
	const underOf = (cell: Cell) => {
		if (cell.phase === 'cover' || cell.phase === 'charge') {
			// 12-25: only once the curtains have all but met (drapeOf, 0.42 s). It used to be solid after 0.2 s, so the person
			// was gone and the velvet closed over a black hole; now it is drawn shut over them.
			return cell.coveredAt > 0 ? clamp01(((now - cell.coveredAt) / 1000 - 0.3) / 0.12) : 0;
		}
		if (cell.success && cell.shownAt) return (now - cell.shownAt) / 1000 < flipS ? 1 : 0;
		return Math.min(1, fogOf(cell) * 1.4);
	};

	// ── Gallery Night: the velvet curtains (2026-11-27) ─────────────────────────────────
	// The cover is the hall's own red velvet (gnDrapeL/R, cut from the background's curtains),
	// not fog: each converting card has a pair drawn shut over it in the same outward ripple,
	// they stir as it gathers, and the outcome is an unveiling — on a gold they are swept open
	// to the sides fast (the gilded card under them), on a failure they part slowly before the
	// seal. Each half hangs from the card's top edge and gathers toward its own side.
	const drapeOf = (cell: Cell) => {
		const s = since(cell);
		// 12-11（使用者：轉換前先給布幕闔上的動畫）：原本 0.22 秒就闔上、幾乎看不到。改成 0.42 秒
		// 被拉過來（先慢、中段快、合攏前收），合攏那一下兩片往中間鼓一下再晃停。
		const SHUT_S = 0.42;
		const settle = (c: number) => (c > SHUT_S ? 0.06 * Math.exp(-(c - SHUT_S) * 6) * Math.sin((c - SHUT_S) * 16) : 0);
		if (cell.phase === 'cover' || cell.phase === 'charge') {
			if (cell.coveredAt <= 0) return null;
			const c = (now - cell.coveredAt) / 1000;
			const u = clamp01(c / SHUT_S);
			const shut = u < 0.5 ? 4 * u * u * u : 1 - (-2 * u + 2) ** 3 / 2;
			// the velvet bellies inward the moment the halves meet
			const meet = c > SHUT_S * 0.85 ? 0.05 * Math.exp(-(c - SHUT_S * 0.85) * 9) : 0;
			// gathering: the velvet bellies toward the middle and stirs, smoothly (no jitter)
			const swell = cell.phase === 'charge' ? easeOut(clamp01(s / chargeS)) : 0;
			const stir = cell.phase === 'charge' ? 0.02 * swell * Math.sin(s * 9 + cell.spin * 6) : 0;
			return { open: 1 - shut, sway: settle(c) + stir, swell: 0.05 * swell + meet, alpha: Math.min(1, c / 0.06) };
		}
		if (cell.phase === 'success') {
			const u = easeOut(clamp01(s / 0.3));
			return { open: u, sway: -0.06 * u, swell: 0, alpha: 1 - clamp01((s - 0.2) / 0.14) };
		}
		if (cell.phase === 'fail') {
			const u = easeOut(clamp01(s / 0.45));
			return { open: 0.85 * u, sway: -0.03 * u, swell: 0, alpha: 1 - clamp01((s - 0.32) / 0.16) };
		}
		return null;
	};

	const sealOf = (cell: Cell) => {
		if (cell.success || (cell.phase !== 'fail' && cell.phase !== 'done')) return null;
		const s = cell.phase === 'fail' ? since(cell) : since(cell) + REVEAL.fail;
		// 12-25: a stamp gathers speed on the way down (it used to brake), meets the card at STAMP_S, which is the beat,
		// presses in and comes back
		const fall = clamp01((s - STAMP_S + 0.1) / 0.1);
		const out = clamp01((s - STAMP_S - REVEAL.sealHold) / 0.3);
		const press = seg(s - STAMP_S, [[0, 1], [0.04, 0.93], [0.13, 1.02], [0.22, 1]]);
		return { scale: (1.8 - 0.8 * fall * fall) * press, alpha: clamp01((s - STAMP_S + 0.1) / 0.03) * (1 - out) };
	};

	context.eventEmitter.subscribeOnMount({
		wildTransferCover: async ({ positions, centre }) => {
			const mine = ++generation;
			startTicker();
			// one fog patch per block (a 2x2 person converts as one unit)
			const random = context.stateGame.spinRandom;
			kickSkip(positions);
			cells = positions.map((p, i) => ({
				key: `${p.reel}:${p.row}:${p.size}`,
				reel: p.reel,
				row: p.row,
				size: p.size,
				symbol: p.symbol,
				success: p.success,
				phase: 'cover' as Phase,
				shownAt: 0,
				at: performance.now(),
				coveredAt: 0,
				spin: (i * 0.618) % 1,
			}));
			const distance = cells.map((c) => refCellDistance(centreOf(c), centre));
			// nearest the centre first; equal distances in a seeded order, so a
			// replay opens the same cells in the same order
			const tie = cells.map(() => random());
			revealOrder = cells.map((_, i) => i).sort((a, b) => distance[a] - distance[b] || tie[a] - tie[b]);
			// the turns' frames are ready long before the first cell opens
			for (const c of cells) if (c.success) void loadFlip(c.symbol.toLowerCase());

			void animateTint(1, REF_TIMING.tint.in);
			// 11-27 (user: the curtains' sound and rhythm had to be refined): the curtains close in rings
			// outward from the centre, each ring drawn shut ON the music's sixteenth grid with its own
			// swish — the first ring fullest, each later one a step higher and softer — so the cover
			// plays as a little run in time with the track instead of one sound under a ripple. Rings
			// that fall on the same sixteenth close together under one swish. (Turbo: no waiting.)
			const rings = [...new Set(distance.map((d) => Math.round(d * 100) / 100))].sort((a, b) => a - b);
			const onGrid = featureScaled(1000) === 1000;
			let lastSwish = -1e9;
			let swishes = 0;
			await Promise.all(
				rings.map(async (d) => {
					await pause(d / REF_TIMING.fog.inSpeed);
					if (mine !== generation) return;
					const toGrid = onGrid ? musicClock.untilNext(0.25) : 0;
					const at = performance.now() + toGrid * 1000;
					if (at - lastSwish > 60) {
						lastSwish = at;
						swishes += 1;
						sound(`sfx_drape_shut_${Math.min(4, swishes)}` as SoundEffectName, toGrid);
					}
					if (toGrid > 0) await waitForTimeout(toGrid * 1000);
					if (mine !== generation) return;
					const t = performance.now();
					cells.forEach((c, i) => {
						if (Math.round(distance[i] * 100) / 100 === d) c.coveredAt = t;
					});
				}),
			);
			// everything covered: the fog churns and the player cannot tell yet
			// 12-11：最後一圈要 0.42 秒才闔好（drapeOf SHUT_S），再多留一點讓合攏的晃動被看到
			await pause(0.55 + REVEAL.hold);
		},
		wildTransferReveal: async () => {
			const mine = ++generation;
			const shown = cells;
			const n = revealOrder.length;
			if (n === 0) return;
			const mode = context.stateGame.gameType === 'freegame' ? 'freegame' : 'basegame';
			// on the BGM's pulse (game/conversionRhythm.ts): half a beat apart; a crowded board drops to a
			// quarter beat, and only past that to an even spread under the cap
			const rhythm = conversionRhythm(symbolManifest.theme, mode);
			// round 49: the reveal is staged — the cards being converted are lit and the rest stand back, and
			// the music holds its breath (the low-pass duck) until the last outcome is out
			context.stateGame.spotCells = shown.flatMap((c) =>
				Array.from({ length: c.size * c.size }, (_, k) => ({ reel: c.reel + (k % c.size), row: c.row + Math.floor(k / c.size) })),
			);
			context.eventEmitter.broadcast({ type: 'soundMusicDuck' });
			chargeS = rhythm.charge;
			const cap = REVEAL.spreadCap[mode] / Math.max(1, n - 1);
			const step = n <= 1 ? 0 : rhythm.step <= cap ? rhythm.step : rhythm.step / 2 <= cap ? rhythm.step / 2 : cap;
			// 12-25 (user: tighter on the beat): the OUTCOMES are the accents, so they are what lands on the beat. The
			// first card used to start gathering on the grid, which put every gold and every seal a quarter beat off
			// it. Now it starts early enough that the outcomes fall on the half beats, and the last one is held until
			// a whole beat (1.25 or 1.75 beats of gathering instead of a flat 1.6×).
			// Every card's times are counted from this one start: waits chained on waits ran up to 30 ms behind the music
			// by the last card.
			const startAt = musicClock.nextAt(n > 1 ? 0.5 : 1, rhythm.charge) - rhythm.charge * 1000;
			await moment(startAt);
			if (mine !== generation) return;
			const LAST_HOLD = rhythm.beat * 1.25;
			const lastHold = n > 1 ? LAST_HOLD + (musicClock.untilNextAfter((n - 1) * step + LAST_HOLD, 1) || 0) : rhythm.charge;
			flipS = rhythm.beat * (mode === 'freegame' ? 1.25 : 1);
			let successes = 0;

			await Promise.all(
				revealOrder.map(async (index, k) => {
					await moment(startAt + k * step * 1000);
					const cell = shown[index];
					if (mine !== generation || !cell) return;
					setPhase(cell, 'charge');
					// 11-29: the hub at the board's centre reaches out to this card (CastStream) — a beam of the lamp's
					// light / a rune bolt — with its own sound (Lumina: a chandelier crystal / an arc snap)
					context.eventEmitter.broadcast({ type: 'wildTransferLink', reel: cell.reel, row: cell.row, size: cell.size });
					sound('sfx_theme_link');
					// round 51: the last card of a reveal is held longer — the suspense of the final draw
					const last = k === n - 1;
					const hold = last ? lastHold : rhythm.charge;
					/** the outcome's beat (performance.now) */
					const hitAt = startAt + (k * step + hold) * 1000;
					context.stateGame.castCell = {
						gesture: k % 3, at: cell.at, duration: (last ? hold : step) * 1000,
						hit: hitAt, last,
					};
					// the neighbours lean in toward the gathering card and let go at the outcome (boardKick)
					kickPull(cell.reel, cell.row, cell.size, hold);
					const box = boxOf(cell);
					// the same light behind every curtain, whatever is under it
					if (box) unveil?.light.gather(cell.key, box, cell.at, hitAt);
					// the figure turns to the cell that is gathering (castSpine43 lookAt)
					{
						const c = centreOf(cell);
						context.stateGame.castFocus = flyProbes.board?.((c.reel + 0.5) * SYMBOL_SIZE, (c.row + 0.5) * SYMBOL_SIZE).p ?? null;
					}
					sound('sfx_convert_charge');
					const left = await moment(cell.success ? hitAt : hitAt - STAMP_S * 1000);
					if (mine !== generation) return;
					cell.shownAt = performance.now();
					if (cell.success) {
						context.stateGame.castResult = { success: true, at: cell.shownAt };
						setPhase(cell, 'success');
						successes += 1;
						const nth = successes;
						if (box) unveil?.light.gold(cell.key, box, flipS, Math.min(5, nth));
						// a rising chime per WILD in this reveal
						// the gold run now, the rising ladder chime half a beat later, as the gold covers the card
						sound('sfx_convert_gold', left);
						// the curtains swept open on the same downbeat as the gold run
						sound('sfx_drape_open', left);
						const rung = Math.min(5, successes);
						// (at half strength: it falls on the next card's outcome, and that one has to be heard)
						sound(`sfx_scatter_stop_${rung}` as SoundEffectName, left + rhythm.chime, 0.55);
						// the turn lands face-on flipS after the outcome (real time, as cardOf reads it):
						// the neighbours are shoved away from the new WILD and spring back (boardKick)
						void moment(hitAt + flipS * 1000).then((toLand) => {
							if (mine !== generation) return;
							// round 51: each further WILD of the same reveal lands harder (up to the fifth)
							const climb = 1 + 0.15 * Math.min(4, nth - 1);
							kickFrom(cell.reel, cell.row, cell.size, climb);
							if (box) unveil?.light.land(box, Math.min(5, nth));
							// the weight of it: a low thump under the chime as the board is shoved
							sound('sfx_wild_land', toLand);
							// and the housing takes it too (round 47)
							context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: (cell.size > 1 ? 0.32 : 0.22) * climb });
						});
						await pause(REVEAL.success);
					} else {
						setPhase(cell, 'fail');
						unveil?.light.hold(cell.key);
						// a hold: the curtains part slowly, low, just before the beat, and the seal is stamped into the gap on it
						sound('sfx_drape_part', left);
						sound('sfx_convert_seal', left + STAMP_S);
						void moment(hitAt).then(() => {
							if (mine !== generation) return;
							context.stateGame.castResult = { success: false, at: performance.now() };
							// the stamp has weight: a light shove of the cells around it (round 32)
							kickLand(cell.reel, cell.row, cell.size, 0.35);
							context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.1 });
						});
						await pause(REVEAL.fail);
					}
					if (mine !== generation) return;
					setPhase(cell, 'done');
				}),
			);
			// round 51: a big haul gets its payoff — once the last gold has landed, every new WILD pops together,
			// the room lights (and its backdrop plays) and the board takes one heavy hit
			if (successes >= 3 && mine === generation) {
				// 12-25: on the next half beat once it is down, all of them at once, with the hall's own hit under it
				const toPayoff = await moment(musicClock.nextAt(0.5, Math.max(0, flipS - REVEAL.success) + 0.1));
				if (mine === generation) {
					for (const c of shown)
						if (c.success)
							for (let i = 0; i < c.size; i++)
								for (let j = 0; j < c.size; j++)
									if (c.row + j >= 0 && c.row + j < BOARD_DIMENSIONS.y) pulseCell(c.reel + i, c.row + j);
					unveil?.light.payoff(shown.filter((c) => c.success).map(boxOf).filter((b) => b !== null));
					flashScene(1);
					waveBoard(0.8);
					sound('sfx_tier_hit', toPayoff);
					context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.5 });
				}
			}
			if (mine !== generation) return;
			context.stateGame.castCell = null;
			context.stateGame.castResult = null;
			context.eventEmitter.broadcast({ type: 'wildTransferHubEnd' });
			context.stateGame.castFocus = null;
			context.stateGame.spotCells = [];
			context.eventEmitter.broadcast({ type: 'soundMusicRelease' });
			void animateTint(0, REF_TIMING.tint.out);
			await pause(REVEAL.settle);
			// the seals and rings finish on their own while the line pays begin
			void pause(Math.max(REVEAL.ringHold + 0.35, REVEAL.sealHold + 0.5)).then(() => {
				if (cells === shown) {
					cells = [];
					cancelAnimationFrame(raf);
				}
			});
		},
		wildTransferClear: () => {
			generation += 1;
			cancelAnimationFrame(raf);
			cancelAnimationFrame(tintRaf);
			cells = [];
			unveil?.light.clear();
			revealOrder = [];
			if (context.stateGame.castCell) context.stateGame.castFocus = null;
			context.stateGame.castCell = null;
			context.stateGame.castResult = null;
			kickClear();
			if (context.stateGame.spotCells.length) {
				context.stateGame.spotCells = [];
				context.eventEmitter.broadcast({ type: 'soundMusicRelease' });
			}
			tint = 0;
			context.stateGame.fogTint = 0;
		},
	});
</script>

<BoardContainer>
	<!-- the swarm from the cast's prop: outside the board mask, it starts over the figure -->
	<CastStream
		onstrike={({ x, y }) => {
			unveil?.light.strike(x, y);
			// the cards are shoved away from the spot, all round it (size 0: a point between cells, none of them stays put)
			kickFrom(x / SYMBOL_SIZE, y / SYMBOL_SIZE, 0, 1.1);
		}}
	/>
	<Container>
		<BoardMask />
		{#each cells as cell (cell.key)}
			{@const v = visibleRows(cell.row, cell.size)}
			{#if v.height > 0}
				{@const w = cell.size * SYMBOL_SIZE}
				{@const h = v.height * SYMBOL_SIZE}
				{@const fog = fogOf(cell)}
				{@const ring = ringOf(cell)}
				{@const seal = sealOf(cell)}
				{@const card = cardOf(cell)}
				{@const under = underOf(cell)}
				{@const blockY = (cell.row + cell.size / 2 - (v.top + v.height / 2)) * SYMBOL_SIZE}
				<!-- centred on the part of the block that is on the board: a block cut
				     by the top edge keeps its patch, ring and seal in view -->
				<Container x={cell.reel * SYMBOL_SIZE + w / 2} y={v.top * SYMBOL_SIZE + h / 2}>
					<!-- under-fog, card, cover: each in an always-mounted layer so their order holds -->
					<Container>
						{#if under > 0}
							<!-- opaque under-fog: the converted card is already swapped in
							     underneath, so nothing of it may show before its turn -->
							<!-- 11-29 (user: which cards convert must not show before their turn): the WILD is drawn at 1.03
							     of its cell (Blocks / WideReels fitOf) and this backing was inset 3 px, so a gold rim of
							     every converted card showed round its backing from the swap on; it now overhangs the WILD -->
							<Rectangle
								x={-w / 2 - SYMBOL_SIZE * 0.025}
								y={-h / 2 - SYMBOL_SIZE * 0.025}
								width={w + SYMBOL_SIZE * 0.05}
								height={h + SYMBOL_SIZE * 0.05}
								backgroundColor={0x1a0a10}
								alpha={under}
							/>
						{/if}
					</Container>
					<!-- 11-27: the card sits under the cover; at the outcome the cover is lifted off it (it used to
					     pop over the cover in one frame). Always mounted, so a late {#if} cannot reorder it. -->
					<Container>
						{#if card}
							<!-- centred on the whole block (the part cut by the board's top edge is masked);
							     the overlay and the turn mount together, so the turn draws above the overlay
							     and both below the glow, ring and seal (a late {#if} mounts on top) -->
							<Container x={card.dx} y={blockY} scale={{ x: card.scale, y: card.scale }} visible={card.show}>
								<SymbolArt
									symbolInfo={getSymbolInfo({ rawSymbol: (card.win ? { name: 'W', from: cell.symbol } : { name: cell.symbol }) as RawSymbol, state: 'win' })}
									symbolName={card.win ? 'W' : cell.symbol}
									mode={card.win ? 'win' : 'none'}
									t={card.t}
									scale={cell.size}
								/>
							</Container>
							<Container>
								<CardFlip person={cell.symbol.toLowerCase()} size={cell.size} t={card.flip} y={blockY} />
							</Container>
						{/if}
					</Container>
					<Container>
						{@const drape = drapeOf(cell)}
						{#if drape && drape.alpha > 0}
							<!-- 11-27 v2: Blender cloth (render_cover_reveal.py curtain): both halves hang from the rod,
							     shut with soft folds at frame 0, gathered into deep lit pleats at the last, the hems
							     trailing the rod. 1.2 cells across, centred on the card; open picks the frame -->
							<FxSheet stem="drape_open" frames={16} px={256} t={drape.open} size={w * 1.2} x={drape.sway * w} y={blockY} alpha={drape.alpha} scaleX={1 + drape.swell} />
						{/if}
					</Container>
					{#if ring && ring.alpha > 0}
						<Sprite
							key="fxSuccessRing"
							anchor={0.5}
							width={w * 1.06 * ring.scale}
							height={h * 1.06 * ring.scale}
							alpha={ring.alpha}
						/>
					{/if}
					{#if seal && seal.alpha > 0}
						<Sprite
							key="fxSeal"
							anchor={0.5}
							width={Math.min(w, h, SYMBOL_SIZE * 2) * 0.62 * seal.scale}
							height={Math.min(w, h, SYMBOL_SIZE * 2) * 0.62 * seal.scale}
							rotation={(cell.spin - 0.5) * 0.3}
							alpha={seal.alpha * 0.95}
						/>
					{/if}
				</Container>
			{/if}
		{/each}
	</Container>
	<!-- over the cells and outside the mask: its shafts and its leaf leave the board -->
	<UnveilLight bind:this={unveil} />
</BoardContainer>
