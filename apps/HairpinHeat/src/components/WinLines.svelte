<script lang="ts" module>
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
		symbolCount: number;
		/** book units (100 = 1x bet), already multiplied */
		win?: number;
		winWithoutMult?: number;
		/** the expanded reels' multipliers inside the run, added (1 when none) */
		multiplier?: number;
	};
</script>

<script lang="ts">
	import { UI_COLORS } from '../game/palette';
	import { Graphics, Container, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { turboPick, isTurbo } from '../game/timeScale';
	import { waitForTimeout } from 'utils-shared/wait';

	import BoardContainer from './BoardContainer.svelte';
	import WinLineRunner from './WinLineRunner.svelte';
	import WinRope from './WinRope.svelte';
	import NineSlice from './NineSlice.svelte';
	import GoldText from './GoldText.svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, SYMBOL_WIDTH, REEL_PADDING, BOARD_DIMENSIONS } from '../game/constants';
	import config from '../game/config';
	import { REF_TIMING } from '../game/refTiming';
	import { featureTimeScale } from '../game/timeScale';
	import { HOLD_MS } from '../game/symbolWinMotion';
	import { winShow, cellKeyOf, WIN_RELEASE_MS, WIN_MIN_LIT_MS } from '../game/winShow.svelte';
	import { Tween } from 'svelte/motion';
	import { cubicInOut } from 'svelte/easing';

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
	// 12-03: the racing set. v10 inherited Bounty's (rice paper, bamboo, steel): four lines of one board came out
	// gold / cream / white and could not be told apart (review-1203/診斷_1203.jpg row 3). Neighbouring line
	// indices get far-apart hues; the cream and gold of the cards' frames are kept off the first few.
	const LINE_COLORS = [
		0xe8452f, 0x4f86d9, 0xf2c45a, 0x3fb7a6, 0xf08a2e, 0x8fd0f0, 0x7cc062, 0xd65d9b, 0xf4ead2,
		0xe8452f, 0x4f86d9, 0xf2c45a, 0x3fb7a6, 0xf08a2e, 0x8fd0f0, 0x7cc062, 0xd65d9b, 0xf4ead2, 0xe8452f,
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
		/** which symbol group this line belongs to (shown together, 0.3 s apart) */
		group: number;
		/** what this line paid, and where to say so */
		win?: number;
		winWithoutMult?: number;
		multiplier?: number;
		plate?: Point;
		/** performance.now() when the runner finished: the value plate pops from here */
		doneAt?: number;
	};

	// volley timings — every winning line runs at once, staggered just enough
	// that the eye can separate them
	const NORMAL = { entry: 80, travel: 540, settle: 140, stagger: 28 };
	const FAST = { entry: 30, travel: 210, settle: 60, stagger: 12 };
	const HOLD_AFTER_MS = 220;

	// The value plate. Sized against the 118px cell: wide enough for a five-digit
	// currency string at 26px, short enough to leave the symbol underneath
	// readable, since the point is to label that symbol rather than cover it.
	const PLATE = { w: 128, h: 56, r: 10 };
	const TOTAL_PLATE = { w: 340, h: 76, r: 14 };

	let lines = $state<ActiveLine[]>([]);
	let show = $state(false);
	// groups started so far: every line of a started group is on screen
	let groupsShown = $state(0);
	let scorePhase = $state<'base' | 'mult' | 'total'>('base');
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
	// 12-03: continuous progress per line (the runner's travel), the painted rope grows to it
	let progress = $state<Record<number, number>>({});
	/** the painted line strip (WinRope); 'code' draws v10's stroked Graphics (dev comparison: ?line=code) */
	// the painted stripe (hud/line_ribbon.png); a chevron tyre-tread strip was tried and dropped (busy over symbols)
	const LINE_TEXTURE = 'hhLineRibbon';
	const lineStyle: 'rope' | 'code' =
		import.meta.env.DEV && typeof window !== 'undefined' && new URLSearchParams(window.location.search).get('line') === 'code' ? 'code' : 'rope';

	const lineScale = $derived(lines.length >= 6 ? 0.7 : 1);
	// 12-21: the line that paid most says so — the painted ray burst opens behind its plate and the plate pops harder
	const topLine = $derived(lines.reduce<ActiveLine | undefined>((best, line) => ((line.win ?? 0) > (best?.win ?? 0) ? line : best), undefined)?.lineIndex);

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

	// the show's lit times (performance.now()): the release waits for the last cell to play its act
	let firstLitAt = Infinity;
	let lastLitAt = -Infinity;
	// 0 on screen .. 1 gone: the lines and plates fade out with the cells' release (12-03)
	const fade = new Tween(0, { duration: 0 });

	const animatePositions = (positions: { reel: number; row: number }[]) => {
		const fresh = positions.filter(
			(p) =>
				p.row >= 1 &&
				p.row <= BOARD_DIMENSIONS.y &&
				!animatedKeys.has(posKey(p)),
		);
		if (fresh.length === 0) return;
		for (const p of fresh) animatedKeys.add(posKey(p));
		const now = performance.now();
		firstLitAt = Math.min(firstLitAt, now);
		lastLitAt = Math.max(lastLitAt, now);
		context.eventEmitter.broadcast({ type: 'boardWithAnimateSymbols', symbolPositions: fresh, show: winShow.id });
	};

	/**
	 * Every cell of the show is lit: let them all go at one moment — the first lit cell's full hold, but never
	 * before the last lit cell has played its drawn act — and fade the lines and plates out with them.
	 */
	const scheduleRelease = (generation: number) => {
		const k = featureTimeScale();
		const now = performance.now();
		const at = Math.max(now, firstLitAt + HOLD_MS / k, lastLitAt + WIN_MIN_LIT_MS / k);
		winShow.releaseAt = at;
		setTimeout(() => {
			if (generation !== showGeneration) return;
			fade.set(1, { duration: WIN_RELEASE_MS / k, easing: cubicInOut }).then(() => {
				if (generation !== showGeneration) return;
				show = false;
				lines = [];
				crossed = {};
				cancelAnimationFrame(tickRaf);
				// the cells' own volleys clear the dim as they resolve; this is only the backstop
				context.stateGame.winningCells = [];
				// the show is over: no cell belongs to it any more (see winLinesHide)
				winShow.cells = new Set();
				winShow.id += 1;
			});
		}, Math.max(0, at - now));
	};

	// 12-21 (sixth review, Poor animations x3): each reel a line lights rings one glockenspiel note, a step up the
	// C major arpeggio per reel (the collaborator's Fang Frenzy ladder: a five-of-a-kind climbs a full octave and
	// a third, a three-of-a-kind stops on the fifth). One voice per symbol group, not per line; turbo keeps the
	// first and the last note; the idle replay is silent (its sounds never repeat, utils.ts).
	const HIT_LADDER = [0, 4, 7, 12, 16];
	let hitSounded = new Set<string>();
	let showSilent = false;
	const hitNote = (line: ActiveLine, reelIndex: number) => {
		if (showSilent) return;
		const reels = [...new Set(line.positions.filter((p) => p.row >= 1 && p.row <= BOARD_DIMENSIONS.y).map((p) => p.reel))].sort((a, b) => a - b);
		const step = reels.indexOf(reelIndex);
		if (step < 0) return;
		const key = `${line.group}:${step}`;
		if (hitSounded.has(key)) return;
		hitSounded.add(key);
		const last = step === reels.length - 1;
		if (isTurbo() && step !== 0 && !last) return;
		context.eventEmitter.broadcast({
			type: 'soundCue',
			name: 'meter_fill',
			volume: last ? 0.5 : 0.38,
			rate: 2 ** (HIT_LADDER[Math.min(step, HIT_LADDER.length - 1)] / 12),
		});
	};

	const onGrenadeReel = (line: ActiveLine, reelIndex: number) => {
		crossed[line.lineIndex] = Math.max(
			crossed[line.lineIndex] ?? 0,
			reelIndex / Math.max(1, line.points.length - 1),
		);
		animatePositions(line.positions.filter((p) => p.reel === reelIndex));
		hitNote(line, reelIndex);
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
		winLinesShow: async ({ wins, total, replay }) => {
			const generation = ++showGeneration;
			hitSounded = new Set();
			showSilent = !!replay;
			capTotal = total;
			animatedKeys = new Set();
			crossed = {};
			progress = {};
			fade.set(0, { duration: 0 });
			firstLitAt = Infinity;
			lastLitAt = -Infinity;

			// SPEC §2.1: all lines of one symbol grow together, left to right; a
			// second symbol's lines 0.3 s later. Turbo values from REF_TIMING.
			const growMs = turboPick(REF_TIMING.lines.grow) * 1000;
			timing = { entry: 30, travel: growMs, settle: 60, stagger: 0 };
			groupsShown = 0;
			scorePhase = 'base';
			const symbolOrder = [...new Set(wins.map((win) => win.symbol))];

			const built: ActiveLine[] = [];
			// every cell any line of this win pays on: a value plate never stands on one (12-03)
			const winKeys = new Set(wins.flatMap((win) => win.positions).map(cellKeyOf));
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
					// 12-03: the value is said where the line LEAVES the winning run — on the next cell along the line,
					// which is not part of this win — so it never covers the symbols it is about (v10 sat it on the
					// last winner's face). A five-of-a-kind has no such cell: its plate sits on the last card's lower
					// edge, below the symbol.
					plate: (() => {
						const cells = win.positions.filter((p) => p.row >= 1 && p.row <= BOARD_DIMENSIONS.y);
						const last = cells[cells.length - 1];
						if (!last) return undefined;
						// the first cell further along the line that no line of this win pays on, else the nearest such
						// cell in the last cell's own reel (stub scan, qa/review-1203/tools/plate_scan.py: plates over a
						// paying cell 89.5 % -> 0 % on boards with < 9 paying cells, 94.8 % -> 14 % on fuller ones)
						for (let r = last.reel + 1; r < paylineRows.length; r++) {
							if (!winKeys.has(cellKeyOf({ reel: r, row: paylineRows[r] + 1 }))) {
								return { x: symbolCenterX(r), y: symbolCenterYFromPayline(paylineRows[r]) };
							}
						}
						for (const d of [1, -1, 2, -2, 3, -3, 4, -4]) {
							const row = last.row + d;
							if (row >= 1 && row <= BOARD_DIMENSIONS.y && !winKeys.has(cellKeyOf({ reel: last.reel, row }))) {
								return { x: symbolCenterX(last.reel), y: (row - 0.5) * SYMBOL_SIZE };
							}
						}
						const lowest = SYMBOL_SIZE * BOARD_DIMENSIONS.y - PLATE.h / 2 - 2;
						return { x: symbolCenterX(last.reel), y: Math.min(lowest, (last.row - 0.5) * SYMBOL_SIZE + SYMBOL_SIZE * 0.34) };
					})(),
					delay: 0,
					travelMs: timing.travel,
					done: false,
					group: Math.max(0, symbolOrder.indexOf(win.symbol)),
				});
			});
			if (built.length === 0) return;
			// register the whole show up front (game/winShow.svelte.ts): the board dims everything else now,
			// each cell lights as the runner crosses its reel, and all of them let go together
			const showCells = wins
				.flatMap((win) => win.positions)
				.filter((p) => p.row >= 1 && p.row <= BOARD_DIMENSIONS.y);
			winShow.id += 1;
			winShow.cells = new Set(showCells.map(cellKeyOf));
			winShow.releaseAt = Infinity;
			winShow.holdUntil = 0;
			context.stateGame.winningCells = [...new Map(showCells.map((p) => [cellKeyOf(p), { reel: p.reel, row: p.row }])).values()];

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

			// Groups start 0.3 s apart; each line says its amount once it has
			// crossed (multiplied lines: raw amount, then xN, then the total).
			const nextMs = turboPick(REF_TIMING.lines.nextSymbol) * 1000;
			const holdMs = turboPick(REF_TIMING.lines.hold) * 1000;
			// the waits below, added up: lit cells may hop on the beat until then (SymbolWinAnim)
			winShow.holdUntil =
				performance.now() + nextMs * (symbolOrder.length - 1) + growMs + (built.some((line) => (line.multiplier ?? 1) > 1) ? holdMs * 0.4 : 0) + holdMs;
			for (let g = 0; g < symbolOrder.length; g++) {
				if (generation !== showGeneration) return;
				groupsShown = g + 1;
				if (g < symbolOrder.length - 1) await waitForTimeout(nextMs);
			}
			await waitForTimeout(growMs);
			if (generation !== showGeneration) return;
			// A multiplied line keeps its amount on its plate through this beat:
			// the multiplier is said once, on the expanded reel's own tag plate
			// (self-check 2026-11-14: a second dark "×2" tag under it read as a
			// duplicate).
			const multiplied = built.some((line) => (line.multiplier ?? 1) > 1);
			if (multiplied) {
				scorePhase = 'mult';
				await waitForTimeout(holdMs * 0.4);
				if (generation !== showGeneration) return;
			}
			scorePhase = 'total';
			await waitForTimeout(holdMs);

			// cancelled while the volley ran — do not touch the board
			if (generation !== showGeneration) return;

			// safety net: anything the runners missed (padding rows are skipped by
			// design) still gets its win animation before the round moves on
			animatePositions(wins.flatMap((win) => win.positions));
			scheduleRelease(generation);
		},
		winLinesHide: () => {
			showGeneration += 1;
			// a hard stop (a spin, a feature, the big-win screen): lit cells of the show let go now, and the show's
			// membership is dropped so a later, non-show win on one of these cells (the scatter celebration) keeps
			// its own hold instead of finding this show's past release time
			winShow.releaseAt = performance.now();
			winShow.cells = new Set();
			fade.set(0, { duration: 0 });
			show = false;
			capTotal = undefined;
			lines = [];
			crossed = {};
			cancelAnimationFrame(tickRaf);
		},
		winLinesClear: () => {
			showGeneration += 1;
			// like a hide (ResumeBet clears before resuming a round): lit cells of a show must not wait forever
			winShow.releaseAt = performance.now();
			winShow.cells = new Set();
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
		if (lineStyle === 'rope') return;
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
			const stroke = (w: number, color: number, alpha: number) => {
				g.moveTo(drawn[0].x, drawn[0].y);
				for (let i = 1; i < drawn.length; i++) g.lineTo(drawn[i].x, drawn[i].y);
				g.stroke({ width: w * width, color, alpha });
			};
			// scorch underlay: reads as a burn mark where the line crosses the
			// gold expanding-wild panel, and all but disappears over the dark board
			// glow, ink outline, the coloured stroke, a highlight down its middle
			stroke(26, line.color, 0.16);
			stroke(13, UI_COLORS.ink, 0.9);
			stroke(7.5, line.color, 1);
			stroke(2.4, 0xffffff, 0.55);
		}
	};
