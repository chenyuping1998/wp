<script lang="ts" module>
	export type EmitterEventWinLines =
		/** `thrown`: the base game's own volley, started by the inmate's throw */
		| { type: 'winLinesShow'; wins: WinLineData[]; fast?: boolean; thrown?: LineThrow }
		| { type: 'winLinesHide' }
		| { type: 'winLinesClear' };

	import type { LineThrow } from '../game/castThrow';

	export type WinLineData = {
		lineIndex: number;
		positions: { reel: number; row: number }[];
		symbolCount: number;
		/** book units (100 = 1x bet), already multiplied by any Neon Frames */
		win?: number;
		/** the Frame multiplier that applied to this line, 1 when none did */
		multiplier?: number;
	};
</script>

<script lang="ts">
	import { Graphics, Container } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { stateBet } from 'state-shared';
	import { waitForTimeout } from 'utils-shared/wait';

	import BoardContainer from './BoardContainer.svelte';
	import WinLineRunner from './WinLineRunner.svelte';
	import LineHits, { type LineHit } from './LineHits.svelte';
	import GoldText from './GoldText.svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, REEL_PADDING, BOARD_DIMENSIONS } from '../game/constants';
	import config from '../game/config';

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
	const LINE_COLORS = [
		0xd6d8d8, 0xb8c7cf, 0xb8ad95, 0x8e9499, 0x76513b,
		0xa8323c, 0xc85a4a, 0xe0a07a, 0xfff3d0, 0x9aa0a6,
		0xc3cbd1, 0xd8b24a, 0xefc978, 0xbf7a3c, 0x8f9a7e,
		0xdcc9a0, 0xa67c52, 0xf0d9a8,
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
		multiplier?: number;
		plate?: Point;
		/** when its runner landed (performance.now) */
		doneAt?: number;
		/** its turn among the lines that end on the same cell, and how many share it */
		turn?: number;
		turns?: number;
	};

	// volley timings — every winning line runs at once, staggered just enough
	// that the eye can separate them
	const NORMAL = { entry: 80, flight: 200, travel: 540, settle: 140, stagger: 28, back: 130 };
	const FAST = { entry: 30, flight: 110, travel: 210, settle: 60, stagger: 12, back: 115 };
	const HOLD_AFTER_MS = 220;

	// Hard Time 2026-11-12: ported from Turf War (Stone 「節奏全部學 turf」).
	// The value (2026-11-06, Stone: 「連線跳小數字在盤面上有點雜亂看不清楚尤其是很
	// 多條線的時候 參考催眠猴淡出」). Was a white-rimmed sticker plate per line,
	// fanned into a column per reel, shown all at once for ~0.3 s: with many lines
	// the board flashed a stack of plates nobody could read. Now as Hypno Monkey
	// says a win: a plain number on the line's last cell over a soft shadow,
	// fading in as the runner lands, holding, fading out. Lines that end on the
	// same cell take turns there instead of stacking, so every line's own value is
	// still said (Deadwood review 2026-10-04) and only one number is ever in a cell.
	const VALUE = { size: Math.round(SYMBOL_SIZE * 0.3), maxW: SYMBOL_SIZE * 0.96 };
	const FADE_IN = 120;
	const FADE_OUT = 180;
	// ONE number on the board at a time (2026-11-07, Stone: 「這些數字太亂了」 —
	// four cells each showing their own value at once, three of them down the
	// wild reel). The lines take turns board-wide, biggest win first; a turn is
	// at most TURN and the volley's values fit in MAX_TOTAL, so with many lines
	// only the biggest are said here and the idle replay (utils.ts) walks every
	// line's own value one by one afterwards.
	const TURN = { normal: 650, fast: 380 };
	const MIN_TURN = { normal: 480, fast: 260 };
	const MAX_TOTAL = { normal: 2900, fast: 1300 };
	// how long the last values stay up once every runner has landed: the volley's
	// own 220 ms hold ended before a number could be read
	const VALUE_HOLD = { normal: 650, fast: 320 };
	const smooth = (t: number) => {
		const c = Math.min(1, Math.max(0, t));
		return c * c * (3 - 2 * c);
	};

	let lines = $state<ActiveLine[]>([]);
	let show = $state(false);
	// debug bookkeeping for __HM_LINES__ (see stateGame.debugWinLineCount)
	$effect(() => {
		context.stateGame.debugWinLineCount = show ? lines.length : 0;
	});
	let timing = $state(NORMAL);
	let thrown = $state.raw<LineThrow | undefined>(undefined);
	// thrown from a hand, a line starts with the flight across the board
	const entryMs = $derived(thrown?.from ? timing.flight : timing.entry);
	let hits = $state.raw<LineHit[]>([]);
	// tick forces the trail Graphics to redraw while the runners move
	let tick = $state(0);
	let now = $state(0);
	let tickRaf = 0;
	// when the values start to go, and how long a turn on a shared cell lasts
	let fadeOutAt = $state(Infinity);
	let turnMs = $state(TURN.normal);
	// crossing progress per line, 0..1, mirrors each grenade's travel
	let crossed = $state<Record<number, number>>({});

	const lineScale = $derived(lines.length >= 6 ? 0.7 : 1);

	// Symbol centre X: same formula as getSymbolX in utils.ts
	const symbolCenterX = (reel: number) => SYMBOL_SIZE * (reel + REEL_PADDING);
	// Payline rows (0..4) map to padded array indices (1..5)
	const symbolCenterYFromPayline = (paylineRow: number) =>
		-SYMBOL_SIZE + (paylineRow + 1 + 0.5) * SYMBOL_SIZE;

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
				!animatedKeys.has(posKey(p)) &&
				// A reel taken over by an expanded wild is presented as ONE panel.
				// Animating the individual W symbols hidden underneath made them
				// scale up out from behind the takeover plate, so the reel read as
				// two stacked layers and the win looked like it came from the
				// symbols below rather than the wild itself. ExpandingWilds reacts
				// to winLinesShow for these reels instead.
				!context.stateGame.stickyWildReels.includes(p.reel),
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
		if (thrown) strike(line, cells, thrown.who);
		animatePositions(cells);
	};

	// Each paying cell is struck once, however many lines share it; the line the
	// throw was for sounds a note there, one step up the scale per cell.
	const strike = (line: ActiveLine, cells: { reel: number; row: number }[], who: LineThrow['who']) => {
		for (const p of cells) {
			if (p.row < 1 || p.row > BOARD_DIMENSIONS.y) continue;
			if (line === lines[0]) context.eventEmitter.broadcast({ type: 'soundLineHit', who, step: leadHits++ });
			const id = `${showGeneration}:${posKey(p)}`;
			if (hits.some((hit) => hit.id === id)) continue;
			hits = [...hits, { id, who, x: symbolCenterX(p.reel), y: symbolCenterYFromPayline(p.row - 1), at: performance.now(), seed: p.reel * 5 + p.row }];
		}
	};
	let leadHits = 0;

	const startTicker = () => {
		cancelAnimationFrame(tickRaf);
		const step = (t: number) => {
			tick++;
			now = t;
			if (show) tickRaf = requestAnimationFrame(step);
		};
		tickRaf = requestAnimationFrame(step);
	};

	context.eventEmitter.subscribeOnMount({
		winLinesShow: async ({ wins: asked, fast, thrown: launch }) => {
			const generation = ++showGeneration;
			thrown = launch;
			hits = [];
			leadHits = 0;
			// the throw is for the longest line, the best paid of those
			const wins = launch
				? [...asked].sort((a, b) => b.symbolCount - a.symbolCount || (b.win ?? 0) - (a.win ?? 0))
				: asked;
			animatedKeys = new Set();
			crossed = {};
			timing = fast || stateBet.isTurbo ? FAST : NORMAL;

			const built: ActiveLine[] = [];
			wins.forEach((win, index) => {
				const paylineRows: readonly number[] = (config.paylines as Readonly<Record<string, readonly number[]>>)[
					String(win.lineIndex)
				];
				if (!paylineRows) return;
				built.push({
					lineIndex: win.lineIndex,
					color: LINE_COLORS[(win.lineIndex - 1) % LINE_COLORS.length],
					points: paylineRows.map((row, reel) => ({
						x: symbolCenterX(reel),
						y: symbolCenterYFromPayline(row),
					})),
					positions: win.positions,
					win: win.win,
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
							y: symbolCenterYFromPayline(last.row - 1) - SYMBOL_SIZE * 0.3,
						};
					})(),
					// stagger drifts a little and each grenade rolls at its own pace
					delay: index * timing.stagger * jitter(win.lineIndex, 0.35),
					// the lead one of a throw keeps exact time: a spoon has to be back
					// in the hand when the figure closes it (its clip's own second)
					travelMs: timing.travel * (launch && index === 0 ? 1 : jitter(win.lineIndex + 7, 0.08)),
					done: false,
				});
			});
			if (built.length === 0) return;

			// Lines that end on the same cell would put their values exactly on top
			// of one another, so three paying lines read as one. Stake review of
			// Deadwood Express, 2026-10-04: "When multiple paylines cross each other,
			// only one winning payline is visually displayed, even though multiple
			// payline wins are included in the final payout." They take turns on
			// that cell, in line order, each shown alone.
			// Since 2026-11-07 every line takes its turn board-wide, not per cell.
			const isFast = timing === FAST;
			const valued = built.filter((line) => line.plate && line.win).sort((a, b) => b.win! - a.win!);
			const total = isFast ? MAX_TOTAL.fast : MAX_TOTAL.normal;
			turnMs = Math.max(
				isFast ? MIN_TURN.fast : MIN_TURN.normal,
				Math.min(isFast ? TURN.fast : TURN.normal, total / Math.max(1, valued.length)),
			);
			const said = valued.slice(0, Math.max(1, Math.floor(total / turnMs)));
			said.forEach((line, i) => {
				line.turn = i;
				line.turns = said.length;
			});
			const extraMs = said.length > 0 ? (said.length - 1) * turnMs + (isFast ? VALUE_HOLD.fast : VALUE_HOLD.normal) : 0;
			fadeOutAt = Infinity;

			lines = built;
			show = true;
			context.eventEmitter.broadcast({ type: 'boardShow' });
			startTicker();

			const volleyMs = Math.max(
				...built.map((line) => line.delay + entryMs + line.travelMs + timing.settle),
			);
			await waitForTimeout(volleyMs + HOLD_AFTER_MS + extraMs);
			// cancelled while the volley ran — do not touch the board
			if (generation !== showGeneration) return;
			// the last values fade out rather than vanish with the lines
			fadeOutAt = performance.now();
			await waitForTimeout(FADE_OUT);
			if (generation !== showGeneration) return;

			// safety net: anything the runners missed (padding rows are skipped by
			// design) still gets its win animation before the round moves on
			animatePositions(wins.flatMap((win) => win.positions));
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
		const width = lines.length >= 6 ? 0.72 : 1;
		for (const line of lines) {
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
			stroke(11, 0x1a1206, 0.5);
			stroke(7, line.color, 0.22);
			stroke(3, line.color, 0.95);
			stroke(1.2, 0xffffff, 0.5);
		}
	};
