<script lang="ts">
	import { anchorToPivot } from 'pixi-svelte';
	import { SpinBoardLight } from 'components-pixi';
	import { frameFlashAlpha, sprayBoardScale, sprayColumnAlpha, sprayPushScale, sprayReelImpacts, spraySpinElapsed } from 'utils-slots';
	import { BOARD_DIMENSIONS as REEL_COLUMNS, BOARD_SIZES as REEL_AREA } from '../game/constants';
	import SpinFxBoardContainer from './BoardContainer.svelte';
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
 import CornerBrand from './CornerBrand.svelte';
	import ArtBriefReview from '../dev/ArtBriefReview.svelte';
	const artReview=import.meta.env.DEV && typeof location!=='undefined' && new URLSearchParams(location.search).has('artReview');
	import { GameVersion } from 'components-ui-html';
	import Modals from './ui/Modals.svelte';
	import ReplayIntro from './ui/ReplayIntro.svelte';

	import { getContext } from '../game/context';
	// side-effect import: paints the shared bet bar in the jungle palette
	import { fitBuyBonusLabel } from '../game/uiTheme';
	import EnableSound from './EnableSound.svelte';
	import EnableGameActor from './EnableGameActor.svelte';
	import ResumeBet from './ResumeBet.svelte';
	import Sound from './Sound.svelte';
	import Background from './Background.svelte';
	import Cast from './Cast.svelte';
	import LoadingScreen from './LoadingScreen.svelte';
	import BoardFrame from './BoardFrame.svelte';
	import Board from './Board.svelte';
	import ReelDust from './ReelDust.svelte';
	import EntryReveal from './EntryReveal.svelte';
	import ScatterBurst from './ScatterBurst.svelte';
	import Blocks from './Blocks.svelte';
	import WildTransfer from './WildTransfer.svelte';
	import LadderHud from './LadderHud.svelte';
	import WideReels from './WideReels.svelte';
	import WinLines from './WinLines.svelte';
	import Win from './Win.svelte';
	import WinFlyLayer from './WinFlyLayer.svelte';
	import FreeSpinIntro from './FreeSpinIntro.svelte';
	import FreeSpinCounter from './FreeSpinCounter.svelte';
	import FreeSpinOutro from './FreeSpinOutro.svelte';
	import Transition from './Transition.svelte';
	import { stateGame } from '../game/stateGame.svelte';
	import { sceneFlash } from '../game/boardKick.svelte';
	import BigMomentFx from './BigMomentFx.svelte';

	const context = getContext();
	const spinBoard = $derived(context.stateGameDerived.boardLayout());
	const spinCamera = $derived.by(() => {
		const main = context.stateLayoutDerived.mainLayout();
		const pivot = anchorToPivot({ anchor: main.anchor, sizes: { width: main.width, height: main.height } });
		return {
			x: main.x + (spinBoard.x - pivot.x) * main.scale,
			y: main.y + (spinBoard.y - pivot.y) * main.scale,
		};
	});


	fitBuyBonusLabel();

	// soft depth-of-field on the jungle scene so the reels read as the subject
	// (light: ink line art smears into mud under a strong blur)
	// 2026-11-26 (user: the backdrop must be sharp): no blur on the background any more
	const backgroundBlur: BlurFilter[] = [];

	onMount(() => (context.stateLayout.showLoadingScreen = true));
    $effect(()=>{
        if(!import.meta.env.DEV || context.stateLayout.showLoadingScreen || new URLSearchParams(location.search).get('signatureScene')!=='fg')return;
        stateGame.gameType='freegame';stateUi.freeSpinCounterShow=true;
        context.eventEmitter.broadcast({type:'freeSpinCounterShow'});
        context.eventEmitter.broadcast({type:'freeSpinCounterUpdate',current:3,total:10});
        context.eventEmitter.broadcast({type:'ladderShow'});
    });

	context.eventEmitter.subscribeOnMount({
		buyBonusConfirm: () => {
			stateModal.modal = { name: 'buyBonusConfirm' };
		},
	});
</script>

