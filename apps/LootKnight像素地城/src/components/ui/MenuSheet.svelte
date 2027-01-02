<script lang="ts">
	/** The menu: the rules, the pay table, the settings and the two volumes, in the stake list's clothes. */
	import { stateModal, stateSound, stateUi } from 'state-shared';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { i18nDerived } from 'components-ui-pixi';
	import { i18nDerived as words } from 'components-ui-html/src/i18n/i18nDerived';

	import { gameText } from '../../game/i18nText';
	import BarSheet from './BarSheet.svelte';
	import KitArt from './KitArt.svelte';
	import VolumeRange from './VolumeRange.svelte';

	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	// an open book, a crown, a cog
	const rows = $derived([
		{ name: 'gameRules' as const, label: i18nDerived.info(), icon: 'ic_info' as const },
		{ name: 'payTable' as const, label: i18nDerived.payTable(), icon: 'ic_pays' as const },
		{ name: 'settings' as const, label: i18nDerived.settings(), icon: 'ic_gear' as const },
	]);
	const go = (name: 'gameRules' | 'payTable' | 'settings') => {
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateUi.menuOpen = false;
		stateModal.modal = { name };
	};
</script>

{#if stateUi.menuOpen}
	<BarSheet title={gameText('menuTitle')} control="menu" onclose={() => (stateUi.menuOpen = false)}>
		<div class="chips menu">
			{#each rows as row (row.name)}
				<button type="button" onclick={() => go(row.name)}><i><KitArt name={row.icon} dot={2} /></i><span>{row.label}</span></button>
			{/each}
		</div>
		<div class="volumes">
			<!-- a hunting horn for the effects, a lute for the music -->
			<div><KitArt name={stateSound.volumeValueSoundEffect ? 'ic_horn' : 'ic_horn_off'} dot={2} /><VolumeRange bind:value={stateSound.volumeValueSoundEffect} label={words.soundEffectVolume()} /></div>
			<div><KitArt name={stateSound.volumeValueMusic ? 'ic_lute' : 'ic_lute_off'} dot={2} /><VolumeRange bind:value={stateSound.volumeValueMusic} label={words.musicVolume()} /></div>
		</div>
	</BarSheet>
{/if}

<style>
	.menu { grid-template-columns: 1fr !important; }
	.menu button { justify-content: flex-start !important; gap: 12px; }
	.menu i { width: 32px; display: grid; place-items: center; flex: none; }
	.volumes { display: grid; gap: 4px; margin: 12px 0 0; }
	.volumes div { display: grid; grid-template-columns: 40px 1fr; align-items: center; justify-items: center; gap: 12px; height: 40px; padding: 0 8px 0 16px; }
	/* a low window: lower rows, the two volumes side by side */
	@media (max-height: 420px) {
		.menu button { height: 44px !important; }
		.volumes { grid-template-columns: 1fr 1fr; margin: 6px 0 0; }
		.volumes div { padding: 0; gap: 4px; height: 32px; }
	}
	@media (max-height: 300px) {
		.menu { gap: 3px !important; }
		.menu button { height: 32px !important; border-block-width: 14px !important; }
		.volumes { margin: 2px 0 0; }
	}
</style>
