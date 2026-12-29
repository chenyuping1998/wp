<script lang="ts">
	import { onMount } from 'svelte';
	import { Container } from 'pixi-svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import { overshoot } from '../game/animate';
	import { SLIP_SIZE, SLIP_WIDEST, slipsFor } from '../game/groupSlips';
	import { progress, showTime, useShowTime } from '../game/showTime.svelte';
	import { stateGame } from '../game/stateGame.svelte';
	import BoardContainer from './BoardContainer.svelte';
	import InkText from './InkText.svelte';

	/** What every winning symbol pays, over its own cells (game/groupSlips.ts), from the moment the show names it (`at`) until the
	 *  board falls: on a slip of paper, because the symbols under it are still there while they are lit. */
	onMount(useShowTime);
	const pop = overshoot(1.8);
	/** a group that comes after the cap pays nothing, and says nothing */
	const paying = $derived(stateGame.groups.filter(({ amount }) => amount > 0));
	const slips = $derived(paying.map(({ id, cells, amount, at }) => ({ id, cells, at, text: bookEventAmountToCurrencyString(amount) })));
	/** all of them at once: a slip never moves */
	const places = $derived(slipsFor(slips));
</script>

<BoardContainer>
	{#each slips as slip, n (slip.id)}
		{#if slip.at <= showTime.t}
			<Container x={places[n].x} y={places[n].y} scale={0.6 + 0.4 * pop(progress(slip.at, 0.18))}>
				<InkText text={slip.text} fontSize={SLIP_SIZE} maxWidth={SLIP_WIDEST - SLIP_SIZE * 0.5} slip />
			</Container>
		{/if}
	{/each}
</BoardContainer>
