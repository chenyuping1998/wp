<script lang="ts">
	/** The stake list: every level of the server's ladder, the one in use lit. */
	import { stateBet, stateBetDerived, stateConfig, stateModal, stateUrlDerived } from 'state-shared';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { i18nDerived, markBetChanged } from 'components-ui-pixi';

	import { gameText } from '../../game/i18nText';
	import GlassSheet from './GlassSheet.svelte';

	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	const open = $derived(stateModal.modal?.name === 'betAmountMenu');
	const amounts = $derived(
		[...new Set(stateConfig.betAmountOptions.length ? stateConfig.betAmountOptions : stateConfig.betMenuOptions)].filter((v) => v > 0).sort((a, b) => a - b),
	);
	// four to a row while the longest figure fits a quarter of it ($1,000.00), fewer for long currencies
	const longest = $derived(Math.max(0, ...amounts.map((v) => numberToCurrencyString(v).length)));
	const cols = $derived(longest <= 7 ? 4 : longest <= 11 ? 3 : 2);
	const social = stateUrlDerived.social();

	let grid = $state<HTMLDivElement>();
	const close = () => (stateModal.modal = null);
	const choose = (value: number) => {
		markBetChanged();
		stateBetDerived.setBetAmount(value);
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
	};
	// opens on the level in use
	$effect(() => {
		if (open && grid) grid.querySelector<HTMLElement>('[aria-pressed="true"]')?.scrollIntoView({ block: 'center' });
	});
</script>

{#if open}
	<GlassSheet title={i18nDerived.betAmount()} place="bet" onclose={close}>
		{#snippet now()}
			<div class="gs-now">{social ? 'PLAY AMOUNT' : gameText('betBase')} <strong>{numberToCurrencyString(stateBet.betAmount)}</strong></div>
			{#if (stateBetDerived.activeBetMode()?.costMultiplier ?? 1) > 1}
				<div class="gs-now total">{social ? 'TOTAL PLAY AMOUNT' : gameText('betTotal')} <strong>{numberToCurrencyString(stateBetDerived.betCost())}</strong></div>
			{/if}
		{/snippet}
		<div class="gs-chips" bind:this={grid} style:--cols={cols}>
			{#each amounts as amount (amount)}
				{@const on = stateBet.betAmount === amount}
				<button type="button" class:on aria-pressed={on} onclick={() => choose(amount)}>{numberToCurrencyString(amount)}</button>
			{/each}
		</div>
		{#snippet foot()}
			<button type="button" class="gs-go" onclick={close}>{gameText('betDone')}</button>
		{/snippet}
	</GlassSheet>
{/if}

<style>
	.total { margin-top: -4px !important; }
	.total strong { font-size: 18px !important; }
	.gs-chips button { font-size: 16px; }
</style>