</script>

{#if show && lines.length > 0}
	<BoardContainer>
		<Container zIndex={10} alpha={1 - fade.current}>
			<Graphics draw={drawTrails} />
			{#if lineStyle === 'rope'}
				{#each visibleLines as line (`r${line.lineIndex}`)}
					<WinRope
						points={line.points}
						color={line.color}
						progress={line.done ? 1 : (progress[line.lineIndex] ?? 0)}
						thickness={lines.length >= 6 ? 15 : 19}
						textureKey={LINE_TEXTURE}
					/>
				{/each}
			{/if}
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
					onprogress={(p) => (progress[line.lineIndex] = p)}
					oncomplete={() => {
						line.done = true;
						line.doneAt = performance.now();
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
				line. The amount already includes any expanded reel's multiplier,
				which is shown once, on that reel's own tag plate. A capped board
				shows no per-line amounts, only the one total below.
			-->
			{#each visibleLines.filter((line) => line.win && line.plate && line.done) as line (`v${line.lineIndex}`)}
				{@const age = tick >= 0 ? (performance.now() - (line.doneAt ?? 0)) / 1000 : 0}
				{@const top = line.lineIndex === topLine}
				{@const pop = age < 0.28 ? 1 + (top ? 0.62 : 0.45) * Math.sin((age / 0.28) * Math.PI) * (1 - age / 0.28) : 1}
				{@const flareU = Math.min(1, age / 0.75)}
				{#if top && flareU < 1}
					<Sprite
						key="hhWinBurst"
						anchor={0.5}
						x={line.plate!.x}
						y={line.plate!.y}
						zIndex={19}
						width={PLATE.w * (1.3 + 1.1 * (1 - (1 - flareU) ** 3))}
						height={PLATE.w * (1.3 + 1.1 * (1 - (1 - flareU) ** 3))}
						rotation={age * 1.4}
						alpha={(1 - flareU) ** 1.3}
					/>
				{/if}
				<!-- the painted hanging tag (hud/tag_plate.png), popped in, ink figures -->
				<Container x={line.plate!.x} y={line.plate!.y} zIndex={20} scale={Math.min(1, age / 0.08) * pop}>
					<Sprite key="bbTagPlate" anchor={0.5} width={PLATE.w} height={PLATE.h} />
					<GoldText
						variant="ink"
						text={bookEventAmountToCurrencyString(line.win!)}
						fontSize={24}
						maxWidth={PLATE.w - 34}
						y={1}
					/>
				</Container>
			{/each}
			<!-- a capped board (H16): no per-line amounts, one total = the capped win -->
			{#if capTotal !== undefined && scorePhase === 'total'}
				<Container x={(SYMBOL_WIDTH * BOARD_DIMENSIONS.x) / 2 + SYMBOL_WIDTH * (REEL_PADDING - 0.5)} y={(SYMBOL_SIZE * BOARD_DIMENSIONS.y) / 2} zIndex={30}>
					<!-- 12-03 (D8): the painted amount plate (hud/amount_plate.png), not a code-drawn rounded rect -->
					<NineSlice key="hhAmountPlate" x={-TOTAL_PLATE.w / 2} y={-TOTAL_PLATE.h / 2} width={TOTAL_PLATE.w} height={TOTAL_PLATE.h} slice={44} k={TOTAL_PLATE.h / 111} />
					<GoldText text={bookEventAmountToCurrencyString(capTotal)} fontSize={52} maxWidth={TOTAL_PLATE.w - 28} y={0} />
				</Container>
			{/if}
		</Container>
	</BoardContainer>
{/if}
