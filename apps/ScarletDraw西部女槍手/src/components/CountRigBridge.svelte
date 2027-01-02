<script lang="ts">
 import {onMount} from 'svelte';import {getContextApp,getContextSpine} from 'pixi-svelte';
 import {sampleCountHand,COUNT_RELEASE_TIME} from '../game/countPerformance';
 const props:{enabled?:boolean;onorigin?:(point:{x:number;y:number})=>void;onrelease?:(point:{x:number;y:number})=>void;onpoint?:()=>void;ontakeoff?:()=>void;onland?:()=>void}=$props();
 const spine=getContextSpine(),app=getContextApp();
 onMount(()=>{
  let release:{x:number;y:number}|null=null,point=false;
  const origin=sampleCountHand(spine.skeleton,'throw',COUNT_RELEASE_TIME);if(origin)props.onorigin?.(origin);
  const listener={event:(_entry:unknown,event:{data:{name:string};time:number})=>{
   if(props.enabled===false)return;
   if(event.data.name==='release')release=sampleCountHand(spine.skeleton,'throw',event.time);if(event.data.name==='point')point=true;
   if(event.data.name==='takeoff')props.ontakeoff?.();if(event.data.name==='land')props.onland?.();
  }};
  spine.state.addListener(listener);
  const sync=()=>{
   if(props.enabled===false){release=null;point=false;return;}
   // Event-time sampling is stable even when one update crosses several frames.
   if(release){const at=release;release=null;props.onrelease?.(at);}
   if(point){point=false;props.onpoint?.();}
  };
  app.stateApp.pixiApplication!.ticker.add(sync,undefined,-5);
  return()=>{spine.state.removeListener(listener);app.stateApp.pixiApplication!.ticker.remove(sync);};
 });
</script>
