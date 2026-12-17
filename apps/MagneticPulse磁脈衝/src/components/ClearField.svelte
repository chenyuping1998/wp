<script lang="ts">
 import { Container, Sprite } from 'pixi-svelte';
 import { clearFieldPose, type ClearingCell } from '../game/clearMotion';

 const {cell,progress,x,y,charge}:{
  cell:ClearingCell;progress:number;x:number;y:number;charge:number;
 }=$props();
 const field=$derived(clearFieldPose(cell,progress));
 const poles=[{side:-1,tint:0xffaa54},{side:1,tint:0x65dfff}];
 const strength=$derived(.83+charge*.26);
</script>

<Container label="clearField" {x} y={y+24} alpha={Math.max(field.glow,field.wake)>.008?1:0}>
 <Sprite key="clearField" anchor={.5} width={62+field.spread*35}
  height={25+field.spread*19} tint={0x82d9f6} alpha={field.wake*.77*strength} blendMode="add"/>
 {#each poles as {side,tint}}
  <Sprite key="windRibbon" anchor={.5}
   x={side*(28-8*field.windup+9*field.spread)} y={side*(4-2*field.windup)}
   width={36+12*field.windup+6*field.spread} height={9+11*field.windup}
   rotation={side===1?Math.PI-.24+.27*field.spread:-.24+.27*field.spread}
   {tint} alpha={field.glow*.87*strength} blendMode="add"/>
 {/each}
</Container>
