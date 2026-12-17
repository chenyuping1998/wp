<script lang="ts" module>
	import type { LineMultiplierSource } from '../game/winLinePresentation';

	export type EmitterEventWinLines =
		| {
				type: 'winLinesShow';
				wins: WinLineData[];
				replay?: boolean;
				/** a capped board: lines carry no amounts and this one total is said instead */
				total?: number;
		  }
		| { type: 'winLinesHide' }
		| { type: 'winLinesClear' };

	export type WinLineData = {
		lineIndex: number;
		/** the paying symbol: lines of one symbol show together */
		symbol: string;
		positions: { reel: number; row: number }[];
		/** book units (100 = 1x bet), already multiplied */
		win?: number;
		winWithoutMult?: number;
		sources: LineMultiplierSource[];
	};
</script>

<script lang="ts">
	import { UI_COLORS } from '../game/palette';
	import { Graphics, Container, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { turboPick } from '../game/timeScale';
	import { waitForTimeout } from 'utils-shared/wait';
	import { stateBet } from 'state-shared';
	import { onDestroy } from 'svelte';

	import BoardContainer from './BoardContainer.svelte';
	import WinLineRunner from './WinLineRunner.svelte';
	import GoldText from './GoldText.svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, SYMBOL_WIDTH, REEL_PADDING, BOARD_DIMENSIONS } from '../game/constants';
	import config from '../game/config';
	import { REF_TIMING } from '../game/refTiming';
	import { beginRailWin, clearRailWin, crossRailWin } from '../game/winLinePresentation';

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
	// Review 2026-11-18 ("Low quality assets"): the pale grey hairlines read as
	// unfinished on the indigo board. Lines are now the game's own palette, bright
	// enough to hold over the cards: old gold, rice paper, bamboo, steel, amber.
	const LINE_COLORS = [
		0xf2c45a, UI_COLORS.paper, 0x9fd18a, 0xb7d0e0, 0xf0a65a,
		0xe9d38a, 0xd9e6c4, 0xf6d9a0, 0xc8dceb, 0xffd27a,
		0xe7c27d, 0xbfe0a8, 0xf4b86a, 0xe0e8ee, 0xf2c45a,
		UI_COLORS.paper, 0x9fd18a, 0xb7d0e0,
	];

	type Point = { x: number; y: number };
	type ActiveLine = {
		lineIndex: number;
		color: number;
		points: Point[];
		positions: { reel: number; row: number }[];
		delay: number;
		travelMs: number;
		done: boolean;
		/** which symbol group this line belongs to (shown together, 0.3 s apart) */
		group: number;
		/** what this line paid, and where to say so */
		win?: number;
		winWithoutMult?: number;
		sources: LineMultiplierSource[];
		transferDelay: number;
		plate?: Point;
		/** performance.now() when the runner finished: the value plate pops from here */
		doneAt?: number;
	};

	// volley timings — every winning line runs at once, staggered just enough
	// that the eye can separate them
	const NORMAL = { entry: 80, travel: 540, settle: 140, stagger: 28 };
	const TRANSFER = {
		normal: { flight: 280, sourceGap: 80, lineGap: 25, merge: 210 },
		turbo: { flight: 160, sourceGap: 44, lineGap: 14, merge: 115 },
	};

	// The value plate. Sized against the 118px cell: wide enough for a five-digit
	// currency string at 26px, short enough to leave the symbol underneath
	// readable, since the point is to label that symbol rather than cover it.
	const PLATE = { w: 128, h: 56, r: 10 };
	const MULTIPLIER_X = 32;
	const TOTAL_PLATE = { w: 340, h: 76, r: 14 };

	let lines = $state<ActiveLine[]>([]);
	let show = $state(false);
	// groups started so far: every line of a started group is on screen
	let groupsShown = $state(0);
	let transfer = $state(TRANSFER.normal);
	let transferAt = $state<number | undefined>();
	let capVisible = $state(false);
	let volley = $state(0);
	let finishCrossing: (() => void) | undefined;
	// a capped board's one total (book units), said at the board's centre
	let capTotal = $state<number | undefined>(undefined);
	const visibleLines = $derived(lines.filter((line) => line.group < groupsShown));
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
	const symbolCenterX = (reel: number) => SYMBOL_WIDTH * (reel + REEL_PADDING);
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
				p.row >= 1 &&
				p.row <= BOARD_DIMENSIONS.y &&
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
		const cells = line.positions.filter((p) => p.reel === reelIndex);
		for (const cell of cells) crossRailWin(cell, performance.now());
		animatePositions(cells);
	};

	const startTicker = () => {
		cancelAnimationFrame(tickRaf);
		const step = (now: number) => {
			tick = now;
			if (show) tickRaf = requestAnimationFrame(step);
		};
		tickRaf = requestAnimationFrame(step);
	};

	const reset = () => {
		showGeneration++;
		finishCrossing?.();
		finishCrossing = undefined;
		show = false;
		capTotal = undefined;
		capVisible = false;
		transferAt = undefined;
		lines = [];
		crossed = {};
		clearRailWin();
		cancelAnimationFrame(tickRaf);
	};
	onDestroy(reset);

	const transferDuration = (line: ActiveLine) =>
		line.sources.length ? line.transferDelay + (line.sources.length - 1) * transfer.sourceGap + transfer.flight + transfer.merge : 0;

	const scoreAt = (line: ActiveLine, now: number) => {
		const age = transferAt === undefined ? -1 : now - transferAt;
		const complete = !line.sources.length || age >= transferDuration(line);
		const landed = Math.max(0, Math.floor((age - line.transferDelay - transfer.flight) / transfer.sourceGap) + 1);
		const mult = line.sources.slice(0, landed).reduce((sum, source) => sum + source.multiplier, 0);
		const finalAge = line.sources.length ? age - transferDuration(line) : now - (line.doneAt ?? now);
		const pop = complete ? Math.max(0, 1 - Math.max(0, finalAge) / 150) : 0;
		return { age, complete, mult, scale: 1 + 0.13 * pop };
	};

	context.eventEmitter.subscribeOnMount({
		winLinesShow: async ({ wins, total }) => {
			reset();
			const generation = showGeneration;
			volley = generation;
			capTotal = total;
			animatedKeys = new Set();
			crossed = {};
			// SPEC §2.1: all lines of one symbol grow together, left to right; a
			// second symbol's lines 0.3 s later. Turbo values from REF_TIMING.
			const growMs = turboPick(REF_TIMING.lines.grow) * 1000;
			timing = { entry: 30, travel: growMs, settle: 60, stagger: 0 };
			transfer = stateBet.isTurbo ? TRANSFER.turbo : TRANSFER.normal;
			groupsShown = 0;
			const symbolOrder = [...new Set(wins.map((win) => win.symbol))];

			const built: ActiveLine[] = [];
			wins.forEach((win) => {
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
					sources: win.winWithoutMult !== undefined ? win.sources : [],
					transferDelay: 0,
					// The value is said at the LAST cell of the line, which is where
					// the eye already is when the runner finishes and where the line
					// stops — saying it at the start would put the number under the
					// runner for the whole crossing.
					plate: (() => {
						const cells = win.positions.filter((p) => p.row >= 1 && p.row <= BOARD_DIMENSIONS.y);
						const last = cells[cells.length - 1];
						if (!last) return undefined;
						// Lifted clear of the symbol's face rather than centred on it: the
						// plate names that symbol, so covering it defeats the point.
						return {
							x: symbolCenterX(last.reel),
							y: (last.row - 0.5) * SYMBOL_SIZE - SYMBOL_SIZE * 0.3,
						};
					})(),
					delay: 0,
					travelMs: timing.travel,
					done: false,
					group: Math.max(0, symbolOrder.indexOf(win.symbol)),
				});
			});
			if (built.length === 0) return;
			built.filter((line) => line.plate && line.sources.length).forEach((line, index) => {
				line.transferDelay = Math.min(5, index) * transfer.lineGap;
			});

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

			const crossing = new Promise<void>((resolve) => { finishCrossing = resolve; });
			beginRailWin(built.flatMap((line) => line.positions), growMs * 0.86);
			lines = built;
			show = true;
			context.eventEmitter.broadcast({ type: 'boardShow' });
			startTicker();

			// Groups start 0.3 s apart; each line says its amount once it has
			// crossed (multiplied lines: raw amount, then xN, then the total).
			const nextMs = turboPick(REF_TIMING.lines.nextSymbol) * 1000;
			const holdMs = turboPick(REF_TIMING.lines.hold) * 1000;
			for (let g = 0; g < symbolOrder.length; g++) {
				if (generation !== showGeneration) return;
				groupsShown = g + 1;
				if (g < symbolOrder.length - 1) await waitForTimeout(nextMs);
			}
			await crossing;
			if (generation !== showGeneration) return;
			transferAt = performance.now();
			capVisible = total !== undefined;
			await waitForTimeout(Math.max(0, ...built.map(transferDuration)) + holdMs);

			// cancelled while the volley ran — do not touch the board
			if (generation !== showGeneration) return;

			// safety net: anything the runners missed (padding rows are skipped by
			// design) still gets its win animation before the round moves on
			animatePositions(wins.flatMap((win) => win.positions));
		},
		winLinesHide: reset,
		winLinesClear: reset,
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
		const width = lines.length >= 6 ? 0.72 : 1;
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
			const grid = 3.5;
			const snap = (value: number) => Math.round(value / grid) * grid;
			const stroke = (w: number, color: number, alpha: number) => {
				let previousY = snap(drawn[0].y);
				g.moveTo(snap(drawn[0].x), previousY);
				for (let i = 1; i < drawn.length; i++) {
					const start = drawn[i - 1];
					const end = drawn[i];
					const steps = Math.max(1, Math.ceil(Math.abs(end.y - start.y) / (grid * 2)));
					for (let part = 1; part <= steps; part++) {
						const progress = part / steps;
						const x = snap(start.x + (end.x - start.x) * progress);
						const y = snap(start.y + (end.y - start.y) * progress);
						g.lineTo(x, previousY).lineTo(x, y);
						previousY = y;
					}
				}
				g.stroke({ width: w * width, color, alpha, join: 'bevel' });
			};
			// scorch underlay: reads as a burn mark where the line crosses the
			// gold expanding-wild panel, and all but disappears over the dark board
			// glow, ink outline, the coloured stroke, a highlight down its middle
			stroke(14, UI_COLORS.ink, 0.92);
			stroke(7, line.color, 1);
			stroke(3.5, UI_COLORS.paper, 0.70);
		}
	};
