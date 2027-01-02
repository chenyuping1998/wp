<script lang="ts">
	/** The stake list, opened from the bar's BET box. Every word in the player's language, socialTerms-safe English in
	 *  social play. */
	import { tick } from 'svelte';
	import { stateBet, stateBetDerived, stateConfig, stateModal, stateUrlDerived } from 'state-shared';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { i18nDerived, markBetChanged } from 'components-ui-pixi';

	import { gameText } from '../../game/i18nText';
	import { inkCentreGroup, whenLaidOut } from '../../game/inkCentreHtml';
	import BarSheet from './BarSheet.svelte';

	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	const open = $derived(stateModal.modal?.name === 'betAmountMenu');
	const social = $derived(stateUrlDerived.social());
	const amounts = $derived(
		[...new Set(stateConfig.betAmountOptions.length ? stateConfig.betAmountOptions : stateConfig.betMenuOptions)]
			.filter((v) => v > 0)
			.sort((a, b) => a - b),
	);
	let grid = $state<HTMLDivElement>();
	// the "scroll for more" hint only when the list really runs past the panel
	let overflows = $state(false);
	const close = () => (stateModal.modal = null);
	const choose = (value: number) => {
		markBetChanged();
		stateBetDerived.setBetAmount(value);
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
	};
	$effect(() => {
		if (!open) return;
		void tick().then(() => {
			overflows = !!grid && grid.scrollHeight > grid.clientHeight + 2;
			const chosen = grid?.querySelector<HTMLButtonElement>('[aria-pressed="true"]');
			if (!chosen || !grid) return;
			grid.scrollTop = chosen.offsetTop - grid.clientHeight * 0.5 + chosen.clientHeight * 0.5;
			chosen.focus({ preventScroll: true });
		});
	});
	// 1126L (QA 1126K, Engine [219]): an amount never breaks inside its number (at 400x225
	// "MX$1,000,000.00" wrapped to "…000.0" / "0" under `overflow-wrap: anywhere`). Every chip keeps one
	// line; when the widest amount does not fit its chip, the whole list's type shrinks together (one
	// size for every chip, never below AMT_MIN_PX).
	const AMT_PX = 20;
	const AMT_MIN_PX = 10;
	const fitAmounts = (list: HTMLElement) => {
		list.style.removeProperty('--amt-size');
		let scale = 1;
		for (const el of list.querySelectorAll<HTMLElement>('button > .amt')) {
			const chip = el.parentElement as HTMLElement;
			const cs = getComputedStyle(chip);
			const room = chip.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
			const need = el.getBoundingClientRect().width;
			if (need > room && room > 0) scale = Math.min(scale, room / need);
		}
		if (scale < 1) list.style.setProperty('--amt-size', `${Math.max(AMT_MIN_PX, Math.floor(AMT_PX * scale * 10) / 10)}px`);
	};
	// the amounts' ink on their chips' centres, one shared offset for the whole
	// list (self-check 2026-11-17 H12: from 1,000.00 up the comma's tail put the
	// ink 1.3 px low); re-run when the list, the language's font or the size changes.
	// The type is fitted first (1126L): the ink is measured at the size it is drawn.
	$effect(() => {
		if (!open || !grid) return;
		void amounts.length;
		const list = grid;
		return whenLaidOut(() => {
			fitAmounts(list);
			inkCentreGroup(
				[...list.querySelectorAll<HTMLElement>('button > .amt')].map((el) => ({ el, box: el.parentElement as HTMLElement })),
			);
		});
	});
</script>

{#if open}
	<BarSheet title={i18nDerived.betAmount()} control="bet" onclose={close}>
		<div class="now">{social ? 'PLAY AMOUNT' : gameText('betBase')} <strong>{numberToCurrencyString(stateBet.betAmount)}</strong></div>
		{#if (stateBetDerived.activeBetMode()?.costMultiplier ?? 1) > 1}
			<div class="total">{social ? 'TOTAL PLAY AMOUNT' : gameText('betTotal')}: {numberToCurrencyString(stateBetDerived.betCost())}</div>
		{/if}
		<div class="chips list" bind:this={grid}>
			{#each amounts as amount (amount)}
				<button type="button" class:on={stateBet.betAmount === amount} aria-pressed={stateBet.betAmount === amount} onclick={() => choose(amount)}
					><span class="amt">{numberToCurrencyString(amount)}</span></button
				>
			{/each}
		</div>
		{#snippet foot()}
			<span>{overflows ? gameText('betScroll') : ''}</span>
			<button type="button" class="go" onclick={close}>{gameText('betDone')}</button>
		{/snippet}
	</BarSheet>
{/if}

<style>
	.total { font-size: 10px; color: var(--capo-parchment); margin: -4px 0 10px; }
	.list {
		position: relative;
		overflow-y: auto;
		min-height: 80px;
		max-height: 236px;
		overscroll-behavior: contain;
		touch-action: pan-y;
		scrollbar-width: thin;
		scrollbar-color: var(--capo-gold) var(--capo-ink-deep);
		padding: 2px 6px 2px 2px;
	}
	/* one line, never broken inside the number (1126L): the script shrinks the list's type when the widest does not fit */
	.list .amt { font: 700 var(--amt-size, 20px) / 1.2 var(--hm-number-font); font-variant-numeric: tabular-nums; }
</style>
