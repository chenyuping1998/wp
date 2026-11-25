<script lang="ts">
 import { Graphics } from 'pixi-svelte';
 import type { Graphics as PixiGraphics } from 'pixi.js';
 import { onMount } from 'svelte';
 import { getContext } from '../game/context';
 const context = getContext();
 let t = $state(0);
 const feature = $derived(context.stateGame.gameType === 'freegame');
 onMount(() => {
  let raf = 0;
  let last = performance.now();
  const tick = (now: number) => { t += Math.min(now - last, 80) / 1000; last = now; raf = requestAnimationFrame(tick); };
  raf = requestAnimationFrame(tick);
  return () => cancelAnimationFrame(raf);
 });
 const draw = (g: PixiGraphics) => {
  g.clear();
  const { width: w, height: h } = context.stateLayoutDerived.canvasSizes();
  const unit = Math.min(w / 1440, h / 900);
  const paper = 0xefeadc;
  // The lanterns, shide and nobori that used to be drawn here are painted
  // objects now (SumoArenaObjects, review 2026-11-19).
  if (feature) {
   // a few salt grains rise in short repeating arcs at the arena edges
   for (let i=0;i<12;i++) {
    const p=(t*.14+i*.137)%1,side=i%2;
    const x=w*(side?.86:.14)+(side?-1:1)*Math.sin(p*Math.PI)*42*unit+Math.sin(i*8.1)*30*unit;
    const y=h*(.83-p*.45),size=(2+i%3)*unit;
    g.poly([x,y-size,x+size,y,x,y+size,x-size,y]).fill({color:paper,alpha:Math.sin(p*Math.PI)*.45});
   }
  }
 };
</script>

<Graphics zIndex={-0.5} draw={draw} eventMode="none" />
