<script lang="ts">
	import { zIndex } from 'constants-shared/zIndex';
	import { Popup } from 'components-shared';
	import { stateModal, stateSound } from 'state-shared';

	import BaseTitle from 'components-ui-html/src/components/BaseTitle.svelte';
	import BaseContent from 'components-ui-html/src/components/BaseContent.svelte';
	import BaseScrollable from 'components-ui-html/src/components/BaseScrollable.svelte';
	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';

	// Copy of components-ui-html's ModalSettings (as HairpinHeat 12-11), only so it can mount the local
	// ModalSettingsSound: translated ON / OFF chip and the painted volume meter (12-13).
	import ModalSettingsSound from './ModalSettingsSound.svelte';
</script>

{#if stateModal.modal?.name === 'settings'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<BaseContent maxWidth="100%">
			<BaseTitle>{i18nDerived.settings()}</BaseTitle>
			<BaseScrollable type="column">
				<wrap class="wrap">
					<ModalSettingsSound bind:value={stateSound.volumeValueMaster}>
						{i18nDerived.masterVolume()}
					</ModalSettingsSound>

					<ModalSettingsSound bind:value={stateSound.volumeValueMusic}>
						{i18nDerived.musicVolume()}
					</ModalSettingsSound>

					<ModalSettingsSound bind:value={stateSound.volumeValueSoundEffect}>
						{i18nDerived.soundEffectVolume()}
					</ModalSettingsSound>
				</wrap>
			</BaseScrollable>
		</BaseContent>
	</Popup>
{/if}

<style lang="scss">
	.wrap {
		display: flex;
		flex-direction: column;
		gap: 1rem;
		/* 12-25: the last ON chip's painted border reaches below its box; the scroll area cut it off */
		padding-bottom: 8px;
		/* 12-25: and the accents of the first caption (GŁOŚNOŚĆ OGÓLNA, ÂM LƯỢNG CHÍNH) reach above it */
		padding-top: 6px;
		/* 12-11: phones too — the painted volume meter (ModalSettingsSound) has no width of its own the way the browser's
		   range had (~130 px), so below 480 px the panel shrank to its captions and the meter to ~35 px */
		min-width: min(300px, 76vw);

		/* short windows: three rows fit without scrolling */
		@media (min-width: 480px) {
			min-width: 360px;
		}

		@media (min-width: 800px) {
			min-width: 480px;
		}
	}
</style>
