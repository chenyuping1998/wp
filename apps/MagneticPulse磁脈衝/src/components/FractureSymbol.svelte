<script lang="ts">
 import { BaseSprite, Container, Graphics, Sprite } from 'pixi-svelte';
 import type { Texture } from 'pixi.js';
 import { SYMBOL_SIZE } from '../game/constants';
 import { getSymbolInfo } from '../game/utils';
 import { clearPose, FRACTURE_FRAME_SIZE, TILE_PIECES, type ClearingCell } from '../game/clearMotion';
 import { getContext } from '../game/context';
 import type { RawSymbol } from '../game/types';
 import { drawSurfaceCrack } from '../game/clearFx';
 import { drawBevelGlints, SYMBOL_SURFACE } from '../game/symbolSurface';
 import { clamp01 } from '../game/symbolMotion';

 const {cell,rawSymbol,progress,x,y,details,charge}:{
  cell:ClearingCell;rawSymbol:RawSymbol;progress:number;x:number;y:number;details:boolean;charge:number;
 }=$props();
 const context=getContext();
 const frames=$derived(context.stateApp.loadedAssets['fracture-'+rawSymbol.name] as Texture[]|undefined);
 const info=$derived(getSymbolInfo({rawSymbol,state:'static'}));
 const size=$derived(SYMBOL_SIZE*info.sizeRatios.width);
 const pose=$derived(clearPose(cell,progress));
 const name=$derived(rawSymbol.name);
 const travel=$derived(pose.scatter);
 const brightness=$derived(pose.shardAlpha);
 const framePosition=$derived(pose.frameTime*Math.max(0,(frames?.length??0)-1));
 const texture=$derived(frames?.[Math.round(framePosition)]);
 const edgeFlash=$derived(Math.max(pose.snap,pose.shock*.72));
</script>

<Container label={pose.fracture>0?"clearFracture":"clearPinch"} x={x+pose.offsetX} y={y+pose.offsetY}
 scale={{x:pose.squashX,y:pose.squashY}} rotation={pose.turn}>
 {#if pose.fracture===0}
  {#if name==='H3'}
   <Sprite key="gyroInner" anchor={.5} width={size*.81} height={size*.81}/>
   <Sprite key="gyroBall" anchor={.5} width={size*.28} height={size*.28}/>
   <Sprite key="gyroOuter" anchor={.5} width={size} height={size} y={size*.02} rotation={-.09}/>
  {:else if name==='P'}
   <Sprite key="coilWarm" anchor={.5} width={size} height={size}/>
   <Sprite key="coilCold" anchor={.5} width={size} height={size}/>
   <Sprite key="coilLock" anchor={.5} width={size*.46} height={size*.46}/>
  {:else}
   <Sprite key={info.assetKey} anchor={.5} width={size} height={size}/>
   <Sprite key={info.assetKey} anchor={.5} width={size} height={size}
    tint={SYMBOL_SURFACE[name].tone} alpha={pose.flash*.12+pose.stored*.17} blendMode="add"/>
  {/if}
  {@const material=name}
  {@const pressure=pose.pinch}
  {@const width=size}
  <Graphics draw={g=>drawSurfaceCrack(g,material,pressure,width)}/>
  {#if details&&pressure>.22}
   <Graphics blendMode="add" alpha={clamp01((pressure-.22)*2.4)} draw={g=>drawBevelGlints(g,material,width,pressure)}/>
  {/if}
 {:else if brightness>0}
  {#if texture}
   <BaseSprite {texture} anchor={.5} width={FRACTURE_FRAME_SIZE} height={FRACTURE_FRAME_SIZE} alpha={brightness}/>
   {#if details&&edgeFlash>.05}
    <BaseSprite {texture} anchor={.5} width={FRACTURE_FRAME_SIZE} height={FRACTURE_FRAME_SIZE}
     tint={SYMBOL_SURFACE[name].tone} alpha={edgeFlash*(.15+.12*charge)} blendMode="add"/>
   {/if}
  {:else}
   {#each TILE_PIECES as piece}
    <Container x={piece.x*travel} y={piece.y*travel+pose.fracture**2*26}
     rotation={piece.turn*travel} alpha={brightness}>
     <Graphics isMask draw={g=>g.poly(piece.mask).fill(0xffffff)}/>
     <Sprite key={info.assetKey} anchor={.5} width={size} height={size}/>
    </Container>
   {/each}
  {/if}
 {/if}
</Container>
