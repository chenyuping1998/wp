<script lang="ts">
	import { onMount } from 'svelte';
	import { EnablePixiExtension } from 'components-pixi';
	import { EnableHotkey } from 'components-shared';
	import { MainContainer } from 'components-layout';
	import { App, Container, Sprite } from 'pixi-svelte';
	import { stateModal, stateReplay, stateBet, stateUrlDerived } from 'state-shared';
	import { GameVersion } from 'components-ui-html';

	import GameUI from './ui/GameUI.svelte';
	import GameNameClock from './GameNameClock.svelte';
	import Modals from './ui/Modals.svelte';
	import ReplayIntro from './ui/ReplayIntro.svelte';

	import { getContext } from '../game/context';
	// side effect: paints the shared bar pieces grey (game/uiTheme.ts)
	import '../game/uiTheme';
	import { useClock, clock } from '../game/clock.svelte';
	import { fx } from '../game/stateFx.svelte';
	import { stageShake } from '../game/bigWinFx';
	import { kickOffset } from '../game/impact';
	import EntryReveal from './EntryReveal.svelte';
	import EnableGameActor from './EnableGameActor.svelte';
	import ResumeBet from './ResumeBet.svelte';
	import Sound from './Sound.svelte';
	import Background from './Background.svelte';
	import LoadingScreen from './LoadingScreen.svelte';
	import Cast from './Cast.svelte';
	import BoardFrame from './BoardFrame.svelte';
	import Board from './Board.svelte';
	import BoardContainer from './BoardContainer.svelte';
	import WinLines from './WinLines.svelte';
	import FxLayer from './FxLayer.svelte';
	import YachtFx from './YachtFx.svelte';
	import BonusBoard from './BonusBoard.svelte';
	import BonusPanel from './BonusPanel.svelte';
	import BigWin from './BigWin.svelte';
	import Banner from './Banner.svelte';
	import Transition from './Transition.svelte';
	import BonusSpinWarm from './BonusSpinWarm.svelte';
	import { portraitBonusLogo, LOGO_SNIPPET_X, FRAME_SCALE_X, FRAME_SCALE_Y } from '../game/stageLayout';
	import LogoSprite from './LogoSprite.svelte';
	import { bandLogo, cornerLogoScale, LOGO_W, LOGO_H } from '../game/logoBand';
	import { wantFeatureArt } from '../game/featureArt.svelte';
	import { loadAfterArt } from '../game/afterArt.svelte';

	const context = getContext();
	useClock();
	/** the reel board stands in the base game and in the FREE GAME; the BONUS has its own board */
	const reelScene = $derived(context.stateGame.scene === 'basegame' || context.stateGame.feature === 'FREE');

	// The big win's screen shake (bigWinFx.ts) moves the stage - backdrop, cast and boards - and not the
	// bar; over-scaled just enough that the backdrop's edges never show. BigWin.svelte shakes its own
	// layer with the same numbers.
	const canvasNow = $derived(context.stateLayoutDerived.canvasSizes());
	// (and the x10 level stamp's shake, fx.shake)
	const shake = $derived(stageShake(fx.bigWin, fx.shake, clock.now, canvasNow));
	// in portrait the host stands behind the housing's top beam and is clipped at it: he takes the
	// housing's kick with it (impact.ts), so no cut line opens above the beam
	const castKick = $derived(context.stateLayoutDerived.layoutType() === 'portrait' ? kickOffset(clock.now) : 0);
	/** START on the loading screen: the entry reveal, on a fresh base game only (not a replay or a resumed round) */
	const startEntry = () => {
		if (stateUrlDerived.replay() || stateBet.betToResume?.active || context.stateGame.scene !== 'basegame') return;
		fx.entry = { start: performance.now() };
	};

	onMount(() => {
		context.stateLayout.showLoadingScreen = true;
	});
	// the FREE GAME / BONUS-only art (featureArt.svelte.ts): loaded at the first trigger (or a resume inside a feature)
	// the after-intro art (afterArt.svelte.ts): fetched once the start set is in, while the intro page is up
	$effect(() => {
		if (context.stateApp.loaded) void loadAfterArt();
	});
	$effect(() => {
		wantFeatureArt(context.stateGame.scene === 'freegame' || context.stateGame.feature !== null);
	});

	// Top-right logo, sized to the room beside or above the board housing and hidden below 40% so it never covers
	// symbols (Deadwood review 2026-10-04); logoBand.ts holds the sizing so the backdrop knows the same box
	const portraitBonus = $derived(context.stateGame.scene === 'freegame' && context.stateLayoutDerived.layoutType() === 'portrait');
	/** stageLayout.ts places the BONUS captain clear of this box */
	const portraitBonusLogoBox = $derived(portraitBonusLogo(context.stateLayoutDerived.canvasSizes().width));
	const logoScale = $derived(cornerLogoScale(context));

	context.eventEmitter.subscribeOnMount({
		buyBonusConfirm: () => {
			stateModal.modal = { name: 'buyBonusConfirm' };
		},
	});
</script>

<App>
	<EnableHotkey />
	<EnableGameActor />
	<EnablePixiExtension />

	<Container pivot={{ x: canvasNow.width / 2, y: canvasNow.height / 2 }} x={canvasNow.width / 2 + shake.x} y={canvasNow.height / 2 + shake.y} scale={1 + shake.k}>
		<!-- 12-08: the scene waits for the start set (the loading screen draws its own plate until then) -->
		{#if context.stateApp.loaded}
			<Background />
		{/if}
	</Container>

	{#if context.stateLayout.showLoadingScreen}
		<LoadingScreen onstart={startEntry} onloaded={() => (context.stateLayout.showLoadingScreen = false)} />
	{:else}
		<ResumeBet />
		<Sound />

		<!-- the stage: shaken by a big win's tiers (the bar and the overlays are not) -->
		<Container pivot={{ x: canvasNow.width / 2, y: canvasNow.height / 2 }} x={canvasNow.width / 2 + shake.x} y={canvasNow.height / 2 + shake.y} scale={1 + shake.k}>
		<MainContainer>
			<!-- the cast first: in portrait it stands behind the housing's top beam -->
			<Container y={castKick}>
				<Cast />
			</Container>
			{#if reelScene}
				<BoardFrame />
			{/if}
		</MainContainer>

		<MainContainer>
			{#if reelScene}
				<Board />
				<BoardContainer>
					<WinLines part="top" />
					<FxLayer space="base" />
					<YachtFx />
				</BoardContainer>
			{:else}
				<BonusBoard />
			{/if}
		</MainContainer>
		</Container>
		<EntryReveal />

		<GameUI>
			{#snippet gameName()}
				<GameNameClock name="" />
			{/snippet}
			{#snippet logo()}
				{#if portraitBonus}
					<LogoSprite x={portraitBonusLogoBox.x - LOGO_SNIPPET_X(context.stateLayoutDerived.canvasSizes().width)} y={portraitBonusLogoBox.y} width={portraitBonusLogoBox.width} height={portraitBonusLogoBox.height} />
				{:else if logoScale > 0 && !bandLogo(context)}
					<LogoSprite x={-LOGO_W * logoScale} y={0} width={LOGO_W * logoScale} height={LOGO_H * logoScale} />
				{/if}
			{/snippet}
		</GameUI>
		<Banner />
		<BigWin />
		<BonusPanel />
		<!-- under the transition's wall: the BONUS seats' spin set up on the GPU out of sight (12-15) -->
		<BonusSpinWarm />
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
