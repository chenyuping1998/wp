<script lang="ts">
	import { anchorToPivot } from 'pixi-svelte';
	import { SpinBoardLight } from 'components-pixi';
	import { frameFlashAlpha, sprayBoardScale, sprayColumnAlpha, sprayPushScale, sprayReelImpacts, spraySpinElapsed } from 'utils-slots';
	import { BOARD_DIMENSIONS as REEL_COLUMNS, BOARD_SIZES as REEL_AREA } from '../game/constants';
	import SpinFxBoardContainer from './BoardContainer.svelte';
 import {onMount} from 'svelte';
 import {App,Container} from 'pixi-svelte';
 import {EnablePixiExtension} from 'components-pixi';
 import {EnableHotkey} from 'components-shared';
 import {MainContainer} from 'components-layout';
 import {UI,UiGameName} from 'components-ui-pixi';
 import {GameVersion} from 'components-ui-html';
 import {stateModal} from 'state-shared';
 import {getContext} from '../game/context';
 import { MAGNETIC_TITLE, type startupEntryPose } from '../game/startupMotion';
 import '../game/uiTheme';
 import EnableGameActor from './EnableGameActor.svelte';
 import ResumeBet from './ResumeBet.svelte';
 import Sound from './Sound.svelte';
 import BarMessage from './BarMessage.svelte';
 import BetLabelDim from './BetLabelDim.svelte';
 import Background from './Background.svelte';
 import LoadingScreen from './LoadingScreen.svelte';
 import BoardFrame from './BoardFrame.svelte';
 import Board from './Board.svelte';
 import TumbleLayer from './TumbleLayer.svelte';
 import ScatterWins from './ScatterWins.svelte';
 import Pulse from './Pulse.svelte';
 import Character from './Character.svelte';
 import Win from './Win.svelte';
 import FreeSpinIntro from './FreeSpinIntro.svelte';
 import FreeSpinOutro from './FreeSpinOutro.svelte';
 import FreeSpinCounter from './FreeSpinCounter.svelte';
 import ReplayIntro from './ReplayIntro.svelte';
 import Transition from './Transition.svelte';
 import Modals from './ui/Modals.svelte';
 const context=getContext();
	const spinBoard = $derived(context.stateGameDerived.boardLayout());
	const spinCamera = $derived.by(() => {
		const main = context.stateLayoutDerived.mainLayout();
		const pivot = anchorToPivot({ anchor: main.anchor, sizes: { width: main.width, height: main.height } });
		return {
			x: main.x + (spinBoard.x - pivot.x) * main.scale,
			y: main.y + (spinBoard.y - pivot.y) * main.scale,
		};
	});

 let entry=$state.raw<ReturnType<typeof startupEntryPose>>();
 const entered=$derived(!context.stateLayout.showLoadingScreen);
 function finishEntry(){
  context.stateLayout.showLoadingScreen=false;
  entry=undefined;
 }
 onMount(()=>{
  const skip=import.meta.env.DEV&&new URLSearchParams(window.location.search).has('skipLoading');
  context.stateLayout.showLoadingScreen=!skip;
 });
 context.eventEmitter.subscribeOnMount({buyBonusConfirm:()=>{stateModal.modal={name:'buyBonusConfirm'};}});
</script>
<svelte:head><title>Magnetic Pulse</title></svelte:head>
<App>
 <EnableGameActor/><EnablePixiExtension/><Container x={spinCamera.x} y={spinCamera.y} pivot={spinCamera} scale={sprayPushScale()}><Background/></Container>
 <Sound {entered}/>
 {#if context.stateApp.loaded}
  {#if entered}
   <EnableHotkey/><ResumeBet/><BetLabelDim/><BarMessage/>
  {/if}
  <MainContainer>
		<Container x={spinBoard.x} y={spinBoard.y} pivot={{ x: spinBoard.x, y: spinBoard.y }} scale={sprayBoardScale()}>
   <Character entryBoard={entry?.board} entryTitle={entry?.title}/>
   <Container alpha={entry?.board??1} y={18*(1-(entry?.board??1))}>
    <BoardFrame/><Board/>
			<SpinFxBoardContainer><SpinBoardLight width={REEL_AREA.width} height={REEL_AREA.height} columns={REEL_COLUMNS.x} color={0x7ae8ff} impacts={sprayReelImpacts()} elapsed={spraySpinElapsed()} flashAlpha={frameFlashAlpha(spraySpinElapsed())} columnAlpha={sprayColumnAlpha} /></SpinFxBoardContainer><TumbleLayer/><ScatterWins/><Pulse/>
   </Container>
  
		</Container>
</MainContainer>
  <Container alpha={entry?.hud??1} eventMode={entered?'auto':'none'}>
   <UI>{#snippet gameName()}<Container scale={0.62}><UiGameName name={MAGNETIC_TITLE}/></Container>{/snippet}{#snippet logo()}{/snippet}</UI>
  </Container>
  {#if entered}
   <Win/><FreeSpinIntro/><FreeSpinCounter/><FreeSpinOutro/><ReplayIntro/><Transition/>
  {/if}
 {/if}
</App>
{#if context.stateLayout.showLoadingScreen}
 <LoadingScreen onentry={frame=>entry=frame} onloaded={finishEntry}/>
{/if}
<Modals>{#snippet version()}<GameVersion version="0.1.0"/>{/snippet}</Modals>
