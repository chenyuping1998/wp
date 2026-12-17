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
	import { onDestroy } from 'svelte';
	import { Container, Rectangle, Sprite } from 'pixi-svelte';
	import { waitForTimeout } from 'utils-shared/wait';

	import BoardContainer from './BoardContainer.svelte';
	import CastStream from './CastStream.svelte';
	import CardFlip, { loadFlip } from './CardFlip.svelte';
	import FxSheet, { loadSheet } from './FxSheet.svelte';
	import SymbolArt from './SymbolArt.svelte';
	import { getSymbolInfo } from '../game/utils';
	import { conversionRhythm } from '../game/conversionRhythm';
	import { musicClock } from '../game/musicClock';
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
	const sound = (name: SoundEffectName, delay = 0) => context.eventEmitter.broadcast({ type: 'soundOnce', name, delay });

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

	let revealOrder: number[] = [];
	/** this reveal's gathering time (three quarters of a beat, conversionRhythm): the charge glow builds over it */
	let chargeS: number = REVEAL.charge;

	// ── drawing helpers (all in seconds since a phase began) ─────────────────
	const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
	const easeOut = (p: number) => 1 - (1 - p) ** 3;
	const since = (cell: Cell) => Math.max(0, (now - cell.at) / 1000);
	const coverP = (cell: Cell) => (cell.coveredAt > 0 ? clamp01((now - cell.coveredAt) / 1000 / 0.3) : 0);

	// ── Fjord Saga: the shield wall (2026-11-25) ────────────────────────────────────
	// The cover is the longhouse's own round shields (artBriefMotion/mg wall_shield_1-3), not
	// fog: each converting card gets one slammed down on it, in the same outward ripple the fog
	// used; the boss lights with rune light through the charge; on the outcome the shield is
	// lifted off (flung up and away on a gold, slid off on a fail) to show the card under it.
	// (the three shields are registered in game/assets.ts as fjShield1-3)
	const easeIn = (p: number) => p * p;
	/** the shield over a cell: scale, rotation, alpha, lift (px up) */
	const shieldOf = (cell: Cell) => {
		const s = since(cell);
		const tilt = (cell.spin - 0.5) * 0.5;
		if (cell.phase === 'cover' || cell.phase === 'charge') {
			const c = cell.coveredAt > 0 ? (now - cell.coveredAt) / 1000 : 0;
			// dropped from above the board: big and faint, slammed flat in 0.16 s, a small settle
			const drop = Math.min(1, c / 0.16);
			const settle = c > 0.16 ? 0.035 * Math.exp(-(c - 0.16) * 14) * Math.cos((c - 0.16) * 40) : 0;
			const push = cell.phase === 'charge' ? 0.035 * easeOut(clamp01(s / chargeS)) : 0;
			return { scale: 1.5 - 0.5 * easeIn(drop) - settle + push, rot: tilt * (1 - drop) * 2 + tilt * 0.1, alpha: Math.min(1, c / 0.08), lift: 0 };
		}
		if (cell.phase === 'success') {
			const u = clamp01(s / 0.26);
			return { scale: 1 + 0.35 * easeOut(u), rot: tilt * 0.1 + 0.6 * u * (cell.spin > 0.5 ? 1 : -1), alpha: 1 - u, lift: 70 * easeOut(u) };
		}
		if (cell.phase === 'fail') {
			const u = clamp01(s / 0.32);
			return { scale: 1 + 0.08 * u, rot: tilt * 0.1, alpha: 1 - easeIn(u), lift: -18 * u };
		}
		return null;
	};

	/** 0..1 how much fog is left on the cell */
	const fogOf = (cell: Cell) => {
		const s = since(cell);
		if (cell.phase === 'cover' || cell.phase === 'charge') return coverP(cell);
		if (cell.phase === 'success') return 1 - clamp01(s / 0.22);
		if (cell.phase === 'fail') return 1 - clamp01(s / 0.3);
		return 0;
	};
	/** mist patch scale: pops in, breathes while covered, swells on the charge, blows out on the result */
	const mistScaleOf = (cell: Cell) => {
		const s = since(cell);
		const breathe = 1 + 0.03 * Math.sin(now / 260 + cell.spin * 6);
		if (cell.phase === 'cover') return (0.55 + 0.45 * easeOut(coverP(cell))) * breathe;
		// gathers smoothly (no jitter: a shaking cell read as the card jumping, 2026-11-25)
		if (cell.phase === 'charge') return breathe * (1 + 0.1 * easeOut(clamp01(s / chargeS)));
		if (cell.phase === 'success') return 1.14 + 0.5 * easeOut(clamp01(s / 0.22));
		if (cell.phase === 'fail') return 1.0 + 0.15 * clamp01(s / 0.3);
		return 1;
	};
	/** additive glow building through the charge, the white flash on success */
	const glowOf = (cell: Cell) => {
		const s = since(cell);
		if (cell.phase === 'charge') return 0.85 * clamp01(s / chargeS) ** 1.5;
		if (cell.phase === 'success') return 1 - clamp01(s / 0.35);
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
	 * of this game's own two cards, FLIP_S), then the WILD gives a small pop and
	 * plays its win act. The under-fog stays opaque through the turn so the
	 * already-swapped card beneath never shows edge-on; it drops the instant the
	 * turn lands face-on, where the overlay is identical to that card.
	 */
	// 0.4 → 0.7 s with the colour change (it has to be read: the gold spreads out from the chest)
	const FLIP_S = 0.7;
	const cardOf = (cell: Cell) => {
		if (!cell.shownAt) return null;
		const s = (now - cell.shownAt) / 1000;
		if (cell.success) {
			const after = s - FLIP_S;
			if (after * 1000 > CARD_MS) return null;
			if (after < 0) return { flip: s / FLIP_S, scale: 1, dx: 0, t: 0, win: true, show: false };
			return { flip: null, scale: seg(after, [[0, 1], [0.1, 1.12], [0.24, 0.97], [0.36, 1.02], [0.5, 1]]), dx: 0, t: after * 1000, win: true, show: true };
		}
		if (s * 1000 > CARD_MS) return null;
		const shake = s < 0.4 ? 3 * Math.sin(s * 60) * (1 - s / 0.4) : 0;
		return { flip: null, scale: seg(s, [[0, 1], [0.08, 1], [0.14, 0.9], [0.24, 1.03], [0.36, 1]]), dx: shake, t: s * 1000, win: false, show: true };
	};
	/** the opaque backing under the fog: covered cells, a success until its turn lands, a failure as the fog lifts */
	const underOf = (cell: Cell) => {
		if (cell.phase === 'cover' || cell.phase === 'charge') return Math.min(1, coverP(cell) * 1.4);
		if (cell.success && cell.shownAt) return (now - cell.shownAt) / 1000 < FLIP_S ? 1 : 0;
		return Math.min(1, fogOf(cell) * 1.4);
	};

	/**
	 * Round 37 (11-27, Effekseer's CC0 textures; Fjord Saga's own — user: no two games the same effect):
	 * on a gold a lightning bolt strikes the card (Thor's, a few flickering frames). The landing then throws
	 * hearth embers (shardsOf). 11-29 (user): the frost / icicle clusters on a gathering card are gone.
	 */
	const boltOf = (cell: Cell) => {
		if (cell.phase !== 'success') return null;
		const s = since(cell);
		if (s >= 0.2) return null;
		// a strike flickers: full, dim, full again, then it is gone
		const alpha = s < 0.05 ? 1 : s < 0.08 ? 0.35 : s < 0.13 ? 0.95 : 0.95 * (1 - (s - 0.13) / 0.07);
		return { alpha, flip: Math.floor(s / 0.033) % 2 ? -1 : 1 };
	};
	/** embers thrown off a landing WILD: angle, travel per ember (fixed per cell) */
	const shardsOf = (cell: Cell, u: number) =>
		Array.from({ length: 7 }, (_, i) => {
			const a = (i / 7) * Math.PI * 2 + cell.spin * 6.28;
			const d = 0.45 + 0.6 * easeOut(u) * (0.8 + 0.4 * ((i * 7 + 3) % 5) / 4);
			return { x: Math.cos(a) * d, y: Math.sin(a) * d + 0.25 * u * u, rot: a + (i % 2 ? 1 : -1) * 5 * u, k: 1 - 0.45 * u };
		});

	const sealOf = (cell: Cell) => {
		if (cell.success || (cell.phase !== 'fail' && cell.phase !== 'done')) return null;
		const s = cell.phase === 'fail' ? since(cell) : since(cell) + REVEAL.fail;
		// the seal slams down as the fog lifts
		const land = clamp01((s - 0.08) / 0.12);
		const out = clamp01((s - 0.2 - REVEAL.sealHold) / 0.3);
		return { scale: 1.8 - 0.8 * easeOut(land), alpha: (s < 0.08 ? 0 : 1) * (1 - out) };
	};

	context.eventEmitter.subscribeOnMount({
		wildTransferCover: async ({ positions, centre }) => {
			const mine = ++generation;
			startTicker();
			// one fog patch per block (a 2x2 person converts as one unit)
			const random = context.stateGame.spinRandom;
			kickSkip(positions);
			for (const n of [1, 2, 3]) void loadSheet(`shield_fling_${n}`, 16, 384);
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
			// 11-27: the cover lands in rings outward from the centre, each ring of shields slammed down ON the music's sixteenth grid with its own hit
			// (the first ring fullest, each later one a step higher and softer; rings on the same
			// sixteenth share one hit; turbo: no waiting) — as Gallery Night's curtains
			const rings = [...new Set(distance.map((d) => Math.round(d * 100) / 100))].sort((a, b) => a - b);
			const onGrid = featureScaled(1000) === 1000;
			let lastHit = -1e9;
			let hits = 0;
			await Promise.all(
				rings.map(async (d) => {
					await pause(d / REF_TIMING.fog.inSpeed);
					if (mine !== generation) return;
					const toGrid = onGrid ? musicClock.untilNext(0.25) : 0;
					const at = performance.now() + toGrid * 1000;
					if (at - lastHit > 60) {
						lastHit = at;
						hits += 1;
						// the centre card already took the stream's own impact (CastStream): no second hit there
						if (d > 0) sound(`sfx_cover_ring_${Math.min(4, hits)}` as SoundEffectName, toGrid);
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
			await pause(0.3 + REVEAL.hold);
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
			// the first cell gathers on the music's half-beat grid (not in turbo), so every outcome after it
			// lands on the sixteenth grid of the track
			if (featureScaled(1000) === 1000) {
				const toGrid = musicClock.untilNext(0.5);
				if (toGrid > 0) await waitForTimeout(toGrid * 1000);
			}
			const cap = REVEAL.spreadCap[mode] / Math.max(1, n - 1);
			const step = n <= 1 ? 0 : rhythm.step <= cap ? rhythm.step : rhythm.step / 2 <= cap ? rhythm.step / 2 : cap;
			let successes = 0;

			await Promise.all(
				revealOrder.map(async (index, k) => {
					await pause(k * step);
					const cell = shown[index];
					if (mine !== generation || !cell) return;
					setPhase(cell, 'charge');
					// 11-29: the hub at the board's centre reaches out to this card (CastStream): a rune bolt, with an arc snap
					context.eventEmitter.broadcast({ type: 'wildTransferLink', reel: cell.reel, row: cell.row, size: cell.size });
					sound('sfx_theme_link');
					// round 51: the last card of a reveal is held longer — the suspense of the final draw
					const hold = n > 1 && k === n - 1 ? rhythm.charge * 1.6 : rhythm.charge;
					// the neighbours lean in toward the gathering card and let go at the outcome (boardKick)
					kickPull(cell.reel, cell.row, cell.size, hold);
					// the figure turns to the cell that is gathering (castSpine43 lookAt)
					{
						const c = centreOf(cell);
						context.stateGame.castFocus = flyProbes.board?.((c.reel + 0.5) * SYMBOL_SIZE, (c.row + 0.5) * SYMBOL_SIZE).p ?? null;
					}
					sound('sfx_convert_charge');
					await pause(hold);
					if (mine !== generation) return;
					cell.shownAt = performance.now();
					if (cell.success) {
						setPhase(cell, 'success');
						successes += 1;
						const nth = successes;
						context.stateGame.castImpulse = { kind: 'nod', seq: context.stateGame.castImpulse.seq + 1 };
						// a rising chime per WILD in this reveal
						// the gold run now, the rising ladder chime half a beat later, as the gold covers the card
						sound('sfx_convert_gold');
						// the shield is flung up off the card: a quick high whoosh with the gold run
						sound('sfx_shield_off');
						// the turn lands face-on FLIP_S after the outcome (real time, as cardOf reads it):
						// the neighbours are shoved away from the new WILD and spring back (boardKick)
						void waitForTimeout(FLIP_S * 1000).then(() => {
							if (mine !== generation) return;
							// round 51: each further WILD of the same reveal lands harder (up to the fifth)
							const climb = 1 + 0.15 * Math.min(4, nth - 1);
							kickFrom(cell.reel, cell.row, cell.size, climb);
							// the weight of it: a low thump under the chime as the board is shoved
							sound('sfx_wild_land');
							// and the housing takes it too (round 47)
							context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: (cell.size > 1 ? 0.32 : 0.22) * climb });
						});
						const rung = Math.min(5, successes);
						void pause(rhythm.chime).then(() => {
							if (mine === generation) sound(`sfx_scatter_stop_${rung}` as SoundEffectName);
						});
						await pause(REVEAL.success);
					} else {
						setPhase(cell, 'fail');
						// a hold: the shield slides off, low and heavy, under the seal
						sound('sfx_shield_slide');
						context.stateGame.castImpulse = { kind: 'flinch', seq: context.stateGame.castImpulse.seq + 1 };
						// the seal lands 80 ms into the fail (sealOf)
						void pause(0.08).then(() => {
							if (mine !== generation) return;
							sound('sfx_convert_seal');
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
				await waitForTimeout(Math.max(0, FLIP_S - REVEAL.success) * 1000 + 120);
				if (mine === generation) {
					for (const c of shown)
						if (c.success)
							for (let i = 0; i < c.size; i++)
								for (let j = 0; j < c.size; j++)
									if (c.row + j >= 0 && c.row + j < BOARD_DIMENSIONS.y) pulseCell(c.reel + i, c.row + j);
					flashScene(1);
					waveBoard(0.8);
					sound('sfx_wild_land');
					context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.5 });
				}
			}
			context.eventEmitter.broadcast({ type: 'wildTransferHubEnd' });
			context.stateGame.castFocus = null;
			context.stateGame.spotCells = [];
			context.eventEmitter.broadcast({ type: 'soundMusicRelease' });
			if (mine !== generation) return;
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
			revealOrder = [];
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
	<CastStream />
	<Container>
		<BoardMask />
		{#each cells as cell (cell.key)}
			{@const v = visibleRows(cell.row, cell.size)}
			{#if v.height > 0}
				{@const w = cell.size * SYMBOL_SIZE}
				{@const h = v.height * SYMBOL_SIZE}
				{@const fog = fogOf(cell)}
				{@const mist = Math.max(w, h) * mistScaleOf(cell)}
				{@const glow = glowOf(cell)}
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
								backgroundColor={0x24170f}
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
						{@const shield = shieldOf(cell)}
						{#if shield && cell.phase === 'success'}
							<!-- 11-27: on a gold the shield is flung off in 3-D (Blender, render_cover_reveal.py shield):
							     lifts toward the camera, tips back over its top edge, spins as it leaves; frame 0 is
							     the flat shield at rest, the same size as the sprite (1.04 of the 2.4-cell field) -->
							{@const fs = since(cell)}
							<FxSheet
								stem={`shield_fling_${(Math.floor(cell.spin * 3) % 3) + 1}`}
								frames={16}
								px={384}
								t={clamp01(fs / 0.34)}
								size={Math.min(w, h) * 2.4}
								alpha={1 - clamp01((fs - 0.26) / 0.1)}
							/>
						{:else if shield && (cell.phase === 'cover' || cell.phase === 'charge') && cell.coveredAt > 0 && now - cell.coveredAt < 180}
							<!-- round 31: the shield comes down in 3-D too — the first part of the Blender fling played
							     backwards (from tipped back above the card, flipping down flat onto it) over the slam's
							     0.18 s; the flat sprite takes over for the settle -->
							<FxSheet
								stem={`shield_fling_${(Math.floor(cell.spin * 3) % 3) + 1}`}
								frames={16}
								px={384}
								t={0.55 * (1 - clamp01((now - cell.coveredAt) / 180)) ** 1.5}
								size={Math.min(w, h) * 2.4}
								alpha={clamp01((now - cell.coveredAt) / 50)}
							/>
						{:else if shield}
							<Sprite
								key={`fjShield${(Math.floor(cell.spin * 3) % 3) + 1}`}
								anchor={0.5}
								y={-shield.lift}
								rotation={shield.rot}
								width={Math.min(w, h) * 1.04 * shield.scale}
								height={Math.min(w, h) * 1.04 * shield.scale}
								alpha={shield.alpha}
							/>
						{:else if fog > 0}
							<Sprite
								key="fxMist"
								anchor={0.5}
								rotation={now / 4000 + cell.spin * 6.28}
								width={mist * 1.18}
								height={mist * 1.18}
								alpha={fog}
							/>
							<Sprite
								key="fxMist"
								anchor={0.5}
								rotation={-now / 5600 + cell.spin * 3.1 + 1.2}
								width={mist * 0.92}
								height={mist * 0.92}
								alpha={fog * 0.9}
							/>
						{/if}
					</Container>
					<!-- round 37: the WILD lands and throws something off with the board's shove — Fjord Saga's own landing,
					     not Gallery Night's dust. 11-29 (user: no icicles in Fjord's conversion): no longer ice shards;
					     hearth embers, round and warm, flung out and falling -->
					<Container>
						{#if cell.success && cell.shownAt > 0}
							{@const ls = (now - cell.shownAt) / 1000 - FLIP_S}
							{#if ls >= 0 && ls < 0.55}
								{#each shardsOf(cell, ls / 0.55) as sh, i (i)}
									<Sprite key="fxGlow" anchor={0.5} x={sh.x * Math.max(w, h)} y={blockY + sh.y * Math.max(w, h)} width={Math.max(w, h) * 0.14 * sh.k} height={Math.max(w, h) * 0.14 * sh.k} tint={i % 3 ? 0xffa64a : 0xffd9a0} blendMode="add" alpha={(1 - ls / 0.55) ** 1.2} />
								{/each}
							{/if}
						{/if}
					</Container>
					<Container>
						{@const bolt = boltOf(cell)}
						{#if bolt && bolt.alpha > 0}
							<Sprite key="efkThunder" anchor={{ x: 0.5, y: 1 }} x={bolt.flip * w * 0.03} y={blockY + h * 0.1} width={w * 0.5} height={h * 2.3} tint={0xcfe8ff} blendMode="add" alpha={bolt.alpha} />
						{/if}
					</Container>
					{#if glow > 0}
						<Sprite
							key="fxGlow"
							anchor={0.5}
							tint={cell.phase === 'success' ? 0xe8fbff : 0x8fe6ff}
							blendMode="add"
							width={Math.max(w, h) * (cell.phase === 'success' ? 2.2 : 1.6)}
							height={Math.max(w, h) * (cell.phase === 'success' ? 2.2 : 1.6)}
							alpha={glow}
						/>
					{/if}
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
</BoardContainer>
