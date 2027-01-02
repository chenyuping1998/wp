<script lang="ts" module>
	import type { CaperFx } from '../game/caperFx';
	export type EmitterEventBoardBlasts =
		/** a rendered effect over the board: x, y in the board's own px, `at` a performance.now() moment */
		{ type: 'boardBlast'; name: CaperFx; x: number; y: number; at: number; rate?: number; flip?: boolean };
</script>

<script lang="ts">
	import { untrack } from 'svelte';
	import * as PIXI from 'pixi.js';
	import { Container, Sprite, getContextApp } from 'pixi-svelte';
	import BoardContainer from './BoardContainer.svelte';
	import { BOARD_ART_DOT as U, BOARD_DIMENSIONS } from '../game/constants';
	import { getContext } from '../game/context';
	import { CAPER_FX } from '../game/caperFx';
	import { stateBet } from 'state-shared';
	import { stateGame } from '../game/stateGame.svelte';
	import { artNameOf } from '../game/constants';
	import { landCues } from '../game/landCues';

	/** The crew's hits and what the loot lets off (design/build_caper_fx.mjs): over the board, under the amounts. */
	type Cue = { name: CaperFx; x: number; y: number; at: number; rate?: number; flip?: boolean };
	const context = getContext();
	const app = getContextApp();
	let cues = $state.raw<Cue[]>([]);
	let now = $state(0);
	let raf = 0;
	const age = (cue: Cue, t: number) => ((t - cue.at) * (cue.rate ?? 1)) / 1000 / CAPER_FX[cue.name].seconds;
	const tick = (t: number) => {
		now = t;
		// emptied in one go: taking one out would hand its sprite to the next
		if (cues.every((cue) => age(cue, t) >= 1)) cues = [];
		raf = cues.length ? requestAnimationFrame(tick) : 0;
	};
	/** sounds the landing acts still owe: a new spin drops them */
	let owed: ReturnType<typeof setTimeout>[] = [];
	const hush = () => {
		owed.forEach(clearTimeout);
		owed = [];
	};
	$effect(() => () => {
		cancelAnimationFrame(raf);
		hush();
	});
	context.eventEmitter.subscribeOnMount({
		boardBlast: ({ type: _, ...cue }) => {
			// sent from inside effects (a symbol's landing, its win): they must not depend on this list
			cues = [...untrack(() => cues), cue];
			now = performance.now();
			if (!raf) raf = requestAnimationFrame(tick);
		},
		// a new board: nothing of the last one's is left over it
		winLinesHide: () => {
			cues = [];
			hush();
		},
		// what this reel's loot does once it is down (game/landCues.ts)
		reelBrake: ({ reel }) => {
			const arts = stateGame.board[reel].reelState.symbols
				.filter((symbol) => symbol.symbolIndex >= 1 && symbol.symbolIndex <= BOARD_DIMENSIONS.y)
				.map((symbol) => artNameOf(symbol.rawSymbol));
			for (const { ms, name, volume, rate } of landCues(reel, arts, stateBet.isTurbo))
				owed.push(setTimeout(() => context.eventEmitter.broadcast({ type: 'soundCue', name, volume, rate }), ms));
		},
	});
	const shown = $derived(
		cues.map((cue) => {
			const u = age(cue, now);
			const on = u >= 0 && u < 1;
			const key = `phCf_${cue.name}${on ? Math.floor(u * CAPER_FX[cue.name].frames) : 0}`;
			const found = (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[key];
			const anchor = (found instanceof PIXI.Texture && found.defaultAnchor) || { x: 0.5, y: 0.5 };
			return { key, on, x: cue.x, y: cue.y, flip: cue.flip, anchor: { x: anchor.x, y: anchor.y } };
		}),
	);
</script>

<BoardContainer>
	<Container zIndex={18} label="board-blasts">
		{#each shown as s, i (i)}
			<Sprite key={s.key} anchor={s.anchor} x={Math.round(s.x / U) * U} y={Math.round(s.y / U) * U} scale={{ x: s.flip ? -U : U, y: U }} alpha={s.on ? 1 : 0} />
		{/each}
	</Container>
</BoardContainer>
