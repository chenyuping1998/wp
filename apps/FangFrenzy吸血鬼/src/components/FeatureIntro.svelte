<script lang="ts">
 import { onMount } from 'svelte';
 import { Container, Graphics, Text } from 'pixi-svelte';
 import type { Graphics as PixiGraphics } from 'pixi.js';
 import { MainContainer } from 'components-layout';
 import { getContext } from '../game/context';
 import { GAME_FONT, GAME_FONT_WEIGHT, BODY_FONT } from '../game/fonts';
 import config from '../game/config';
 import { INTRO_REVEAL_MS, introPoseAt, revealAt } from '../game/introMotion';
 import FangIntroIllustration from './FangIntroIllustration.svelte';

 const props: { ondone?: () => void; reducedMotion?: boolean } = $props();
 const context = getContext();
 const layout = $derived(context.stateLayoutDerived.mainLayout());
 const stacked = $derived(layout.width / layout.height < 1.2);
 let elapsed = $state(0);
 const pose = $derived(introPoseAt(elapsed, props.reducedMotion));
 const wheelTop = Math.max(...config.fgWheelValues);
 const moonTop = Math.max(...Object.values(config.rouletteSegments).flat().filter((v): v is number => typeof v === 'number'));
 const spins = Object.values(config.scatterSpins).join(', ');
 const panels = [
  { title: 'FREE SPINS', figure: '3-5', accent: 0xcfe3e8, body: `Land 3, 4 or 5 Scatters for ${spins} Free Spins.` },
  { title: 'BAT WHEEL', figure: `${wheelTop}X`, accent: 0x7fe0d8, body: 'Every winning Free Spin turns the wheel. Your multiplier only climbs and stays all feature.' },
  { title: 'MOON WHEEL', figure: `${moonTop.toLocaleString()}X`, accent: 0xffd34e, body: 'May appear after a base round. LEVEL UP climbs through four moon phases.' },
 ];
 onMount(() => {
  const start = performance.now();
  let done = false;
  const advance = () => {
   const age = performance.now() - start;
   if ((!document.hidden || !done) && !props.reducedMotion) elapsed = age;
   if (!done && (props.reducedMotion || age >= INTRO_REVEAL_MS)) { done = true; props.ondone?.(); }
  };
  advance();
  const timer = setInterval(advance, 16);   // 60 Hz: the reveal is time-based, 30 Hz updates read as stepping
  return () => clearInterval(timer);
 });
 const boxes = $derived.by(() => {
  const left = layout.width * (stacked ? 0.075 : 0.14);
  const width = layout.width - left * 2;
  const top = layout.height * (stacked ? 0.255 : 0.25);
  const height = layout.height * (stacked ? 0.60 : 0.61);
  const gap = stacked ? layout.height * 0.018 : width * 0.052;
  return panels.map((_, i) => stacked
   ? { x: left, y: top + i * (height + gap) / 3, w: width, h: (height - gap * 2) / 3 }
   : { x: left + i * (width + gap) / 3, y: top, w: (width - gap * 2) / 3, h: height });
 });
 const reveals = $derived(panels.map((_, i) => revealAt(elapsed, i, props.reducedMotion)));
 const titleSize = $derived(layout.width * (stacked ? 0.029 : 0.0175));
 const bodySize = $derived(layout.width * (stacked ? 0.0225 : 0.013));
 const figureSize = $derived(layout.width * (stacked ? 0.030 : 0.026));
 const slots = $derived(boxes.map((b) => stacked ? {
  art: { x: b.w * 0.025, y: b.h * 0.08, w: b.w * 0.30, h: b.h * 0.82 },
  textX: b.w * 0.36, textW: b.w * 0.59, titleY: b.h * 0.18,
  figureY: b.h * 0.18, bodyY: b.h * 0.43,
 } : {
  art: { x: b.w * 0.06, y: b.h * 0.18, w: b.w * 0.88, h: b.h * 0.40 },
  textX: b.w / 2, textW: b.w * 0.82, titleY: b.h * 0.08,
  figureY: b.h * 0.64, bodyY: b.h * 0.76,
 }));
 function drawBanner(g: PixiGraphics, i: number) {
  g.clear();
  const b = boxes[i], r = reveals[i], h = b.h * r.open;
  if (h < 1) return;
  const c = b.w * 0.05;
  g.poly([0, 0, b.w, 0, b.w, h - c, b.w - c, h, b.w / 2, h - c * 0.55, c, h, 0, h - c]);
  g.fill({ color: i === 1 ? 0x27172f : 0x20172f, alpha: 0.96 });
  g.stroke({ color: panels[i].accent, alpha: 0.62, width: 2 });
  g.moveTo(5, 5).lineTo(b.w - 5, 5).stroke({ color: 0xb3203a, width: 5 });
  g.roundRect(-b.w * 0.035, -5, b.w * 1.07, 9, 4).fill({ color: 0x8b859e });
  g.roundRect(-b.w * 0.035, -5, b.w * 1.07, 3, 1).fill({ color: 0xd8dce9 });
  for (const x of [-b.w * 0.05, b.w * 1.05]) {
   g.poly([x, -11, x + 9, 0, x, 11, x - 9, 0]).fill({ color: 0xbbb8ce });
  }
  if (r.open >= 0.99) {
   const active = i === 0 ? pose.phase >= 0 && pose.phase < 1600 : i === 1 ? pose.batSpinning || pose.batHit > 0 : pose.moonSpinning || pose.moonBanner > 0;
   g.moveTo(b.w * 0.15, h - 14).lineTo(b.w * 0.85, h - 14);
   g.stroke({ color: panels[i].accent, width: active ? 3 : 1, alpha: active ? 0.9 : 0.3 });
  }
 }
</script>

<MainContainer>
 {#each panels as panel, i (i)}
  {@const b = boxes[i]}
  {@const r = reveals[i]}
  {@const s = slots[i]}
  {#if r.visible}
   <Container x={b.x} y={b.y + r.drop * layout.height}>
    <Graphics draw={(g) => drawBanner(g, i)} />
    <Container alpha={r.art} x={s.art.x} y={s.art.y}>
     {#if r.art > 0}
      <FangIntroIllustration index={i} width={s.art.w} height={s.art.h} {elapsed} reducedMotion={props.reducedMotion ?? false} />
     {/if}
    </Container>
    <Text text={panel.title} alpha={r.text} anchor={{ x: stacked ? 0 : 0.5, y: 0 }} x={s.textX} y={s.titleY}
     style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: titleSize, letterSpacing: 1, fill: panel.accent }} />
    <Text text={panel.figure} alpha={r.text} anchor={{ x: stacked ? 1 : 0.5, y: 0 }} x={stacked ? b.w * 0.95 : s.textX} y={s.figureY}
     style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: figureSize, fill: panel.accent }} />
    <Text text={panel.body} alpha={r.text} anchor={{ x: stacked ? 0 : 0.5, y: 0 }} x={s.textX} y={s.bodyY}
     style={{ fontFamily: BODY_FONT, fontWeight: '600', fontSize: bodySize, fill: 0xe6deee, align: stacked ? 'left' : 'center', wordWrap: true, wordWrapWidth: s.textW, lineHeight: bodySize * 1.4 }} />
   </Container>
  {/if}
 {/each}
</MainContainer>
