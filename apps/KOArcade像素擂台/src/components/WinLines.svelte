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
	import { turboPick } from '../game/timeScale';
	import { waitForTimeout } from 'utils-shared/wait';

	import BoardContainer from './BoardContainer.svelte';
	import WinLineRunner from './WinLineRunner.svelte';
	import GoldText from './GoldText.svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, SYMBOL_WIDTH, REEL_PADDING, BOARD_DIMENSIONS } from '../game/constants';
	import config from '../game/config';
	import { REF_TIMING } from '../game/refTiming';
	import { stateBet } from 'state-shared';
	import { heroPick } from '../game/heroPick.svelte';
	import { musicClock } from '../game/musicClock';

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
		/** reels whose cell on this line paid (the strike bursts there) */
		hits: number[];
		/** the first line of its symbol group: only it speaks, so ten lines do not ring ten times */
		voiced: boolean;
	};

	// volley timings — every winning line runs at once, staggered just enough
	// that the eye can separate them
	const NORMAL = { entry: 80, travel: 540, settle: 140, stagger: 28 };
	const FAST = { entry: 30, travel: 210, settle: 60, stagger: 12 };
	const HOLD_AFTER_MS = 220;

	// The value plate. Sized against the 118px cell: wide enough for a five-digit
	// currency string at 26px, short enough to leave the symbol underneath
	// readable, since the point is to label that symbol rather than cover it.
	// Hero Squad's hanging tag (ui/tag_plate, 384x132)
	const PLATE = { w: 146, h: 50, r: 10 };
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
	/** 12-12: ms per reel the strike crosses, a 16th note of the playing BGM (Turbo: the Turbo grow / 4) */
	let hopMs = $state(110);
	/** the idle replay of the last win runs silent */
	let voiced = $state(true);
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
		// 12-12 (音效對拍): the strike hits each paying cell on a 16th of the music, each a scale step higher
		if (voiced && line.voiced && line.hits.includes(reelIndex)) {
			context.eventEmitter.broadcast({
				type: 'soundCue',
				name: `line_hit_${heroPick.hero}`,
				volume: 0.7,
				rate: musicClock.stepRate(line.hits.indexOf(reelIndex)),
			});
		}
		crossed[line.lineIndex] = Math.max(
			crossed[line.lineIndex] ?? 0,
			reelIndex / Math.max(1, line.points.length - 1),
		);
		animatePositions(line.positions.filter((p) => p.reel === reelIndex));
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
			voiced = !replay;
			// 12-12: start on the music's next 16th (at most a 16th late; no wait in Turbo or with the music off)
			const turbo = stateBet.isTurbo;
			hopMs = turbo ? (turboPick(REF_TIMING.lines.grow) * 1000) / 4 : (musicClock.beat() * 1000) / 4;
			if (!turbo && !replay) {
				const lead = musicClock.untilNext(4);
				if (lead > 0) await waitForTimeout(lead * 1000);
				if (generation !== showGeneration) return;
			}
			capTotal = total;
			animatedKeys = new Set();
			crossed = {};
			// SPEC §2.1: all lines of one symbol grow together, left to right; a
			// second symbol's lines 0.3 s later. Turbo values from REF_TIMING.
			const growMs = hopMs * (BOARD_DIMENSIONS.x - 1) + 120;
			timing = { entry: 30, travel: growMs, settle: 60, stagger: 0 };
			groupsShown = 0;
			scorePhase = 'base';
			const symbolOrder = [...new Set(wins.map((win) => win.symbol))];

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
					hits: [...new Set(win.positions.filter((p) => p.row >= 1 && p.row <= BOARD_DIMENSIONS.y).map((p) => p.reel))].sort((a, b) => a - b),
					voiced: !built.some((other) => other.group === Math.max(0, symbolOrder.indexOf(win.symbol))),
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

			// Groups start 0.3 s apart; each line says its amount once it has
			// crossed (multiplied lines: raw amount, then xN, then the total).
			// the next symbol's lines come in an eighth note later (Turbo: the Turbo gap)
			const nextMs = turbo ? turboPick(REF_TIMING.lines.nextSymbol) * 1000 : (musicClock.beat() * 1000) / 2;
			const holdMs = turboPick(REF_TIMING.lines.hold) * 1000;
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
		},
		winLinesHide: () => {
			showGeneration += 1;
			show = false;
			capTotal = undefined;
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
			// 12-19 KO: a thinner rail, and over it pixel chevrons (an arcade "GO →" track) marching along the line
			// in the line's colour, in whole steps; they appear in the fist's wake and keep marching while it shows
			stroke(lines.length >= 4 ? 6 : 8, UI_COLORS.ink, 0.92);
			stroke(lines.length >= 4 ? 2.5 : 3.5, line.color, 0.9);
			drawChevrons(g, drawn, line.color, width);
		}
	};

	// 12-19 上機回饋: with many lines (wilds) the chevrons crowded the board — smaller, and smaller still and fewer
	// when four or more lines run at once
	const CHEVRON_GAP = SYMBOL_WIDTH * 0.3;
	const drawChevrons = (g: PixiGraphics, pts: Point[], color: number, width: number) => {
		// march: one chevron gap every 0.36 s, in four whole steps (pixel art moves in steps, never glides)
		const phase = (Math.floor(((performance.now() / 360) % 1) * 4) / 4) * CHEVRON_GAP;
		const many = lines.length >= 4;
		const gap = many ? CHEVRON_GAP * 1.6 : CHEVRON_GAP;
		const size = SYMBOL_WIDTH * (many ? 0.035 : 0.05) * width;
		let carried = gap - (phase / CHEVRON_GAP) * gap;
		for (let i = 1; i < pts.length; i++) {
			const a = pts[i - 1];
			const b = pts[i];
			const len = Math.hypot(b.x - a.x, b.y - a.y);
			if (len < 1) continue;
			const ux = (b.x - a.x) / len;
			const uy = (b.y - a.y) / len;
			let d = carried;
			while (d <= len) {
				const cx = a.x + ux * d;
				const cy = a.y + uy * d;
				// a ">" made of two thick strokes: tip ahead, arms back and out
				const tipX = cx + ux * size;
				const tipY = cy + uy * size;
				const backX = cx - ux * size;
				const backY = cy - uy * size;
				const nx = -uy * size * 1.1;
				const ny = ux * size * 1.1;
				for (const [w, c] of [[size * 0.95, UI_COLORS.ink], [size * 0.5, color]] as const) {
					g.moveTo(backX + nx, backY + ny).lineTo(tipX, tipY).lineTo(backX - nx, backY - ny);
					g.stroke({ width: w, color: c, alpha: 1, join: 'miter', cap: 'square' });
				}
				d += gap;
			}
			carried = d - len;
		}
	};
