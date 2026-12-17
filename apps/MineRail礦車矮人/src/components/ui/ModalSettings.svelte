<script lang="ts">
	import { zIndex } from 'constants-shared/zIndex';
	import { Popup } from 'components-shared';
	import { stateModal, stateSound } from 'state-shared';

	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';

	// Copy of components-ui-html's ModalSettings, only so it can mount the local
	// ModalSettingsSound (translated ON / OFF caption).
	// 12-12 polish: drawn in this game's own stepped slate panel (as the pay table) instead of the shared
	// BaseContent box, with a stepped gold title and one plaque per volume.
	import ModalSettingsSound from './ModalSettingsSound.svelte';
	import { popupGhost } from './popupGhost';
</script>

{#if stateModal.modal?.name === 'settings'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="lk-settings" use:popupGhost>
			<h2>{i18nDerived.settings()}</h2>
			<div class="wrap">
				<ModalSettingsSound kind="master" bind:value={stateSound.volumeValueMaster}>
					{i18nDerived.masterVolume()}
				</ModalSettingsSound>

				<ModalSettingsSound kind="music" bind:value={stateSound.volumeValueMusic}>
					{i18nDerived.musicVolume()}
				</ModalSettingsSound>

				<ModalSettingsSound kind="fx" bind:value={stateSound.volumeValueSoundEffect}>
					{i18nDerived.soundEffectVolume()}
				</ModalSettingsSound>
			</div>
		</div>
	</Popup>
{/if}

<style lang="scss">
	@keyframes slideUp {
		from { opacity: 0; transform: translateY(14px); }
		to { opacity: 1; transform: translateY(0); }
	}
	.lk-settings {
		/* above the Popup's click-to-close layer */
		position: relative;
		z-index: 100;
		box-sizing: border-box;
		width: min(34rem, 92vw);
		max-height: 86vh;
		overflow-y: auto;
		padding: 0.5rem 0.8rem 0.7rem;
		border: 24px solid transparent;
		border-image: var(--lk-frame-panel) 32 fill / 24px stretch;
		image-rendering: pixelated;
		color: var(--capo-bone);
		font-family: var(--gb-body-font);
		animation: slideUp 0.35s cubic-bezier(0.22, 1, 0.36, 1) both;

		h2 {
			margin: 0 0 0.8rem;
			display: flex;
			align-items: center;
			justify-content: center;
			gap: 0.8rem;
			font-family: var(--hm-title-font);
			font-size: 1.6rem;
			font-weight: 700;
			letter-spacing: 0.1em;
			text-transform: uppercase;
			color: var(--capo-gold-light);
			text-shadow: 3px 3px 0 var(--capo-ink-deep);
			&::before,
			&::after {
				content: '';
				width: 3rem;
				height: 4px;
				background: linear-gradient(90deg, transparent 0 25%, var(--capo-gold) 25% 50%, transparent 50% 62%, var(--capo-gold) 62%);
				box-shadow: 2px 2px 0 var(--capo-ink-deep);
			}
			&::after { transform: scaleX(-1); }
		}
	}
	.wrap {
		display: flex;
		flex-direction: column;
		gap: 0.55rem;
	}
</style>
