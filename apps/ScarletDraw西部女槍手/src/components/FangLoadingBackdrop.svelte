<script lang="ts">
 import { onMount } from 'svelte';
 import { Sprite, Graphics, Container } from 'pixi-svelte';
 import type { Graphics as PixiGraphics } from 'pixi.js';
 import { MainContainer } from 'components-layout';
 import { getContext } from '../game/context';
 import FangCurtain from './FangCurtain.svelte';
 import FangMoonlight from './FangMoonlight.svelte';

 const context = getContext();
 const props: { reducedMotion?: boolean } = $props();
 const layout = $derived(context.stateLayoutDerived.mainLayout());
 // Use contain-width in portrait: keep BOTH animated windows visible instead
 // of cropping every animated object off the edges with the usual cover crop.
 const scale = $derived(Math.max(layout.width / 1672, layout.height / 941));
 const portrait = $derived(layout.width / layout.height < 1.2);
 const w = $derived(portrait ? layout.width : 1672 * scale);
 const h = $derived(portrait ? layout.height : 941 * scale);
 const x = $derived((layout.width - w) / 2);
 const y = $derived((layout.height - h) / 2);
 let seconds = $state(0);
 onMount(() => {
  const start = performance.now();
  const id = setInterval(() => { if (!props.reducedMotion && !document.hidden) seconds = (performance.now() - start) / 1000; }, 40);
  return () => clearInterval(id);
 });
 const flames = [
  { x: 99 / 1672, y: 577 / 941 }, { x: 125 / 1672, y: 566 / 941 }, { x: 151 / 1672, y: 579 / 941 },
  { x: 1521 / 1672, y: 577 / 941 }, { x: 1548 / 1672, y: 566 / 941 }, { x: 1573 / 1672, y: 579 / 941 },
 ];
 function drawFlames(g: PixiGraphics) {
  g.clear();
  flames.forEach((f, i) => {
   const t = seconds * (3.1 + i * 0.17) + i * 2.1;
   const flicker = 1 + 0.12 * Math.sin(t * 2.3) + 0.07 * Math.sin(t * 4.9);
   const cx = f.x * w, cy = f.y * h;
   const fh = h * 0.023 * flicker, fw = Math.max(2, w * 0.0033);
   const lean = Math.sin(t) * fw * 0.48;
   // Soft candle light, never stars or hard rings. The wax stays fixed.
   for (let ring = 5; ring >= 1; ring--) {
    g.ellipse(cx, cy - fh * 0.5, fw * (3 + ring * 1.7), fh * (1 + ring * 0.3));
    g.fill({ color: 0xff9f43, alpha: 0.014 * flicker });
   }
   g.moveTo(cx, cy);
   g.bezierCurveTo(cx - fw * 1.4, cy - fh * 0.2, cx - fw + lean, cy - fh * 0.6, cx + lean, cy - fh);
   g.bezierCurveTo(cx + fw + lean, cy - fh * 0.5, cx + fw * 1.2, cy - fh * 0.15, cx, cy);
   g.fill({ color: 0xff9f43, alpha: 0.98 });
   g.ellipse(cx, cy - fh * 0.26, fw * 0.48, fh * 0.28);
   g.fill({ color: 0xfff1cc });
  });
 }
</script>

<MainContainer>
 <Container {x} {y}>
  <Sprite key="fangIntroBackdrop" width={w} height={h} />
  <FangMoonlight width={w} height={h} {seconds} reduced={props.reducedMotion} />
  <Graphics draw={drawFlames} />
  <FangCurtain x={-w * 0.025} y={-h * 0.02} width={w * 0.155} height={h * 1.03} {seconds} side={1} />
  <FangCurtain x={w * 0.87} y={-h * 0.02} width={w * 0.155} height={h * 1.03} {seconds} side={-1} />
 </Container>
 <Graphics draw={(g) => { g.clear(); g.rect(0, 0, layout.width, layout.height); g.fill({ color: 0x120c22, alpha: 0.22 }); }} />
</MainContainer>
