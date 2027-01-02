<script lang="ts">
 import {Container,Rectangle} from 'pixi-svelte';
 import {FadeContainer} from 'components-pixi';
 import {SECOND} from 'constants-shared/time';
 import {getContext} from '../game/context';
 import WestScene from './WestScene.svelte';
 const context=getContext();
 const base=$derived(context.stateGame.gameType==='basegame');
 const feature=$derived(context.stateGame.gameType==='freegame');
 // The plate always covers the canvas at its own proportions. A tall screen looks at the saloon side of the street
 // (x 330 of 1672); everything in the scene is drawn in the plate's own pixels, so parts and paint stay together.
 const plate=$derived.by(()=>{
  const {width,height}=context.stateLayoutDerived.canvasSizes();
  const s=Math.max(width/1672,height/941),w=1672*s;
  const focus=width/height<1.2?330:836;
  return{x:Math.max(width-w,Math.min(0,width/2-focus*s)),y:(height-941*s)/2,width:w,height:941*s};
 });
</script>
<Rectangle {...context.stateLayoutDerived.canvasSizes()} backgroundColor={0x3a1d16} zIndex={-3}/>
<Container zIndex={-2}><WestScene mode="base" {...plate} active={base}/></Container>
<FadeContainer show={feature} duration={SECOND} zIndex={-1}><WestScene mode="feature" {...plate} active={feature}/></FadeContainer>
