<script lang="ts">
	import '../game/gpuAddBlend';
	import { onMount } from 'svelte';

	import { EnablePixiExtension } from 'components-pixi';
	import { EnableHotkey } from 'components-shared';
	import { MainContainer } from 'components-layout';
	import { App, Container } from 'pixi-svelte';
	import { stateModal } from 'state-shared';

	import { UI, UiGameName } from 'components-ui-pixi';
	import { GameVersion } from 'components-ui-html';
	import Modals from './ui/Modals.svelte';

	import { getContext } from '../game/context';
	// side-effect import: paints the shared bet bar in this game's palette
	import '../game/uiTheme';
	import EnableSound from './EnableSound.svelte';
	import EnableGameActor from './EnableGameActor.svelte';
	import ResumeBet from './ResumeBet.svelte';
	import Sound from './Sound.svelte';
	import BetLabelDim from './BetLabelDim.svelte';
	import BarMessage from './BarMessage.svelte';
	import Background from './Background.svelte';
	import LoadingScreen from './LoadingScreen.svelte';
	import BoardFrame from './BoardFrame.svelte';
	import Board from './Board.svelte';
	import EntryReveal from './EntryReveal.svelte';
	import ScatterBurst from './ScatterBurst.svelte';
	import TumbleLayer from './TumbleLayer.svelte';
	import Anticipations from './Anticipations.svelte';
	import ScatterWins from './ScatterWins.svelte';
	import MedusaThrow from './MedusaThrow.svelte';
	import Medusa from './Medusa.svelte';
	import { boardShake } from '../game/boardShake.svelte';
	import Win from './Win.svelte';
	import FreeSpinIntro from './FreeSpinIntro.svelte';
	import FreeSpinCounter from './FreeSpinCounter.svelte';
	import FreeSpinOutro from './FreeSpinOutro.svelte';
	import CastCharge from './CastCharge.svelte';
	import ReplayIntro from './ReplayIntro.svelte';
	import Transition from './Transition.svelte';

	const context = getContext();
	// local art QA only: lets a browser console raise a panel or a banner and hold it (stripped from builds)
	if (import.meta.env.DEV) (globalThis as typeof globalThis & { __dragonEmit?: unknown }).__dragonEmit = context.eventEmitter;


	// x100 pearl: the whole picture is knocked once (boardShake.joltScene, ATG 戰神賽特 red ball)
	$effect(() => {
		context.stateApp.pixiApplication?.stage.position.set(boardShake.stageX, boardShake.stageY);
	});

	onMount(() => (context.stateLayout.showLoadingScreen = true));

	context.eventEmitter.subscribeOnMount({
		buyBonusConfirm: () => {
			context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_buybonus_confirm' });
			stateModal.modal = { name: 'buyBonusConfirm' };
		},
	});
</script>

<App>
	<EnableSound />
	<EnableHotkey />
	<EnableGameActor />
	<EnablePixiExtension />

	<!-- Scene owns fixed architecture and three restrained background actions. -->
	<Background />

	{#if context.stateLayout.showLoadingScreen}
		<LoadingScreen onloaded={() => (context.stateLayout.showLoadingScreen = false)} />
	{:else}
		<ResumeBet />
		<!--
			The reason why <Sound /> is rendered after clicking the loading screen:
			"Autoplay with sound is allowed if: The user has interacted with the domain (click, tap, etc.)."
			Ref: https://developer.chrome.com/blog/autoplay
		-->
		<Sound />
		<BetLabelDim />
		<BarMessage />

		<MainContainer>
			<BoardFrame />
		</MainContainer>

		<MainContainer>
			<!-- order is the draw order; Medusa stands beside the board, behind the orbs -->
			<Medusa />
			<Board />
			<TumbleLayer />
			<Anticipations />
			<ScatterBurst />
			<ScatterWins />
			<!-- Multipliers draw in their reserved slots; settlement flies their values to the readout. -->
			<MedusaThrow />
		</MainContainer>

		<UI>
			{#snippet gameName()}
				<Container scale={0.62}><UiGameName name="FISHNET FATALE" /></Container>
			{/snippet}
			{#snippet logo()}
				<!-- The painted wordmark is mounted on the fixed board frame. -->
			{/snippet}
		</UI>
		<!-- the loading gate's second half: its backdrop fades off the board, the cast and the bar together -->
		<EntryReveal />
		<FreeSpinIntro />
		<FreeSpinCounter />
		<!-- the big win is a full-screen scene (11-18): over the FG counter, under the FG end card -->
		<Win />
		<FreeSpinOutro />
		<!-- the caster's prop charging on the FS plaques: over their dimming, under the portal. The plaques, the end card
		     and the portal mount inside {#if} and are appended to the stage when they show, so mount order alone put the
		     plaque's dimming over the glow (Fishnet 12-13: the glow never showed on the plaque). zIndex 1 keeps the glow
		     above every plaque; the portal shares it and, mounted later, stays above the glow (stable sort). -->
		<Container zIndex={1}><MainContainer><CastCharge /></MainContainer></Container>

		<Container zIndex={1}><Transition /></Container>
	{/if}
</App>

<!--
	The replay card is DOM (Stake review 2026-12-03: laid out like the example card),
	so it lives outside <App>, over the canvas. Inert unless ?replay=true.
-->
<ReplayIntro />


<Modals>
	{#snippet version()}
		<GameVersion version="0.0.0" />
	{/snippet}
</Modals>
