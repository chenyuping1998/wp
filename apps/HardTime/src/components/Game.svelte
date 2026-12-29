<script lang="ts">
	import { GAME_FONT, TITLE_FONT, TITLE_FONT_WEIGHT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { onMount } from 'svelte';

	import { BlurFilter } from 'pixi.js';
	import { EnablePixiExtension } from 'components-pixi';
	import { EnableHotkey } from 'components-shared';
	import { MainContainer } from 'components-layout';
	import { App, Container, Sprite, Text, REM, anchorToPivot } from 'pixi-svelte';
	import { BREATH_AMPLITUDE, breathScale, frameFlashAlpha, sprayBoardScale, sprayColumnAlpha, sprayPushScale, sprayReelImpacts, spraySpinElapsed } from 'utils-slots';
	import { stateModal, stateReplay, stateUi } from 'state-shared';

	import { UiGameName } from 'components-ui-pixi';
	// bet bar v3 (the connected console), mounted by the game: ui/HardTimeUI.svelte
	import HardTimeUI from './ui/HardTimeUI.svelte';
	import { GameVersion } from 'components-ui-html';
	import Modals from './ui/Modals.svelte';
	import ReplayIntro from './ui/ReplayIntro.svelte';
	import InmatePick from './ui/InmatePick.svelte';
	import { stateInmatePick } from '../game/inmatePick.svelte';

	import { getContext } from '../game/context';
	// side-effect import: paints the shared bet bar in the jungle palette
	import '../game/uiTheme';
	import EnableSound from './EnableSound.svelte';
	import EnableGameActor from './EnableGameActor.svelte';
	import ResumeBet from './ResumeBet.svelte';
	import Sound from './Sound.svelte';
	import Background from './Background.svelte';
	import Cast from './Cast.svelte';
	import LoadingScreen from './LoadingScreen.svelte';
	import BoardFrame from './BoardFrame.svelte';
	import Board from './Board.svelte';
	import BoardContainer from './BoardContainer.svelte';
	import SpinBoardLight from './SpinBoardLight.svelte';
	import { BOARD_DIMENSIONS, BOARD_SIZES, SPIN_LIGHT_COLOR } from '../game/constants';
	import ReelDust from './ReelDust.svelte';
	import EntryReveal from './EntryReveal.svelte';
	import ScatterBurst from './ScatterBurst.svelte';
	import Searchlights from './Searchlights.svelte';
	import WildColumns from './WildColumns.svelte';
	import Anticipations from './Anticipations.svelte';
	import WinLines from './WinLines.svelte';
	import Win from './Win.svelte';
	import FreeSpinIntro from './FreeSpinIntro.svelte';
	import FreeSpinCounter from './FreeSpinCounter.svelte';
	import FreeSpinOutro from './FreeSpinOutro.svelte';
	import Transition from './Transition.svelte';
	import { nameHitsHousing, portraitBand, portraitLogoBox } from '../game/cornerLogo';
	import { CORNER_LOGO, LOGO_INK, cornerLogoFit } from '../game/logoArt';
	import { stateGame } from '../game/stateGame.svelte';

	const context = getContext();

	// the corner logo's size and how it yields: game/logoArt.ts
	const logoScale = $derived(cornerLogoFit(context));
	// "13:42 RAP SHEET" ends ~235px in
	// Portrait: the strip above the housing holds the logo (left) and the prisoner's
	// upper body (right, Cast.svelte). The corner logo and the typed name stand
	// down there — the strip's logo carries the title, the clock stays.
	const portrait = $derived(portraitBand(context));
	const hideName = $derived(nameHitsHousing(context, 235) || portrait !== null);

	// soft depth-of-field on the jungle scene so the reels read as the subject
	const desktopBlur = [new BlurFilter({ strength: 4, quality: 3 })];
	const mobileBlur = [new BlurFilter({ strength: 2, quality: 1 })];
	const backgroundBlur = $derived(context.stateLayoutDerived.canvasSizes().width < 600 ? mobileBlur : desktopBlur);

	onMount(() => (context.stateLayout.showLoadingScreen = true));

	// Reel FX v1 (SPEC「轉輪效果第一版要怎麼接」): on the press the board breathes (x1.006 for 300 ms) and the scene
	// pushes in (x1.035, turbo x1.02, ~660 ms), both about the board's centre. The board pivot is in MainContainer
	// coordinates; the scene's is the same point on the canvas.
	const spinBoard = $derived(context.stateGameDerived.boardLayout());
	const spinCamera = $derived.by(() => {
		const main = context.stateLayoutDerived.mainLayout();
		const pivot = anchorToPivot({ anchor: main.anchor, sizes: { width: main.width, height: main.height } });
		return {
			x: main.x + (spinBoard.x - pivot.x) * main.scale,
			y: main.y + (spinBoard.y - pivot.y) * main.scale,
		};
	});
	const lightColor = SPIN_LIGHT_COLOR;
	// the logo takes the press harder than the board (x1.035 over 300 ms), about its own centre
	const logoBreath = $derived(breathScale(spraySpinElapsed(), BREATH_AMPLITUDE.logo));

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

	<Container x={spinCamera.x} y={spinCamera.y} pivot={spinCamera} scale={sprayPushScale()}>
		<Container filters={backgroundBlur}>
			<Background />
		</Container>
	</Container>
	<!-- corner vignette seats the blurred scene behind the board -->
	<Sprite
		key="fxVignette"
		width={context.stateLayoutDerived.canvasSizes().width}
		height={context.stateLayoutDerived.canvasSizes().height}
		alpha={0.9}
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

		<!-- Someone standing at the right edge; behind the board's housing so the
		     reels always win any overlap. See Cast.svelte. -->
		<Cast />

		<MainContainer>
			<Container x={spinBoard.x} y={spinBoard.y} pivot={{ x: spinBoard.x, y: spinBoard.y }} scale={sprayBoardScale()}>
				<BoardFrame />
			</Container>
		</MainContainer>

		<!-- Portrait: the logo in the strip's left half. A running feature's
		     counter takes that slot (FreeSpinCounter.svelte), so it stands down. -->
		{#if portrait && !stateUi.freeSpinCounterShow}
			{@const logo = portraitLogoBox(portrait, LOGO_INK)}
			<Sprite key="hmLogo" anchor={0.5} x={logo.x} y={logo.y} width={logo.width * logoBreath} height={logo.height * logoBreath} />
		{/if}

		<MainContainer label="ht-board">
			<Container x={spinBoard.x} y={spinBoard.y} pivot={{ x: spinBoard.x, y: spinBoard.y }} scale={sprayBoardScale()}>
				<Board />
				<BoardContainer>
					<SpinBoardLight
						width={BOARD_SIZES.width}
						height={BOARD_SIZES.height}
						columns={BOARD_DIMENSIONS.x}
						color={lightColor}
						impacts={sprayReelImpacts()}
						elapsed={spraySpinElapsed()}
						flashAlpha={frameFlashAlpha(spraySpinElapsed())}
						columnAlpha={sprayColumnAlpha}
					/>
				</BoardContainer>
				<ReelDust />
				<WildColumns />
				<Searchlights />
				<Anticipations />
				<ScatterBurst />
				<WinLines />
			</Container>
		</MainContainer>

		<EntryReveal />

		<HardTimeUI>
			{#snippet gameName()}
				<UiGameName name={hideName ? '' : 'RAP SHEET'} />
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
				{#if context.stateLayoutDerived.canvasSizes().width >= 480}
					<!-- The game's logo art (1200×520), not the name typed in the title
					     font: a plain text title in the corner is one of the things
					     review's "low quality assets" tag lists (2026-09-29 audit). -->
					<!-- ink is only the middle 60% of the 1200×520 canvas, so draw it wider
					     than Capo's full-bleed logo to land the letters at the same size -->
					{#if logoScale > 0 && !portrait}
						<!-- anchored at its centre (same rest position as the old top-right anchor) so the press breath
						     grows it in place -->
						{@const lw = CORNER_LOGO.width * logoScale}
						{@const lh = CORNER_LOGO.height * logoScale}
						<Sprite
							key="hmLogo"
							anchor={0.5}
							x={CORNER_LOGO.offsetX * logoScale - lw / 2}
							y={lh / 2}
							width={lw * logoBreath}
							height={lh * logoBreath}
						/>
					{/if}
				{/if}
			{/snippet}
		</HardTimeUI>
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

{#if stateInmatePick.open && !context.stateLayout.showLoadingScreen && stateModal.modal?.name !== 'error'}
	<InmatePick />
{/if}

<Modals>
	{#snippet version()}
		<GameVersion version="0.0.0" />
	{/snippet}
</Modals>
