<script lang="ts">
 import {getContextApp,getContextSpine} from 'pixi-svelte';
 import {onMount} from 'svelte';
 import {countFaceAt} from '../game/countPerformance';
 const {animationName}:{animationName:string}=$props();
 const spine=getContextSpine(),app=getContextApp();
 onMount(()=>{
  const sync=()=>{const track=spine.state.tracks[0],face=countFaceAt(track?.animation?.name??animationName,track?.trackTime??0);spine.skeleton.setAttachment('head',face);};
  sync();app.stateApp.pixiApplication!.ticker.add(sync,undefined,-4);
  return()=>app.stateApp.pixiApplication!.ticker.remove(sync);
 });
</script>
