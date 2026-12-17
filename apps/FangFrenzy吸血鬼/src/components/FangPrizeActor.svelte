<script lang="ts">
 import {Container,Sprite} from 'pixi-svelte';import FangRigidPart from './FangRigidPart.svelte';import FangBatActor from './FangBatActor.svelte';
 import {FANG_WIN_MS,symbolAct} from '../game/fangActing';import {SYMBOL_SIZE} from '../game/constants';import type {getSymbolInfo} from '../game/utils';
 const props:{symbolName:string;symbolInfo:ReturnType<typeof getSymbolInfo>;progress:number;reduced?:boolean}=$props();
 const width=$derived(SYMBOL_SIZE*props.symbolInfo.sizeRatios.width),height=$derived(SYMBOL_SIZE*props.symbolInfo.sizeRatios.height);
 const phase=$derived(Math.max(0,Math.min(1,props.progress))),act=$derived(symbolAct(phase)),time=$derived(phase*FANG_WIN_MS/1000),reduced=$derived(props.reduced??false);
 const head=$derived(act.blink?'fangWildHeadBlink':act.grin?'fangWildHeadLaugh':'fangWildHead');
 const garlic=$derived(act.blink?'fangGarlicBlink':act.grin?'fangGarlicGrin':'fangGarlicBody');const sides=[-1,1];
</script>

{#if reduced}
 <Sprite key={props.symbolInfo.assetKey} {width} {height} anchor={.5}/>
{:else if props.symbolName==='H1'}
 <Sprite key="fangCoffinBody" {width} {height} anchor={.5}/>
 <FangRigidPart assetKey="fangCoffinLid" {width} {height} pivotX={50} pivotY={128} pose={{yaw:act.coffin,x:.008*act.energy}} tint={0x58435e} alpha={.6*act.energy}/>
 <FangRigidPart assetKey="fangCoffinLid" {width} {height} pivotX={50} pivotY={128} pose={{yaw:act.coffin}}/>
{:else if props.symbolName==='H2'}
 <Container y={height*(239/256-.5)} pivot={{x:0,y:height*(239/256-.5)}} rotation={act.goblet}>
  <Sprite key="fangGobletBody" {width} {height} anchor={.5}/>
  <FangRigidPart assetKey="fangGobletLiquid" {width} {height} pivotX={128} pivotY={86} pose={{roll:-act.goblet*.8+act.slosh,pitch:act.slosh*.8}}/>
  <FangRigidPart assetKey="fangGobletUmbrella" {width} {height} pivotX={163} pivotY={87} pose={{roll:act.umbrella,yaw:act.slosh}}/>
  <FangRigidPart assetKey="fangGobletStraw" {width} {height} pivotX={79} pivotY={84} pose={{roll:act.straw}}/>
 </Container>
{:else if props.symbolName==='H3'}
 <FangRigidPart assetKey="fangGarlicCloveL" {width} {height} pivotX={104} pivotY={228} pose={{roll:-act.clove}}/>
 <FangRigidPart assetKey="fangGarlicCloveR" {width} {height} pivotX={152} pivotY={228} pose={{roll:act.clove}}/>
 <Sprite key={garlic} {width} {height} anchor={.5}/>
 <FangRigidPart assetKey="fangGarlicSprout" {width} {height} pivotX={124} pivotY={92} pose={{roll:act.sprout}}/>
{:else if props.symbolName==='H4'}
 <FangBatActor {width} {height} {time} energy={act.energy} blink={act.blink}/>
{:else if props.symbolName==='W'}
 <Sprite key="fangWildBody" {width} {height} anchor={.5}/>
 <FangRigidPart assetKey={head} {width} {height} pivotX={128} pivotY={148} pose={{yaw:act.yaw*1.2,pitch:act.nod*.4,roll:act.nod}}/>
{:else if props.symbolName==='S'}
 {#each sides as side (side)}
  <Container x={side*width*.0461} y={-height*.0225} scale={{x:-side,y:1}}>
   <Container x={-width*.2} y={-height*.04}>
    <FangRigidPart assetKey="fangIntroWing" width={width*.5} height={height*.5} pivotX={230.4} pivotY={148.48} pose={{roll:Math.sin(time*12+side*.06)*.46*act.energy,yaw:Math.sin(time*12+.45)*.48*act.energy}}/>
   </Container>
  </Container>
 {/each}
 <Container y={-height*.01953125}>
  <FangRigidPart assetKey="fangIntroMoon" width={width*.6328125} height={height*.7421875} pivotX={128} pivotY={30} pose={{yaw:act.yaw*.3,roll:act.nod*.45}}/>
 </Container>
{:else if props.symbolName.startsWith('L')}
 <Sprite key={'fang'+props.symbolName+'Recess'} {width} {height} anchor={.5}/>
 <FangRigidPart assetKey={'fang'+props.symbolName+'Letter'} {width} {height} pivotX={128} pivotY={185} pose={{yaw:act.letter,y:act.lift*.45+.025*act.energy}} tint={0x120d1c} alpha={.22*act.energy}/>
 <FangRigidPart assetKey={'fang'+props.symbolName+'Letter'} {width} {height} pivotX={128} pivotY={185} pose={{yaw:act.letter,y:act.lift,roll:act.nod*.45}}/>
{:else}
 <Sprite key={props.symbolInfo.assetKey} {width} {height} anchor={.5}/>
{/if}
