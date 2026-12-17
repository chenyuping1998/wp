<script lang="ts" module>
	export type EmitterEventWinLines =
		| { type: 'winLinesShow'; wins: WinLineData[]; fast?: boolean }
		| { type: 'winLinesHide' }
		| { type: 'winLinesClear' };

	export type WinLineData = {
		lineIndex: number;
		positions: { reel: number; row: number }[];
		symbolCount: number;
		/** book units (100 = 1x bet), already multiplied by any Neon Frames */
		win?: number;
		winWithoutMult?: number;
		/** the Frame multiplier that applied to this line, 1 when none did */
		multiplier?: number;
	};
</script>

<script lang="ts">
	import { Graphics, Container } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { featureTimeScale } from '../game/timeScale';
	import { waitForTimeout } from 'utils-shared/wait';

	import BoardContainer from './BoardContainer.svelte';
	import WinLineRunner from './WinLineRunner.svelte';
	import GoldText from './GoldText.svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, REEL_PADDING, BOARD_DIMENSIONS } from '../game/constants';
	import config from '../game/config';
	import { REF_TIMING } from '../game/refTiming';
	import { musicClock } from '../game/musicClock';
	import symbolManifest from '../game/artBriefSymbols.json';
	import { pulseCell, pulseClear } from '../game/symbolPulse.svelte';
	import { stateBet } from 'state-shared';
	import FlyProbe from './FlyProbe.svelte';
	import { flyProbes, launchWinFly, winFly } from '../game/winFly.svelte';
	import { stateGame } from '../game/stateGame.svelte';

	const context = getContext();

	// One warm family, not a rainbow. Lines still have to be told apart when four
	// of them light at once, so this varies VALUE and TEMPERATURE — pale gold,
	// cream, bronze, copper, wine, smoke — rather than hue. The 35-entry set this
	// replaces ran cyan, mint, magenta, violet and lime across a board whose whole
	// palette is gold on near-black; a three-line win drew a rainbow over it, which
	// is the "too colourful, looks messy" note in the first place.
	//
	// Only 14 are ever used (config.paylines), but the list is longer so the
	// modulo below never wraps onto an adjacent index.
	// round 35 (11-27): the theme's own palette (the old list was a dusty western set from the template);
	// neighbours in the list are far apart in hue, so two lines in a volley never look alike
	const LINE_PALETTES: Record<string, number[]> = {
		spray: [0xff4f8b, 0x2ec4e6, 0xffd23f, 0x7cf05a, 0xb46bff, 0xff8a2a, 0x3df2c4, 0xff5fd2, 0x5aa8ff, 0xf2f05a, 0xff6464, 0x46e08c, 0xd38cff, 0x22d3ee, 0xffb02e, 0x9bff6a, 0xff7ab8, 0x6f8bff],
		gallery: [0xe8c25a, 0xc8384a, 0x3fae7a, 0x4a78d0, 0xf2e2b4, 0x9a5ac8, 0xe07a3c, 0x5ac8c0, 0xd85a8a, 0xb8d05a, 0xf0a84a, 0x6a8ae0, 0xe04a5a, 0x4ac88a, 0xd8b0f0, 0xc8a050, 0x5ab0e0, 0xf07ab0],
		fjord: [0x8fd8ff, 0xe8b84a, 0xe0603a, 0x8ac06a, 0xf2ecd8, 0x5a8ae0, 0xd88a3a, 0x6ad0c0, 0xc84a4a, 0xb8c8d8, 0xf0d070, 0x4ab0a0, 0xe89060, 0x9ab8ff, 0xd0e0a0, 0xc06a3a, 0x70c8f0, 0xe8a0a0],
	};
	const LINE_COLORS = LINE_PALETTES[(symbolManifest as { theme?: string }).theme ?? 'spray'] ?? LINE_PALETTES.spray;

	// deterministic per-line jitter: same line always moves the same way, but no
	// two lines in a volley share an exact speed or start — identical timings
	// across every runner is the giveaway that a machine laid them out
	const jitter = (lineIndex: number, spread: number) => {
		const h = Math.sin(lineIndex * 12.9898) * 43758.5453;
		return 1 + (h - Math.floor(h) - 0.5) * 2 * spread;
	};

	type Point = { x: number; y: number };
	type ActiveLine = {
		lineIndex: number;
		color: number;
		points: Point[];
		positions: { reel: number; row: number }[];
		delay: number;
		travelMs: number;
		done: boolean;
		/** what this line paid, and where to say so */
		win?: number;
		winWithoutMult?: number;
		multiplier?: number;
		plate?: Point;
		/** last reel that pays on this line: the line is bright up to here, faint after */
		lastReel: number;
	};

	// volley timings — every winning line runs at once, staggered just enough
	// that the eye can separate them
	const NORMAL = { entry: 80, travel: 540, settle: 140, stagger: 28 };
	const FAST = { entry: 30, travel: 210, settle: 60, stagger: 12 };
	const HOLD_AFTER_MS = 220;

	// The value plate. Sized against the 118px cell: wide enough for a five-digit
	// currency string at 26px, short enough to leave the symbol underneath
	// readable, since the point is to label that symbol rather than cover it.
	const PLATE = { w: 104, h: 40, r: 10 };
	// round 34 (11-27): the line's amount plate in the theme's own material instead of the alchemy template's
	// violet — a sticker with a pink offset shadow (Spray Monkey), a velvet placard in a gilt frame (Gallery
	// Night), dark oak bound in iron with four rivets (Fjord Saga). The line's colour stays on the edge so a
	// several-line win still reads line by line.
	const PLATE_THEME = (symbolManifest as { theme?: string }).theme ?? 'spray';
	const drawPlate = (g: PixiGraphics, color: number) => {
		g.clear();
		const { w, h, r } = PLATE;
		if (PLATE_THEME === 'gallery') {
			g.roundRect(-w / 2 - 3, -h / 2 - 3, w + 6, h + 6, r + 2);
			g.fill({ color: 0xc9a24e });
			g.roundRect(-w / 2, -h / 2, w, h, r);
			g.fill({ color: 0x163424, alpha: 0.96 });
			g.roundRect(-w / 2 + 3, -h / 2 + 3, w - 6, h - 6, r - 2);
			g.stroke({ width: 1.6, color, alpha: 0.95 });
		} else if (PLATE_THEME === 'fjord') {
			g.roundRect(-w / 2 - 2, -h / 2 - 2, w + 4, h + 4, 6);
			g.fill({ color: 0x6f747c });
			g.roundRect(-w / 2, -h / 2, w, h, 5);
			g.fill({ color: 0x2b1b10, alpha: 0.97 });
			g.roundRect(-w / 2 + 3, -h / 2 + 3, w - 6, h - 6, 4);
			g.stroke({ width: 1.6, color, alpha: 0.95 });
			for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
				g.circle(x * (w / 2 - 6), y * (h / 2 - 6), 2.4);
				g.fill({ color: 0xb8bec6 });
			}
		} else {
			g.roundRect(-w / 2 + 4, -h / 2 + 4, w, h, r);
			g.fill({ color: 0xff4f8b, alpha: 0.9 });
			g.roundRect(-w / 2, -h / 2, w, h, r);
			g.fill({ color: 0x1b1030, alpha: 0.95 });
			g.roundRect(-w / 2, -h / 2, w, h, r);
			g.stroke({ width: 2.5, color, alpha: 0.95 });
		}
	};

	let lines = $state<ActiveLine[]>([]);
	let show = $state(false);
	let activeIndex = $state(0);
	let scorePhase = $state<'base' | 'mult' | 'total'>('base');
	// line win v2 (2026-11-22): when the runner reached each paying cell (the
	// contact ring) and when the plate last changed (its pop)
	let reachedAt: Record<string, number> = {};
	let phaseAt = $state(0);
	$effect(() => {
		activeIndex;
		scorePhase;
		phaseAt = performance.now();
	});
	// TURBO 2 (2026-11-26): every paying line at once, in one beat
	let allAtOnce = $state(false);
	const visibleLines = $derived(allAtOnce ? lines : lines.filter((_, i) => i === activeIndex));
	// debug bookkeeping for __HM_LINES__ (see stateGame.debugWinLineCount)
	$effect(() => {
		context.stateGame.debugWinLineCount = show ? lines.length : 0;
	});
	let timing = $state(NORMAL);
	// tick forces the trail Graphics to redraw while the runners move
	let tick = $state(0);
	let tickRaf = 0;
	// crossing progress per line, 0..1, mirrors each grenade's travel
	let crossed = $state<Record<number, number>>({});

	const lineScale = $derived(lines.length >= 6 ? 0.7 : 1);

	// Symbol centre X: same formula as getSymbolX in utils.ts
	const symbolCenterX = (reel: number) => SYMBOL_SIZE * (reel + REEL_PADDING);
	// Payline rows (0..4) map to padded array indices (1..5)
	const symbolCenterYFromPayline = (paylineRow: number) =>
		(paylineRow + 0.5) * SYMBOL_SIZE;

	// ── symbols light up in the grenade's wake ────────────────────────────────
	// A position may sit on several winning lines; animating the same one twice
	// re-assigns symbolState='win' without retriggering the effect and the game
	// would hang waiting for a completion that never fires. Dedupe per volley.
	let animatedKeys = new Set<string>();
	const posKey = (p: { reel: number; row: number }) => `${p.reel},${p.row}`;

	// Bumped by every show, hide and clear. winLinesShow awaits the whole volley
	// before running its safety-net animation, so without this that trailing call
	// still fires after the volley has been cancelled — and since the idle replay
	// can be interrupted mid-volley by the player spinning, it would scatter win
	// animations across a board that is already spinning again.
	let showGeneration = 0;

	const animatePositions = (positions: { reel: number; row: number }[]) => {
		const fresh = positions.filter(
			(p) =>
				p.row >= 0 &&
				p.row < BOARD_DIMENSIONS.y &&
				!animatedKeys.has(posKey(p)),
		);
		if (fresh.length === 0) return;
		for (const p of fresh) animatedKeys.add(posKey(p));
		context.eventEmitter.broadcast({ type: 'boardWithAnimateSymbols', symbolPositions: fresh });
	};

	const onGrenadeReel = (line: ActiveLine, reelIndex: number) => {
		crossed[line.lineIndex] = Math.max(
			crossed[line.lineIndex] ?? 0,
			reelIndex / Math.max(1, line.points.length - 1),
		);
		// a cell an earlier line already lit answers this one with a pop of its own (symbolPulse, 11-27)
		for (const p of line.positions)
			if (p.reel === reelIndex && p.row >= 0 && p.row < BOARD_DIMENSIONS.y && animatedKeys.has(posKey(p))) {
				pulseCell(p.reel, p.row);
				// 11-30: and it counts as lit for this line too — a big block an earlier line lit stayed dimmed
				// when a later line crossed it, as this cell is not sent again (Board.svelte's lit set)
				const lit = context.stateGame.winningCells;
				if (!lit.some((q) => q.reel === p.reel && q.row === p.row)) context.stateGame.winningCells = [...lit, { reel: p.reel, row: p.row }];
			}
		animatePositions(line.positions.filter((p) => p.reel === reelIndex));
		const now = performance.now();
		for (const p of line.positions) {
			if (p.reel !== reelIndex) continue;
			const key = `${line.lineIndex}:${posKey(p)}`;
			if (!(key in reachedAt)) reachedAt[key] = now;
		}
	};

	const startTicker = () => {
		cancelAnimationFrame(tickRaf);
		const step = () => {
			tick++;
			if (show) tickRaf = requestAnimationFrame(step);
		};
		tickRaf = requestAnimationFrame(step);
	};

	context.eventEmitter.subscribeOnMount({
		winLinesShow: async ({ wins, fast }) => {
			const generation = ++showGeneration;
			animatedKeys = new Set();
			pulseClear();
			crossed = {};
			reachedAt = {};
			// line pays keep the reference's pace in turbo (timeScale.ts)
			const scale = featureTimeScale();
			// 11-27 (user: TURBO 1 waited too long through many lines): TURBO 1 says each line in
			// half a beat (still on the music's half-beat grid) and the runner crosses twice as fast;
			// TURBO 2 plays them all at once below; off keeps the full beat per line
			const pace = stateBet.isTurbo && stateBet.turboLevel !== 2 ? 2 : 1;
			timing = { entry: 30 / scale / pace, travel: 450 / scale / pace, settle: 60 / scale / pace, stagger: 0 };
			activeIndex = 0;
			scorePhase = 'base';

			const built: ActiveLine[] = [];
			wins.forEach((win, index) => {
				const paylineRows: readonly number[] = (config.paylines as Readonly<Record<string, readonly number[]>>)[
					String(win.lineIndex)
				];
				if (!paylineRows) return;
				built.push({
					lineIndex: win.lineIndex,
					color: LINE_COLORS[win.lineIndex % LINE_COLORS.length],
					points: paylineRows.map((row, reel) => ({
						x: symbolCenterX(reel),
						y: symbolCenterYFromPayline(row),
					})),
					positions: win.positions,
					win: win.win,
					winWithoutMult: win.winWithoutMult ?? win.win,
					multiplier: win.multiplier,
					// The value is said at the LAST cell of the line, which is where
					// the eye already is when the runner finishes and where the line
					// stops — saying it at the start would put the number under the
					// runner for the whole crossing.
					plate: (() => {
						const cells = win.positions.filter((p) => p.row >= 0 && p.row < BOARD_DIMENSIONS.y);
						const last = cells[cells.length - 1];
						if (!last) return undefined;
						// Lifted clear of the symbol's face rather than centred on it: the
						// plate names that symbol, so covering it defeats the point.
						return {
							x: symbolCenterX(last.reel),
							y: symbolCenterYFromPayline(last.row) - SYMBOL_SIZE * 0.3,
						};
					})(),
					lastReel: Math.max(0, ...win.positions.map((p) => p.reel)),
					// stagger drifts a little and each grenade rolls at its own pace
					delay: 0,
					travelMs: timing.travel,
					done: false,
				});
			});
			if (built.length === 0) return;

			// Lines that end on the same cell would put their value plates exactly
			// on top of one another, so three paying lines read as one. Stake
			// review of Deadwood Express, 2026-10-04: "When multiple paylines cross
			// each other, only one winning payline is visually displayed, even
			// though multiple payline wins are included in the final payout."
			// Plates sharing a cell are fanned out into a column, clamped inside
			// the board, so every line's own value is on screen and they visibly
			// add up to the total. Ported from Deadwood's WinLines (2026-10-14).
			const groups = new Map<string, ActiveLine[]>();
			for (const line of built) {
				if (!line.plate || !line.win) continue;
				const key = `${line.plate.x},${line.plate.y}`;
				groups.set(key, [...(groups.get(key) ?? []), line]);
			}
			const pitch = PLATE.h + 8;
			const minY = PLATE.h / 2 + 2;
			const maxY = SYMBOL_SIZE * BOARD_DIMENSIONS.y - PLATE.h / 2 - 2;
			for (const group of groups.values()) {
				if (group.length < 2) continue;
				const span = pitch * (group.length - 1);
				const origin = group[0].plate!;
				const first = Math.min(Math.max(origin.y - span / 2, minY), Math.max(minY, maxY - span));
				group.forEach((line, i) => {
					line.plate = { x: origin.x, y: first + pitch * i };
				});
			}

			lines = built;
			show = true;
			context.eventEmitter.broadcast({ type: 'boardShow' });
			startTicker();

			// One line at a time: raw award -> multiplier -> final award. 2026-11-24: each line
			// lasts one beat of the BGM (0.7 s before; 0.67 / 0.71 s now in the base game) and
			// starts on the music's half-beat grid with a note one step up the scale, so a
			// several-line win plays as a rising phrase in time with the track (game/musicClock.ts).
			// The sub-steps keep their old proportions. Turbo / no sampled music: as before.
			// The token also cancels idle replays immediately when a new spin starts.
			allAtOnce = stateBet.isTurbo && stateBet.turboLevel === 2;
			if (allAtOnce) {
				// TURBO 2: all lines run together, say their totals together and fly to the meter together
				scorePhase = 'total';
				if (winFly.armed) context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_line_note_1' });
				await waitForTimeout(REF_TIMING.scoreShowDuration * 1000 * 0.6);
				if (generation !== showGeneration) return;
				for (const paid of built) if (paid.plate && paid.win) launchWinFly(paid.plate.x, paid.plate.y, paid.win, 0.45);
				await waitForTimeout(REF_TIMING.scoreShowDuration * 1000 * 0.4);
				if (generation !== showGeneration) return;
				stateGame.castFocus = null;
				animatePositions(wins.flatMap((win) => win.positions));
				return;
			}
			const beat = scale === 1 ? musicClock.beat() : null;
			const period = (beat ?? REF_TIMING.scoreShowDuration) / scale / pace;
			const k = period / REF_TIMING.scoreShowDuration;
			for (let i = 0; i < built.length; i++) {
				if (generation !== showGeneration) return;
				const onGrid = beat ? musicClock.untilNext(0.5) : 0;
				// the round's own showing only: the idle replay of the same lines stays quiet (winFly.armed)
				if (winFly.armed) context.eventEmitter.broadcast({ type: 'soundOnce', name: `sfx_line_note_${Math.min(5, i + 1)}` as 'sfx_line_note_1', delay: onGrid });
				if (onGrid > 0) await waitForTimeout(onGrid * 1000);
				if (generation !== showGeneration) return;
				activeIndex = i;
				scorePhase = 'base';
				// the figure looks at the plate being said (round's own showing only)
				if (winFly.armed && built[i].plate) stateGame.castFocus = flyProbes.board?.(built[i].plate!.x, built[i].plate!.y).p ?? null;
				await waitForTimeout(REF_TIMING.multipleDelay * 1000 * k);
				if (generation !== showGeneration) return;
				scorePhase = 'mult';
				await waitForTimeout(REF_TIMING.multipleShow * 1000 * k);
				if (generation !== showGeneration) return;
				scorePhase = 'total';
				// the value leaves its plate for the WIN meter and lands on the off-beat after the next note
				{
					const paid = built[i];
					if (paid.plate && paid.win) launchWinFly(paid.plate.x, paid.plate.y, paid.win, (period * 0.857));
				}
				// a little short of the full beat, so the next line's wait finds the grid point ahead
				await waitForTimeout((REF_TIMING.scoreShowDuration - REF_TIMING.multipleDelay - REF_TIMING.multipleShow) * 1000 * k - (beat ? 60 / pace : 0));
			}

			stateGame.castFocus = null;
			// cancelled while the volley ran — do not touch the board
			if (generation !== showGeneration) return;

			// safety net: anything the runners missed (padding rows are skipped by
			// design) still gets its win animation before the round moves on
			animatePositions(wins.flatMap((win) => win.positions));
		},
		winLinesHide: () => {
			stateGame.castFocus = null;
			allAtOnce = false;
			showGeneration += 1;
			show = false;
			lines = [];
			crossed = {};
			cancelAnimationFrame(tickRaf);
		},
		winLinesClear: () => {
			showGeneration += 1;
			lines = [];
			crossed = {};
		},
	});

	// walk the polyline up to `p` of total length and return the drawn portion
	const pathAt = (points: Point[], p: number) => {
		if (p >= 1) return points;
		const lengths = points.slice(1).map((pt, i) => Math.hypot(pt.x - points[i].x, pt.y - points[i].y));
		const total = lengths.reduce((sum, l) => sum + l, 0);
		let want = total * Math.max(0, p);
		const out = [points[0]];
		for (let i = 0; i < lengths.length; i++) {
			if (want >= lengths[i]) {
				out.push(points[i + 1]);
				want -= lengths[i];
				continue;
			}
			const f = lengths[i] === 0 ? 0 : want / lengths[i];
			out.push({
				x: points[i].x + (points[i + 1].x - points[i].x) * f,
				y: points[i].y + (points[i + 1].y - points[i].y) * f,
			});
			break;
		}
		return out;
	};

	/** the part of the polyline between fractions a and b of its length */
	const pathBetween = (points: Point[], a: number, b: number) => {
		const full = pathAt(points, b);
		const head = pathAt(points, a);
		const start = head[head.length - 1];
		// pathAt always ends on an interpolated point, so the next vertex is at head.length - 1
		return [start, ...full.slice(head.length - 1)];
	};
	const lengthTo = (points: Point[], upto: number) => {
		let sum = 0;
		for (let i = 1; i <= upto && i < points.length; i++) sum += Math.hypot(points[i].x - points[i - 1].x, points[i].y - points[i - 1].y);
		return sum;
	};
	const RING_MS = 380;
	// 2026-11-28 (user: keep improving the animation; no two games the same effect): the line used to be one
	// neon stroke in every game, and each paying cell got a thin hard ring (against the house rule). Each game
	// now draws the line in its own matter:
	//   spray    a sprayed tag line — dark outline, the colour, a soft overspray, a slight hand wobble; a paint
	//            dot lands on each paying cell with three drops flicked out
	//   gallery  a gilt moulding — two fine parallel gold lines; a small gold lozenge grows on each paying cell
	//   fjord    a chiselled line — short cut dashes over a faint glow; a rune notch is cut into each cell
	const LINE_THEME = PLATE_THEME;
	/** the polyline resampled every `step` px: x, y, distance along, and the unit normal */
	const resample = (pts: Point[], step: number) => {
		const out: { x: number; y: number; d: number; nx: number; ny: number }[] = [];
		let d = 0;
		for (let i = 1; i < pts.length; i++) {
			const ax = pts[i - 1].x;
			const ay = pts[i - 1].y;
			const len = Math.hypot(pts[i].x - ax, pts[i].y - ay);
			if (len < 1e-6) continue;
			const ux = (pts[i].x - ax) / len;
			const uy = (pts[i].y - ay) / len;
			for (let t = 0; t < len; t += step) out.push({ x: ax + ux * t, y: ay + uy * t, d: d + t, nx: -uy, ny: ux });
			d += len;
		}
		const last = pts[pts.length - 1];
		const prev = out[out.length - 1];
		if (last) out.push({ x: last.x, y: last.y, d, nx: prev?.nx ?? 0, ny: prev?.ny ?? 1 });
		return out;
	};
	const drawTrails = (g: PixiGraphics) => {
		tick; // redraw every frame while the volley runs
		g.clear();
		const width = lines.length >= 6 ? 0.72 : 1;
		const now = performance.now();
		for (const line of visibleLines) {
			const p = line.done ? 1 : (crossed[line.lineIndex] ?? 0);
			if (p <= 0) continue;
			// line win v2: thin, and bright only over the cells that pay; the rest
			// of the payline is a faint guide so a 3-of-a-kind reads as three cells
			const total = lengthTo(line.points, line.points.length - 1) || 1;
			const paying = Math.min(1, lengthTo(line.points, line.lastReel) / total);
			if (p > paying + 1e-6) {
				const rest = pathBetween(line.points, paying, p);
				if (rest.length >= 2) {
					g.moveTo(rest[0].x, rest[0].y);
					for (let i = 1; i < rest.length; i++) g.lineTo(rest[i].x, rest[i].y);
					g.stroke({ width: 1.6 * width, color: line.color, alpha: 0.25 });
				}
			}
			// contact: a thin ring opens on each paying cell as the runner reaches
			// it, and a small node stays to mark the cell while the line is shown
			for (const pos of line.positions) {
				const at = reachedAt[`${line.lineIndex}:${posKey(pos)}`];
				if (at === undefined || pos.row < 0 || pos.row >= BOARD_DIMENSIONS.y) continue;
				const cx = symbolCenterX(pos.reel);
				const cy = symbolCenterYFromPayline(pos.row);
				const age = now - at;
				const grow = Math.min(1, age / 180);
				const pop = 1 + 0.35 * Math.sin(Math.PI * Math.min(1, age / RING_MS));
				if (LINE_THEME === 'gallery') {
					// a small gold lozenge grows on the cell
					const L = 5.5 * width * grow * pop;
					g.poly([cx, cy - L, cx + L, cy, cx, cy + L, cx - L, cy]).fill({ color: line.color, alpha: 0.95 });
					g.poly([cx, cy - L, cx + L, cy, cx, cy + L, cx - L, cy]).stroke({ width: 1, color: 0xfff1c4, alpha: 0.9 });
				} else if (LINE_THEME === 'fjord') {
					// a rune notch cut into the cell: two crossing cuts, bright when fresh
					const r = 6 * width * grow;
					const fresh = 1 - Math.min(1, age / RING_MS) * 0.35;
					g.moveTo(cx - r, cy - r).lineTo(cx + r, cy + r).moveTo(cx + r, cy - r).lineTo(cx - r, cy + r);
					g.stroke({ width: 4.5 * width, color: 0x120c06, alpha: 0.5 });
					g.moveTo(cx - r, cy - r).lineTo(cx + r, cy + r).moveTo(cx + r, cy - r).lineTo(cx - r, cy + r);
					g.stroke({ width: 2.2 * width, color: line.color, alpha: fresh });
				} else {
					// a paint dot lands, three drops flicked out of it
					g.circle(cx, cy, 5.2 * width * grow * pop).fill({ color: 0x1b1033, alpha: 0.85 });
					g.circle(cx, cy, 4 * width * grow * pop).fill({ color: line.color, alpha: 1 });
					const flick = Math.min(1, age / 260);
					for (let k = 0; k < 3; k++) {
						const a = (k * 2.1 + pos.reel * 1.3 + pos.row) % (Math.PI * 2);
						const rr = SYMBOL_SIZE * (0.08 + 0.07 * flick);
						g.circle(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr, (1.6 - 0.4 * k * 0.5) * width * grow).fill({ color: line.color, alpha: 0.9 * (1 - 0.3 * flick) });
					}
				}
			}
			const drawn = pathAt(line.points, Math.min(p, paying));
			if (drawn.length < 2) continue;
			// Pixi 8: build the path, THEN stroke it. `lineStyle` is the v7 call and
			// only sets state — under v8 the path is never rendered, so these four
			// trails drew nothing at all. That is why the win-line runner had never
			// been seen animating: its particle sprites were on screen, the line it
			// was supposed to be drawing behind them was not.
			const stroke = (w: number, color: number, alpha: number) => {
				g.moveTo(drawn[0].x, drawn[0].y);
				for (let i = 1; i < drawn.length; i++) g.lineTo(drawn[i].x, drawn[i].y);
				g.stroke({ width: w * width, color, alpha });
			};
			// scorch underlay: reads as a burn mark where the line crosses the
			// gold expanding-wild panel, and all but disappears over the dark board
			// thinner than v1 (11/7/3/1.2): the line guides, the symbols perform
			if (LINE_THEME === 'gallery') {
				// two fine parallel gold lines, like a frame's moulding
				const rs = resample(drawn, 6);
				for (const off of [-2.2, 2.2]) {
					g.moveTo(rs[0].x + rs[0].nx * off * width, rs[0].y + rs[0].ny * off * width);
					for (let i = 1; i < rs.length; i++) g.lineTo(rs[i].x + rs[i].nx * off * width, rs[i].y + rs[i].ny * off * width);
					g.stroke({ width: (off < 0 ? 1.6 : 1.1) * width, color: off < 0 ? line.color : 0xfff1c4, alpha: off < 0 ? 0.95 : 0.7 });
				}
				stroke(6, line.color, 0.08);
			} else if (LINE_THEME === 'fjord') {
				// chiselled: short cut dashes over a faint glow
				stroke(7, line.color, 0.14);
				const rs = resample(drawn, 2);
				const DASH = 10;
				const GAP = 4;
				let open = false;
				for (const q of rs) {
					const on = q.d % (DASH + GAP) < DASH;
					if (on && !open) { g.moveTo(q.x, q.y); open = true; }
					else if (on) g.lineTo(q.x, q.y);
					else if (open) { g.stroke({ width: 3.4 * width, color: 0x120c06, alpha: 0.45 }); open = false; }
				}
				if (open) g.stroke({ width: 3.4 * width, color: 0x120c06, alpha: 0.45 });
				open = false;
				for (const q of rs) {
					const on = q.d % (DASH + GAP) < DASH;
					if (on && !open) { g.moveTo(q.x, q.y - 0.6); open = true; }
					else if (on) g.lineTo(q.x, q.y - 0.6);
					else if (open) { g.stroke({ width: 2 * width, color: line.color, alpha: 0.95 }); open = false; }
				}
				if (open) g.stroke({ width: 2 * width, color: line.color, alpha: 0.95 });
			} else {
				// a sprayed tag line: overspray, outline, the colour with a slight hand wobble, a glint
				const rs = resample(drawn, 7);
				const seed = line.lineIndex * 1.7;
				const path = (amp: number) => {
					g.moveTo(rs[0].x, rs[0].y);
					for (let i = 1; i < rs.length; i++) {
						const w = i === rs.length - 1 ? 0 : amp * Math.sin(rs[i].d * 0.09 + seed);
						g.lineTo(rs[i].x + rs[i].nx * w, rs[i].y + rs[i].ny * w);
					}
				};
				path(1.4);
				g.stroke({ width: 10 * width, color: line.color, alpha: 0.12, cap: 'round', join: 'round' });
				path(1.4);
				g.stroke({ width: 5 * width, color: 0x1b1033, alpha: 0.75, cap: 'round', join: 'round' });
				path(1.4);
				g.stroke({ width: 3 * width, color: line.color, alpha: 1, cap: 'round', join: 'round' });
				path(1.4);
				g.stroke({ width: 0.9 * width, color: 0xffffff, alpha: 0.45, cap: 'round', join: 'round' });
			}
		}
	};
