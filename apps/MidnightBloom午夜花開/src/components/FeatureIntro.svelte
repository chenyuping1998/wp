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
 // 2026-12-20 Midnight Bloom: the Moon Respin and the two hostesses (the wheels are gone)
 const panels = [
  { title: 'MOON RESPIN', figure: '2 + 1', accent: 0x5468a8, tint: 0xdfe6f7, body: 'Two Scatters hold while the other reels respin for a third.' },
  { title: 'VESPER', figure: 'WILD', accent: 0x8e3f93, tint: 0xf1dcf1, body: 'Vines create Wilds that stick and spread in Free Spins.' },
  { title: 'ISOLDE', figure: `${config.potionLimit}X`, accent: 0x4c8a2c, tint: 0xe2f0d6, body: 'Potions boost line wins and stack in Free Spins.' },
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
 // 12-20 (user: every word on a card must stay inside its frame). The frame is the arch drawn below: EDGE is how far
 // in from the gold line text may start, and inside the arch the room narrows with the curve, so each line's width
 // is taken at its own height. Every text is then measured with Pixi's own metrics and shrunk until it fits its
 // room — width AND height — on any screen shape, instead of trusting one font size per layout.
 const EDGE = 18;
 const archOfBox = (b: { w: number; h: number }) => Math.min(b.w * 0.5, b.h * (stacked ? 0.25 : 0.2));
 /** half the usable width of the card at height y (the arch is near-elliptical above its base) */
 function halfAt(b: { w: number; h: number }, y: number) {
  const a = archOfBox(b), half = b.w / 2 - EDGE;
  if (y >= a) return half;
  const d = (a - Math.max(0, y)) / a;
  return half * Math.sqrt(Math.max(0, 1 - d * d)) - EDGE * 0.5;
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
 // 12-20 (day greenhouse): each card is a pane of ivory glass with an arched top, like the greenhouse windows behind
 // it — a gold frame with a fine inner line, a tinted pool of light behind the art, and the morning glory from the
 // background crowning the arch. The card grows down from its arch as it opens (it used to unroll like a scroll).
 const archOf = archOfBox;
 function arch(g: PixiGraphics, w: number, h: number, a: number, inset: number) {
  const x0 = inset, x1 = w - inset, top = inset, base = Math.min(h - inset, a + inset);
  g.moveTo(x0, h - inset).lineTo(x0, base);
  g.bezierCurveTo(x0, top + (base - top) * 0.3, w / 2 - (w / 2 - x0) * 0.55, top, w / 2, top);
  g.bezierCurveTo(w / 2 + (x1 - w / 2) * 0.55, top, x1, top + (base - top) * 0.3, x1, base);
  g.lineTo(x1, h - inset).closePath();
 }
 function drawBanner(g: PixiGraphics, i: number) {
  g.clear();
  const b = boxes[i], r = reveals[i], a = archOf(b), h = a + (b.h - a) * r.open;
  if (h < 1) return;
  // a soft shadow on the marble behind the pane
  arch(g, b.w, h + 6, a, -4); g.fill({ color: 0x5b2f63, alpha: 0.10 });
  arch(g, b.w, h, a, 0); g.fill({ color: 0xfffaf6, alpha: 0.93 });
  // the tinted light the art sits in
  if (r.open > 0.4) {
   const s = slots[i].art, cx = s.x + s.w / 2, cy = s.y + s.h / 2;
   for (let k = 6; k >= 1; k--) g.ellipse(cx, cy, s.w * (0.2 + k * 0.07), s.h * (0.2 + k * 0.07)).fill({ color: panels[i].tint, alpha: 0.16 * r.open });
  }
  arch(g, b.w, h, a, 0); g.stroke({ color: 0xc9a35a, width: 3 });
  arch(g, b.w, h, a, 7); g.stroke({ color: 0xc9a35a, width: 1, alpha: 0.6 });
  arch(g, b.w, h, a, -2); g.stroke({ color: 0xffffff, width: 1.2, alpha: 0.8 });
  if (r.open >= 0.99) {
   // the accent rule: lit while this card's little demonstration plays
   const active = elapsed > 900 + i * 350 && elapsed < 2600 + i * 350;
   g.moveTo(b.w * 0.2, h - 16).lineTo(b.w * 0.8, h - 16);
   g.stroke({ color: panels[i].accent, width: active ? 2.5 : 1, alpha: active ? 0.85 : 0.35 });
   g.circle(b.w / 2, h - 16, active ? 3.5 : 2.5).fill({ color: 0xc9a35a });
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
    <Sprite key="bloomGardenFlower" anchor={{ x: 0.5, y: 0.62 }} x={b.w / 2} y={0}
     width={Math.min(b.w, b.h) * 0.2 * 380 / 520} height={Math.min(b.w, b.h) * 0.2} alpha={r.open} />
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
     style={{ ...bodyStyle(s.body.size, s.textW), fill: 0x4a3650 }} />
   </Container>
  {/if}
 {/each}
</MainContainer>