</script>

{#if show && lines.length > 0}
	<BoardContainer>
		<Container zIndex={10}>
			<Graphics draw={drawTrails} />
			{#each visibleLines as line (line.lineIndex)}
				<WinLineRunner
					points={line.points}
					color={line.color}
					hero={heroPick.hero}
					delay={line.delay}
					scale={lineScale}
					{hopMs}
					hits={line.hits}
					combo={voiced && line.voiced}
					settleMs={timing.settle}
					onreel={(reelIndex) => onGrenadeReel(line, reelIndex)}
					oncomplete={() => {
						// the lead line's arrival is the score's payoff: the hero's finishing note with the line chime
						if (voiced && line.voiced && !line.done) {
							context.eventEmitter.broadcast({ type: 'soundCue', name: `line_end_${heroPick.hero}`, volume: 0.75 });
							// 12-19 KO: a 4- or 5-hit combo lands with the whole board shaking
							if (line.hits.length >= 4) context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: line.hits.length >= 5 ? 1.2 : 0.8 });
							context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_winlevel_small' });
						}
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
			<!-- 12-19 上機回饋: three lines and more say no per-line amounts (the plates piled up over the board); the
			     WIN readout in the bar carries the total -->
			{#each lines.length >= 3 ? [] : visibleLines.filter((line) => line.win && line.plate && line.done) as line (`v${line.lineIndex}`)}
				{@const age = tick >= 0 ? (performance.now() - (line.doneAt ?? 0)) / 1000 : 0}
				{@const pop = age < 0.28 ? 1 + 0.45 * Math.sin((age / 0.28) * Math.PI) * (1 - age / 0.28) : 1}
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
