<script lang="ts">
	/** How many rounds to play by themselves. Rounds only, no loss or single-win limit (decided 2026-11-07); START and the lit
	 *  spin tile do the same thing (GlassBar startAuto). */
	import { AUTO_SPINS_TEXT_OPTION_MAP, stateI18nDerived, stateUi, type AutoSpinsText } from 'state-shared';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { i18nDerived } from 'components-ui-pixi';

	import { barSheets } from '../../game/barSheets.svelte';
	import { gameText } from '../../game/i18nText';
	import GlassSheet from './GlassSheet.svelte';

	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	const rounds = ['10', '25', '50', '100', '250', '500', '1000', '∞'].filter((o) => o in AUTO_SPINS_TEXT_OPTION_MAP) as AutoSpinsText[];
	const pick = (count: AutoSpinsText) => {
		stateUi.autoSpinsText = count;
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
	};
</script>

{#if barSheets.auto}
	<GlassSheet title={i18nDerived.autoSpin()} place="auto" live onclose={() => (barSheets.auto = false)}>
		{#snippet now()}
			<div class="gs-now">{stateI18nDerived.translate('NUMBER OF ROUNDS')} <strong>{stateUi.autoSpinsText}</strong></div>
		{/snippet}
		<div class="gs-chips">
			{#each rounds as count (count)}
				{@const on = stateUi.autoSpinsText === count}
				<button type="button" class:on class:endless={count === '∞'} aria-pressed={on} onclick={() => pick(count)}>{count}</button>
			{/each}
		</div>
		{#snippet foot()}
			<button type="button" class="gs-go" onclick={() => barSheets.startAuto?.()}>{gameText('start')}</button>
		{/snippet}
	</GlassSheet>
{/if}

<style>
	/* ∞ is as low as a small letter: larger, to weigh the same as the figures */
	.endless { font-size: 26px !important; }
</style>