<App>
 {#if artReview}
  <EnablePixiExtension />
  <ArtBriefReview />
 {:else}
	<EnableSound />
	<EnableHotkey />
	<EnableGameActor />
	<EnablePixiExtension />

	<Container filters={backgroundBlur}>
		<Container x={spinCamera.x} y={spinCamera.y} pivot={spinCamera} scale={sprayPushScale()}><Background /></Container>
	</Container>
	<!-- corner vignette seats the scene behind the board. Light: the backdrop
	     is a paper-and-ink plate and must not go dark (house rule; the cast is
	     warm flat colour with dark-brown outlines and needs the paper behind it) -->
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

		<!-- Someone standing at the right edge; behind the board's housing so the
		     reels always win any overlap. See Cast.svelte. -->
		<Cast />

		<!-- scene tint while a conversion runs (the reference turns the room red;
		     ours is the theme's). Screen space: over the room and the cast, under
		     the housing, the board and the HUD. WildTransfer.svelte drives it. -->
		<!-- 11-27: always mounted (a late {#if} re-attaches as the stage's LAST child, i.e. over the
		     board and the HUD), and the theme's own dark instead of the alchemy template's emerald -->
		<Container>
			{#if stateGame.fogTint > 0}
				<Rectangle
					width={context.stateLayoutDerived.canvasSizes().width}
					height={context.stateLayoutDerived.canvasSizes().height}
					backgroundColor={0x2a0f1c}
					alpha={0.32 * stateGame.fogTint}
				/>
			{/if}
			<!-- the room answers each new WILD: a soft swell of the theme's light round the board
			     (boardKick.sceneFlash, a quick rise and a slower fade; additive, no edge) -->
			{#if sceneFlash() > 0}
				<Sprite
					key="fxGlow"
					anchor={0.5}
					x={context.stateLayoutDerived.canvasSizes().width / 2}
					y={context.stateLayoutDerived.canvasSizes().height * 0.46}
					width={context.stateLayoutDerived.canvasSizes().width * 1.5}
					height={context.stateLayoutDerived.canvasSizes().height * 1.5}
					tint={0xffd27a}
					blendMode="add"
					alpha={0.22 * sceneFlash()}
				/>
			{/if}
			<!-- the big-moment backdrop: each game's own Effekseer-textured show behind the board (round 44) -->
			<BigMomentFx />
		</Container>

		<MainContainer>
		<Container x={spinBoard.x} y={spinBoard.y} pivot={{ x: spinBoard.x, y: spinBoard.y }} scale={sprayBoardScale()}>
			<BoardFrame />
		
		</Container>
</MainContainer>

		<!-- Portrait: the logo in the strip's left half. A running feature's
		     counter takes that slot (FreeSpinCounter.svelte), so it stands down. -->


		<!-- label: CastSpine puts the warden's striking forearm directly above
		     this layer (over the symbols, under the UI and the win banners) -->
		<MainContainer label="ht-board">
		<Container x={spinBoard.x} y={spinBoard.y} pivot={{ x: spinBoard.x, y: spinBoard.y }} scale={sprayBoardScale()}>
			<Board />
			<SpinFxBoardContainer><SpinBoardLight width={REEL_AREA.width} height={REEL_AREA.height} columns={REEL_COLUMNS.x} color={0xf5ca83} impacts={sprayReelImpacts()} elapsed={spraySpinElapsed()} flashAlpha={frameFlashAlpha(spraySpinElapsed())} columnAlpha={sprayColumnAlpha} /></SpinFxBoardContainer>
			<!-- over spinning reels: each game's own Effekseer streaks (speed lines / light wisps / draught), masked to the board -->
			<!-- 12-11 使用者：轉輪時的煙霧（ReelSpinFx：博物館往上的光絲、噴漆往下的速度線）拿掉 -->
			<ReelDust />
			<WideReels />
			<Blocks />
			<WildTransfer />
			<ScatterBurst />
			<WinLines />
		
		</Container>
</MainContainer>
		<LadderHud />

		<EntryReveal />

		<UI>
			{#snippet gameName()}
				<!-- app copy of UiGameName: the shared one is hard-coded white,
				     unreadable on the parchment plate -->
				<GameClock name="" />
			{/snippet}
			{#snippet logo()}{/snippet}
		</UI>
		<WinFlyLayer />
		<CornerBrand />
		<Win />
		<FreeSpinIntro />
		<FreeSpinCounter />
		<FreeSpinOutro />
		<Transition />
	{/if}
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
