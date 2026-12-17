<script lang="ts">
 import { Container, Graphics, Sprite } from 'pixi-svelte';

 const {size,turn}:{size:number;turn:number}=$props();
 const hinge=[-.018,.016];
 const leverCut=[[.08,-.28],[-.069,-.018],[-.057,.021],[-.02,.04],[.033,.031],[.075,-.025],[.24,-.20]];
 const leverEdge=[.08,-.50,.50,-.50,.50,-.20,...[...leverCut].reverse().flat()];
 const housingEdge=[-.50,-.50,.08,-.50,...leverCut.flat(),.50,-.20,.50,.50,-.50,.50];
 const x=$derived(hinge[0]*size),y=$derived(hinge[1]*size);
</script>

<Container>
 <Graphics isMask draw={g=>g.poly(housingEdge.map(value=>value*size)).fill(0xffffff)}/>
 <Sprite key="mgH2" anchor={.5} width={size} height={size}/>
</Container>
<Graphics draw={g=>{
 g.ellipse(x,y+1,size*.082,size*.056).fill({color:0x272b2c,alpha:.83});
 g.ellipse(x,y+2,size*.095,size*.070).stroke({color:0xb9a591,width:1,alpha:.64});
}}/>
<Container {x} {y} pivot={{x,y}} rotation={turn}>
 <Graphics isMask draw={g=>g.poly(leverEdge.map(value=>value*size)).fill(0xffffff)}/>
 <Sprite key="mgH2" anchor={.5} width={size} height={size}/>
</Container>
