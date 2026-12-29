<script lang="ts">
	// The game's UI root, in place of components-ui-pixi's <UI>: the same
	// pieces as the shared UI.svelte + UIDefault.svelte (space-hold, the shift
	// shortcuts when uiTheme.platformUx asks for them, the fade on uiShow /
	// uiHide), with bar v3 (./MummyBar.svelte) as the one layout in every
	// orientation. The shared package in this workspace has no customLayout
	// hook to plug a game's bar into, and the bar replaces all of its layouts
	// anyway, so the game mounts it here and the package stays untouched for the
	// other games built from it. Static Shift, 2026-11-10 (from Pickle Panic's).
	//
	// Replay: as in the shared UI, a replay the game drives itself
	// (stateReplay.enabled, set by ResumeBet) keeps the game's own bar, which
	// then shows its replay control; the template's bare replay strip is only
	// for a replay the game has not taken over.
	import type { Snippet } from 'svelte';
	import { stateModal, stateReplay, stateUi } from 'state-shared';
	import { EnableSpaceHold } from 'components-shared';
	import UIReplay from 'components-ui-pixi/src/components/UIReplay.svelte';
	import UiFadeContainer from 'components-ui-pixi/src/components/UiFadeContainer.svelte';
	import EnableShortcuts from 'components-ui-pixi/src/components/EnableShortcuts.svelte';
	import { platformUx } from 'components-ui-pixi/src/platformUx.svelte';

	import MummyBar from './MummyBar.svelte';
	import BuySign from './BuySign.svelte';

	const props: { gameName: Snippet; logo: Snippet } = $props();
	// 12-28 (as Tunnel Teller v42): while the rounds panel is up, the Space that closes it must not turn into a hold that
	// chains rounds. Unmounted rather than disabled: the key still down when it comes back is a repeat, which is ignored.
	let roundsPanelOpen = $state(false);
	// 12-28: a Space still down when the window loses the keyboard (alt-tab, a click into the page around the game) never
	// sends its keyup here, and the hold went on betting with nobody at the keys: let go of it the way the key would.
	$effect(() => {
		const release = () => window.dispatchEvent(new KeyboardEvent('keyup', { key: ' ' }));
		window.addEventListener('blur', release);
		return () => window.removeEventListener('blur', release);
	});
	const bareReplay = $derived(!stateReplay.enabled && stateUi.config.mode === 'replay');
</script>

{#if bareReplay}
	<UIReplay gameName={props.gameName} logo={props.logo} />
{:else}
	<!-- 12-17 self-check [171]: a replay places no bets, so held Space is not wired
	     either (the shift shortcuts drop their bet keys during a replay themselves) -->
	{#if !stateReplay.enabled && !roundsPanelOpen}
		<EnableSpaceHold />
	{/if}
	<!-- not over the connection error: Shift+I / Shift+P put the rules in its place and the way to reload was gone -->
	{#if platformUx()?.shortcuts && stateModal.modal?.name !== 'error'}
		<EnableShortcuts />
	{/if}
	<UiFadeContainer>
		<!-- 12-09: a wide screen's buy tile hangs beside the board (Sumo Monkey's layout) -->
		<BuySign />
		<MummyBar gameName={props.gameName} logo={props.logo} onroundspanel={(open) => (roundsPanelOpen = open)} />
	</UiFadeContainer>
{/if}
