<script lang="ts" module>
	import { board, stateGame } from '../game/stateGame.svelte';
	import { beastShow } from '../game/beastShow.svelte';
	import type { Track } from '../game/flowWarp';
	import type { Position } from '../game/types';

	type Big = (typeof beastShow.bigs)[number];

	/** a cell that lies under a big WILD: nothing of its own is drawn */
	export const underBig = ({ reel, row }: Position) => beastShow.bigs.some(({ cells }) => cells.some((cell) => cell.reel === reel && cell.row === row));

	/** the big ones of this clearing, for the groups that take them along (components/Projectiles.svelte) */
	type Won = { x: number; y: number; track: Track; start: number };
	let won: { clearing: number; bigs: Won[] } = { clearing: -1, bigs: [] };
	const clearing = () => stateGame.groups[0]?.id ?? -1;
	/** the big WILD that covers this point of the page, while its clearing is on */
	export const wonBig = (point: { x: number; y: number }, cell: number) =>
		won.clearing === clearing() ? won.bigs.find((big) => Math.abs(big.x - point.x) < cell && Math.abs(big.y - point.y) < cell) : undefined;
</script>

<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { Container, getContextApp, Sprite } from 'pixi-svelte';

	import { groupInk } from '../game/beastShow.svelte';
	import { trackAt } from '../game/flowWarp';
	import { CARD_SHARE } from '../game/symbolCards';
	import { stateXstateDerived } from '../game/stateXstate';
	import { marginTime, useMarginTime } from '../game/marginClock.svelte';
	import { afterglow } from '../game/symbolWinMotion';
	import { useStepBack } from '../game/stepBack.svelte';
	import SymbolWarp, { trackOf, warpReady, winTrack } from './SymbolWarp.svelte';

	/**
	 * One big WILD in place of the pictures of its four cells: it opens as it lands, folds up again, and opens now and then
	 * while the board stands. When its cells pay it opens once more and stays open until the last group has taken it.
	 */
	type Props = { big: Big; cell: number };
	const props: Props = $props();
	const app = getContextApp();
	const ready = warpReady('wild_big', app.stateApp.loadedAssets);

	const size = $derived(props.cell * (1 + CARD_SHARE));
	const paying = $derived(props.big.cells.every((cell) => board.cellAt(cell)?.symbolState === 'win'));
	/** one that does not pay steps back like the cells round it, and is four WILDs again when the board falls */
	const light = $derived(beastShow.lit?.cells ?? (stateGame.winningCells.length ? stateGame.winningCells : null));
	const back = useStepBack(() => light !== null && !stateGame.winCelebrationShow && !paying && !light.some(({ reel, row }) => props.big.cells.some((cell) => cell.reel === reel && cell.row === row)));

	/** the act on show; null = the resting picture */
	let act = $state.raw<{ track: Track; start: number } | null>(null);
	const begin = (track: Track) => (act = { track, start: performance.now() });
	const FRAME_MS = 1000 / 60;
	onMount(useMarginTime);
	/** margin time at which it is open: it goes on moving until the last group has taken it */
	let openAt = $state<number | null>(null);
	const glow = $derived(paying && openAt !== null ? afterglow('W', marginTime.t - openAt) : { x: 0, y: 0, rotation: 0, scale: { x: 1, y: 1 } });

	/** the way to full bloom from wherever it is: a big WILD that has just landed is still opening, or has begun to fold */
	const bloomFrom = (track: Track): Track => {
		if (!act) return track;
		const { p } = trackAt(act.track, (performance.now() - act.start) / FRAME_MS);
		const open = track.peak;
		const settle = [[open, 2.92], [open + 5, 3.05], [track.frames, 3]] as const;
		// not open yet: on it goes. Open: it folds half way and opens again. Folding: it turns round
		const keys = p < 2.6 ? [[0, p], ...settle] : p < 3.4 ? [[0, p], [Math.round(open * 0.42), 3.7], ...settle] : [[0, p], ...settle];
		return { frames: track.frames, peak: open, legs: [{ from: 1, to: 4, keys: keys as [number, number][] }] };
	};

	const IDLE_EVERY_MS = 7000;
	$effect(() => {
		if (!ready) return;
		if (paying) {
			untrack(() => {
				const { track, start } = begin(bloomFrom(winTrack('wild_big', stateGame.lightMs)));
				openAt = marginTime.t + (track.peak * FRAME_MS) / 1000;
				if (won.clearing !== clearing()) won = { clearing: clearing(), bigs: [] };
				won.bigs.push({ x: props.big.x, y: props.big.y, track, start });
			});
			return;
		}
		// it lands, then stands
		untrack(() => begin(trackOf('wild_big', 'idle')));
		const { frames } = trackOf('wild_big', 'idle');
		let rest = setTimeout(() => (act = null), frames * FRAME_MS);
		const again = setInterval(() => {
			if (!stateXstateDerived.isIdle()) return;
			begin(trackOf('wild_big', 'idle'));
			rest = setTimeout(() => (act = null), frames * FRAME_MS);
		}, IDLE_EVERY_MS);
		return () => {
			clearTimeout(rest);
			clearInterval(again);
		};
	});
</script>

<Container x={props.big.x} y={props.big.y} alpha={back.alpha} tint={back.tint}>
	<Container>
		<!-- half gone it shows what is under it, as the small ones do: their own ground -->
		{#if back.amount > 0}
			<Sprite key="maCell_wild" anchor={0.5} width={size} height={size} />
		{/if}
	</Container>
	<Container scale={glow.scale}>
		{#if act}
			{#key act}
				<SymbolWarp name="wild_big" track={act.track} start={act.start} {size} shadow={false} />
			{/key}
		{:else}
			<Sprite key="maWBig" anchor={0.5} width={size} height={size} />
		{/if}
	</Container>
	<Container>
		{#if paying}
			<!-- wide enough to leave the word on its label free -->
			<Sprite key="maWinFrame" anchor={0.5} width={props.cell * 2.14} height={props.cell * 2.14} tint={groupInk(props.big.cells[0])} />
		{/if}
	</Container>
</Container>
