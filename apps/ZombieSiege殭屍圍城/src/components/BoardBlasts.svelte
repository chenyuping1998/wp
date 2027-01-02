<script lang="ts" module>
	import type { SiegeFx } from '../game/siegeFx';
	export type EmitterEventBoardBlasts =
		/** a rendered effect over the board: x, y in the board's own px, `at` a performance.now() moment */
		{ type: 'boardBlast'; name: SiegeFx; x: number; y: number; at: number; rate?: number; flip?: boolean };
</script>

<script lang="ts">
	import { Container } from 'pixi-svelte';
	import BoardContainer from './BoardContainer.svelte';
	import SkyFx, { type SkyCue } from './SkyFx.svelte';
	import { BOARD_ART_DOT as U } from '../game/constants';
	import { getContext } from '../game/context';
	import { SIEGE_FX } from '../game/siegeFx';

	/** What the symbols let off as they pay (game/symbolBlasts.ts) and the money going home: over the board, under the amounts. */
	const context = getContext();
	let cues = $state.raw<SkyCue[]>([]);
	let now = $state(0);
	let raf = 0;
	const over = (cue: SkyCue, t: number) => t > cue.at + (SIEGE_FX[cue.name].seconds * 1000) / (cue.rate ?? 1);
	const tick = (t: number) => {
		now = t;
		// emptied in one go: taking one out would hand its sprite to the next
		if (cues.every((cue) => over(cue, t))) cues = [];
		raf = cues.length ? requestAnimationFrame(tick) : 0;
	};
	$effect(() => () => cancelAnimationFrame(raf));
	context.eventEmitter.subscribeOnMount({
		boardBlast: ({ type: _, ...cue }) => {
			cues = [...cues, cue];
			now = performance.now();
			if (!raf) raf = requestAnimationFrame(tick);
		},
		// a new board: nothing of the last one's is left over it
		zombieSpinEnd: () => (cues = []),
	});
</script>

{#if cues.length}
	<BoardContainer>
		<Container zIndex={18}>
			<SkyFx {cues} age={now} k={U} />
		</Container>
	</BoardContainer>
{/if}