</script>

{#if show && lines.length > 0}
	<BoardContainer>
		<Container zIndex={10} sortableChildren>
			<Graphics draw={drawTrails} />
			{#each visibleLines as line (volley + ":" + line.lineIndex)}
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
						line.doneAt = performance.now();
						crossed[line.lineIndex] = 1;
						if (lines.every((item) => item.done)) {
							finishCrossing?.();
							finishCrossing = undefined;
						}
					}}
				/>
			{/each}
			{#each visibleLines.filter((line) => line.win && line.plate && line.done) as line (line.lineIndex)}
				{@const plate = line.plate!}
				{@const score = scoreAt(line, tick)}
				<Container x={plate.x} y={plate.y} zIndex={20} label={'win-line-amount-' + line.lineIndex}>
					<Sprite key="bbTagPlate" anchor={0.5} width={PLATE.w} height={PLATE.h} />
					<Container scale={score.scale}>
						<GoldText
							variant="ink"
							text={bookEventAmountToCurrencyString(score.complete ? line.win! : line.winWithoutMult!)}
							fontSize={score.mult && !score.complete ? 22 : 24}
							maxWidth={score.mult && !score.complete ? 63 : PLATE.w - 28}
							x={score.mult && !score.complete ? -21 : 0}
							y={1}
						/>
					</Container>
					{#if score.mult && !score.complete}
						<GoldText variant="ink" fill={0x5d241d} text={'×' + score.mult} fontSize={24} maxWidth={44} x={MULTIPLIER_X} y={1} />
					{/if}
				</Container>
				{#if !score.complete}
					{#each line.sources as source, index (index)}
						{@const elapsed = score.age - line.transferDelay - index * transfer.sourceGap}
						{#if elapsed >= 0 && elapsed < transfer.flight}
							{@const u = elapsed / transfer.flight}
							{@const x = Math.round(source.x + (plate.x + MULTIPLIER_X - source.x) * u)}
							{@const rise = Math.min(52, Math.abs(plate.x - source.x) * 0.2 + 24)}
							{@const y = Math.round(source.y + (plate.y + 1 - source.y) * u - Math.sin(Math.PI * u) * rise)}
							<Container {x} {y} zIndex={25} label={'win-line-fly-' + line.lineIndex + '-' + index}>
								<GoldText text={'×' + source.multiplier} fontSize={29} fill={0xf9bd1d} stroke={0x211413} />
							</Container>
						{/if}
					{/each}
				{/if}
			{/each}
			<!-- a capped board (H16): no per-line amounts, one total = the capped win -->
			{#if capTotal !== undefined && capVisible}
				<Container x={(SYMBOL_WIDTH * BOARD_DIMENSIONS.x) / 2 + SYMBOL_WIDTH * (REEL_PADDING - 0.5)} y={(SYMBOL_SIZE * BOARD_DIMENSIONS.y) / 2} zIndex={30}>
					<Graphics
						draw={(g) => {
							g.clear();
							g.roundRect(-TOTAL_PLATE.w / 2, -TOTAL_PLATE.h / 2, TOTAL_PLATE.w, TOTAL_PLATE.h, TOTAL_PLATE.r);
							g.fill({ color: 0x140a24, alpha: 0.9 });
							g.roundRect(-TOTAL_PLATE.w / 2, -TOTAL_PLATE.h / 2, TOTAL_PLATE.w, TOTAL_PLATE.h, TOTAL_PLATE.r);
							g.stroke({ width: 3, color: 0xefc978, alpha: 0.95 });
						}}
					/>
					<GoldText text={bookEventAmountToCurrencyString(capTotal)} fontSize={52} maxWidth={TOTAL_PLATE.w - 28} y={0} />
				</Container>
			{/if}
		</Container>
	</BoardContainer>
{/if}
