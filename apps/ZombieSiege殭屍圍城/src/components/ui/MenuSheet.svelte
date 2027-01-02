<script lang="ts">
	/** The menu: the three pages and the two volumes a player reaches for. */
	import { stateModal, stateSound, stateUi, stateUrlDerived } from 'state-shared';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { i18nDerived } from 'components-ui-pixi';
	import { i18nDerived as words } from 'components-ui-html/src/i18n/i18nDerived';

	import { commonText, rulesLang } from '../../game/rulesCommon';
	import { getSocialTerms } from '../../game/socialTerms';
	import BarIcon from './BarIcon.svelte';
	import GlassSheet from './GlassSheet.svelte';
	import VolumeRow from './VolumeRow.svelte';

	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	const title = commonText(rulesLang(), getSocialTerms(), stateUrlDerived.social()).controls.menu[0];
	const rows = $derived([
		{ name: 'gameRules' as const, icon: 'info' as const, label: i18nDerived.info() },
		{ name: 'payTable' as const, icon: 'paytable' as const, label: i18nDerived.payTable() },
		{ name: 'settings' as const, icon: 'settings' as const, label: i18nDerived.settings() },
	]);
	const go = (name: 'gameRules' | 'payTable' | 'settings') => {
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateUi.menuOpen = false;
		stateModal.modal = { name };
	};
</script>

{#if stateUi.menuOpen}
	<GlassSheet {title} place="menu" live onclose={() => (stateUi.menuOpen = false)}>
		<div class="gs-rows">
			{#each rows as row (row.name)}
				<button type="button" class="gs-row" onclick={() => go(row.name)}>
					<i><BarIcon kind={row.icon} bare /></i><span>{row.label}</span>
					<svg viewBox="-20 -20 40 40" aria-hidden="true"><path d="M-6 -12 L6 0 L-6 12" /></svg>
				</button>
			{/each}
		</div>
		<div class="gs-line"></div>
		<div class="volumes">
			<VolumeRow kind="sfx" label={words.soundEffectVolume()} bind:value={stateSound.volumeValueSoundEffect} />
			<VolumeRow kind="music" label={words.musicVolume()} bind:value={stateSound.volumeValueMusic} />
		</div>
	</GlassSheet>
{/if}

<style>
	/* the smallest pop-out: the two side by side */
	@media (max-height: 300px) {
		.volumes { display: grid; grid-template-columns: 1fr 1fr; }
	}
</style>
