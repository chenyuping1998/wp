<script lang="ts">
	import '../game/renderBudget';
	import { GAME_FONT, TITLE_FONT, TITLE_FONT_WEIGHT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { onMount } from 'svelte';

	import { EnablePixiExtension } from 'components-pixi';
	import { EnableHotkey } from 'components-shared';
	import { MainContainer } from 'components-layout';
	import { App, Container } from 'pixi-svelte';
	import { sprayPushScale, sprayReelImpacts } from 'utils-slots';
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
	// side-effect import: paints the shared bet bar in the jungle palette
	import { fitBuyBonusLabel } from '../game/uiTheme';
	import EnableSound from './EnableSound.svelte';
	import EnableGameActor from './EnableGameActor.svelte';
	import ResumeBet from './ResumeBet.svelte';
	import Sound from './Sound.svelte';
	import Background from './Background.svelte';
	import CornerLogo from './CornerLogo.svelte';
	import LoadingScreen from './LoadingScreen.svelte';
	import Cast from './Cast.svelte';
	import HeroBodySheets from './HeroBodySheets.svelte';
	import BoardFrame from './BoardFrame.svelte';
	import Board from './Board.svelte';
	import ReelDust from './ReelDust.svelte';
	import EntryReveal from './EntryReveal.svelte';
	import ScatterBurst from './ScatterBurst.svelte';
	import FeatureReels from './FeatureReels.svelte';
	import HeroLayer from './HeroLayer.svelte';
	import Anticipations from './Anticipations.svelte';
	import ScatterFly from './ScatterFly.svelte';
	import WinLines from './WinLines.svelte';
	import Win from './Win.svelte';
	import FreeSpinIntro from './FreeSpinIntro.svelte';
	import FreeSpinCounter from './FreeSpinCounter.svelte';
	import FreeSpinOutro from './FreeSpinOutro.svelte';
	import Transition from './Transition.svelte';
	import { housingRect, portraitBand } from '../game/cornerLogo';
	import { barFootprint } from '../game/barFootprint.svelte';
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
	const zoomLimit = $derived.by(() => {
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		const frame = housingRect(context);
		const halfW = (frame.right - frame.left) / 2;
		const halfH = (frame.bottom - frame.top) / 2;
		const controlsTop = barFootprint.scale ? barFootprint.top : height;
		if (halfW <= 0 || halfH <= 0) return 0;
		return Math.max(0, Math.min(
			(frame.left - 2) / halfW,
			(width - frame.right - 2) / halfW,
			(frame.top - 2) / halfH,
			(controlsTop - frame.bottom - 2) / halfH,
		));
	});
	// Stage-space scenery and MainContainer-space reels share one camera centre.
	const spinZoom = $derived(reducedMotion.current ? 1 : Math.min(1 + zoomLimit, sprayPushScale()));
	const reelRecoil = $derived.by(() => {
		if (reducedMotion.current) return 0;
		const hit = sprayReelImpacts().at(-1);
		return hit ? Math.sin(3 * Math.PI * hit.age) * (1 - hit.age) ** 2 * hit.strength * 13 : 0;
	});

	// The clock line top left; the logo art (CornerLogo.svelte) carries the title.
	// Portrait: the strip above the housing holds the logo (left) and the cast's
	// upper body (right, Cast.svelte). The corner logo and the typed name stand
	// down there — the strip's logo carries the title, the clock stays.
	// the Buy plate's caption, fitted to the plate in the player's language
	fitBuyBonusLabel();

	const portrait = $derived(portraitBand(context));

	// Hero Squad pick cards: first visit (no stored pick) or opened again from settings / the side figure;
	// only between rounds, never in a replay (SPEC §3-1)
	const showHeroPick = $derived(
		!context.stateLayout.showLoadingScreen &&
			!stateUrlDerived.replay() &&
			(!heroPick.picked || heroPickUi.open) &&
			context.stateXstateDerived.isIdle(),
	);
	// short portrait (320x568): the free-game HUD takes the strip's top line
	// right of the clock (hudLayout.portraitCompactStrip), so the name stands down
	// while a feature runs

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

		<!-- The side character stands right of the board (Cast.svelte): the driver in the base game,
		     the rival in the free games once her rig is exported (until then nobody, design/INTERIM.md).
		     Behind the board's housing so the reels always win any overlap. -->
		<Container label="spin-cast" x={canvasCentre.x} y={canvasCentre.y} pivot={canvasCentre} scale={spinZoom}>
			<Cast />
		</Container>
		<!-- only the picked hero's body sheets stay in memory (iPhone 12 FG crash, 2026-12-19) -->
		<HeroBodySheets />

		<MainContainer>
			<Container label="spin-housing" x={spinBoard.x} y={spinBoard.y + reelRecoil} pivot={spinBoard} scale={spinZoom}>
				<BoardFrame />
			</Container>
		</MainContainer>

		<!-- label: CastSpine puts the warden's striking forearm directly above
		     this layer (over the symbols, under the UI and the win banners) -->
		<MainContainer label="ht-board">
			<Container label="spin-board" x={spinBoard.x} y={spinBoard.y + reelRecoil} pivot={spinBoard} scale={spinZoom}>
				<Board />
				<ReelDust />
				<FeatureReels />
				<HeroLayer />
				<Anticipations />
				<ScatterBurst />
				<WinLines />
			</Container>
		</MainContainer>
		<!-- 12-12: no SLASH meter in Hero Squad (Loot Knight's; SlashMeter.svelte is kept unmounted) -->
		<ScatterFly />

		<EntryReveal />

		<UI>
			{#snippet gameName()}
				<!-- app copy of UiGameName: the shared one is hard-coded white,
				     unreadable on the parchment plate -->
				<!-- the logo art carries the title (CornerLogo): the line shows the clock only -->
				<GameClock name="" />
			{/snippet}
			{#snippet logo()}
				<!--
					The top-right title is the house convention (HotMiami, Moooo and
					GoBananas all repeat the game name here), so the CONTENT stays.
					What does not survive a narrow viewport is having it at all: the
					top-left slot already prints the clock and the same name, both are
					pinned 20px from their own edge, and at 375 CSS px wide the two
					strings run into each other — "CAPO NOSTRA" over "CAPO NOSTRA"
					rendered as "CAPO NOSTOSTRA" in portrait.

					Measured on the portrait build: the left string occupies ~260 CSS px
					and this one ~120, so they need ~420 to clear. 480 leaves margin and
					covers Mobile S at 360. Below it the duplicate is simply not drawn —
					nothing is lost, the name is still on screen top-left.
				-->
				<!-- the logo art is on order (design/INTERIM.md); the name is in the clock line -->
			{/snippet}
		</UI>
		<CornerLogo />
		<Win />
		<FreeSpinIntro />
		<FreeSpinCounter />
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
