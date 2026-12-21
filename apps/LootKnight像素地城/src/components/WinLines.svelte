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
	import { featuredSymbolWin } from '../game/symbolFrameAct';
	import { UI_COLORS } from '../game/palette';
	import { Graphics, Container, Sprite, BaseSprite, getContextApp, getContextParent } from 'pixi-svelte';
	import type { Graphics as PixiGraphics, Texture } from 'pixi.js';
	import { turboPick } from '../game/timeScale';
	import { waitForTimeout } from 'utils-shared/wait';

	import BoardContainer from './BoardContainer.svelte';
	import WinLineRunner from './WinLineRunner.svelte';
	import ParentRef from './ParentRef.svelte';
	import type { Container as PixiContainer } from 'pixi.js';
	import GoldText from './GoldText.svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, SYMBOL_WIDTH, REEL_PADDING, BOARD_ART_DOT, BOARD_DIMENSIONS } from '../game/constants';
	import { REF_TIMING } from '../game/refTiming';

	const context = getContext();
	const app = getContextApp();
	const parent = getContextParent().parent;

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
	let timing = $state({ entry: 36, travel: 450, settle: 75 });
	let bank = $state<{ from: Point; to: Point; at: number; ms: number; amount: number }>();
	// tick forces the trail Graphics to redraw while the runners move
	let tick = $state(0);
	let tickRaf = 0;
	let finishVolley: (() => void) | undefined;
	// crossing progress per line, 0..1, mirrors each grenade's travel
	let crossed = $state<Record<number, number>>({});

	// 12-19 (使用者：火把效果不好，「改成類似英雄小隊那樣的劍氣，然後得分時連線搭配角色揮劍」): Hero Squad's knight
	// strike runs each line — the sword crescent (fx/line/proj_knight) flies along it, three afterimages tinted to
	// the line behind it, and each winning cell bursts with the knight's hit (fx/line/hit_knight, half size) and a
	// cut (line_hit_sword). The volley launches on the board knight's sword swing (PixelFigure cast_swing).
	const ART = BOARD_ART_DOT;
	const SLASH_SIZE = 0.95;
	const GHOSTS = 3;
	const GHOST_STEP = 34;
	const HIT_FPS = 24;
	const fxSheet = (key: string): Texture[] => {
		const list = ((app.stateApp.loadedAssets ?? {}) as Record<string, unknown>)[key];
		return Array.isArray(list) ? (list as Texture[]) : [];
	};
	const slashFrames = $derived(fxSheet('lkLineSlash'));
	const hitFrames = $derived(fxSheet('lkLineHit'));
	/** the crescent opens once and holds its widest drawing (Hero Squad frameAt, knight) */
	const slashAt = (ms: number) => (slashFrames.length ? slashFrames[Math.min(slashFrames.length - 1, Math.min(2, Math.floor((Math.max(0, ms) / 1000) * 15)))] : null);
	let sparks = $state<{ x: number; y: number; at: number }[]>([]);
	/** the lines' own container (BoardContainer's), to bring the knight's hand into board coordinates */
	let linesNode: PixiContainer | undefined;
	/** 12-19 the crescent's flight from the knight's sword hand to each first-group line's first cell */
	let lead = $state<{ from: Point; at: number; ms: number } | undefined>(undefined);
	let reachedCells: Record<number, number> = {};
	/** 12-19 when each line's runner started (its progress is linear in time, WinLineRunner) */
	let runStart: Record<number, number> = {};
	/**
	 * Where a line's crescent is at `time` — one continuous flight: out of the knight's hand to the line's first cell
	 * (first group, `lead`), then along the line at the same speed. Afterimages and heading read the same function a
	 * few ms back, so they never jump (the 12-19 note: 「劍氣也不順暢」).
	 */
	const flightAt = (line: ActiveLine, time: number): Point | null => {
		const first = line.points[0];
		const fromHand = lead && line.group === 0 ? lead : undefined;
		if (fromHand && time < fromHand.at) return null;
		if (fromHand && time < fromHand.at + fromHand.ms) {
			const u = (time - fromHand.at) / fromHand.ms;
			return { x: fromHand.from.x + (first.x - fromHand.from.x) * u, y: fromHand.from.y + (first.y - fromHand.from.y) * u };
		}
		const start = runStart[line.lineIndex];
		if (start === undefined) return fromHand ? first : null;
		if (time < start) return fromHand ? first : null;
		return pathAt(line.points, Math.min(1, (time - start) / line.travelMs)).at(-1)!;
	};
	const flightAge = (line: ActiveLine, time: number) => {
		const fromHand = lead && line.group === 0 ? lead : undefined;
		return time - (fromHand ? fromHand.at : (runStart[line.lineIndex] ?? time));
	};
	const lineLength = (points: Point[]) => points.slice(1).reduce((sum, p, i) => sum + Math.hypot(p.x - points[i].x, p.y - points[i].y), 0);
	const reachCells = (line: ActiveLine, reached: number, leadLine: boolean) => {
		const from = (reachedCells[line.lineIndex] ?? -1) + 1;
		if (reached < from) return;
		reachedCells[line.lineIndex] = reached;
		const now = performance.now();
		for (let i = from; i <= reached; i++) {
			const p = line.points[i];
			if (!p) continue;
			sparks.push({ x: p.x, y: p.y, at: now });
			// one cut per cell from the lead line of the group only (four lines must not stack four)
			if (leadLine) context.eventEmitter.broadcast({ type: 'soundCue', name: 'line_hit_sword', volume: 0.55, delay: 0, rate: 1 + 0.04 * i });
		}
	};


	// Symbol centre X: same formula as getSymbolX in utils.ts
	const symbolCenterX = (reel: number) => SYMBOL_WIDTH * (reel + REEL_PADDING);
	// Payline rows (0..4) map to padded array indices (1..5)
	const symbolCenterY = (row: number) => (row - 0.5) * SYMBOL_SIZE;

	// ── symbols light up in the grenade's wake ────────────────────────────────
	// A position may sit on several winning lines; animating the same one twice
	// re-assigns symbolState='win' without retriggering the effect and the game
	// would hang waiting for a completion that never fires. Dedupe per volley.
	let animatedKeys = new Set<string>();
	let featuredWins: Promise<unknown>[] = [];
	let showPaidFx = false;
	const posKey = (p: { reel: number; row: number }) => `${p.reel},${p.row}`;

	// Bumped by every show, hide and clear. winLinesShow awaits the whole volley
	// before running its safety-net animation, so without this that trailing call
	// still fires after the volley has been cancelled — and since the idle replay
	// can be interrupted mid-volley by the player spinning, it would scatter win
	// animations across a board that is already spinning again.
	let showGeneration = $state(0);

	const animatePositions = (positions: { reel: number; row: number }[]) => {
		const fresh = positions.filter((position) => {
			const key = posKey(position);
			if (position.row < 1 || position.row > BOARD_DIMENSIONS.y || animatedKeys.has(key)) return false;
			animatedKeys.add(key);
			return true;
		});
		if (fresh.length === 0) return;
		context.stateGame.winningCells = [...context.stateGame.winningCells, ...fresh];
		if (showPaidFx) context.stateGame.paidLineFxCells = [...context.stateGame.paidLineFxCells, ...fresh];
		const event = { type: 'boardWithAnimateSymbols' as const, symbolPositions: fresh, preserveFocus: true };
		const hasFeature = fresh.some(({ reel, row }) =>
			featuredSymbolWin(context.stateGame.board[reel]?.reelState.symbols[row]?.rawSymbol.name ?? ''),
		);
		if (hasFeature) featuredWins.push(context.eventEmitter.broadcastAsync(event));
		else context.eventEmitter.broadcast(event);
	};

	const bankTotal = (from: Point, amount: number, ms: number) => {
		const target = app.stateApp.pixiApplication?.stage.getChildByLabel('lk-win-target', true);
		if (!target) return;
		const hud = parent.toLocal(target.getGlobalPosition());
		const b = context.stateGameDerived.boardLayout();
		bank = {
			from,
			to: { x: (hud.x - b.x) / b.scale + b.pivot.x, y: (hud.y - b.y) / b.scale + b.pivot.y },
			at: performance.now(), ms, amount,
		};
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
			showPaidFx = !replay;
			context.stateGame.paidLineFxCells = [];
			finishVolley?.();
			finishVolley = undefined;
			capTotal = total;
			bank = undefined;
			context.stateGame.winningCells = [];
			animatedKeys = new Set();
			featuredWins = [];
			crossed = {};
			sparks = [];
			reachedCells = {};
			runStart = {};
			lead = undefined;
			// SPEC §2.1: all lines of one symbol grow together, left to right; a
			// second symbol's lines 0.3 s later. Turbo values from REF_TIMING.
			const growMs = turboPick(REF_TIMING.lines.grow) * 1000;
			timing = { entry: turboPick({ normal: 36, turbo: 24 }), travel: growMs, settle: turboPick({ normal: 75, turbo: 38 }) };
			groupsShown = 0;
			scorePhase = 'base';
			const symbolOrder = [...new Set(wins.map((win) => win.symbol))];

			const built: ActiveLine[] = [];
			for (const win of wins) {
				const positions = win.positions.filter((p) => p.row >= 1 && p.row <= BOARD_DIMENSIONS.y)
					.sort((a, b) => a.reel - b.reel);
				const last = positions.at(-1);
				if (!last) continue;
				built.push({
					lineIndex: win.lineIndex,
					color: LINE_COLORS[win.lineIndex % LINE_COLORS.length],
					points: positions.map((p) => ({ x: symbolCenterX(p.reel), y: symbolCenterY(p.row) })),
					positions,
					win: win.win,
					winWithoutMult: win.winWithoutMult ?? win.win,
					multiplier: win.multiplier,
					plate: { x: symbolCenterX(last.reel), y: symbolCenterY(last.row) - SYMBOL_SIZE * 0.3 },
					travelMs: timing.travel,
					done: false,
					group: Math.max(0, symbolOrder.indexOf(win.symbol)),
				});
			}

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
			const volleyFinished = new Promise<void>((resolve) => (finishVolley = resolve));
			context.eventEmitter.broadcast({ type: 'boardShow' });
			startTicker();

			// Groups start 0.3 s apart; each line says its amount once it has
			// crossed (multiplied lines: raw amount, then xN, then the total).
			const nextMs = turboPick(REF_TIMING.lines.nextSymbol) * 1000;
			const holdMs = turboPick(REF_TIMING.lines.hold) * 1000;
			// 12-19 launch on the knight's swing (cued with the lines; ~0.75 s in at the slower cast rate), at most 1.2 s
			if (context.stateGame.lineSwingPending && !replay) {
				const asked = performance.now();
				const since = context.stateGame.knightSwingAt;
				while (context.stateGame.knightSwingAt === since && performance.now() - asked < 1200) {
					await waitForTimeout(16);
					if (generation !== showGeneration) return;
				}
				const hand = context.stateGame.knightSwingAt !== since ? context.stateGame.knightSwingFrom : null;
				if (hand && linesNode) {
					// the crescent leaves the sword and crosses to the board; the lines start where it lands
					// at the lines' own speed, so the crescent does not slow down or jump where it reaches the board
					const from = linesNode.toLocal(hand);
					const firsts = built.filter((line) => line.group === 0);
					const speed = Math.max(...firsts.map((line) => lineLength(line.points) / Math.max(1, line.travelMs)), 0.4);
					const far = Math.max(...firsts.map((line) => Math.hypot(line.points[0].x - from.x, line.points[0].y - from.y)), 0);
					const ms = Math.min(320, Math.max(140, far / speed));
					lead = { from, at: performance.now(), ms };
					timing = { ...timing, entry: 0 };
					context.eventEmitter.broadcast({ type: 'soundCue', name: 'sword_draw', volume: 0.35, delay: 0, rate: 1.2 });
					await waitForTimeout(ms);
					if (generation !== showGeneration) return;
				}
			}
			context.stateGame.lineSwingPending = false;
			for (let g = 0; g < symbolOrder.length; g++) {
				if (generation !== showGeneration) return;
				groupsShown = g + 1;
				if (g < symbolOrder.length - 1) await waitForTimeout(nextMs);
			}
			await Promise.race([
				volleyFinished,
				waitForTimeout(timing.entry + growMs + timing.settle + 500),
			]);
			if (generation !== showGeneration) return;
			finishVolley = undefined;
			// A hidden or stalled renderer can miss the runner's final frame.
			// Complete the visible payout before starting the hold in that case.
			animatePositions(wins.flatMap((win) => win.positions));
			for (const line of lines) {
				if (line.done) continue;
				line.done = true;
				line.doneAt = performance.now();
				crossed[line.lineIndex] = 1;
			}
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
			const holdBeforeBank = holdMs * 0.44;
			await waitForTimeout(holdBeforeBank);
			if (generation !== showGeneration) return;
			const lineSum = total ?? built.reduce((sum, line) => sum + (line.win ?? 0), 0);
			if (!replay && lineSum > 0) {
				const from = total === undefined ? built.at(-1)?.plate : { x: SYMBOL_WIDTH * BOARD_DIMENSIONS.x / 2, y: SYMBOL_SIZE * BOARD_DIMENSIONS.y / 2 };
				if (from) bankTotal(from, lineSum, holdMs - holdBeforeBank);
			}
			await waitForTimeout(holdMs - holdBeforeBank);
			// The next round or win banner can replace the board as soon as this returns.
			if (generation === showGeneration && !replay) await Promise.all(featuredWins);

			// cancelled while the volley ran — do not touch the board
			if (generation !== showGeneration) return;

			bank = undefined;
			context.stateGame.winningCells = [];
			context.stateGame.paidLineFxCells = [];
		},
		winLinesHide: () => {
			showPaidFx = false;
			context.stateGame.paidLineFxCells = [];
			showGeneration += 1;
			finishVolley?.();
			finishVolley = undefined;
			if (show) context.stateGame.winningCells = [];
			bank = undefined;
			show = false;
			capTotal = undefined;
			lines = [];
			crossed = {};
			sparks = [];
			reachedCells = {};
			runStart = {};
			lead = undefined;
			cancelAnimationFrame(tickRaf);
		},
		winLinesClear: () => {
			showPaidFx = false;
			context.stateGame.paidLineFxCells = [];
			showGeneration += 1;
			finishVolley?.();
			finishVolley = undefined;
			if (show) context.stateGame.winningCells = [];
			bank = undefined;
			show = false;
			lines = [];
			crossed = {};
			sparks = [];
			reachedCells = {};
			runStart = {};
			lead = undefined;
			cancelAnimationFrame(tickRaf);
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
		const grid = BOARD_ART_DOT;
		const snap = (value: number) => Math.round(value / grid) * grid;
		// many lines at once draw thinner so the board stays readable (Hero Squad: 0.72 from six lines)
		const thin = lines.length >= 6 ? 0.72 : 1;
		for (const cell of context.stateGame.winningCells) {
			const cx = snap(symbolCenterX(cell.reel));
			const cy = snap(symbolCenterY(cell.row));
			for (const dx of [-1, 1]) for (const dy of [-1, 1]) {
				const x = cx + (dx < 0 ? -29 : 28) * grid;
				const y = cy + (dy < 0 ? -18 : 17) * grid;
				g.rect(x + (dx > 0 ? -5 * grid : 0), y, 6 * grid, grid);
				g.rect(x, y + (dy > 0 ? -3 * grid : 0), grid, 4 * grid);
			}
		}
		g.fill({ color: UI_COLORS.gold, alpha: 0.60 });
		for (const line of [...visibleLines].sort((a, b) => Number(b.done) - Number(a.done))) {
			const p = crossed[line.lineIndex];
			if (p === undefined) continue;
			const drawn = pathAt(line.points, p);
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
				g.stroke({ width: w * grid * thin, color, alpha, join: 'bevel' });
			};
			// 12-19 (「線的材質參照英雄小隊」): Hero Squad's stroke — a heavy ink outline, the full-strength colour, a pale
			// core down the middle — kept after the line has crossed (it used to fade to 54% and lose its core)
			if (p > 0 && drawn.length > 1) {
				stroke(4, UI_COLORS.ink, 0.92);
				stroke(2, line.color, 1);
				stroke(1, UI_COLORS.paper, 0.7);
			}
		}
	};
