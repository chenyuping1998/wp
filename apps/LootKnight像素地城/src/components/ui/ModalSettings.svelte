<script lang="ts">
	import { stateModal, stateSound } from 'state-shared';
	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';

	import Panel from './Panel.svelte';
	import ModalSettingsSound from './ModalSettingsSound.svelte';

	/** The three volumes (local for the translated ON / OFF and the game's own plates). */
</script>

{#if stateModal.modal?.name === 'settings'}
	<Panel title={i18nDerived.settings()} wide={250} onclose={() => (stateModal.modal = null)}>
		<ModalSettingsSound kind="master" bind:value={stateSound.volumeValueMaster}>{i18nDerived.masterVolume()}</ModalSettingsSound>
		<ModalSettingsSound kind="music" bind:value={stateSound.volumeValueMusic}>{i18nDerived.musicVolume()}</ModalSettingsSound>
		<ModalSettingsSound kind="fx" bind:value={stateSound.volumeValueSoundEffect}>{i18nDerived.soundEffectVolume()}</ModalSettingsSound>
	</Panel>
{/if}
