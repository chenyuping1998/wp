<script lang="ts">
 import { onMount } from 'svelte';
 import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
 import { CanvasTextMetrics, TextStyle, type Graphics as PixiGraphics } from 'pixi.js';
 import { MainContainer } from 'components-layout';
 import { getContext } from '../game/context';
 import { GAME_FONT, GAME_FONT_WEIGHT, BODY_FONT } from '../game/fonts';
 import config from '../game/config';
 import { INTRO_REVEAL_MS, revealAt } from '../game/introMotion';
 import BloomIntroIllustration from './BloomIntroIllustration.svelte';

 const props: { ondone?: () => void; reducedMotion?: boolean } = $props();
 const context = getContext();
 const layout = $derived(context.stateLayoutDerived.mainLayout());
 const stacked = $derived(layout.width / layout.height < 1.2);
 let elapsed = $state(0);
 const panels = [
  { title: 'RED LIGHT RESPIN', figure: '2 + 1', accent: 0xff5a46, tint: 0xff2a1f, body: 'Two Scatters hold while the other reels respin for a third.' },
  { title: 'ROXY', figure: 'WILD', accent: 0xff9a3d, tint: 0xff7a1a, body: `Burn trails leave Wilds. Five on one reel multiply its lines by ${config.burnValues.join('X or ')}X.` },
  { title: 'JADE', figure: `${config.potionLimit}X`, accent: 0x7fd4f5, tint: 0x2f8fe0, body: `Nitro bottles multiply line wins, stack in Free Spins and overheat at ${config.overheatAt}X.` },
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
  const left = layout.width * (stacked ? 0.105 : 0.19);
  const width = layout.width - left * 2;
  const top = layout.height * (stacked ? 0.265 : 0.27);
  const height = layout.height * (stacked ? 0.53 : 0.50);
  const gap = stacked ? layout.height * 0.018 : width * 0.052;
  return panels.map((_, i) => stacked
   ? { x: left, y: top + i * (height + gap) / 3, w: width, h: (height - gap * 2) / 3 }
   : { x: left + i * (width + gap) / 3, y: top, w: (width - gap * 2) / 3, h: height });
 });
 const reveals = $derived(panels.map((_, i) => revealAt(elapsed, i, props.reducedMotion)));
 const titleBase = $derived(layout.width * (stacked ? 0.029 : 0.0175));
 const bodyBase = $derived(layout.width * (stacked ? 0.0225 : 0.013));
 const figureBase = $derived(layout.width * (stacked ? 0.030 : 0.026));
 // 12-20 (user: every word on a card must stay inside its frame). The frame is the plate drawn below: EDGE is how far
 // in from the gold line text may start, and at the cut corners the room narrows, so each line's width
 // is taken at its own height. Every text is then measured with Pixi's own metrics and shrunk until it fits its
 // room — width AND height — on any screen shape, instead of trusting one font size per layout.
 const EDGE = 18;
 /** the corner cut of the pit board */
 const archOfBox = (b: { w: number; h: number }) => Math.min(b.w, b.h) * 0.1;
 /** half the usable width of the card at height y (the top corners are cut at 45 degrees) */
 function halfAt(b: { w: number; h: number }, y: number) {
  const a = archOfBox(b), half = b.w / 2 - EDGE;
  if (y >= a) return half;
  return half - (a - Math.max(0, y));
 }
 type Fit = { size: number; width: number; height: number };
 function fit(text: string, base: number, style: (size: number) => ConstructorParameters<typeof TextStyle>[0], maxW: number, maxH: number): Fit {
  let size = base;
  for (let n = 0; n < 40; n++) {
   const m = CanvasTextMetrics.measureText(text, new TextStyle(style(size)));
   if ((m.width <= maxW && m.height <= maxH) || size < 6) return { size, width: m.width, height: m.height };
   size *= 0.94;
  }
  return { size, width: maxW, height: maxH };
 }
 const titleStyle = (size: number) => ({ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: size, letterSpacing: 1 });
 const figureStyle = (size: number) => ({ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: size });
 const bodyStyle = (size: number, wrap: number) => ({ fontFamily: BODY_FONT, fontWeight: '700' as const, fontSize: size, wordWrap: true, wordWrapWidth: wrap, lineHeight: size * 1.4, align: (stacked ? 'left' : 'center') as 'left' | 'center' });
 // measure again once the faces have loaded (Lilita One / Nunito are wider than the fallback they replace)
 let fontsReady = $state(0);
 onMount(() => { void document.fonts?.ready.then(() => { fontsReady += 1; }); });
 const slots = $derived(boxes.map((b, i) => {
  void fontsReady;
  const bottom = b.h - 30;                     // above the accent rule (h - 16) and the inner gold line
  if (stacked) {
   const art = { x: b.w * 0.03, y: b.h * 0.10, w: b.w * 0.29, h: b.h * 0.78 };
   const textX = b.w * 0.36, titleY = b.h * 0.2;
   const right = b.w / 2 + halfAt(b, titleY);
   const figure = fit(panels[i].figure, figureBase, figureStyle, b.w * 0.2, b.h * 0.16);
   const figureX = right - 4;
   const title = fit(panels[i].title, titleBase, titleStyle, figureX - figure.width - 14 - textX, b.h * 0.16);
   const bodyY = titleY + Math.max(title.height, figure.height) + b.h * 0.06;
   const textW = b.w - EDGE - 6 - textX;
   const body = fit(panels[i].body, bodyBase, (z) => bodyStyle(z, textW), textW, bottom - bodyY);
   return { art, textX, textW, titleY, figureX, figureY: titleY, bodyY, title, figure, body };
  }
  const art = { x: b.w * 0.08, y: b.h * 0.22, w: b.w * 0.84, h: b.h * 0.36 };
  const textX = b.w / 2, titleY = b.h * 0.115;
  const title = fit(panels[i].title, titleBase, titleStyle, 2 * halfAt(b, titleY), art.y - titleY - 6);
  const figureY = art.y + art.h + b.h * 0.02;
  const textW = b.w - 2 * (EDGE + 6);
  const figure = fit(panels[i].figure, figureBase, figureStyle, textW, b.h * 0.08);
  const bodyY = figureY + figure.height + b.h * 0.015;
  const body = fit(panels[i].body, bodyBase, (z) => bodyStyle(z, textW), textW, bottom - bodyY);
  return { art, textX, textW, titleY, figureX: textX, figureY, bodyY, title, figure, body };
 }));
 // Each card is a pit board: a dark plate with cut corners, a lane stripe in the driver's colour down its left edge
 // and a row of rev lamps under the text. It opens downwards from its top edge.
 const cut = archOfBox;
 function plate(g: PixiGraphics, w: number, h: number, c: number, inset: number) {
  const a = inset, x1 = w - inset, y1 = h - inset;
  g.poly([a + c, a, x1, a, x1, y1 - c, x1 - c, y1, a, y1, a, a + c]);
 }
 function drawBanner(g: PixiGraphics, i: number) {
  g.clear();
  const b = boxes[i], r = reveals[i], c = cut(b), h = c * 2 + (b.h - c * 2) * r.open;
  if (h < 1) return;
  plate(g, b.w, h + 7, c, -5); g.fill({ color: 0x000000, alpha: 0.35 });
  plate(g, b.w, h, c, 0); g.fill({ color: 0x1a1d22, alpha: 0.96 }); 
  plate(g, b.w, h, c, 0); g.stroke({ color: 0x8b949c, width: 2.5 });
  if (r.open > 0.4) {
   const s = slots[i].art;
   g.rect(s.x, s.y, s.w, s.h).fill({ color: 0x0f1114, alpha: r.open });
   for (let k = 24; k >= 1; k--) g.ellipse(s.x + s.w / 2, s.y + s.h / 2, s.w * (0.04 + k * 0.019), s.h * (0.04 + k * 0.019)).fill({ color: panels[i].tint, alpha: 0.018 * r.open });
   g.moveTo(s.x, s.y + s.h).lineTo(s.x + s.w, s.y + s.h).stroke({ color: panels[i].accent, width: 2 });
  }
  g.rect(0, c + 4, 5, Math.max(0, h - c - 8)).fill({ color: panels[i].accent });
  if (r.open >= 0.99) {
   // rev lamps: they climb while this card's demonstration plays, then stay lit
   const lit = Math.floor(Math.max(0, Math.min(1, (elapsed - 900 - i * 350) / 1500)) * 9);
   const w = Math.min(14, b.w * 0.045), gap = w * 1.45, x0 = b.w / 2 - gap * 4 - w / 2;
   for (let n = 0; n < 9; n++) g.rect(x0 + n * gap, h - 17, w, 5).fill({ color: n < lit ? (n > 6 ? 0xff2a1f : panels[i].accent) : 0x343a42 });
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
      <BloomIntroIllustration index={i} width={s.art.w} height={s.art.h} {elapsed} reducedMotion={props.reducedMotion ?? false} />
     {/if}
    </Container>
    <Text text={panel.title} alpha={r.text} anchor={{ x: stacked ? 0 : 0.5, y: 0 }} x={s.textX} y={s.titleY}
     style={{ ...titleStyle(s.title.size), fill: panel.accent }} />
    <Text text={panel.figure} alpha={r.text} anchor={{ x: stacked ? 1 : 0.5, y: 0 }} x={s.figureX} y={s.figureY}
     style={{ ...figureStyle(s.figure.size), fill: panel.accent }} />
    <Text text={panel.body} alpha={r.text} anchor={{ x: stacked ? 0 : 0.5, y: 0 }} x={s.textX} y={s.bodyY}
     style={{ ...bodyStyle(s.body.size, s.textW), fill: 0xdfe3e7 }} />
   </Container>
  {/if}
 {/each}
</MainContainer>
