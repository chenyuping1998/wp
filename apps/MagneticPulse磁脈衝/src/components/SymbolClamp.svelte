<script lang="ts">
 import { Container, Graphics, Sprite } from 'pixi-svelte';
 const {size,pressure}:{size:number;pressure:number}=$props();
 const shaft=$derived({ x:size*.145,y:-size*.144,w:size*.155,h:size*.329 });
 const screwAdvance=$derived(size*.051*pressure);
</script>

<Sprite key="mgL3" anchor={.5} width={size} height={size}/>
<Graphics draw={g=>g.rect(shaft.x,shaft.y,shaft.w,shaft.h).fill({color:0x281710,alpha:.95})}/>
<Container>
 <Graphics isMask draw={g=>g.rect(shaft.x,shaft.y,shaft.w,shaft.h).fill(0xffffff)}/>
 <Sprite key="mgL3" y={screwAdvance} anchor={.5} width={size} height={size}/>
</Container>
