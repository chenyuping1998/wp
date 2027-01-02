<script lang="ts">import {Graphics} from 'pixi-svelte';import {dimensions} from './fixture.svelte';const {onpress}:{onpress:()=>void}=$props();</script>
<Graphics eventMode="static" cursor="pointer" onpointerup={onpress} draw={g=>{g.clear();g.rect(0,0,dimensions.width,dimensions.height).fill({color:0xffffff,alpha:.001});}} />
