<script lang="ts">
 // Three tooled-leather cards (ui/intro_1..3): the feature plays in the window, the words are on the parchment, its
 // number is stamped on the brass plate. They come up one after another and settle. On a tall screen each card becomes
 // a wide leather strip with the same window at its left.
 import { onDestroy, onMount } from 'svelte';
 import { BaseSprite, Container, Graphics, Sprite, Text, getContextApp } from 'pixi-svelte';
 import { CanvasTextMetrics, Rectangle, TextStyle, Texture, type Graphics as PixiGraphics } from 'pixi.js';
 import { MainContainer } from 'components-layout';
 import { getContext } from '../game/context';
 import { GAME_FONT, GAME_FONT_WEIGHT, BODY_FONT } from '../game/fonts';
 import config from '../game/config';
 import { INTRO_REVEAL_MS, revealAt } from '../game/introMotion';
 import IntroIllustration from './IntroIllustration.svelte';

 const props: { ondone?: () => void; reducedMotion?: boolean } = $props();
 const context = getContext();
 const app = getContextApp();
 const layout = $derived(context.stateLayoutDerived.mainLayout());
 const stacked = $derived(layout.width / layout.height < 1.2);
 let elapsed = $state(0);
 const panels = [
  { art: 'sdIntro1', title: 'HIGH NOON RESPIN', figure: '2 + 1', ink: 0x8a3210, body: 'Two Scatters hold while the other reels respin for a third.' },
  { art: 'sdIntro2', title: 'SCARLETT', figure: `UP TO ${Math.max(...config.drawValues)}X`, ink: 0x9c1f1c, body: 'She collects every bounty poster with a Quick Draw multiplier.' },
  { art: 'sdIntro3', title: 'DELILAH', figure: '2 SHOTS', ink: 0x1f4470, body: 'She stays, the rest respins, and she collects again.' },
 ];
 const STAGGER = 130;
 onMount(() => {
  const start = performance.now();
  let done = false;
  const advance = () => {
   const age = performance.now() - start;
   if ((!document.hidden || !done) && !props.reducedMotion) elapsed = age;
   if (!done && (props.reducedMotion || age >= INTRO_REVEAL_MS)) { done = true; props.ondone?.(); }
  };
  advance();
  const timer = setInterval(advance, 16);
  return () => clearInterval(timer);
 });
 // measured off the card art (683 x 1024)
 const CARD = 683 / 1024;
 const WINDOW = { x: 0.155, y: 0.135, w: 0.69, h: 0.39 }, PAPER = { x: 0.185, y: 0.56, w: 0.63, h: 0.31 }, PLATE = { x: 0.505, y: 0.928, w: 0.40, h: 0.05 };
 const windowArt = panels.map(({ art }) => {
  const sheet = app.stateApp.loadedAssets?.[art] as Texture | undefined;
  return sheet ? new Texture({ source: sheet.source, frame: new Rectangle(sheet.width * 0.16, sheet.height * 0.14, sheet.width * 0.68, sheet.height * 0.385) }) : undefined;
 });
 onDestroy(() => windowArt.forEach((t) => t?.destroy(false)));
 const boxes = $derived.by(() => {
  if (stacked) {
   const w = layout.width * 0.86, top = layout.height * 0.245, gap = layout.height * 0.016, h = (layout.height * 0.60 - gap * 2) / 3;
   return panels.map((_, i) => ({ x: (layout.width - w) / 2, y: top + i * (h + gap), w, h }));
  }
  const top = layout.height * 0.255, h = Math.min(layout.height * 0.655, layout.width * 0.29 / CARD), w = h * CARD, gap = w * 0.09;
  return panels.map((_, i) => ({ x: layout.width / 2 + (i - 1) * (w + gap) - w / 2, y: top, w, h }));
 });
 const reveals = $derived(panels.map((_, i) => revealAt(elapsed - i * STAGGER, i, props.reducedMotion)));
 type Fit = { size: number; width: number; height: number };
 // measured with Pixi's own metrics and shrunk until the words fit their field, width and height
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
 const bodyStyle = (size: number, wrap: number) => ({ fontFamily: BODY_FONT, fontWeight: '800' as const, fontSize: size, wordWrap: true, wordWrapWidth: wrap, lineHeight: size * 1.32, align: 'center' as const });
 let fontsReady = $state(0);
 onMount(() => { void document.fonts?.ready.then(() => { fontsReady += 1; }); });
 const slots = $derived(boxes.map((b, i) => {
  void fontsReady;
  if (stacked) {
   const art = { x: b.h * 0.1, y: b.h * 0.1, w: b.w * 0.37, h: b.h * 0.8 };
   const px = art.x + art.w + b.h * 0.06, paper = { x: px, y: b.h * 0.1, w: b.w - px - b.h * 0.1, h: b.h * 0.8 };
   const cx = paper.x + paper.w / 2, room = paper.w * 0.88;
   const title = fit(panels[i].title, paper.h * 0.17, titleStyle, room, paper.h * 0.2);
   const plate = { x: cx, y: paper.y + paper.h * 0.85, w: Math.min(room, paper.w * 0.56), h: paper.h * 0.17 };
   const figure = fit(panels[i].figure, plate.h, titleStyle, plate.w * 0.9, plate.h * 0.9);
   const titleY = paper.y + paper.h * 0.07, bodyY = titleY + title.height + paper.h * 0.03;
   const bodyH = plate.y - plate.h * 0.62 - bodyY;
   const body = fit(panels[i].body, paper.h * 0.125, (z) => bodyStyle(z, room), room, bodyH);
   return { art, paper, plate, cx, room, titleY, title, figure, body, bodyY: bodyY + (bodyH - body.height) / 2 };
  }
  const art = { x: b.w * WINDOW.x, y: b.h * WINDOW.y, w: b.w * WINDOW.w, h: b.h * WINDOW.h };
  const paper = { x: b.w * PAPER.x, y: b.h * PAPER.y, w: b.w * PAPER.w, h: b.h * PAPER.h };
  const cx = b.w / 2, room = paper.w;
  const title = fit(panels[i].title, paper.h * 0.25, titleStyle, room, paper.h * 0.26);
  const plate = { x: b.w * PLATE.x, y: b.h * PLATE.y, w: b.w * PLATE.w, h: b.h * PLATE.h };
  const figure = fit(panels[i].figure, plate.h, titleStyle, plate.w, plate.h * 0.95);
  const titleY = paper.y + paper.h * 0.02, bodyY = titleY + title.height + paper.h * 0.05, bodyH = paper.y + paper.h * 0.97 - bodyY;
  const body = fit(panels[i].body, paper.h * 0.155, (z) => bodyStyle(z, room), room, bodyH);
  return { art, paper, plate, cx, room, titleY, title, figure, body, bodyY: bodyY + (bodyH - body.height) * 0.4 };
 }));
 function drawStrip(g: PixiGraphics, i: number) {
  g.clear();
  const { w, h } = boxes[i], s = slots[i], r = h * 0.09;
  g.roundRect(-4, 4, w + 8, h + 6, r).fill({ color: 0x120503, alpha: 0.5 });
  g.roundRect(0, 0, w, h, r).fill({ color: 0x5a2416 }).stroke({ color: 0x2b0f08, width: 4 });
  g.roundRect(4, 4, w - 8, h - 8, r * 0.8).stroke({ color: 0xc8923c, width: 3 });
  // saddle stitching between the edge and the windows
  const inset = h * 0.055;
  for (let x = inset + 8; x < w - inset - 8; x += 13) for (const y of [inset, h - inset]) g.roundRect(x, y - 1, 8, 2, 1).fill({ color: 0xe7c98e, alpha: 0.75 });
  g.roundRect(s.art.x - 3, s.art.y - 3, s.art.w + 6, s.art.h + 6, 6).fill({ color: 0xc8923c });
  g.roundRect(s.paper.x - 2, s.paper.y - 2, s.paper.w + 4, s.paper.h + 4, 6).fill({ color: 0x8a5a2a });
  g.roundRect(s.paper.x, s.paper.y, s.paper.w, s.paper.h, 5).fill({ color: 0xecc787 });
  g.roundRect(s.plate.x - s.plate.w / 2, s.plate.y - s.plate.h / 2, s.plate.w, s.plate.h, 4).fill({ color: 0xd9a441 }).stroke({ color: 0x7a4a18, width: 2 });
 }
