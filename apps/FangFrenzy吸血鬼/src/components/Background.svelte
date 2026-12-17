<script lang="ts">
 import {Rectangle} from 'pixi-svelte';
 import {FadeContainer} from 'components-pixi';
 import {SECOND} from 'constants-shared/time';
 import {getContext} from '../game/context';
 import FangScene from './FangScene.svelte';
 const context=getContext();
 const hold=$derived(context.stateGame.gameType==='holdandspin');
 const base=$derived(context.stateGame.gameType==='basegame');
 const feature=$derived(context.stateGame.gameType==='freegame');
 // Both side attachment points survive the portrait projection. All parts,
 // lights and backing plates use this same transform throughout the crossfade.
 const plate=$derived.by(()=>{
  const {width,height}=context.stateLayoutDerived.canvasSizes();
  if(width/height<1.2)return{x:0,y:0,width,height};
  const s=Math.max(width/1672,height/941);return{x:(width-1672*s)/2,y:(height-941*s)/2,width:1672*s,height:941*s};
 });
</script>
<Rectangle {...context.stateLayoutDerived.canvasSizes()} backgroundColor={0x231a3a} zIndex={-3}/>
<FadeContainer show={base} duration={SECOND} zIndex={-2}><FangScene mode="base" {...plate} active={base}/></FadeContainer>
<FadeContainer show={feature} duration={SECOND} zIndex={-1}><FangScene mode="feature" {...plate} active={feature}/></FadeContainer>
<FadeContainer show={hold} duration={SECOND} zIndex={-1}><FangScene mode="hold" {...plate} active={hold}/></FadeContainer>
