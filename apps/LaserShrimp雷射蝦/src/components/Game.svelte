<script lang="ts">
	import { anchorToPivot } from 'pixi-svelte';
	import { SpinBoardLight } from 'components-pixi';
	import { frameFlashAlpha, sprayBoardScale, sprayColumnAlpha, sprayPushScale, sprayReelImpacts, spraySpinElapsed } from 'utils-slots';
	import { BOARD_BEZEL, BOARD_DIMENSIONS as REEL_COLUMNS, BOARD_SIZES as REEL_AREA } from '../game/constants';
	import SpinFxBoardContainer from './BoardContainer.svelte';
	import '../game/gpuAddBlend';
	import { onMount } from 'svelte';
	import { App, Container } from 'pixi-svelte';
	import { EnablePixiExtension } from 'components-pixi';
	import { EnableHotkey } from 'components-shared';
	import { MainContainer } from 'components-layout';
	import { UI } from 'components-ui-pixi';
	import { GameVersion } from 'components-ui-html';
	import { stateModal } from 'state-shared';
	import { getContext } from '../game/context';
	import '../game/uiTheme';
	import EnableGameActor from './EnableGameActor.svelte';
	import ResumeBet from './ResumeBet.svelte';
	import Sound from './Sound.svelte';
	import BarMessage from './BarMessage.svelte';
	import BetLabelDim from './BetLabelDim.svelte';
	import Background from './Background.svelte';
	import LoadingScreen from './LoadingScreen.svelte';
	import Board from './Board.svelte';
	import Shrimp from './Shrimp.svelte';
	import Lasers from './Lasers.svelte';
	import AmmoLog from './AmmoLog.svelte';
	import Wordmark from './Wordmark.svelte';
	import Win from './Win.svelte';
	import ScoreBank from './ScoreBank.svelte';
	import FreeSpinIntro from './FreeSpinIntro.svelte';
	import FreeSpinOutro from './FreeSpinOutro.svelte';
	import FreeSpinCounter from './FreeSpinCounter.svelte';
	import ReplayIntro from './ReplayIntro.svelte';
	import Transition from './Transition.svelte';
	import Modals from './ui/Modals.svelte';

	const context = getContext();
	const spinBoard = $derived(context.stateGameDerived.boardLayout());
	const spinFocus = $derived.by(() => {
		const main = context.stateLayoutDerived.mainLayout();
		return { x: spinBoard.x - (main.width > main.height ? main.width * .24 : 0), y: spinBoard.y };
	});
	let cameraMotion = $state(true);
	const backgroundPush = $derived(cameraMotion ? 1 + (sprayPushScale() - 1) * 1.74 : 1);
	const scenePush = $derived.by(() => {
		if (!cameraMotion) return 1;
		const main = context.stateLayoutDerived.mainLayout();
		const push = 1 + (sprayBoardScale() - 1) * 2.02;
		const halfFrame = (spinBoard.width / 2 + BOARD_BEZEL.overhang.x) * spinBoard.scale;
		const leftFit = spinFocus.x / Math.max(1, spinFocus.x - spinBoard.x + halfFrame);
		const rightFit = (main.width - spinFocus.x) / Math.max(1, spinBoard.x + halfFrame - spinFocus.x);
		return Math.min(push, Math.max(1, Math.min(leftFit, rightFit)));
	});
	const spinCamera = $derived.by(() => {
		const main = context.stateLayoutDerived.mainLayout();
		const pivot = anchorToPivot({ anchor: main.anchor, sizes: { width: main.width, height: main.height } });
		return {
			x: main.x + (spinFocus.x - pivot.x) * main.scale,
			y: main.y + (spinFocus.y - pivot.y) * main.scale,
		};
	});

	const entered = $derived(!context.stateLayout.showLoadingScreen);
	let revealFromLoading = $state(false);
	const showGame = $derived(entered || revealFromLoading);

	onMount(() => {
		const skip = import.meta.env.DEV && new URLSearchParams(window.location.search).has('skipLoading');
		context.stateLayout.showLoadingScreen = !skip;
		const preference = matchMedia('(prefers-reduced-motion: reduce)');
		const update = () => { cameraMotion = !preference.matches; };
		update();
		preference.addEventListener('change', update);
		return () => preference.removeEventListener('change', update);
	});
	context.eventEmitter.subscribeOnMount({
		buyBonusConfirm: () => {
			stateModal.modal = { name: 'buyBonusConfirm' };
		},
	});
</script>

<svelte:head><title>Laser Shrimp</title></svelte:head>
<App>
	<EnableGameActor />
	<EnablePixiExtension />
	<Container label="Spin background push" x={spinCamera.x} y={spinCamera.y} pivot={spinCamera} scale={backgroundPush}>
		<Background />
	</Container>
	<Sound {entered} />
	{#if context.stateApp.loaded}
		{#if entered}
			<EnableHotkey /><ResumeBet /><BetLabelDim /><BarMessage />
		{/if}
		<Container label="Gameplay scene" visible={showGame} eventMode={entered ? 'auto' : 'none'}>
			<MainContainer>
				<Container label="Spin scene push" x={spinFocus.x} y={spinFocus.y} pivot={spinFocus} scale={scenePush}>
					<Board />
					<SpinFxBoardContainer>
						<SpinBoardLight width={REEL_AREA.width} height={REEL_AREA.height} columns={REEL_COLUMNS.x} color={0x6df3ee} impacts={sprayReelImpacts()} elapsed={spraySpinElapsed()} flashAlpha={frameFlashAlpha(spraySpinElapsed())} columnAlpha={sprayColumnAlpha} />
					</SpinFxBoardContainer>
					<Shrimp />
					<FreeSpinCounter />
					<AmmoLog />
					<Lasers />
				</Container>
				<Wordmark visible={entered} />
			</MainContainer>
			<UI>
				{#snippet gameName()}{/snippet}
				{#snippet logo()}{/snippet}
			</UI>
		</Container>
		{#if entered}
			<Win /><FreeSpinIntro /><FreeSpinOutro /><ReplayIntro /><ScoreBank /><Transition />
		{/if}
	{/if}
</App>
{#if context.stateLayout.showLoadingScreen}
	<LoadingScreen oncovered={() => (revealFromLoading = true)}
		onloaded={() => (context.stateLayout.showLoadingScreen = false)} />
{/if}
<Modals>{#snippet version()}<GameVersion version="0.1.0" />{/snippet}</Modals>
