<script lang="ts">
	import { GAME_FONT, TITLE_FONT, TITLE_FONT_WEIGHT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { onMount } from 'svelte';

	import { EnablePixiExtension } from 'components-pixi';
	import { EnableHotkey } from 'components-shared';
	import { MainContainer } from 'components-layout';
	import { App, Container } from 'pixi-svelte';
	import { stateModal, stateReplay, stateUi } from 'state-shared';
	import { MediaQuery } from 'svelte/reactivity';

	import { UI } from 'components-ui-pixi';
	import GameClock from './GameClock.svelte';
	import { GameVersion } from 'components-ui-html';
	import Modals from './ui/Modals.svelte';
	import ReplayIntro from './ui/ReplayIntro.svelte';
	import HeroPickCards from './ui/HeroPickCards.svelte';
	import { heroPick, heroPickUi } from '../game/heroPick.svelte';
	import { stateUrlDerived } from 'state-shared';

	import { getContext } from '../game/context';
	// side-effect import: bar v5 and the menus' colours
	import '../game/uiTheme';
	import { cameraPushScale } from '../game/spinBreath.svelte';
	import EnableSound from './EnableSound.svelte';
	import EnableGameActor from './EnableGameActor.svelte';
	import ResumeBet from './ResumeBet.svelte';
	import Sound from './Sound.svelte';
	import Background from './Background.svelte';
	import CornerLogo from './CornerLogo.svelte';
	import LoadingScreen from './LoadingScreen.svelte';
	import Cast from './Cast.svelte';
	import BoardFrame from './BoardFrame.svelte';
	import Board from './Board.svelte';
	import ReelDust from './ReelDust.svelte';
	import EntryReveal from './EntryReveal.svelte';
	import TorchSweep from './TorchSweep.svelte';
	import ZombieLayer from './ZombieLayer.svelte';
	import DawnMeter from './DawnMeter.svelte';
	import FreeSpinCounter from './FreeSpinCounter.svelte';
	import FreeSpinIntro from './FreeSpinIntro.svelte';
	import Anticipations from './Anticipations.svelte';
	import BoardBlasts from './BoardBlasts.svelte';
	import WinLines from './WinLines.svelte';
	import Win from './Win.svelte';
	import FreeSpinOutro from './FreeSpinOutro.svelte';
	import Transition from './Transition.svelte';
	import { stateGame } from '../game/stateGame.svelte';

	const context = getContext();
	const spinBoard = $derived(context.stateGameDerived.boardLayout());
	const reducedMotion = new MediaQuery('(prefers-reduced-motion: reduce)');
	const canvasCentre = $derived.by(() => {
		const main = context.stateLayoutDerived.mainLayout();
		return {
			x: main.x + (spinBoard.x - main.width * main.anchor) * main.scale,
			y: main.y + (spinBoard.y - main.height * main.anchor) * main.scale,
		};
	});
	// The push may carry the frame past the screen's edge for a moment, never a cell.
	const zoomLimit = $derived.by(() => {
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		const scale = context.stateLayoutDerived.mainLayout().scale * spinBoard.scale;
		const halfW = (spinBoard.width * scale) / 2;
		const halfH = (spinBoard.height * scale) / 2;
		if (halfW <= 0 || halfH <= 0) return 0;
		const { x, y } = canvasCentre;
		return Math.max(0, Math.min(x / halfW, (width - x) / halfW, y / halfH, (height - y) / halfH) - 1);
	});
	// Stage-space scenery and MainContainer-space reels share one camera centre.
	const spinZoom = $derived(reducedMotion.current ? 1 : Math.min(1 + zoomLimit, cameraPushScale()));

	// The clock line top left; the logo art (CornerLogo.svelte) carries the title.
	// The survivors' cards: first visit (no stored pick) or opened again from settings / the side figure;
	// only between rounds, never in a replay (SPEC §3-1)
	const showHeroPick = $derived(
		!context.stateLayout.showLoadingScreen &&
			!stateUrlDerived.replay() &&
			(!heroPick.picked || heroPickUi.open) &&
			context.stateXstateDerived.isIdle(),
	);
	onMount(() => (context.stateLayout.showLoadingScreen = true));

	context.eventEmitter.subscribeOnMount({
		buyBonusConfirm: () => {
			stateModal.modal = { name: 'buyBonusConfirm' };
		},
	});
</script>

<App>
	<EnableSound />
	<EnableHotkey />
	<EnableGameActor />
	<EnablePixiExtension />

	<Container label="spin-scenery" x={canvasCentre.x} y={canvasCentre.y} pivot={canvasCentre} scale={spinZoom}>
		<Background />
	</Container>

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

		<!-- the picked survivor, left of the board, behind its housing (Cast.svelte) -->
		<Container label="spin-cast" x={canvasCentre.x} y={canvasCentre.y} pivot={canvasCentre} scale={spinZoom}>
			<Cast />
		</Container>

		<MainContainer>
			<Container label="spin-housing" x={spinBoard.x} y={spinBoard.y} pivot={spinBoard} scale={spinZoom}>
				<BoardFrame />
			</Container>
		</MainContainer>

		<MainContainer label="ht-board">
			<Container label="spin-board" x={spinBoard.x} y={spinBoard.y} pivot={spinBoard} scale={spinZoom}>
				<Board />
				<ReelDust />
				<TorchSweep />
				<Anticipations />
				<ZombieLayer />
				<BoardBlasts />
				<WinLines />
				<DawnMeter />
				<FreeSpinCounter />
			</Container>
		</MainContainer>

		<EntryReveal />

		<UI>
			{#snippet gameName()}
				<!-- the logo art carries the title (CornerLogo): the line shows the clock only -->
				<GameClock name="" />
			{/snippet}
			{#snippet logo()}
				<!-- the logo art is on order (design/INTERIM.md); the name is in the clock line -->
			{/snippet}
		</UI>
		<CornerLogo />
		<Win />
		<FreeSpinIntro />
		<FreeSpinOutro />
		<Transition />
	{/if}
</App>

<!-- DOM, so it lives outside <App> — the pixi tree cannot host HTML. -->
{#if stateReplay.waiting}
	<ReplayIntro
		onstart={() => {
			stateReplay.waiting = false;
			stateReplay.startRequested = true;
		}}
	/>
{/if}

{#if showHeroPick}
	<HeroPickCards />
{/if}

<Modals>
	{#snippet version()}
		<GameVersion version="0.0.0" />
	{/snippet}
</Modals>
