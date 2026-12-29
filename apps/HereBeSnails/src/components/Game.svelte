<script lang="ts">
	import { onMount } from 'svelte';

	import { EnablePixiExtension } from 'components-pixi';
	import { EnableHotkey } from 'components-shared';
	import { GameVersion } from 'components-ui-html';
	import { UI } from 'components-ui-pixi';
	import { App, Container, Sprite } from 'pixi-svelte';
	import { stateModal, stateReplay } from 'state-shared';

	import { getContext } from '../game/context';
	// paints the shared bet bar in this game's colours (side effect of the import)
	import { fitBuyBonusLabel } from '../game/uiTheme';

	import Background from './Background.svelte';
	import Beasts from './Beasts.svelte';
	import Board from './Board.svelte';
	import BoardFrame from './BoardFrame.svelte';
	import BoardWinLayer from './BoardWinLayer.svelte';
	import BossPrize from './BossPrize.svelte';
	import { preloadCastRigs } from '../game/castRigLoad.svelte';
	import ClusterWins from './ClusterWins.svelte';
	import EnableGameActor from './EnableGameActor.svelte';
	import FearBubble from './FearBubble.svelte';
	import FeatureCard from './FeatureCard.svelte';
	import FeatureHud from './FeatureHud.svelte';
	import FeatureTotal from './FeatureTotal.svelte';
	import GameClock from './GameClock.svelte';
	import Lead from './Lead.svelte';
	import LoadingScreen from './LoadingScreen.svelte';
	import Logo from './Logo.svelte';
	import LostHealth from './LostHealth.svelte';
	import PageTurn from './PageTurn.svelte';
	import Projectiles from './Projectiles.svelte';
	import ReelDust from './ReelDust.svelte';
	import ResumeBet from './ResumeBet.svelte';
	import RewardSigns from './RewardSigns.svelte';
	import Sound from './Sound.svelte';
	import StrikeOut from './StrikeOut.svelte';
	import Win from './Win.svelte';
	import Modals from './ui/Modals.svelte';
	import ReplayIntro from './ui/ReplayIntro.svelte';

	const context = getContext();
	const GAME_NAME = 'HERE BE SNAILS';
	const page = $derived(context.stateGameDerived.page());
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());

	fitBuyBonusLabel();
	onMount(() => {
		context.stateLayout.showLoadingScreen = true;
		void preloadCastRigs();
	});
	context.eventEmitter.subscribeOnMount({
		buyBonusConfirm: () => {
			stateModal.modal = { name: 'buyBonusConfirm' };
		},
	});
</script>

<!-- before the stage, whose children wait for the pictures: the loading screen's button and the leaf are heard too -->
<Sound />

<App>
	<EnableHotkey />
	<EnableGameActor />
	<EnablePixiExtension />

	<Container><Background /></Container>
	<Sprite key="maVignette" width={canvas.width} height={canvas.height} alpha={0.18} />

	<!-- everything that comes and goes sits in a Container of its own: a late mount would land on top (design/check_layer_order.mjs) -->
	<Container>
		{#if context.stateLayout.showLoadingScreen}
			<LoadingScreen onloaded={() => (context.stateLayout.showLoadingScreen = false)} />
		{:else}
			<ResumeBet />

			<Container><Logo /></Container>
			<Container><BoardFrame /></Container>
			<!-- its work may come over the frame, never over a symbol (game/marginLayout.ts STAND) -->
			<Container><Lead /></Container>
			<Container><Board /></Container>
			<Container><ReelDust /></Container>
			<Container><Beasts /></Container>
			<Container><FearBubble /></Container>
			<Container><BoardWinLayer /></Container>
			<Container><Projectiles /></Container>
			<Container><LostHealth /></Container>
			<Container><ClusterWins /></Container>
			<Container><FeatureHud /></Container>
			<Container><RewardSigns /></Container>
			<Container><BossPrize /></Container>
			<Container><StrikeOut /></Container>

			<UI>
				{#snippet gameName()}
					<GameClock name={page.clock.name ? GAME_NAME : ''} />
				{/snippet}
				{#snippet logo()}{/snippet}
			</UI>

			<Container><Win /></Container>
			<Container><FeatureCard /></Container>
			<Container><FeatureTotal /></Container>
		{/if}
	</Container>
	<PageTurn />
</App>

{#if stateReplay.waiting}
	<ReplayIntro
		onstart={() => {
			stateReplay.waiting = false;
			stateReplay.startRequested = true;
		}}
	/>
{/if}

<Modals>
	{#snippet version()}
		<GameVersion version="0.0.0" />
	{/snippet}
</Modals>
