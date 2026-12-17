<script lang="ts">
 import { onMount } from 'svelte';
 import { Container, Graphics, Text } from 'pixi-svelte';
 import { CanvasTextMetrics, TextStyle } from 'pixi.js';
 import { FadeContainer } from 'components-pixi';
 import { MainContainer } from 'components-layout';
 import { GAME_FONT, GAME_FONT_WEIGHT, BODY_FONT } from '../game/fonts';
 import { getContext } from '../game/context';
 import config from '../game/config';
 import FeatureIntro from './FeatureIntro.svelte';
 import LoadingPoster from './LoadingPoster.svelte';
 import LoadingGauge from './LoadingGauge.svelte';
 import PressToContinue from './PressToContinue.svelte';

 const props: { onloaded: () => void } = $props();
 const context = getContext();
 const layout = $derived(context.stateLayoutDerived.mainLayout());
 const portrait = $derived(layout.width / layout.height < 1.2);
 const maxWin = config.betModes.base.max_win;
 const TIPS = [
  '3, 4 OR 5 SCATTERS AWARD 10, 12 OR 15 FREE SPINS',
  'EVERY WINNING FREE SPIN TURNS THE BAT WHEEL',
  'THE MULTIPLIER ONLY CLIMBS AND STAYS ALL FEATURE',
  'THE MOON WHEEL HAS FOUR MOON PHASES',
  'LEVEL UP CLIMBS ALL THE WAY TO 3,000X',
  '30 FIXED LINES, LEFT TO RIGHT',
 ];
 let tick = $state(0), introDone = $state(false), reducedMotion = $state(false);
 let progress = $state(0), leaving = $state(false), exit = $state(0);
 onMount(() => {
  const media = matchMedia('(prefers-reduced-motion: reduce)');
  reducedMotion = media.matches;
  const change = () => { reducedMotion = media.matches; };
  media.addEventListener('change', change);
  const timer = setInterval(() => { tick += 1; }, 40);
  return () => { clearInterval(timer); media.removeEventListener('change', change); };
 });
 $effect(() => {
  const target = context.stateApp.loaded ? 100 : 80;
  const timer = setInterval(() => {
   progress = Math.min(target, progress + 2);
   if (progress >= target) clearInterval(timer);
  }, 25);
  return () => clearInterval(timer);
 });
 $effect(() => {
  if (!leaving) return;
  if (reducedMotion) { props.onloaded(); return; }
  const start = performance.now();
  const timer = setInterval(() => {
   exit = Math.min(1, (performance.now() - start) / 560);
   if (exit >= 1) { clearInterval(timer); props.onloaded(); }
  }, 16);
  return () => clearInterval(timer);
 });
 const titleSize = $derived(portrait ? 57 : 58);
 const titleStyle = $derived({
  fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: titleSize,
  letterSpacing: 4, fill: 0xdfe6f0,
  stroke: { color: 0x170e25, width: 6, join: 'round' as const },
  dropShadow: { color: 0x000000, alpha: 0.5, blur: 5, angle: Math.PI / 2, distance: 4 },
 });
 const titleMetrics = $derived.by(() => {
  tick; // Remeasure as the self-hosted display font becomes available.
  const name = CanvasTextMetrics.measureText('FANG', new TextStyle(titleStyle)).width;
  const accent = CanvasTextMetrics.measureText('FRENZY', new TextStyle(titleStyle)).width;
  return { name, total: name + 18 + accent };
 });
 const tipTime = $derived(tick * 40);
 const tipIndex = $derived(Math.floor(tipTime / 3400) % TIPS.length);
 const tipAlpha = $derived(reducedMotion ? 1 : Math.min(1, (tipTime % 3400) / 300, (3400 - tipTime % 3400) / 300));
</script>

<LoadingPoster heroAspect={0.6680} showHero={!context.stateApp.loaded} {reducedMotion} />
<MainContainer>
 <Container x={layout.width / 2} y={layout.height * (portrait ? 0.155 : 0.13)} scale={Math.min(1, layout.width * 0.86 / titleMetrics.total)}>
  <Text text="FANG" anchor={{ x: 0, y: 0.5 }} x={-titleMetrics.total / 2} style={titleStyle} />
  <Text text="FRENZY" anchor={{ x: 0, y: 0.5 }} x={-titleMetrics.total / 2 + titleMetrics.name + 18} style={{ ...titleStyle, fill: 0xce3855 }} />
 </Container>
 <Text text={`${Object.keys(config.paylines).length} LINES · MAX WIN ${maxWin.toLocaleString()}X`} anchor={0.5} x={layout.width / 2} y={layout.height * (portrait ? 0.205 : 0.195)}
  style={{ fontFamily: BODY_FONT, fontSize: portrait ? 17 : 15, fontWeight: '600', letterSpacing: 3, fill: 0xb9aec9 }} />
</MainContainer>

<FadeContainer show={!context.stateApp.loaded}>
 <MainContainer>
  <Container x={layout.width / 2} y={layout.height * 0.59}>
   <Text text={`${config.numReels}X${config.numRows[0]}, ${Object.keys(config.paylines).length} LINES — MAX WIN ${maxWin.toLocaleString()}X`}
    anchor={0.5} y={-112} style={{ fontFamily: BODY_FONT, fontSize: 16, fontWeight: '600', letterSpacing: 2, fill: 0xe4daec }} />
   <LoadingGauge theme="fang" label="RAISING THE BLOOD MOON" {progress} {reducedMotion} x={0} y={0} />
   <Text text={TIPS[tipIndex]} anchor={0.5} y={132} alpha={tipAlpha}
    style={{ fontFamily: BODY_FONT, fontSize: 14, fontWeight: '600', letterSpacing: 1, fill: 0xcfe3e8, align: 'center', wordWrap: true, wordWrapWidth: layout.width * 0.75 }} />
  </Container>
 </MainContainer>
</FadeContainer>

<FadeContainer show={context.stateApp.loaded}>
 <FeatureIntro ondone={() => (introDone = true)} {reducedMotion} />
</FadeContainer>
{#if context.stateApp.loaded && !leaving}
 <PressToContinue showLabel={introDone} onpress={() => (leaving = true)} />
{/if}
{#if leaving}
 <!-- A wine-red cape sweeps across the whole screen before handover. It is drawn in canvas space (not the centred
      main layout, whose left edge sits inside a wide screen) and starts fully off the left edge, so it is pulled in
      from the very left. -->
 <Graphics draw={(g) => {
  g.clear();
  const { width: W, height: H } = context.stateLayoutDerived.canvasSizes();
  const e = exit < 0.5 ? 4 * exit ** 3 : 1 - (-2 * exit + 2) ** 3 / 2;
  // the curve's furthest right point is about edge + 0.03W, so -0.22W is off screen and 1.32W leaves nothing uncovered
  const edge = W * (-0.22 + 1.54 * e);
  const curve = () => g.bezierCurveTo(edge - W * 0.22, H * 0.35, edge + W * 0.1, H * 0.62, edge - W * 0.08, H + 1);
  g.moveTo(-W * 0.4, -1).lineTo(edge, -1); curve(); g.lineTo(-W * 0.4, H + 1).closePath().fill({ color: 0x180e25 });
  g.moveTo(edge, -1); curve(); g.stroke({ color: 0xb3203a, width: 18 });
 }} />
{/if}
