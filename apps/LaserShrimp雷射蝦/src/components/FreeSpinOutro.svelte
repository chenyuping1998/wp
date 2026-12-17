<script lang="ts" module>
 import type { WinLevelData } from '../game/winLevelMap';
 export type EmitterEventFreeSpinOutro =
  | {type:'freeSpinOutroShow'}
  | {type:'freeSpinOutroHide'}
  | {type:'freeSpinOutroCountUp';amount:number;winLevelData:WinLevelData};
</script>
<script lang="ts">
 import { Tween } from 'svelte/motion';
 import { cubicOut } from 'svelte/easing';
 import { stateUi } from 'state-shared';
 import { FadeContainer } from 'components-pixi';
 import { CanvasSizeRectangle } from 'components-layout';
 import { Text } from 'pixi-svelte';
 import { waitForResolve } from 'utils-shared/wait';
 import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
 import { getContext } from '../game/context';
 import { BAR_FONT } from '../game/fonts';
 import { gameText } from '../game/i18nText';
 import FreeSpinAnimation from './FreeSpinAnimation.svelte';
 import PressToContinue from './PressToContinue.svelte';

 const context=getContext();
 const displayed=new Tween(0);
 let show=$state(false),total=$state(0),done=$state(()=>{});
 context.eventEmitter.subscribeOnMount({
  freeSpinOutroShow:()=>show=true,
  freeSpinOutroHide:()=>show=false,
  freeSpinOutroCountUp:async e=>{
   total=stateUi.freeSpinCounterTotal;
   await displayed.set(0,{duration:0});
   void displayed.set(e.amount,{duration:790,easing:cubicOut});
   await waitForResolve(resolve=>done=resolve);
  },
 });
</script>
<FadeContainer {show}>
 <CanvasSizeRectangle backgroundColor={0x000000} backgroundAlpha={.62}/>
 <FreeSpinAnimation emblem="emblemHaul">
  {#snippet children({sizes})}
   <Text anchor={.5} y={-75} text={gameText('totalWin')} style={{fontFamily:BAR_FONT,fontSize:34,fontWeight:'900',fill:0xf2c14e}}/>
   <Text anchor={.5} y={8} text={bookEventAmountToCurrencyString(Math.round(displayed.current))}
    style={{fontFamily:BAR_FONT,fontSize:Math.min(66,sizes.width*.105),fontWeight:'900',fill:0xe0fcff}}/>
   <Text anchor={.5} y={82} text={total+' '+gameText('freeSpins')} style={{fontFamily:BAR_FONT,fontSize:20,fontWeight:'800',letterSpacing:2,fill:0x9fbbc9}}/>
  {/snippet}
 </FreeSpinAnimation>
 <PressToContinue onpress={()=>done()}/>
</FadeContainer>
