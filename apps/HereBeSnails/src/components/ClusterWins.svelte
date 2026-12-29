<script lang="ts">
	import { onMount } from 'svelte';
	import { Container } from 'pixi-svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import { overshoot } from '../game/animate';
	import { beastShow } from '../game/beastShow.svelte';
	import { BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';
	import { SLIP_SIZE, SLIP_WIDEST, slipsFor } from '../game/groupSlips';
	import { marginTime, progress, useMarginTime } from '../game/marginClock.svelte';
	import { stateGame } from '../game/stateGame.svelte';
	import BoardContainer from './BoardContainer.svelte';
	import InkText from './InkText.svelte';

	/** What every group pays, over its own cells (game/groupSlips.ts), from the moment the show names it (`at`) until the board
	 *  falls: on a slip of paper, because the symbols under it are still there while they are lit. When turbo has thrown several
	 *  at once, what they came to stands in the middle of the board after that. */
	onMount(useMarginTime);
	const pop = overshoot(1.8);
	const grown = (at: number) => 0.6 + 0.4 * pop(progress(at, 0.18));
	/** a group that comes after the cap pays nothing, and says nothing */
	const paying = $derived(stateGame.groups.filter(({ amount }) => amount > 0));
	const slips = $derived(paying.map(({ id, cells, amount }) => ({ id, cells, text: bookEventAmountToCurrencyString(amount) })));
	/** all of them at once, also those whose turn comes later: a slip never moves */
	const places = $derived(slipsFor(slips));
	const shown = $derived(slips.flatMap(({ id, text }, n) => {
		const at = paying[n]?.at ?? null;
		return at === null || at > marginTime.t ? [] : [{ id, text, at, ...places[n] }];
	}));
</script>

<BoardContainer>
	<Container>
		{#each shown as slip (slip.id)}
			<Container x={slip.x} y={slip.y} scale={grown(slip.at)}>
				<InkText text={slip.text} fontSize={SLIP_SIZE} maxWidth={SLIP_WIDEST - SLIP_SIZE * 0.5} slip />
			</Container>
		{/each}
	</Container>
	<Container>
		{#if beastShow.sum}
			<Container x={BOARD_SIZES.width / 2} y={BOARD_SIZES.height / 2} scale={grown(beastShow.sum.at)}>
				<InkText text={bookEventAmountToCurrencyString(beastShow.sum.amount)} fontSize={SYMBOL_SIZE * 0.62} maxWidth={SYMBOL_SIZE * 5} slip />
			</Container>
		{/if}
	</Container>
</BoardContainer>
