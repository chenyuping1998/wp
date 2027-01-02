<script lang="ts">
	// must stay first: caps the renderer before pixi-svelte initialises (iPhone 12 memory)
	import '../game/renderBudget';
	import '../game/gpuAddBlend';
	import SpinKick from './SpinKick.svelte';
	import { boardCentreOnCanvas, cameraPushScale, spinBreathElapsed } from '../game/spinBreath.svelte';
	import { breathScale } from '../game/reelFxV1';
	import { onMount } from 'svelte';
	import {onDestroy} from 'svelte';
	import { recoil } from '../game/recoil.svelte';
	import { stage } from '../game/stage.svelte';
	import Standoff from './Standoff.svelte';
	import { Tween } from 'svelte/motion';
	import { cubicInOut } from 'svelte/easing';
	import { SECOND } from 'constants-shared/time';

	import { BlurFilter } from 'pixi.js';
	import { EnablePixiExtension } from 'components-pixi';
	import { EnableHotkey } from 'components-shared';
	import { MainContainer } from 'components-layout';
	import { App, Container, Sprite } from 'pixi-svelte';
	import { stateModal, stateBet } from 'state-shared';

	import { UI, UiGameName } from 'components-ui-pixi';
	import { GameVersion } from 'components-ui-html';
	import Modals from './ui/Modals.svelte';
	import ReplayIntro from './ui/ReplayIntro.svelte';
	import { stateReplay } from 'state-shared';

	import { getContext } from '../game/context';
	// side-effect import: paints the shared bet bar in the game's palette
	import '../game/uiTheme';
	import EnableGameActor from './EnableGameActor.svelte';
	import ResumeBet from './ResumeBet.svelte';
	import Sound from './Sound.svelte';
	import Background from './Background.svelte';
	import LoadingScreen from './LoadingScreen.svelte';
	import BoardFrame from './BoardFrame.svelte';
	import Hostess from './Hostess.svelte';
	import Board from './Board.svelte';
	import IdleActs from './IdleActs.svelte';
	import ReelDust from './ReelDust.svelte';
	import SaloonEntry from './SaloonEntry.svelte';
	import { moonEntryPose, playGreenhouseEntry } from '../game/greenhouseEntry';
	import ScatterBurst from './ScatterBurst.svelte';
	import FxWarm from './FxWarm.svelte';
	import BoardCracks from './BoardCracks.svelte';
	import ShowdownLayer from './ShowdownLayer.svelte';
	import Anticipations from './Anticipations.svelte';
	import WinLines from './WinLines.svelte';
	import HostessPick from './ui/HostessPick.svelte';
	import { hostessPick, hostessOfKey } from '../game/hostessPlay.svelte';
	import { stateUrlDerived } from 'state-shared';
	import Win from './Win.svelte';
	import FreeSpinIntro from './FreeSpinIntro.svelte';
	import FreeSpinCounter from './FreeSpinCounter.svelte';
	import FreeSpinOutro from './FreeSpinOutro.svelte';
	import Transition from './Transition.svelte';

	const context = getContext();
	let entryElapsed = $state<number | null>(null);
	let entry: ReturnType<typeof playGreenhouseEntry> | undefined;
	const showGame = () => { context.stateLayout.showLoadingScreen = false; };
	const finishEntry = () => {
		entryElapsed = null;
		context.stateGame.entryReady = true;
	};
	function enterGame() {
		if (!context.stateLayout.showLoadingScreen || entryElapsed !== null) return;
		if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
			showGame();
			finishEntry();
			context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'entryReveal' });
			return;
		}
		entryElapsed = 0;
		context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'entrySteps' });
		entry = playGreenhouseEntry({
			onFrame: (elapsed) => { entryElapsed = elapsed; },
			onCover: showGame,
			onOpen: () => context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'entryReveal' }),
			onDone: finishEntry,
		});
	}
	onDestroy(() => entry?.stop());
	// A blow (game/recoil.svelte.ts) moves the picture, the board all the way and the town behind it less, so the two
	// come apart; the controls stay where they are. A hair of scale keeps the edges covered.
	const shaken = (share: number) => {
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		const unit = context.stateLayoutDerived.mainLayout().scale * share, x = recoil.x * unit, y = recoil.y * unit;
		// and it leans in on whatever is being waited for (game/stage.svelte.ts), never past its own edge
		const push = stage.push * (0.35 + 0.65 * share), lean = -stage.side * 0.55 * push * (width / 2);
		return {
			pivot: { x: width / 2, y: height / 2 }, x: width / 2 + x + lean, y: height / 2 + y,
			scale: 1 + push + Math.max(Math.abs(x) / (width / 2), Math.abs(y) / (height / 2)) * 1.1,
		};
	};
	const townCamera = $derived(shaken(0.45));
	const boardCamera = $derived(shaken(1));

	// A touch of depth-of-field on the scene so the reels read as the subject,
	// BY MODE (2026-09-27). It was 4 everywhere, which smeared the painted plates
	// ("why is the background always blurry, it cannot be as sharp as
	// Deadwood"), then 1.0 everywhere; the user then asked for it per mode:
	//   base game      0.6  a calm tunnel — the least the range allows
	//   free spins     1.0  the busiest plate of the family: gold veins,
	//                       crystals, smoke and debris round the board
	//   hold and spin  0.6  the vault is as calm as the base tunnel (the user
	//                       named base and FG only; this follows base)
	// One filter, eased to the new strength over the same second the plates
	// crossfade in (Background.svelte), so the switch is not a jump in focus.
	const BLUR_BASE = 0.6;
	const BLUR_FEATURE = 1.0;
	// antialias 'off' (2026-12-19 self-review): this pass covers the whole scene, and an
	// antialiased filter target adds 4x MSAA buffers the size of the screen — the
	// GoBananinja iPhone crash. A 0.6-1.0 blur has no edges for MSAA to smooth.
	const blur = new BlurFilter({ strength: BLUR_BASE, quality: 3, resolution: 'inherit', antialias: 'off' });
	const backgroundBlur = [blur];
	const blurTarget = $derived(
		context.stateGame.gameType === 'freegame' ? BLUR_FEATURE : BLUR_BASE,
	);
	const blurTween = new Tween(BLUR_BASE, { duration: SECOND, easing: cubicInOut });
	$effect(() => {
		blurTween.set(blurTarget);
	});
	$effect(() => {
		blur.strength = blurTween.current;
	});

	onMount(() => {
		context.stateGame.entryReady = false;
		context.stateLayout.showLoadingScreen = true;
	});

	// A replay is played as the hostess whose maths mode it was (?mode=base_delilah ...)
	$effect(() => {
		if (!stateUrlDerived.replay()) return;
		const owner = hostessOfKey(`${stateUrlDerived.mode() ?? ''}`);
		if (owner) context.stateGame.hostess = owner;
	});

	// The hostess pick cards (SPEC §5): first visit (no stored choice) or opened again from the Features menu or
	// the settings; only between rounds, never in a replay. Her choice decides the gameplay and the maths mode.
	const showHostessPick = $derived(
		context.stateGame.entryReady && !context.stateLayout.showLoadingScreen &&
			!stateUrlDerived.replay() &&
			(!hostessPick.picked || hostessPick.open) &&
			context.stateXstateDerived.isIdle(),
	);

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

	<Container {...townCamera}>
		<!-- reel FX v1 (12-12): the camera pushes in toward the board centre at the spin press -->
		<Container x={boardCentreOnCanvas().x} y={boardCentreOnCanvas().y} pivot={boardCentreOnCanvas()} scale={cameraPushScale()}>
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
	</Container>

	<!-- Keep the loading display in its own Pixi subtree. Hide that entire subtree at
	     the handoff, including any cards still running their reveal. -->
	{#if context.stateLayout.showLoadingScreen || entryElapsed !== null}
		<Container visible={context.stateLayout.showLoadingScreen} zIndex={80}>
			{#if context.stateLayout.showLoadingScreen}
				<LoadingScreen entering={entryElapsed !== null} oncontinue={enterGame} />
			{/if}
		</Container>
	{/if}
	{#if context.stateApp.loaded}
		<Sound gameVisible={!context.stateLayout.showLoadingScreen} />
	{/if}
	{#if !context.stateLayout.showLoadingScreen}
		<ResumeBet />

		<Container {...boardCamera}>
		<!-- reel FX v1 (12-12): board, frame and the Count breathe and push in together at the spin press -->
		<Container x={boardCentreOnCanvas().x} y={boardCentreOnCanvas().y} pivot={boardCentreOnCanvas()} scale={cameraPushScale() * breathScale(spinBreathElapsed())}>
		<MainContainer>
			<BoardFrame />
			<!-- 2026-12-20 the hostess (Scarlett or Delilah) stands beside the board; the reels sit above her -->
			<Hostess entryLight={entryElapsed === null ? 0 : moonEntryPose(entryElapsed).hostess} />
		</MainContainer>

		<MainContainer>
			<FxWarm />
			<BoardCracks />
			<Board />
			<IdleActs />
			<ReelDust />
			<Anticipations />
			<ScatterBurst />
			<ShowdownLayer />
			<WinLines />
			<SpinKick />
		</MainContainer>
		</Container>

		</Container>

		<UI>
			{#snippet gameName()}
				<UiGameName name="SCARLET DRAW" />
			{/snippet}
			{#snippet logo()}
			{/snippet}
		</UI>
		<Win />
		<FreeSpinIntro />
		<FreeSpinCounter />
		<FreeSpinOutro />
		<Transition />
		<Standoff />
	{/if}
	{#if entryElapsed !== null}
		<SaloonEntry elapsed={entryElapsed} showingGame={!context.stateLayout.showLoadingScreen} onhurry={() => entry?.hurry()} />
	{/if}
</App>

<!-- DOM, so it lives outside <App> — the pixi tree cannot host HTML. -->
{#if showHostessPick}
	<HostessPick />
{/if}

{#if context.stateGame.entryReady && stateReplay.waiting}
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
