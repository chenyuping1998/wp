<script lang="ts" module>
	import type { WinAward } from '../game/winChoreography';
	export type WinWayData = WinAward;
	export type EmitterEventWinWays =
		| { type: 'winLinesShow'; wins: WinWayData[]; fast?: boolean; replay?: boolean }
		| { type: 'winLinesHide' } | { type: 'winLinesClear' };
</script>

<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { Container, Graphics, Sprite, Text, getContextApp } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { stateBet, stateBetDerived } from 'state-shared';
	import { waitForTimeout } from 'utils-shared/wait';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import BoardContainer from './BoardContainer.svelte';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { BOARD_DIMENSIONS, BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';
	import { MESH_WINS, MESH_WIN_LONGEST_MS } from '../game/meshWin';
	import { GAME_FONT } from '../game/fonts';
	import { getSymbolInfo } from '../game/utils';
	import type { SymbolName } from '../game/types';
	import { gridMs } from '../game/musicClock';
	import { cellKey, createWinPlan, runWinPlan, winViewAt, type WinPlan } from '../game/winChoreography';
	import { drawWayPerformance, drawWinScorePlate } from '../game/drawWayPerformance';

	const context = getContext(), app = getContextApp();
	let plan = $state<WinPlan | null>(null);
	let clock = $state(0), show = $state(false);
	let captionWidth = $state(0), amountWidth = $state(0);
	let started = 0, generation = 0, ownsCount = false;
	const view = $derived(plan ? winViewAt(plan, clock) : null);
	const group = $derived(view?.group);
	const summary = $derived(view?.phase === 'summary');
	const icon = $derived(group ? getSymbolInfo({ rawSymbol: { name: group.award.symbol as SymbolName }, state: 'static' }).assetKey : undefined);
	const scored = $derived(summary || view?.phase === 'count' || view?.phase === 'resolve' || view?.phase === 'release');
	const subtitle = $derived(summary ? 'TOTAL WIN' : group ? `${group.award.ways.toLocaleString()} ${group.award.ways === 1 ? 'WAY' : 'WAYS'}  ·  ${group.index + 1} / ${plan!.groups.length}` : 'WINNING WAYS');
	const amount = $derived(scored ? bookEventAmountToCurrencyString(view?.amount ?? 0) : '');
	const footerY = BOARD_SIZES.height + SYMBOL_SIZE * 0.2;

	const stopCount = (done = false) => {
		if (!ownsCount) return;
		ownsCount = false;
		context.eventEmitter.broadcast({ type: 'soundCountUp', on: false, done });
	};
	const clear = () => {
		generation++; stopCount(); show = false; plan = null; clock = 0;
		stateGame.winLitCells = null; stateGame.winDimAlpha = 0.62; stateGame.winMotionRates = {};
	};
	onDestroy(clear);
	onMount(() => {
		const tick = () => { if (show && plan) clock = Math.min(plan.duration, performance.now() - started); };
		const ticker = app.stateApp.pixiApplication?.ticker;
		ticker?.add(tick);
		return () => { ticker?.remove(tick); };
	});
	$effect(() => {
		stateGame.winLitCells = show && view ? view.cells.map(cellKey) : null;
		stateGame.winDimAlpha = view?.dim ?? 0.62;
	});

	context.eventEmitter.subscribeOnMount({
		winLinesShow: async ({ wins, fast, replay }) => {
			clear();
			const mine = generation;
			const built = createWinPlan(wins, {
				speed: stateBetDerived.timeScale(), fast, turbo: stateBet.isTurbo,
				beatMs: gridMs(4), reels: BOARD_DIMENSIONS.x, rows: BOARD_DIMENSIONS.y,
				actor: (cell, symbol) => {
					const actual = stateGame.board[cell.reel]?.reelState.symbols[cell.row]?.rawSymbol.name ?? symbol;
					const spec = MESH_WINS[actual];
					return { symbol: actual, durationMs: spec?.durationMs ?? MESH_WIN_LONGEST_MS, hitMs: spec?.hitMs ?? 660 };
				},
			});
			if (!built.groups.length) return;
			plan = built; clock = 0; started = performance.now(); show = true;
			context.eventEmitter.broadcast({ type: 'boardShow' });
			await runWinPlan(built, {
				now: () => performance.now(), wait: waitForTimeout,
				shift: late => { started += late; },
				active: () => mine === generation,
				emit: cue => {
					clock = Math.max(clock, cue.at);
					const current = built.groups[cue.group];
					if (cue.type === 'act' && cue.act) {
						stateGame.winMotionRates[cellKey(cue.act.cell)] = current.rate;
						context.eventEmitter.broadcast({ type: 'boardWithAnimateSymbols', symbolPositions: [cue.act.cell], minVisibleMs: cue.act.end - cue.act.start });
					}
					if (replay) return;
					if (cue.type === 'trace') context.eventEmitter.broadcast({ type: 'soundGolfRoll', rate: current.rate });
					if (cue.type === 'beat') {
						context.eventEmitter.broadcast({ type: 'soundWinWake', index: cue.reel ?? 0, onGrid: false });
						if (cue.reel === Math.max(...current.acts.map(a => a.cell.reel))) context.eventEmitter.broadcast({ type: 'soundGolfCup' });
					}
					if (cue.type === 'score') { ownsCount = true; context.eventEmitter.broadcast({ type: 'soundCountUp', on: true }); }
					if (cue.type === 'counted') stopCount(true);
				},
			});
		},
		winLinesHide: clear, winLinesClear: clear, boardWinAnimCancel: clear,
	});

	const drawRoutes = (g: PixiGraphics) => { if (plan) drawWayPerformance(g, plan, clock, SYMBOL_SIZE); else g.clear(); };
	const drawScore = (g: PixiGraphics) => drawWinScorePlate(g, SYMBOL_SIZE);
</script>

{#if show && plan && view}
	<BoardContainer>
		<Container zIndex={10}>
			<Graphics draw={drawRoutes} />
			<Container x={BOARD_SIZES.width/2} y={footerY} alpha={view.alpha}>
				<Graphics draw={drawScore} />
				{#if icon && !summary}
					<Sprite key={icon} anchor={0.5} x={-SYMBOL_SIZE*1.78} width={SYMBOL_SIZE*0.34} height={SYMBOL_SIZE*0.34} />
				{/if}
				<Container x={-SYMBOL_SIZE*(summary ? 1.85 : 1.52)} scale={Math.min(1,SYMBOL_SIZE*1.9/Math.max(1,captionWidth))}>
					<Text text={subtitle} anchor={{x:0,y:0.5}} onresize={({width})=>captionWidth=width}
						style={{fontFamily:GAME_FONT,fontSize:SYMBOL_SIZE*0.145,fill:0x173c30}} />
				</Container>
				{#if scored}
					<Container x={SYMBOL_SIZE*1.9} scale={Math.min(1,SYMBOL_SIZE*1.45/Math.max(1,amountWidth))}>
						<Text text={amount} anchor={{x:1,y:0.5}} onresize={({width})=>amountWidth=width}
							style={{fontFamily:GAME_FONT,fontSize:SYMBOL_SIZE*0.22,fill:0x173c30}} />
					</Container>
				{/if}
			</Container>
		</Container>
	</BoardContainer>
{/if}
