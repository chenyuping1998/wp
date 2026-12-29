<script lang="ts">
	import { GAME_FONT, TITLE_FONT, TITLE_FONT_WEIGHT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { onMount } from 'svelte';

	import { BlurFilter } from 'pixi.js';
	import { EnablePixiExtension } from 'components-pixi';
	import { EnableHotkey } from 'components-shared';
	import { MainContainer } from 'components-layout';
	import { App, Container, Rectangle, Sprite, Text, REM } from 'pixi-svelte';
	import { stateModal, stateReplay, stateUi } from 'state-shared';

	import { UI } from 'components-ui-pixi';
	import GameClock from './GameClock.svelte';
	import { GameVersion } from 'components-ui-html';
	import Modals from './ui/Modals.svelte';
	import ReplayIntro from './ui/ReplayIntro.svelte';

	import { getContext } from '../game/context';
	// side-effect import: paints the shared bet bar in the jungle palette
	import { fitBuyBonusLabel } from '../game/uiTheme';
	import EnableSound from './EnableSound.svelte';
	import EnableGameActor from './EnableGameActor.svelte';
	import EnableTextureMemory from './EnableTextureMemory.svelte';
	import ResumeBet from './ResumeBet.svelte';
	import Sound from './Sound.svelte';
	import Background from './Background.svelte';
	import CornerLogo from './CornerLogo.svelte';
	import LoadingScreen from './LoadingScreen.svelte';
	import Cast from './Cast.svelte';
	import BoardFrame from './BoardFrame.svelte';
	import FlagWave from './FlagWave.svelte';
	import Board from './Board.svelte';
	import ReelDust from './ReelDust.svelte';
	import EntryReveal from './EntryReveal.svelte';
	import ScatterBurst from './ScatterBurst.svelte';
	import FeatureReels from './FeatureReels.svelte';
	import Anticipations from './Anticipations.svelte';
	import SlashMeter from './SlashMeter.svelte';
	import ScatterFly from './ScatterFly.svelte';
	import WinLines from './WinLines.svelte';
	import Win from './Win.svelte';
	import FreeSpinIntro from './FreeSpinIntro.svelte';
	import FreeSpinCounter from './FreeSpinCounter.svelte';
	import FreeSpinOutro from './FreeSpinOutro.svelte';
	import Transition from './Transition.svelte';
	import { portraitBand } from '../game/cornerLogo';
	import { stateGame } from '../game/stateGame.svelte';

	const context = getContext();

	// The clock line top left; the logo art (CornerLogo.svelte) carries the title.
	// Portrait: the strip above the housing holds the logo (left) and the cast's
	// upper body (right, Cast.svelte). The corner logo and the typed name stand
	// down there — the strip's logo carries the title, the clock stays.
	// the Buy plate's caption, fitted to the plate in the player's language
	fitBuyBonusLabel();

	const portrait = $derived(portraitBand(context));
	// short portrait (320x568): the free-game HUD takes the strip's top line
	// right of the clock (hudLayout.portraitCompactStrip), so the name stands down
	// while a feature runs

	// soft depth-of-field on the scene so the reels read as the subject
	// (light: ink line art smears into mud under a strong blur)
	const desktopBlur = [new BlurFilter({ strength: 1.6, quality: 2 })];
	const mobileBlur = [new BlurFilter({ strength: 1, quality: 1 })];
	const backgroundBlur = $derived(context.stateLayoutDerived.canvasSizes().width < 600 ? mobileBlur : desktopBlur);

	onMount(() => (context.stateLayout.showLoadingScreen = true));

	context.eventEmitter.subscribeOnMount({
		buyBonusConfirm: () => {
			stateModal.modal = { name: 'buyBonusConfirm' };
		},
	});
</script>

<App>
	<!-- phone memory (house-rules G10): release decoded images after upload, cap a 3x phone at 2x -->
	<EnableTextureMemory />
	<EnableSound />
	<EnableHotkey />
	<EnableGameActor />
	<EnablePixiExtension />

	<Container filters={backgroundBlur}>
		<Background />
	</Container>
	<!-- corner vignette seats the scene behind the board (generic soft FX texture) -->
	<Sprite
		key="fxVignette"
		width={context.stateLayoutDerived.canvasSizes().width}
		height={context.stateLayoutDerived.canvasSizes().height}
		alpha={0.2}
	/>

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
		<Cast />

		<!-- the chequered flag stands behind the housing: its cut arm is hidden by the frame (brief 1123D §3) -->
		<MainContainer>
			<FlagWave />
		</MainContainer>
		<MainContainer>
			<BoardFrame />
		</MainContainer>

		<!-- label: CastSpine puts the warden's striking forearm directly above
		     this layer (over the symbols, under the UI and the win banners) -->
		<MainContainer label="ht-board">
			<Board />
			<ReelDust />
			<!-- expanded VOLLEY / DUEL / SLASH reels: over the symbols, under the lines -->
			<FeatureReels />
			<Anticipations />
			<ScatterBurst />
			<WinLines />
		</MainContainer>
		<SlashMeter />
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

<Modals>
	{#snippet version()}
		<GameVersion version="0.0.0" />
	{/snippet}
</Modals>
