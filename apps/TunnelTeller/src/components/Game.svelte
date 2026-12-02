<script lang="ts">
	import { onMount } from 'svelte';
	import { EnablePixiExtension } from 'components-pixi';
	import { EnableHotkey } from 'components-shared';
	import { MainContainer } from 'components-layout';
	import { App, Container, Sprite } from 'pixi-svelte';
	import { stateModal, stateReplay } from 'state-shared';
	import { GameVersion } from 'components-ui-html';

	import GameUI from './ui/GameUI.svelte';
	import GameNameClock from './GameNameClock.svelte';
	import Modals from './ui/Modals.svelte';
	import ReplayIntro from './ui/ReplayIntro.svelte';

	import { getContext } from '../game/context';
	// side effect: paints the shared bar pieces grey (game/uiTheme.ts)
	import '../game/uiTheme';
	import { useClock } from '../game/clock.svelte';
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

	const context = getContext();
	useClock();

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

	<Container>
		<Background />
	</Container>

	{#if context.stateLayout.showLoadingScreen}
		<LoadingScreen onstart={() => {}} onloaded={() => (context.stateLayout.showLoadingScreen = false)} />
	{:else}
		<ResumeBet />
		<Sound />

		<MainContainer>
			<!-- the cast first: in portrait it stands behind the housing's top beam -->
			<Cast />
			{#if context.stateGame.scene === 'basegame'}
				<BoardFrame />
			{/if}
		</MainContainer>

		<MainContainer>
			{#if context.stateGame.scene === 'basegame'}
				<Board />
				<BoardContainer>
					<WinLines />
					<FxLayer space="base" />
				</BoardContainer>
			{:else}
				<BonusBoard />
			{/if}
		</MainContainer>

		<GameUI>
			{#snippet gameName()}
				<GameNameClock name="" />
			{/snippet}
			{#snippet logo()}
				{#if portraitBonus}
					<Sprite key="ttLogo" x={36 - context.stateLayoutDerived.canvasSizes().width} y={36} width={portraitBonusLogoWidth} height={portraitBonusLogoWidth * 0.375} />
				{:else if logoScale > 0}
					<Sprite key="ttLogo" x={-LOGO_W * logoScale} y={0} width={LOGO_W * logoScale} height={LOGO_H * logoScale} />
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
