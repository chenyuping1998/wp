<script lang="ts">
	import { onMount } from 'svelte';

	import { EnablePixiExtension } from 'components-pixi';
	import { EnableHotkey } from 'components-shared';
	import { GameVersion } from 'components-ui-html';
	import { UI } from 'components-ui-pixi';
	import { App, Container, Sprite } from 'pixi-svelte';
	import { stateModal, stateReplay } from 'state-shared';

	import { boardKnock } from '../game/boardKnock.svelte';
	import { getContext } from '../game/context';
	import { GAME_NAME } from '../game/gameName';
	import { lakeShow, shownSegments } from '../game/lakeShow.svelte';
	// paints the shared bet bar in this game's colours (side effect of the import)
	import { fitBuyBonusLabel } from '../game/uiTheme';

	import Background from './Background.svelte';
	import Board from './Board.svelte';
	import BoardFrame from './BoardFrame.svelte';
	import BoardWinLayer from './BoardWinLayer.svelte';
	import { preloadCastRigs } from '../game/castRigLoad.svelte';
	import EnableGameActor from './EnableGameActor.svelte';
	import FeatureCard from './FeatureCard.svelte';
	import FeatureHud from './FeatureHud.svelte';
	import FeatureTotal from './FeatureTotal.svelte';
	import GameClock from './GameClock.svelte';
	import JamSpray from './JamSpray.svelte';
	import LakeRow from './LakeRow.svelte';
	import Lead from './Lead.svelte';
	import LoadingScreen from './LoadingScreen.svelte';
	import Logo from './Logo.svelte';
	import LowWall from './LowWall.svelte';
	import ReelDust from './ReelDust.svelte';
	import ResumeBet from './ResumeBet.svelte';
	import SceneCover from './SceneCover.svelte';
	import SceneLife from './SceneLife.svelte';
	import Sound from './Sound.svelte';
	import WarmUp from './WarmUp.svelte';
	import WaysWins from './WaysWins.svelte';
	import Win from './Win.svelte';
	import Modals from './ui/Modals.svelte';
	import ReplayIntro from './ui/ReplayIntro.svelte';

	const context = getContext();
	const page = $derived(context.stateGameDerived.page());
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	/** the frame and all that is on it are knocked as one piece */
	const knock = $derived({ x: boardKnock.x, y: boardKnock.y });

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

<!-- before the stage, whose children wait for the pictures: the loading screen's button and the cover are heard too -->
<Sound />

<App>
	<EnableHotkey />
	<EnableGameActor />
	<EnablePixiExtension />

	<Container><Background /></Container>
	<Sprite key="lkVignette" width={canvas.width} height={canvas.height} alpha={0.18} />

	<!-- everything that comes and goes sits in a Container of its own: a late mount would land on top (design/check_layer_order.mjs) -->
	<Container>
		{#if context.stateLayout.showLoadingScreen}
			<LoadingScreen onloaded={() => (context.stateLayout.showLoadingScreen = false)} />
		{:else}
			<ResumeBet />

			<Container><LowWall /></Container>
			<!-- on the floor in front of that wall -->
			<Container>
				{#if page.behind}
					<SceneLife scene={context.stateGame.scene} front />
				{/if}
			</Container>
			<Container><Logo /></Container>
			<Container {...knock}><BoardFrame /></Container>
			<Container><Lead /></Container>
			<Container {...knock}><Board /></Container>
			<Container {...knock}><ReelDust /></Container>
			<Container {...knock}>
				<LakeRow {page} seats={lakeShow.seats} segments={shownSegments()} tags={lakeShow.tags} scene={context.stateGame.scene} final={lakeShow.final} slamAt={lakeShow.slamAt} flashAt={lakeShow.flashAt} sixAt={lakeShow.sixAt} over={lakeShow.over} line={lakeShow.line} />
			</Container>
			<Container {...knock}><BoardWinLayer /></Container>
			<Container {...knock}><JamSpray /></Container>
			<Container {...knock}><WaysWins /></Container>
			<Container><FeatureHud /></Container>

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
	<SceneCover />
	<WarmUp />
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