</script>

{#if show && lines.length > 0}
	<BoardContainer>
		<Container zIndex={10}>
			<Graphics draw={drawTrails} />
			{#each lines as line, index (line.lineIndex)}
				<WinLineRunner
					points={line.points}
					color={line.color}
					delay={line.delay}
					scale={lineScale}
					{entryMs}
					{thrown}
					lead={index === 0}
					returnMs={thrown?.who === 'digger' ? timing.back : 0}
					travelMs={line.travelMs}
					settleMs={timing.settle}
					onreel={(reelIndex) => onGrenadeReel(line, reelIndex)}
					oncomplete={() => {
						line.doneAt = performance.now();
						line.done = true;
						crossed[line.lineIndex] = 1;
						if (thrown && index === 0) context.eventEmitter.broadcast({ type: 'soundLineEnd', who: thrown.who });
					}}
				/>
			{/each}
			{#if thrown}<LineHits {hits} {now} />{/if}
			<!--
				What the line actually paid, said on the board: on its last winning
				cell, once its runner has crossed, with the Frame multiplier when one
				applied (the one number a player cannot derive from the pay table).
				One number on the board at a time, biggest first (see TURN above),
				once every runner has landed; each fades out before the next fades in.
			-->
			{#each lines.every((line) => line.done) ? lines.filter((line) => line.win && line.plate && line.turn !== undefined) : [] as line (`v${line.lineIndex}`)}
				{@const allDone = Math.max(...lines.map((other) => other.doneAt ?? 0))}
				{@const from = allDone + (line.turn ?? 0) * turnMs}
				{@const last = (line.turn ?? 0) >= (line.turns ?? 1) - 1}
				{@const until = last ? fadeOutAt : from + turnMs - FADE_OUT}
				{@const alpha = smooth((now - from) / FADE_IN) * (1 - smooth((now - until) / FADE_OUT))}
				{#if alpha > 0.01}
					<Container x={line.plate!.x} y={line.plate!.y} alpha={alpha} zIndex={20}>
						<Graphics
							draw={(g) => {
								g.clear();
								// a soft ink shadow, no rim: lifts the digits off the symbol art
								const h = (line.multiplier ?? 1) > 1 ? VALUE.size * 1.9 : VALUE.size * 1.25;
								g.roundRect(-VALUE.maxW / 2, -h / 2, VALUE.maxW, h, h / 2);
								g.fill({ color: 0x0b0c0e, alpha: 0.5 });
							}}
						/>
						<GoldText
							text={bookEventAmountToCurrencyString(line.win!)}
							fontSize={VALUE.size}
							maxWidth={VALUE.maxW - 10}
							y={(line.multiplier ?? 1) > 1 ? -VALUE.size * 0.38 : 0}
						/>
						{#if (line.multiplier ?? 1) > 1}
							<GoldText
								text={`x${line.multiplier}`}
								fontSize={Math.round(VALUE.size * 0.72)}
								maxWidth={VALUE.maxW - 20}
								y={VALUE.size * 0.5}
							/>
						{/if}
					</Container>
				{/if}
			{/each}
		</Container>
	</BoardContainer>
{/if}
