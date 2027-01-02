<script lang="ts">
	/** How many rounds to play by themselves, in the stake list's clothes. Rounds only, no loss or single-win limit (decided
	 *  2026-11-07); START is the bar's own (MummyBar startAuto). */
	import { AUTO_SPINS_TEXT_OPTION_MAP, stateI18nDerived, stateUi, type AutoSpinsText } from 'state-shared';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { i18nDerived } from 'components-ui-pixi';

	import { barSheets } from '../../game/barSheets.svelte';
	import { gameText } from '../../game/i18nText';
	import { AUTO_ROUNDS } from './mummyBarGeometry';
	import BarSheet from './BarSheet.svelte';
	import KitArt from './KitArt.svelte';

	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	const rounds = AUTO_ROUNDS.filter((count) => count in AUTO_SPINS_TEXT_OPTION_MAP) as AutoSpinsText[];
	const pick = (count: AutoSpinsText) => {
		stateUi.autoSpinsText = count;
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
	};
</script>

{#if barSheets.auto}
	<BarSheet title={i18nDerived.autoSpin()} control="auto" onclose={() => (barSheets.auto = false)}>
		<div class="now">
			{stateI18nDerived.translate('NUMBER OF ROUNDS')}
			{#if stateUi.autoSpinsText === '∞'}<KitArt name="ic_inf" dot={3} />{:else}<strong>{stateUi.autoSpinsText}</strong>{/if}
		</div>
		<div class="chips rounds">
			{#each rounds as count (count)}
				{@const on = stateUi.autoSpinsText === count}
				<button type="button" class:on aria-pressed={on} aria-label={count} onclick={() => pick(count)}>
					{#if count === '∞'}<KitArt name="ic_inf" dot={2} />{:else}{count}{/if}
				</button>
			{/each}
		</div>
		{#snippet foot()}
			<button type="button" class="go" onclick={() => barSheets.startAuto?.()}>{gameText('start')}</button>
		{/snippet}
	</BarSheet>
{/if}

<style>
	.now { min-height: 30px; }
	@media (max-height: 500px) {
		.rounds { grid-template-columns: repeat(4, minmax(0, 1fr)) !important; }
	}
</style>
