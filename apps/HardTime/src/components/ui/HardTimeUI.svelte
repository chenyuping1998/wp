<script lang="ts">
	// The game's UI root, in place of components-ui-pixi's <UI>: the same
	// pieces as the shared UI.svelte + UIDefault.svelte (space-hold, the shift
	// shortcuts when uiTheme.platformUx asks for them, the fade on uiShow /
	// uiHide), with bar v3 (./MummyBar.svelte) as the one layout in every
	// orientation. The shared package in this workspace has no customLayout
	// hook to plug a game's bar into, and the bar replaces all of its layouts
	// anyway, so the game mounts it here and the package stays untouched for the
	// other games built from it (Turf War and Capo Nostra share this workspace).
	// Pickle Panic's root (2026-11-10), ported to Hard Time 2026-11-12.
	//
	// Replay: as in the shared UI, a replay the game drives itself
	// (stateReplay.enabled, set by ResumeBet) keeps the game's own bar, which
	// then shows its replay control; the template's bare replay strip is only
	// for a replay the game has not taken over.
	import type { Snippet } from 'svelte';
	import { stateReplay, stateUi } from 'state-shared';
	import { EnableSpaceHold } from 'components-shared';
	import UIReplay from 'components-ui-pixi/src/components/UIReplay.svelte';
	import UiFadeContainer from 'components-ui-pixi/src/components/UiFadeContainer.svelte';
	import EnableShortcuts from 'components-ui-pixi/src/components/EnableShortcuts.svelte';
	import { platformUx } from 'components-ui-pixi/src/platformUx.svelte';

	import { stateInmatePick } from '../../game/inmatePick.svelte';
	import MummyBar from './MummyBar.svelte';

	const props: { gameName: Snippet; logo: Snippet } = $props();
	// Engine [228], v34 self-check 2026-12-24: the keyboard belongs to whatever is on top. While the pick screen is up,
	// Shift+B / Shift+A opened the buy menu and the autoplay panel behind it and Shift+arrows changed the bet unseen;
	// while the rounds panel is up, the Space that closes it must not turn into a hold that chains rounds. Unmounted
	// rather than disabled: the key still down when they come back is a repeat, which OnHotkey ignores.
	let roundsPanelOpen = $state(false);
	const bareReplay = $derived(!stateReplay.enabled && stateUi.config.mode === 'replay');
</script>

{#if bareReplay}
	<UIReplay gameName={props.gameName} logo={props.logo} />
{:else}
	{#if !roundsPanelOpen && !stateInmatePick.open}
		<EnableSpaceHold />
	{/if}
	{#if platformUx()?.shortcuts && !stateInmatePick.open}
		<EnableShortcuts />
	{/if}
	<UiFadeContainer>
		<MummyBar gameName={props.gameName} logo={props.logo} onroundspanel={(open) => (roundsPanelOpen = open)} />
	</UiFadeContainer>
{/if}
