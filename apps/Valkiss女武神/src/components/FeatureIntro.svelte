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
  { title: 'GATE RESPIN', figure: '2 + 1', accent: 0xffb45e, tint: 0xf07a2c, body: 'Two Scatters hold while the other reels respin for a third.' },
  { title: 'SIGRUN', figure: 'WILD', accent: 0xff9a55, tint: 0xe0531f, body: `Spears pierce a row and turn it Wild. In Free Spins every Wild sticks, up to ${config.stickyLimit}.` },
  { title: 'FREYA', figure: `${config.potionLimit}X`, accent: 0xffe3a1, tint: 0xd99a3c, body: `Shields multiply line wins and stack in Free Spins. ${config.wallSize} side by side form a Shield Wall: +${config.wallBonus}X each.` },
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
 /** the notch at each corner of the stele */
 const archOfBox = (b: { w: number; h: number }) => Math.min(b.w, b.h) * 0.1;
 /** half the usable width of the card at height y (the corners are square notches) */
 function halfAt(b: { w: number; h: number }, y: number) {
  const a = archOfBox(b) * .5, half = b.w / 2 - EDGE;
  return y >= a + 9 ? half : half - a;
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
 // measure again once the faces have loaded (Cinzel / Nunito are wider than the fallback they replace)
 let fontsReady = $state(0);
 onMount(() => { void document.fonts?.ready.then(() => { fontsReady += 1; }); });
 const slots = $derived(boxes.map((b, i) => {
  void fontsReady;
  const bottom = b.h - 30;                     // above the gold groove at the foot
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
 // Each card is a standing stone: black, notched inwards at its corners, with a groove round its face that molten gold
 // fills from the foot up while the demonstration plays. It rises out of the ground, foot first.
 const cut = archOfBox;
 function stele(b: { w: number; h: number }, c: number, inset: number, top = 0) {
  const a = inset, x1 = b.w - inset, y0 = top + inset, y1 = b.h - inset;
  return [a + c, y0, x1 - c, y0, x1 - c, y0 + c, x1, y0 + c, x1, y1 - c, x1 - c, y1 - c, x1 - c, y1, a + c, y1, a + c, y1 - c, a, y1 - c, a, y0 + c, a + c, y0 + c];
 }
 function drawBanner(g: PixiGraphics, i: number) {
  g.clear();
  const b = boxes[i], r = reveals[i], c = cut(b) * .5, top = (b.h - c * 4) * (1 - r.open);
  if (r.open <= 0) return;
  g.poly(stele(b, c, 0, top)).fill({ color: 0x1c1411, alpha: .97 }).stroke({ color: 0x4a3426, width: 3 });
  if (r.open > .4) {
   const s = slots[i].art;
   g.rect(s.x, s.y, s.w, s.h).fill({ color: 0x120d0c, alpha: r.open });
   for (let k = 24; k >= 1; k--) g.ellipse(s.x + s.w / 2, s.y + s.h * .62, s.w * (.04 + k * .019), s.h * (.04 + k * .016)).fill({ color: panels[i].tint, alpha: .016 * r.open });
  }
  if (r.open < .99) return;
  const groove = stele(b, c, 9);
  g.poly(groove).stroke({ color: 0x0b0706, width: 4 });
  const fill = props.reducedMotion ? 1 : Math.max(0, Math.min(1, (elapsed - 700 - i * 350) / 1500));
  if (fill <= 0) return;
  // both sides at once: from the middle of the foot, round, to the middle of the head
  const n = groove.length / 2, at = (k: number) => ({ x: groove[(k % n) * 2], y: groove[(k % n) * 2 + 1] });
  const foot = { x: b.w / 2, y: b.h - 9 }, head = { x: b.w / 2, y: 9 };
  for (const path of [[foot, at(6), at(5), at(4), at(3), at(2), at(1), head], [foot, at(7), at(8), at(9), at(10), at(11), at(0), head]]) {
   const lens = path.slice(1).map((q, k) => Math.hypot(q.x - path[k].x, q.y - path[k].y));
   let left = lens.reduce((a, v) => a + v, 0) * fill;
   const pts = [path[0]];
   for (let k = 0; k < lens.length && left > 0; k++) {
    const f = Math.min(1, left / lens[k]);
    pts.push({ x: path[k].x + (path[k + 1].x - path[k].x) * f, y: path[k].y + (path[k + 1].y - path[k].y) * f });
    left -= lens[k];
   }
   for (const [color, width] of [[0xc98a2c, 2.6], [panels[i].accent, 1.2]] as const) {
    g.moveTo(pts[0].x, pts[0].y); for (const q of pts.slice(1)) g.lineTo(q.x, q.y);
    g.stroke({ color, width });
   }
   if (fill < 1) { const q = pts[pts.length - 1]; g.circle(q.x, q.y, 5).fill({ color: 0xfff0c8 }); }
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
     style={{ ...bodyStyle(s.body.size, s.textW), fill: 0xf0e2cf }} />
   </Container>
  {/if}
 {/each}
</MainContainer>
