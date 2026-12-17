<script lang="ts">
	import '../game/gpuAddBlend';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { onMount } from 'svelte';
	import {onDestroy} from 'svelte';
	import {multiplierImpactAt,multiplierImpactProfile} from '../game/scarabPresentation';

	import { EnablePixiExtension } from 'components-pixi';
	import { EnableHotkey } from 'components-shared';
	import { MainContainer } from 'components-layout';
	import { App, Container, Sprite, Text, REM } from 'pixi-svelte';
	import { stateModal } from 'state-shared';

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
	import Mascot from './Mascot.svelte';
	import Board from './Board.svelte';
	import ReelDust from './ReelDust.svelte';
	import EntryReveal from './EntryReveal.svelte';
	import ScatterBurst from './ScatterBurst.svelte';
	import StickyPrizes from './StickyPrizes.svelte';
	import Anticipations from './Anticipations.svelte';
	import WinLines from './WinLines.svelte';
	import FgArcWheel from './FgArcWheel.svelte';
	import RareRoulette from './RareRoulette.svelte';
	import Win from './Win.svelte';
	import FreeSpinIntro from './FreeSpinIntro.svelte';
	import FreeSpinCounter from './FreeSpinCounter.svelte';
	import FreeSpinOutro from './FreeSpinOutro.svelte';
	import Transition from './Transition.svelte';

	const context = getContext();
	let impactAge=$state(-1),impactValue=$state(1),impactRaf=0;
	context.eventEmitter.subscribeOnMount({fgWheelImpact:({value})=>{
		cancelAnimationFrame(impactRaf);impactValue=value;impactAge=0;
		const start=performance.now(),duration=multiplierImpactProfile(value).duration;
		const tick=(now:number)=>{impactAge=now-start;if(impactAge<duration)impactRaf=requestAnimationFrame(tick);else impactAge=-1;};
		impactRaf=requestAnimationFrame(tick);
	}});
	onDestroy(()=>cancelAnimationFrame(impactRaf));

	// The multiplier's arrival kicks the scene; the controls remain stationary.
	const quakeCamera = $derived.by(() => {
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		const hit=multiplierImpactAt(impactValue,impactAge);
		const overscan=1+Math.max(Math.abs(hit.x)/(width/2),Math.abs(hit.y)/(height/2))*1.1;
		return { pivot: { x: width / 2, y: height / 2 }, x: width / 2+hit.x, y: height / 2+hit.y, scale: overscan };
	});

	onMount(() => (context.stateLayout.showLoadingScreen = true));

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

	<Container {...quakeCamera}>
		<!-- Keep all scene layers and animated props sharp; no depth-of-field filter. -->
		<Background />
		<!-- Corner vignette keeps the board readable without softening the scene. -->
		<Sprite
			key="fxVignette"
			width={context.stateLayoutDerived.canvasSizes().width}
			height={context.stateLayoutDerived.canvasSizes().height}
			alpha={0.62}
		/>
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

		<Container {...quakeCamera}>
		<MainContainer>
			<!-- Before the frame, so if a narrow layout ever brings the two close
			     the housing is the thing that stays in front. -->
			<Mascot />
			<BoardFrame />
		</MainContainer>

		<MainContainer>
			<Board />
			<ReelDust />
			<StickyPrizes />
			<Anticipations />
			<ScatterBurst />
			<WinLines />
			<FgArcWheel />
		</MainContainer>

		</Container>

		<EntryReveal />

		<UI>
			{#snippet gameName()}
				<UiGameName name="VOLT MONSTER" />
			{/snippet}
			{#snippet logo()}
				<!-- The same name again, top right. Not in portrait: on a phone's
				     width it ran into the clock-and-name on the left and the two
				     printed over each other as one unreadable line. -->
				{#if context.stateLayoutDerived.layoutType() !== 'portrait'}
					<Text
						anchor={{ x: 1, y: 0 }}
						text="VOLT MONSTER"
						style={{
							fontFamily: GAME_FONT,
							fontSize: REM * 1.5,
							fontWeight: GAME_FONT_WEIGHT,
							lineHeight: REM * 2,
							fill: 0xffffff,
						}}
					/>
				{/if}
			{/snippet}
		</UI>
		<Win />
		<FreeSpinIntro />
		<FreeSpinCounter />
		<FreeSpinOutro />
		<RareRoulette />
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
