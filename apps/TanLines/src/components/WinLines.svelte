<script lang="ts" module>
	export type EmitterEventWinLines =
		| { type: 'winLinesShow'; wins: WinLineData[]; fast?: boolean; mode?: 'all' | 'cycle' }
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
	import BarSlice from './ui/BarSlice.svelte';
	import { BAR_KIT } from '../game/barKit';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, REEL_PADDING, BOARD_DIMENSIONS } from '../game/constants';
	import config from '../game/config';
	import { REF_TIMING } from '../game/refTiming';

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
	// 12-24: the game's own colours (the pennants, the towels, the ball), each bright enough to read as a line on the dimmed
	// board. The list this replaces was greys and browns from another game's metal palette.
	const LINE_COLORS = [
		0xffd45e, 0xff8f6b, 0x5fd6c4, 0xfff3d0, 0xf7a8b8,
		0xffb347, 0x8fe3ff, 0xffe08a, 0xff9d8a, 0x7fe0b0,
		0xffc978, 0xf5d0a0, 0x9fd8e8, 0xffb7a0, 0xe8e0a0,
		0xffd9b0, 0x8fd0c0, 0xffe6c0,
	];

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
		/** the plate stands after the last paying cell: the line runs on into it */
		tail?: boolean;
		/** the plate sits on a merged block: lines ending in the same block share ONE plate when shown together */
		block?: string;
		/** set on the first line of such a group: what the shared plate says (raw, final) */
		shared?: { winWithoutMult: number; win: number };
		/** a later line of such a group: its value is in the shared plate */
		folded?: boolean;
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

	let lines = $state<ActiveLine[]>([]);
	let show = $state(false);
	let activeIndex = $state(0);
	let scorePhase = $state<'base' | 'mult' | 'total'>('base');
	// Tan Lines 12-20 (Stone: 「連線動畫太慢 不要一條一條連…參考血月伯爵」). The round shows every paying line in ONE
	// beat, as the reference does (frames light, the line effect sweeps once, one amount goes raw -> xN -> total):
	// one line at a time cost 0.7 s a line, and a merged block pays dozens of the 50 lines. Only the idle replay,
	// which holds nothing up, still walks the lines one by one with each line's own value.
	let mode = $state<'all' | 'cycle'>('all');
	const visibleLines = $derived(mode === 'all' ? lines : lines.filter((_, i) => i === activeIndex));
	/** a runner spark per line up to this many; past it the trails alone sweep (50 sparks is a smear, and 100 sprites) */
	const RUNNER_MAX = 6;
	/** each line's own value plate up to this many lines at once; past it one plate says the sum */
	const PLATES_MAX = 4;
	const perLinePlates = $derived(mode === 'cycle' || lines.length <= PLATES_MAX);
	const sum = (pick: (line: ActiveLine) => number | undefined) => lines.reduce((total, line) => total + (pick(line) ?? 0), 0);
	const sumMultiplier = $derived(Math.max(1, ...lines.map((line) => line.multiplier ?? 1)));
	let sweepStart = 0;
	let sweepAge = 0;
	/**
	 * Ten lines or more are a SWEEP, not a drawing that stands: they cross and are gone, and the lit cells and the
	 * one amount hold the rest of the beat. Filmed 12-21 with 38 lines on a 6x6 person: a wire mesh sat across her
	 * face for the whole 0.7 s. A few lines stay to the end, each with its own value plate to read against.
	 */
	const SWEEP_LINES = 10;
	const SWEEP_FADE_MS = 220;
	/** the glint that runs a drawn line once */
	const SHINE_MS = 260;
	/**
	 * The amount arrives: it pops in as the sweep starts (it must stand for the whole 0.7 s to be read) and takes a
	 * small knock when its line reaches it.
	 */
	const platePop = (arrives: boolean) => {
		tick;
		if (mode !== 'all') return 1;
		const s = featureTimeScale();
		const u = (sweepAge - timing.entry * 0.5) / (190 / s);
		const pop = u <= 0 ? 0.4 : u >= 1 ? 1 : 0.4 + 0.6 * (1 - (1 - u) ** 3) + 0.14 * Math.sin(Math.PI * u);
		const v = (sweepAge - timing.entry - timing.travel) / (200 / s);
		return pop * (arrives && v > 0 && v < 1 ? 1 + 0.1 * Math.sin(Math.PI * v) : 1);
	};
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

	const lineScale = $derived(visibleLines.length >= 4 ? 0.7 : 1);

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
		// Each cell ONCE. All lines are lit in one call now, and two lines sharing a cell handed Board the same
		// symbol twice: the second pass reset it to static, restarted its win and overwrote the first pass's
		// `oncomplete`, so the first promise never resolved and the volley's dim sat on the board until the 3.9 s
		// watchdog (filmed 12-21: three lines, two sharing J J, board half dark until the idle replay took over).
		const fresh: { reel: number; row: number }[] = [];
		for (const p of positions) {
			if (p.row < 0 || p.row >= BOARD_DIMENSIONS.y || animatedKeys.has(posKey(p))) continue;
			animatedKeys.add(posKey(p));
			fresh.push(p);
		}
		if (fresh.length === 0) return;
		context.eventEmitter.broadcast({ type: 'boardWithAnimateSymbols', symbolPositions: fresh });
	};

	const onGrenadeReel = (line: ActiveLine, reelIndex: number) => {
		crossed[line.lineIndex] = Math.max(
			crossed[line.lineIndex] ?? 0,
			reelIndex / Math.max(1, line.points.length - 1),
		);
		// point 0 is the lead-in at the first cell's left edge, so point i is reel i - 1
		animatePositions(line.positions.filter((p) => p.reel === reelIndex - 1));
	};

	const startTicker = () => {
		cancelAnimationFrame(tickRaf);
		const step = (now: number) => {
			tick++;
			// every line of an all-at-once show sweeps on this one clock (lines past RUNNER_MAX have no runner to report)
			if (mode === 'all' && show) {
				if (!sweepStart) sweepStart = now;
				sweepAge = now - sweepStart;
				const p = Math.min(1, Math.max(0, (sweepAge - timing.entry) / timing.travel));
				const eased = 1 - (1 - p) ** 2;
				for (const line of lines) {
					crossed[line.lineIndex] = Math.max(crossed[line.lineIndex] ?? 0, eased);
					if (p >= 1) line.done = true;
				}
			}
			if (show) tickRaf = requestAnimationFrame(step);
		};
		tickRaf = requestAnimationFrame(step);
	};

	context.eventEmitter.subscribeOnMount({
		winLinesShow: async ({ wins, mode: wanted }) => {
			const generation = ++showGeneration;
			mode = wanted ?? 'all';
			sweepStart = 0;
			sweepAge = 0;
			animatedKeys = new Set();
			crossed = {};
			// line pays keep the reference's pace in turbo (timeScale.ts)
			const scale = featureTimeScale();
			timing = { entry: 30 / scale, travel: 450 / scale, settle: 60 / scale, stagger: 0 };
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
					// 12-24: the line is drawn through the cells that PAY and stops there, at its amount. It used to run on across
					// the dimmed half of the board, a hairline over cards that had nothing to do with the win.
					points: (() => {
						const lastReel = Math.max(0, ...win.positions.filter((p) => p.row >= 0 && p.row < BOARD_DIMENSIONS.y).map((p) => p.reel));
						const pts = paylineRows.slice(0, lastReel + 1).map((row, reel) => ({ x: symbolCenterX(reel), y: symbolCenterYFromPayline(row) }));
						// lead in from the left edge of the first cell, so a 1-cell-wide win still has a line
						pts.unshift({ x: pts[0].x - SYMBOL_SIZE * 0.5 + 6, y: pts[0].y });
						return pts;
					})(),
					positions: win.positions,
					win: win.win,
					winWithoutMult: win.winWithoutMult ?? win.win,
					multiplier: win.multiplier,
					// The value is said at the LAST cell of the line, which is where
					// the eye already is when the runner finishes and where the line
					// stops — saying it at the start would put the number under the
					// runner for the whole crossing.
					...(() => {
						const cells = win.positions.filter((p) => p.row >= 0 && p.row < BOARD_DIMENSIONS.y);
						const last = cells[cells.length - 1];
						if (!last) return {};
						// On a merged block the plate goes to the foot of the block, not a third of the way down the cell
						// the line happens to end in: that is the person's face on a 2x2, and with every line lit at once
						// three plates stacked there hid her through her own win (filmed 12-21).
						const bar = context.stateGame.bars.find((b) => b.size > 1 && last.reel >= b.reel && last.reel < b.reel + b.size);
						if (bar) {
							const top = Math.floor((last.row + bar.offset) / bar.size) * bar.size - bar.offset;
							const foot = Math.min(BOARD_DIMENSIONS.y, top + bar.size) * SYMBOL_SIZE;
							// a WILD card's foot is its WILD ribbon (the lowest quarter of the card): the plate sits above it
							const symbol = bar.symbols[Math.floor((last.row + bar.offset) / bar.size)];
							const lift = symbol?.name === 'W' ? bar.size * SYMBOL_SIZE * 0.27 : 8;
							return {
								block: `${bar.reel}:${top}`,
								plate: { x: SYMBOL_SIZE * (bar.reel + bar.size / 2), y: Math.max(PLATE.h / 2 + 2, foot - PLATE.h / 2 - lift) },
							};
						}
						// 12-24: the amount stands at the END of the line, on the dimmed cell after the last paying one, so it
						// covers no paying card (it sat a third of the way down the last card, on her forehead). When that
						// next cell pays too (another line), or there is none, it straddles the top edge of the last cell.
						const next = { reel: last.reel + 1, row: last.row };
						const nextPays = wins.some((w) => w.positions.some((p) => p.reel === next.reel && p.row === next.row));
						if (next.reel < BOARD_DIMENSIONS.x && !nextPays)
							return { plate: { x: SYMBOL_SIZE * next.reel + PLATE.w / 2 + 6, y: symbolCenterYFromPayline(last.row) }, tail: true };
						return { plate: { x: symbolCenterX(last.reel), y: Math.max(PLATE.h / 2 + 2, last.row * SYMBOL_SIZE + 4) } };
					})(),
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
				if (group[0].block) {
					// one plate for the block, their sum (the idle replay still says each line's own value there)
					group[0].shared = {
						winWithoutMult: group.reduce((total, line) => total + (line.winWithoutMult ?? 0), 0),
						win: group.reduce((total, line) => total + (line.win ?? 0), 0),
					};
					group.slice(1).forEach((line) => (line.folded = true));
					continue;
				}
				const span = pitch * (group.length - 1);
				const origin = group[0].plate!;
				const first = Math.min(Math.max(origin.y - span / 2, minY), Math.max(minY, maxY - span));
				group.forEach((line, i) => {
					line.plate = { x: origin.x, y: first + pitch * i };
				});
			}

			// a line whose amount stands after its last cell runs on into that plate
			for (const line of built) {
				if (!line.tail || !line.plate) continue;
				const end = line.points[line.points.length - 1];
				line.points = [...line.points, { x: line.plate.x - PLATE.w / 2 + 4, y: end.y }];
			}

			lines = built;
			show = true;
			context.eventEmitter.broadcast({ type: 'boardShow' });
			startTicker();

			// All at once: every winning cell lights now (the frames light, then the lines sweep), and the amount
			// goes raw award -> multiplier -> final award once, 0.7 s for the whole win. Without a multiplier
			// (every base-game win) the amount just stands for the 0.7 s.
			// Idle replay ('cycle'): one line at a time, the same 0.7 s each.
			// The token also cancels idle replays immediately when a new spin starts.
			if (mode === 'all') animatePositions(wins.flatMap((win) => win.positions));
			const passes = mode === 'all' ? 1 : built.length;
			const hasMult = (i: number) => (mode === 'all' ? built.some((line) => (line.multiplier ?? 1) > 1) : (built[i].multiplier ?? 1) > 1);
			for (let i = 0; i < passes; i++) {
				if (generation !== showGeneration) return;
				if (mode === 'cycle') {
					// The idle replay lights each line's OWN cells, the whole line at once. The dedupe set used to last
					// the whole show, so a cell two lines share (every line through a merged block does) lit for the
					// first of them only and stood dimmed under the others: a line drawn across dark cards (filmed 12-21).
					animatedKeys = new Set();
					animatePositions(built[i].positions);
				}
				if (!hasMult(i)) {
					activeIndex = i;
					scorePhase = 'total';
					await waitForTimeout(REF_TIMING.scoreShowDuration * 1000 / scale);
					continue;
				}
				if (generation !== showGeneration) return;
				activeIndex = i;
				scorePhase = 'base';
				await waitForTimeout(REF_TIMING.multipleDelay * 1000 / scale);
				if (generation !== showGeneration) return;
				scorePhase = 'mult';
				await waitForTimeout(REF_TIMING.multipleShow * 1000 / scale);
				if (generation !== showGeneration) return;
				scorePhase = 'total';
				await waitForTimeout((REF_TIMING.scoreShowDuration - REF_TIMING.multipleDelay - REF_TIMING.multipleShow) * 1000 / scale);
			}

			// cancelled while the volley ran — do not touch the board
			if (generation !== showGeneration) return;

			// safety net: anything the runners missed (padding rows are skipped by
			// design) still gets its win animation before the round moves on.
			// Not after the idle replay: its set holds the last line only, so this would light every other line again.
			if (mode === 'all') animatePositions(wins.flatMap((win) => win.positions));
		},
		winLinesHide: () => {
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

	const drawTrails = (g: PixiGraphics) => {
		tick; // redraw every frame while the volley runs
		g.clear();
		// thinner and lighter the more lines share the board, so 30 of them stay lines and not a slab
		const n = visibleLines.length;
		const width = n >= 20 ? 0.5 : n >= 6 ? 0.72 : 1;
		const gone =
			mode === 'all' && n >= SWEEP_LINES
				? Math.min(1, Math.max(0, (sweepAge - timing.entry - timing.travel * 0.55) / (SWEEP_FADE_MS / featureTimeScale())))
				: 0;
		if (gone >= 1) return;
		const fade = (n >= 20 ? 0.6 : n >= 10 ? 0.8 : 1) * (1 - gone);
		for (const line of visibleLines) {
			const p = line.done ? 1 : (crossed[line.lineIndex] ?? 0);
			if (p <= 0) continue;
			const drawn = pathAt(line.points, p);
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
			// a dark keyline so the cord reads on a pale card as well as on the dimmed board, the cord in the line's own
			// colour, a cream highlight along it
			if (n >= SWEEP_LINES) {
				// a sweep of many lines is a shimmer that crosses and goes: no keyline, hair-thin, or it is a wire mesh on her face
				stroke(4, line.color, 0.5 * fade);
				stroke(1.6, 0xfffbe8, 0.45 * fade);
				continue;
			}
			stroke(10, 0x1a1206, 0.55 * fade);
			stroke(6, line.color, 0.98 * fade);
			stroke(2, 0xfffbe8, 0.7 * fade);
			// once drawn, one glint runs its length (a few lines only: on a sweep of thirty it is noise)
			if (mode === 'all' && n < SWEEP_LINES && p >= 1) {
				const q = (sweepAge - timing.entry - timing.travel) / (SHINE_MS / featureTimeScale());
				if (q > 0 && q < 1.2) {
					const head = pathAt(line.points, Math.min(1, q));
					const from = pathAt(line.points, Math.max(0, q - 0.2));
					const a = from[from.length - 1];
					const seg = [a, ...head.slice(from.length - 1)];
					if (seg.length >= 2) {
						g.moveTo(seg[0].x, seg[0].y);
						for (let i = 1; i < seg.length; i++) g.lineTo(seg[i].x, seg[i].y);
						g.stroke({ width: 4 * width, color: 0xffffff, alpha: 0.9 * fade * Math.min(1, (1.2 - q) / 0.2) });
					}
				}
			}
		}
	};
</script>

{#if show && lines.length > 0}
	<BoardContainer>
		<Container zIndex={10}>
			<Graphics draw={drawTrails} />
			{#each visibleLines.slice(0, mode === 'all' && visibleLines.length > RUNNER_MAX ? 0 : RUNNER_MAX) as line (line.lineIndex)}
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
			{#each perLinePlates ? visibleLines.filter((line) => line.win && line.plate && !(mode === 'all' && line.folded)) : [] as line (`v${line.lineIndex}`)}
				{@const said = mode === 'all' && line.shared ? line.shared : { winWithoutMult: line.winWithoutMult!, win: line.win! }}
				<Container x={line.plate!.x} y={line.plate!.y} zIndex={20} scale={platePop(!!line.tail)}>
					<!-- the bar's painted readout plate (house rule A21, 12-17), its cream rim
					     tinted with the line's own colour: it was a code-drawn round rect -->
					<BarSlice part={BAR_KIT.plate} x={-PLATE.w / 2} y={-PLATE.h / 2} width={PLATE.w} height={PLATE.h} k={PLATE.h / BAR_KIT.plate.size[1]} tint={line.color} />
					<GoldText
						text={scorePhase === 'mult' && (line.multiplier ?? 1) > 1 ? `×${line.multiplier}` : bookEventAmountToCurrencyString(scorePhase === 'base' ? said.winWithoutMult : said.win)}
						fontSize={26}
						maxWidth={PLATE.w - 12}
						y={0}
					/>
				</Container>
			{/each}
			{#if !perLinePlates}
				<!-- many lines at once: one plate, the sum of them, in the middle of the board (raw -> xN -> total) -->
				{@const k = 1.5}
				<Container x={(SYMBOL_SIZE * BOARD_DIMENSIONS.x) / 2} y={(SYMBOL_SIZE * BOARD_DIMENSIONS.y) / 2} zIndex={20} scale={platePop(false)}>
					<BarSlice part={BAR_KIT.plate} x={(-PLATE.w * k * 1.25) / 2} y={(-PLATE.h * k) / 2} width={PLATE.w * k * 1.25} height={PLATE.h * k} k={(PLATE.h * k) / BAR_KIT.plate.size[1]} />
					<GoldText
						text={scorePhase === 'mult' && sumMultiplier > 1 ? `×${sumMultiplier}` : bookEventAmountToCurrencyString(scorePhase === 'base' ? sum((line) => line.winWithoutMult) : sum((line) => line.win))}
						fontSize={26 * k}
						maxWidth={PLATE.w * k * 1.25 - 18}
						y={0}
					/>
				</Container>
			{/if}
		</Container>
	</BoardContainer>
{/if}
