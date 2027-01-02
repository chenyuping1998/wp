<script lang="ts">
	/** The settings page of the menu: three volumes and the survivor. Stands where the menu stood. */
	import { stateModal, stateSound, stateUi } from 'state-shared';
	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';

	import { HERO_NAME } from '../../game/featureRules';
	import { heroPick, openHeroPick } from '../../game/heroPick.svelte';
	import { gameText } from '../../game/i18nText';
	import GlassSheet from './GlassSheet.svelte';
	import VolumeRow from './VolumeRow.svelte';

	const close = () => (stateModal.modal = null);
	const back = () => {
		close();
		stateUi.menuOpen = true;
	};
</script>

{#if stateModal.modal?.name === 'settings'}
	<GlassSheet title={i18nDerived.settings()} place="menu" onclose={close} onback={back}>
		<div class="volumes">
			<VolumeRow named kind="master" label={i18nDerived.masterVolume()} bind:value={stateSound.volumeValueMaster} />
			<VolumeRow named kind="music" label={i18nDerived.musicVolume()} bind:value={stateSound.volumeValueMusic} />
			<VolumeRow named kind="sfx" label={i18nDerived.soundEffectVolume()} bind:value={stateSound.volumeValueSoundEffect} />
		</div>
		<div class="gs-line"></div>
		<button
			type="button"
			class="gs-row"
			onclick={() => {
				close();
				openHeroPick();
			}}
		>
			<span>{gameText('heroChange')}<small>{HERO_NAME[heroPick.hero]}</small></span>
			<svg viewBox="-20 -20 40 40" aria-hidden="true"><path d="M-6 -12 L6 0 L-6 12" /></svg>
		</button>
	</GlassSheet>
{/if}

<style>
	.volumes { display: grid; gap: 8px; }
	small { display: block; margin-top: 2px; font-size: 12px; font-weight: 800; color: var(--gs-accent); }
</style>
