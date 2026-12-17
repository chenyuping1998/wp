<script lang="ts">
 import {getContextApp,getContextParent} from 'pixi-svelte';
 import {inlineBetAnchor} from '../../game/inlineBetAnchor.svelte';
 const app=getContextApp(),parent=getContextParent();
 // The HTML menu uses CSS pixels; the BET plate lives in Pixi screen space.
 // Read its real world bounds so letterboxing, iframe sizing and canvas scaling
 // all use the same anchor as the button that opened the menu.
 $effect(()=>{
  const application=app.stateApp.pixiApplication;
  if(!application)return;
  const measure=()=>{
   const bounds=parent.parent.getBounds();
   const rect=(application.canvas as HTMLCanvasElement).getBoundingClientRect();
   const sx=rect.width/application.screen.width,sy=rect.height/application.screen.height;
   return{left:rect.left+bounds.x*sx,top:rect.top+bounds.y*sy,width:bounds.width*sx,height:bounds.height*sy};
  };
  inlineBetAnchor.measure=measure;
  return()=>{if(inlineBetAnchor.measure===measure)inlineBetAnchor.measure=null;};
 });
</script>
