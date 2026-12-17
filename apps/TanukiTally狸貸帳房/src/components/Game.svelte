<script lang="ts">
	import '../game/renderBudget';
	import { onMount } from 'svelte';
	import { EnablePixiExtension } from 'components-pixi';
	import { EnableHotkey } from 'components-shared';
	import { MainContainer } from 'components-layout';
	import { App, Container, Sprite } from 'pixi-svelte';
	import { stateModal, stateReplay, stateBet, stateUrlDerived } from 'state-shared';
	import { GameVersion } from 'components-ui-html';
	import { sprayBoardScale, sprayPushScale } from 'utils-slots';

	import GameUI from './ui/GameUI.svelte';
	import GameNameClock from './GameNameClock.svelte';
	import Modals from './ui/Modals.svelte';
	import ReplayIntro from './ui/ReplayIntro.svelte';

	import { getContext } from '../game/context';
	// side effect: paints the shared bar pieces grey (game/uiTheme.ts)
	import '../game/uiTheme';
	import { useClock, clock } from '../game/clock.svelte';
	import { fx } from '../game/stateFx.svelte';
	import { bigWinShake } from '../game/bigWinFx';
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
	import BonusBoard from './BonusBoard.svelte';
	import BonusPanel from './BonusPanel.svelte';
	import BigWin from './BigWin.svelte';
	import Banner from './Banner.svelte';
	import Transition from './Transition.svelte';
	import { hangingLogo } from '../game/logoSign';
	import LogoSprite from './LogoSprite.svelte';

	const context = getContext();
	useClock();

	// The big win's screen shake (bigWinFx.ts) moves the stage - backdrop, cast and boards - and not the
	// bar; over-scaled just enough that the backdrop's edges never show. BigWin.svelte shakes its own
	// layer with the same numbers.
	const canvasNow = $derived(context.stateLayoutDerived.canvasSizes());
	const shake = $derived(bigWinShake(fx.bigWin, clock.now, canvasNow));
	const spinBoard = $derived(context.stateGameDerived.boardLayout());
	const spinCamera = $derived.by(() => {
		const main = context.stateLayoutDerived.mainLayout();
		return {
			x: main.x + (spinBoard.x - main.width * main.anchor) * main.scale,
			y: main.y + (spinBoard.y - main.height * main.anchor) * main.scale,
		};
	});
	// in portrait the miner stands behind the housing's top beam and is clipped at it: he takes the
	// housing's kick with it (impact.ts), so no cut line opens above the beam
	const castKick = $derived(context.stateGame.scene === 'basegame' && context.stateLayoutDerived.layoutType() === 'portrait' ? kickOffset(clock.now) : 0);
	/** START on the loading screen: the entry reveal, on a fresh base game only (not a replay or a resumed round) */
	const startEntry = () => {
		if (stateUrlDerived.replay() || stateBet.betToResume?.active || context.stateGame.scene !== 'basegame') return;
		fx.entry = { start: performance.now() };
	};

	onMount(() => {
		context.stateLayout.showLoadingScreen = true;
	});

	// Top-right logo, sized to the room beside or above the board housing and
	// hidden below 40% so it never covers symbols (Deadwood review 2026-10-04).
	const LOGO_W = 220;
	const LOGO_H = LOGO_W * 0.375;
	const LOGO_INSET = 20;
	const FRAME_SCALE = 1.1;
	const portraitBonus = $derived(context.stateGame.scene === 'freegame' && context.stateLayoutDerived.layoutType() === 'portrait');
	const portraitBonusLogoWidth = $derived(Math.min(200, context.stateLayoutDerived.canvasSizes().width * 0.47));
	const logoScale = $derived.by(() => {
		const canvas = context.stateLayoutDerived.canvasSizes();
		const main = context.stateLayoutDerived.mainLayout();
		const board = context.stateGameDerived.boardLayout();
		const halfW = (board.width * board.scale * FRAME_SCALE) / 2;
		const halfH = (board.height * board.scale * FRAME_SCALE) / 2;
		const right = main.x + (board.x + halfW - main.width * main.anchor) * main.scale;
		const top = main.y + (board.y - halfH - main.height * main.anchor) * main.scale;
		const besideW = canvas.width - LOGO_INSET - right - 6;
		const above = top - 6;
		const s = Math.min(1, Math.max(besideW / LOGO_W, above / LOGO_H));
		return s < 0.4 ? 0 : s;
	});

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
		<Container x={spinCamera.x} y={spinCamera.y} pivot={spinCamera} scale={context.stateGame.scene === 'basegame' ? sprayPushScale() : 1}>
			<Background />
		</Container>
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
			{#if context.stateGame.scene === 'basegame'}
				<Container x={spinBoard.x} y={spinBoard.y} pivot={spinBoard} scale={sprayBoardScale()}>
					<BoardFrame />
				</Container>
			{/if}
		</MainContainer>

		<MainContainer>
			{#if context.stateGame.scene === 'basegame'}
				<Container x={spinBoard.x} y={spinBoard.y} pivot={spinBoard} scale={sprayBoardScale()}>
					<Board />
					<BoardContainer>
						<WinLines />
						<FxLayer space="base" />
					</BoardContainer>
				</Container>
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
					<LogoSprite x={36 - context.stateLayoutDerived.canvasSizes().width} y={36} width={portraitBonusLogoWidth} height={portraitBonusLogoWidth * 0.375} />
				{:else if logoScale > 0 && !(context.stateGame.scene === 'basegame' && hangingLogo(context))}
					<LogoSprite x={-LOGO_W * logoScale} y={0} width={LOGO_W * logoScale} height={LOGO_H * logoScale} />
				{/if}
			{/snippet}
		</GameUI>
		<Banner />
		<BigWin />
		<BonusPanel />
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