</script>

{#if show && lines.length > 0}
	<BoardContainer>
		<FlyProbe kind="board" />
		<Container zIndex={10}>
			<Graphics draw={drawTrails} />
			{#each visibleLines as line (line.lineIndex)}
				<WinLineRunner
					points={line.points}
					color={line.color}
					delay={line.delay}
					scale={lineScale}
					entryMs={timing.entry}
					travelMs={line.travelMs}
					settleMs={timing.settle}
					onreel={(reelIndex) => onGrenadeReel(line, reelIndex)}
					oncomplete={() => {
						line.done = true;
						crossed[line.lineIndex] = 1;
					}}
				/>
			{/each}
			<!--
				What the line actually paid, said on the board.

				Only after the runner has crossed (`done`), so the number arrives as
				the payoff of the crossing rather than sitting there through it. The
				plate is drawn over the last winning cell, tinted with the line's own
				colour so a board with four lines on it can still be read line by
				line, and it carries the Frame multiplier when one applied — that is
				the one number a player cannot derive from the pay table.
			-->
			{#each visibleLines.filter((line) => line.win && line.plate) as line (`v${line.lineIndex}`)}
				{@const age = tick >= 0 ? performance.now() - phaseAt : 0}
				{@const pop = age < 220 ? 1 + 0.14 * Math.sin(Math.PI * (age / 220)) : 1}
				<Container x={line.plate!.x} y={line.plate!.y} zIndex={20} scale={pop} rotation={PLATE_THEME === 'spray' ? -0.04 : 0}>
					<Graphics draw={(g) => drawPlate(g, line.color)} />
					<GoldText
						text={scorePhase === 'mult' && (line.multiplier ?? 1) > 1 ? `×${line.multiplier}` : bookEventAmountToCurrencyString(scorePhase === 'base' ? line.winWithoutMult! : line.win!)}
						fontSize={26}
						maxWidth={PLATE.w - 12}
						y={0}
					/>
				</Container>
			{/each}
		</Container>
	</BoardContainer>
{/if}
