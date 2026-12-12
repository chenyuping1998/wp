<script lang="ts">
 import {Graphics} from 'pixi.js';
 import {getContextParent} from 'pixi-svelte';
 import {onDestroy} from 'svelte';
 import type {IdleFrame} from '../game/symbolIdleMotion';
 const props=$props<{name:string;frame:IdleFrame;width:number;height:number}>();
 const parent=getContextParent(),ink=new Graphics();ink.eventMode='none';parent.addToParent(ink);
 $effect(()=>{
  const f=props.frame,w=props.width,h=props.height;ink.clear();
  // Delft Tulips (11-26): only the medallion keeps a code accent (a light arc sweeping round it); the Plumed Altar
  // motes in H3's crystal and the ink arcs beside H4's mirror had nothing to sit on in the Delft jar and the purse.
  if(props.name==='S'&&f.act>.01){
   ink.arc(0,-h*.055,w*.19,f.u*Math.PI*2,f.u*Math.PI*2+Math.PI*.8).stroke({width:Math.max(1,w*.014),color:0xf2e3bd,alpha:f.act*.8});
  }
 });
 onDestroy(()=>ink.destroy());
</script>
