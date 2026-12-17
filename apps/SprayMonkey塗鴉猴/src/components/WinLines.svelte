<script lang="ts" module>
	import type { Position } from '../game/types';

	export type EmitterEventWinLines =
		| { type: 'winLinesShow'; wins: WinLineData[]; fast?: boolean }
		| { type: 'winLinesHide' }
		| { type: 'winLinesClear' };

	export type WinLineData = {
		lineIndex: number;
		positions: Position[];
		symbolCount: number;
		win?: number;
		winWithoutMult?: number;
		multiplier?: number;
	};
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Container, Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { stateBet } from 'state-shared';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { waitForTimeout } from 'utils-shared/wait';

	import BoardContainer from './BoardContainer.svelte';
	import WinLineRunner, { type SprayHit } from './WinLineRunner.svelte';
	import GoldText from './GoldText.svelte';
	import FlyProbe from './FlyProbe.svelte';
	import { BOARD_DIMENSIONS, BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';
	import { getContext } from '../game/context';
	import { musicClock } from '../game/musicClock';
	import { REF_TIMING } from '../game/refTiming';
	import { stateGame } from '../game/stateGame.svelte';
	import { pulseCell, pulseClear } from '../game/symbolPulse.svelte';
	import { getSymbolX, getSymbolY } from '../game/utils';
	import { flyProbes, launchWinFly, winFly } from '../game/winFly.svelte';

	type Point = { x: number; y: number };
	type Pass = {
		connected: boolean;
		steps: { at: number; cells: Position[] }[];
		hits: SprayHit[];
		plate: Point;
		win: number;
		base: number;
		multiplier: number;
	};

	const context = getContext();
	const PLATE = { w: 112, h: 36 };
	const FIRST_HIT = 0.08;
	const LAST_HIT = 0.41;
	const BASE_SCORE = 0.43;
	const MULTIPLIER = 0.59;
	const FINAL_SCORE = 0.75;

	let pass = $state.raw<Pass | null>(null);
	let progress = $state(0);
	let generation = 0;
	let frame = 0;
	let startedAt = 0;
	let hitStep = 0;
	let passId = 0;
	let periodMs = $state(0);
	let celebrate = false;
	let animatedCells = new Set<number>();
	let focus: Point | null = null;
	let announcedWin = false;
	let castPresented = false;
	let announcedMultiplier = false;

	const cellKey = ({ reel, row }: Position) => reel * BOARD_DIMENSIONS.y + row;
	const isOnBoard = ({ reel, row }: Position) =>
		Number.isInteger(reel) && Number.isInteger(row) &&
		reel >= 0 && reel < BOARD_DIMENSIONS.x && row >= 0 && row < BOARD_DIMENSIONS.y;
	const center = ({ reel, row }: Position): Point => ({ x: getSymbolX(reel), y: getSymbolY(row) });

	const makePass = (groups: Position[][], win: number, base: number, multiplier: number, together: boolean): Pass => {
		const steps = groups.map((cells, i) => ({
			cells,
			at: FIRST_HIT + (LAST_HIT - FIRST_HIT) * i / Math.max(1, groups.length - 1),
		}));
		const hits = steps.flatMap(({ cells, at }, i) =>
			cells.map((cell) => {
				const to = center(cell);
				return {
					at,
					start: i === 0 || together ? Math.max(0, at - 0.075) : steps[i - 1].at,
					from: i === 0 || together ? { x: to.x - SYMBOL_SIZE * 0.34, y: to.y } : center(groups[i - 1][0]),
					to,
				};
			}),
		);
		const last = hits[hits.length - 1].to;
		return {
			connected: !together, steps, hits, win, base, multiplier,
			plate: {
				x: Math.min(BOARD_SIZES.width - PLATE.w / 2 - 24, Math.max(PLATE.w / 2 + 24, last.x)),
				y: last.y - SYMBOL_SIZE * 0.28,
			},
		};
	};

	const stop = () => {
		generation++;
		if (frame) cancelAnimationFrame(frame);
		if (pass) {
			stateGame.winningCells = [];
			pulseClear();
		}
		if (stateGame.castFocus === focus) stateGame.castFocus = null;
		focus = null;
		pass = null;
		stateGame.debugWinLineCount = 0;
	};

	const pointCastAt = (point: Point) => {
		if (!celebrate) return;
		stateGame.castFocus = flyProbes.board?.(point.x, point.y).p ?? null;
		focus = stateGame.castFocus;
	};

	const advance = (now: number) => {
		if (!pass) return;
		const previous = progress;
		progress = Math.min(1, Math.max(previous, (now - startedAt) / periodMs));
		while (hitStep < pass.steps.length && progress >= pass.steps[hitStep].at) {
			const { cells } = pass.steps[hitStep++];
			context.eventEmitter.broadcast({ type: 'blocksPaylineHit', pass: passId, cells });
			const fresh: Position[] = [];
			for (const cell of cells) {
				const key = cellKey(cell);
				if (animatedCells.has(key)) pulseCell(cell.reel, cell.row);
				else {
					animatedCells.add(key);
					fresh.push(cell);
				}
			}
			stateGame.winningCells = [...stateGame.winningCells, ...cells];
			if (fresh.length) {
				context.eventEmitter.broadcast({ type: 'boardWithAnimateSymbols', symbolPositions: fresh, highlight: false });
			}
			if (celebrate && !announcedWin) {
				announcedWin = true;
				context.eventEmitter.broadcast({ type: 'soundPayline', phase: 'hit' });
				stateGame.castImpulse = { kind: 'nod', seq: stateGame.castImpulse.seq + 1 };
			}
			// One target per sweep step, even when Turbo 2 lights several rows.
			pointCastAt({ x: getSymbolX(cells[0].reel), y: cells.reduce((sum, cell) => sum + getSymbolY(cell.row), 0) / cells.length });
		}
		if (previous < BASE_SCORE && progress >= BASE_SCORE) {
			pointCastAt(pass.plate);
			if (celebrate && !castPresented) {
				castPresented = true;
				stateGame.castImpulse = { kind: 'payoff', seq: stateGame.castImpulse.seq + 1 };
			}
		}
		if (celebrate && pass.multiplier > 1 && previous < MULTIPLIER && progress >= MULTIPLIER && !announcedMultiplier) {
			announcedMultiplier = true;
			context.eventEmitter.broadcast({ type: 'soundPayline', phase: 'multiplier' });
		}
	};

	const tick = (now: number) => {
		advance(now);
		if (pass && progress < 1) frame = requestAnimationFrame(tick);
	};

	context.eventEmitter.subscribeOnMount({
		winLinesShow: async ({ wins }) => {
			stop();
			const token = generation;
			const lines = wins.map((win) => ({
				...win,
				cells: [...new Map(win.positions.filter(isOnBoard).map((cell) => [cellKey(cell), cell])).values()]
					.sort((a, b) => a.reel - b.reel || a.row - b.row),
			})).filter((line) => line.cells.length);
			if (!lines.length) return;
			stateGame.debugWinLineCount = lines.length;
			animatedCells = new Set();
			pulseClear();
			celebrate = winFly.armed;
			announcedWin = false;
			castPresented = false;
			announcedMultiplier = false;

			const together = stateBet.isTurbo && stateBet.turboLevel === 2;
			const pace = stateBet.isTurbo && !together ? 2 : 1;
			const beat = together ? null : musicClock.beat();
			periodMs = 1000 * (beat ?? REF_TIMING.scoreShowDuration) / pace;

			// Turbo 2 keeps one sweep and one score while honoring every paying line.
			const passes = together ? (() => {
				const cells = [...new Map(lines.flatMap((line) => line.cells).map((cell) => [cellKey(cell), cell])).values()];
				const groups = Array.from({ length: BOARD_DIMENSIONS.x }, (_, reel) =>
					cells.filter((cell) => cell.reel === reel).sort((a, b) => a.row - b.row)
				).filter((group) => group.length);
				const total = lines.reduce((sum, line) => sum + (line.win ?? 0), 0);
				return [makePass(groups, total, total, 1, true)];
			})() : lines.map((line) => makePass(
				line.cells.map((cell) => [cell]), line.win ?? 0, line.winWithoutMult ?? line.win ?? 0, line.multiplier ?? 1, false,
			));

			context.eventEmitter.broadcast({ type: 'boardShow' });
			for (let i = 0; i < passes.length; i++) {
				const next = passes[i];
				const onGrid = beat ? musicClock.untilNext(0.5) : 0;
				if (onGrid > 0) await waitForTimeout(onGrid * 1000);
				if (token !== generation) return;

				cancelAnimationFrame(frame);
				stateGame.winningCells = [];
				progress = 0;
				hitStep = 0;
				passId++;
				startedAt = performance.now();
				pass = next;
				pointCastAt(next.hits[0].to);
				frame = requestAnimationFrame(tick);

				const flightAt = periodMs * (next.multiplier > 1 ? FINAL_SCORE : 0.61);
				await waitForTimeout(flightAt);
				if (token !== generation) return;
				advance(performance.now());

				const flightSeconds = Math.max(0.24, periodMs / 1000 * 0.65);
				const flying = launchWinFly(next.plate.x, next.plate.y, next.win, flightSeconds, i === passes.length - 1);
				const last = i === passes.length - 1;
				const left = periodMs - flightAt - (beat && !last ? 60 / pace : 0);
				await waitForTimeout(last && flying ? Math.max(left, flightSeconds * 1000 + 34) : left);
				if (token !== generation) return;
			}
		},
		winLinesHide: stop,
		winLinesClear: stop,
	});
	onDestroy(stop);

	const drawPlate = (g: PixiGraphics) => {
		const { w, h } = PLATE;
		const x = w / 2;
		const y = h / 2;
		const shape = [-x + 10, -y + 2, x - 5, -y, x + 2, -y + 8, x - 1, y - 5,
			x - 12, y, -x + 4, y - 1, -x - 2, y - 9, -x, -y + 9];
		g.poly(shape.map((n, i) => n + (i % 2 ? 4 : 3))).fill({ color: 0xbd376f });
		g.poly(shape).fill({ color: 0x27172f }).stroke({ width: 2.4, color: 0xffa2bb, join: 'round' });
	};

	const drawScoreAccent = (g: PixiGraphics) => {
		if (!score) return;
		const { phase, pulse } = score;
		const color = phase === 'mult' ? 0x65f0e1 : phase === 'base' ? 0xff9fcb : 0xffe399;
		const edge = PLATE.w / 2;
		g.moveTo(-edge + 13, PLATE.h / 2 - 5)
			.quadraticCurveTo(0, PLATE.h / 2 - 3, edge - 13, PLATE.h / 2 - 7 - 3 * pulse)
			.stroke({ color, width: 1.8 + pulse, alpha: .58 + .39 * pulse, cap: 'round' });
	};

	const score = $derived.by(() => {
		if (!pass || !pass.win || progress < BASE_SCORE) return null;
		const multiplied = pass.multiplier > 1;
		const phase = !multiplied || progress >= FINAL_SCORE ? 'total' : progress >= MULTIPLIER ? 'mult' : 'base';
		const entered = phase === 'mult' ? MULTIPLIER : phase === 'total' && multiplied ? FINAL_SCORE : BASE_SCORE;
		const pop = Math.min(1, (progress - entered) * periodMs / 125);
		return {
			text: phase === 'mult' ? `×${pass.multiplier}` : bookEventAmountToCurrencyString(phase === 'base' ? pass.base : pass.win),
			phase,
			pulse: (1 - pop) ** 2,
			scale: 1 + (phase === 'mult' ? 0.18 : 0.09) * Math.sin(Math.PI * pop),
		};
	});
</script>

{#if pass}
	<BoardContainer>
		<FlyProbe kind="board" />
		<Container label="sprayPaylines">
			<WinLineRunner hits={pass.hits} {progress} {periodMs} connected={pass.connected} plate={pass.plate} scoreAt={BASE_SCORE} />
			{#if score}
				<Container label="sprayScore" x={pass.plate.x} y={pass.plate.y} scale={score.scale} rotation={-0.035}>
					<Graphics draw={drawPlate} />
					<Graphics draw={drawScoreAccent} />
					<GoldText text={score.text} fontSize={26} maxWidth={PLATE.w - 12} y={0} />
				</Container>
			{/if}
		</Container>
	</BoardContainer>
{/if}