</script>

<MainContainer>
 {#each panels as panel, i (i)}
  {@const b = boxes[i]}
  {@const r = reveals[i]}
  {@const s = slots[i]}
  {#if r.visible}
   <Container x={b.x + b.w / 2} y={b.y + b.h + r.drop * layout.height} rotation={r.drop * (i - 1) * 0.12}>
    <Container x={-b.w / 2} y={-b.h}>
     {#if stacked}
      <Graphics draw={(g) => drawStrip(g, i)} />
      {#if windowArt[i]}<BaseSprite texture={windowArt[i]} x={s.art.x} y={s.art.y} width={s.art.w} height={s.art.h} />{/if}
     {:else}
      <Sprite key={panel.art} width={b.w} height={b.h} />
     {/if}
     {#if r.art > 0}
      <Container alpha={r.art} x={s.art.x} y={s.art.y}>
       <IntroIllustration index={i} width={s.art.w} height={s.art.h} elapsed={elapsed - 500 - i * STAGGER} reducedMotion={props.reducedMotion ?? false} />
      </Container>
     {/if}
     <Text text={panel.title} alpha={r.text} anchor={{ x: 0.5, y: 0 }} x={s.cx} y={s.titleY} style={{ ...titleStyle(s.title.size), fill: panel.ink }} />
     <Text text={panel.body} alpha={r.text} anchor={{ x: 0.5, y: 0 }} x={s.cx} y={s.bodyY} style={{ ...bodyStyle(s.body.size, s.room), fill: 0x3a1a0e }} />
     <Text text={panel.figure} alpha={r.text} anchor={0.5} x={s.plate.x} y={s.plate.y} style={{ ...titleStyle(s.figure.size), fill: 0x3a170c }} />
    </Container>
   </Container>
  {/if}
 {/each}
</MainContainer>
