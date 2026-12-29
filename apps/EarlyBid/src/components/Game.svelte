<script lang="ts">
	import { onMount } from 'svelte';
	import { BlurFilter } from 'pixi.js';

	import { EnablePixiExtension } from 'components-pixi';
	import { EnableHotkey } from 'components-shared';
	import { MainContainer } from 'components-layout';
	import { GameVersion } from 'components-ui-html';
	import { UI } from 'components-ui-pixi';
	import { App, Container, REM, Sprite } from 'pixi-svelte';
	import { stateModal, stateReplay } from 'state-shared';

	import { LOGO_ART } from '../game/artMetrics';
	import { getContext } from '../game/context';
	import { castTopStd, clockFont, cornerLogoScale, nameHitsHousing, portraitBand, portraitLogoBox } from '../game/cornerLogo';
	import { portraitCompactStrip } from '../game/hudLayout';
	import { seatShow } from '../game/seatShow.svelte';
	import { stateGame } from '../game/stateGame.svelte';
	// paints the shared bet bar in this game's colours (side effect of the import)
	import { fitBuyBonusLabel } from '../game/uiTheme';

	import Anticipations from './Anticipations.svelte';
	import Background from './Background.svelte';
	import Board from './Board.svelte';
	import BoardFrame from './BoardFrame.svelte';
	import BoardRail from './BoardRail.svelte';
	import BoardWinLayer from './BoardWinLayer.svelte';
	import Cast from './Cast.svelte';
	import { preloadCastRigs } from './CastRig.svelte';
	import EnableGameActor from './EnableGameActor.svelte';
	import FreeSpinCounter from './FreeSpinCounter.svelte';
	import FreeSpinIntro from './FreeSpinIntro.svelte';
	import FreeSpinOutro from './FreeSpinOutro.svelte';
	import GameClock from './GameClock.svelte';
	import Hush from './Hush.svelte';
	import LoadingScreen from './LoadingScreen.svelte';
	import MultiplierPlate from './MultiplierPlate.svelte';
	import Notice from './Notice.svelte';
	import ReelDust from './ReelDust.svelte';
	import ReserveBoard from './ReserveBoard.svelte';
	import ResumeBet from './ResumeBet.svelte';
	import SaleCounter from './SaleCounter.svelte';
	import SaleGavel from './SaleGavel.svelte';
	import ScatterBurst from './ScatterBurst.svelte';
	import Seats from './Seats.svelte';
	import SwanCloseUp from './SwanCloseUp.svelte';
	import Sound from './Sound.svelte';
	import Transition from './Transition.svelte';
	import Win from './Win.svelte';
	import WinLines from './WinLines.svelte';
	import Modals from './ui/Modals.svelte';
	import ReplayIntro from './ui/ReplayIntro.svelte';

	const context = getContext();
	const GAME_NAME = 'SOLD TO THE SWAN';

	// Corner logo (landscape): gives way to the housing and to the figure's head in a small window (game/cornerLogo.ts).
	const LOGO_W = REM * 11.5;
	const CORNER_LOGO = { width: LOGO_W, height: (LOGO_W * LOGO_ART.h) / LOGO_ART.w, offsetX: 0, inkLeft: LOGO_ART.ink.left, inkBottom: LOGO_ART.ink.bottom };
	const logoScale = $derived(cornerLogoScale(context, CORNER_LOGO, stateGame.featureSplashShow ? null : castTopStd(context, 0.2)));

	// Portrait: the strip above the housing holds the logo on the left and the figure on the right. The logo makes room for
	// whatever has to be told there: the multiplier, the feature's counters.
	const band = $derived(portraitBand(context));
	const telling = $derived(seatShow.length > 0 || stateGame.reserve.show || stateGame.sale.show);
	const compact = $derived(portraitCompactStrip(context) !== null && telling);
	const nameRight = $derived(20 + (318 * clockFont(context)) / 24);
	const hideName = $derived(
		nameHitsHousing(context, nameRight) || nameRight > context.stateLayoutDerived.canvasSizes().width - 8 || band !== null || compact,
	);

	fitBuyBonusLabel();

	// a little depth of field, so the board reads as the subject; the lighter pass on phones
	const desktopBlur = [new BlurFilter({ strength: 1.4, quality: 2 })];
	const mobileBlur = [new BlurFilter({ strength: 0.8, quality: 1 })];
	const blur = $derived(context.stateLayoutDerived.canvasSizes().width < 600 ? mobileBlur : desktopBlur);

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

<!-- before the stage, whose children wait for the pictures: the loading screen's button and the doors are heard too -->
<Sound />

<App>
	<EnableHotkey />
	<EnableGameActor />
	<EnablePixiExtension />

	<Container filters={blur}>
		<Background />
	</Container>
	<Sprite
		key="fxVignette"
		width={context.stateLayoutDerived.canvasSizes().width}
		height={context.stateLayoutDerived.canvasSizes().height}
		alpha={0.18}
	/>

	<!-- everything that comes and goes sits in a Container of its own: a late mount would land on top (design/check_layer_order.mjs) -->
	<Container>
		{#if context.stateLayout.showLoadingScreen}
			<LoadingScreen onloaded={() => (context.stateLayout.showLoadingScreen = false)} />
		{:else}
			<ResumeBet />

			<MainContainer>
				<BoardFrame />
			</MainContainer>
			<Container>
				{#if band && !telling}
					{@const logo = portraitLogoBox(band, LOGO_ART.ink)}
					<Sprite key="swLogo" anchor={0.5} x={logo.x} y={logo.y} width={logo.width} height={logo.height} />
				{/if}
			</Container>
			<MainContainer>
				<Container><Board /></Container>
				<Container><ReelDust /></Container>
				<BoardRail />
				<Container><Anticipations /></Container>
			</MainContainer>

			<Container><Hush /></Container>
			<!-- beside the board, over the dark of the swan's beat: in free spins the swan herself stands there -->
			<Container><Cast /></Container>
			<MainContainer>
				<Seats />
				<Container><SwanCloseUp /></Container>
				<Container><BoardWinLayer /></Container>
				<Container><ScatterBurst /></Container>
				<Container><WinLines /></Container>
			</MainContainer>
			<Container><ReserveBoard /></Container>
			<Container><FreeSpinCounter /></Container>
			<Container><SaleCounter /></Container>
			<Container><MultiplierPlate /></Container>
			<MainContainer>
				<Container><SaleGavel /></Container>
				<Container><Notice /></Container>
			</MainContainer>

			<UI>
				{#snippet gameName()}
					<GameClock name={hideName ? '' : GAME_NAME} />
				{/snippet}
				{#snippet logo()}
					{#if context.stateLayoutDerived.canvasSizes().width >= 480 && logoScale > 0 && !band}
						<Sprite
							key="swLogo"
							anchor={{ x: 1, y: 0 }}
							x={CORNER_LOGO.offsetX * logoScale}
							width={CORNER_LOGO.width * logoScale}
							height={CORNER_LOGO.height * logoScale}
						/>
					{/if}
				{/snippet}
			</UI>

			<Container><Win /></Container>
			<Container><FreeSpinIntro /></Container>
			<Container><FreeSpinOutro /></Container>
		{/if}
	</Container>
	<Transition />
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