</script>

{#if show && lines.length > 0}
	<BoardContainer>
		<Container zIndex={10}>
			<ParentRef onref={(node) => (linesNode = node)} />
			<Graphics label="lk-win-lines" draw={drawTrails} />
			{#each visibleLines as line (`${showGeneration}:${line.lineIndex}`)}
				<WinLineRunner
					points={line.points}
					entryMs={timing.entry}
					travelMs={line.travelMs}
					settleMs={timing.settle}
					ontravel={(progress, reached) => {
						if (line.done) return;
						if (runStart[line.lineIndex] === undefined) runStart[line.lineIndex] = performance.now() - progress * line.travelMs;
						crossed[line.lineIndex] = progress;
						reachCells(line, reached, visibleLines.find((item) => item.group === line.group) === line);
						animatePositions(line.positions.slice(0, reached + 1));
					}}
					oncomplete={() => {
						reachCells(line, line.points.length - 1, false);
						line.done = true;
						line.doneAt = performance.now();
						crossed[line.lineIndex] = 1;
						if (lines.every((item) => item.done)) finishVolley?.();
					}}
				/>
			{/each}
			{#if tick >= 0}
				{@const now = tick >= 0 ? performance.now() : 0}
				{#each sparks as spark, i (i)}
					{@const f = Math.floor(((now - spark.at) / 1000) * HIT_FPS)}
					{#if f >= 0 && f < hitFrames.length}
						<BaseSprite
							texture={hitFrames[f]}
							x={spark.x}
							y={spark.y + SYMBOL_WIDTH * 0.12}
							anchor={hitFrames[f].defaultAnchor ?? { x: 0.5, y: 0.5 }}
							width={hitFrames[f].orig.width * ART * 0.5}
							height={hitFrames[f].orig.height * ART * 0.5}
							roundPixels
						/>
					{/if}
				{/each}
				{#each lines.filter((line) => !line.done && (line.group < groupsShown || (lead && line.group === 0))) as line (`s${showGeneration}:${line.lineIndex}`)}
					{@const head = flightAt(line, now)}
					{#if head}
						{@const back = flightAt(line, now - 24) ?? head}
						{@const rot = Math.hypot(head.x - back.x, head.y - back.y) > 0.5 ? Math.atan2(head.y - back.y, head.x - back.x) : Math.atan2((line.points[1] ?? head).y - head.y, (line.points[1] ?? head).x - head.x + 0.001)}
						{#each [3, 2, 1, 0] as g (g)}
							{@const at = now - g * GHOST_STEP}
							{@const p = g ? flightAt(line, at) : head}
							{@const tex = p ? slashAt(flightAge(line, at)) : null}
							{#if p && tex}
								<BaseSprite
									texture={tex}
									x={p.x}
									y={p.y}
									rotation={rot}
									anchor={tex.defaultAnchor ?? { x: 0.5, y: 0.5 }}
									width={tex.orig.width * ART * SLASH_SIZE * (1 - g * 0.08)}
									height={tex.orig.height * ART * SLASH_SIZE * (1 - g * 0.08)}
									tint={g ? line.color : 0xffffff}
									alpha={g ? [0.55, 0.35, 0.2][g - 1] : 1}
								/>
							{/if}
						{/each}
					{/if}
				{/each}
			{/if}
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
			{#if bank}
				{@const p = tick >= 0 ? Math.min(1, (performance.now() - bank.at) / bank.ms) : 0}
				{@const grid = BOARD_ART_DOT}
				<Container
					label="lk-win-bank"
					x={Math.round((bank.from.x + (bank.to.x - bank.from.x) * p) / grid) * grid}
					y={Math.round((bank.from.y + (bank.to.y - bank.from.y) * p - Math.sin(Math.PI * p) * 32) / grid) * grid}
					zIndex={40}
					alpha={Math.min(1, (1 - p) * 5)}
				>
					<GoldText text={bookEventAmountToCurrencyString(bank.amount)} fontSize={30} maxWidth={150} y={0} />
				</Container>
			{/if}

		</Container>
	</BoardContainer>
{/if}
