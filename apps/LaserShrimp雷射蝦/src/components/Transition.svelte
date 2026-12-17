<script lang="ts" module>
 import type { GameType } from '../game/types';
 export type EmitterEventTransition = { type:'transition'; to?:GameType };
</script>
<script lang="ts">
 import { waitForResolve } from 'utils-shared/wait';
 import TransitionAnimation from './TransitionAnimation.svelte';
 import { getContext } from '../game/context';
 import { reducedMotion } from '../game/motion';

 const context=getContext();
 let transitioning=$state(false);
 let target=$state<GameType>('basegame');
 let covered=$state(()=>{});
 let finished=$state(()=>{});
 context.eventEmitter.subscribeOnMount({
  transition:async({to})=>{
   if (reducedMotion()) {
    if (to) context.stateGame.gameType = to;
    return;
   }
   target=to??context.stateGame.gameType;
   covered=()=>{if(to)context.stateGame.gameType=to;};
   transitioning=true;
   context.eventEmitter.broadcast({type:'soundTransitionBlast'});
   await waitForResolve(resolve=>finished=resolve);
   transitioning=false;
  },
 });
</script>

{#if transitioning}
 <TransitionAnimation {target} oncover={()=>covered()} oncomplete={()=>finished()}/>
{/if}
