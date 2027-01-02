<script lang="ts">
 import { onMount } from 'svelte';
 import { Container, Sprite, Text } from 'pixi-svelte';
 import { FadeContainer } from 'components-pixi';
 import { MainContainer } from 'components-layout';
 import { BODY_FONT } from '../game/fonts';
 import { getContext } from '../game/context';
 import config from '../game/config';
 import FeatureIntro from './FeatureIntro.svelte';
 import LoadingPoster from './LoadingPoster.svelte';
 import LoadingGauge from './LoadingGauge.svelte';
 import PressToContinue from './PressToContinue.svelte';

 const props: { entering: boolean; oncontinue: () => void } = $props();
 const context = getContext();
 const layout = $derived(context.stateLayoutDerived.mainLayout());
 const portrait = $derived(layout.width / layout.height < 1.2);
 const maxWin = 10000;
 const TIPS = [
  '3, 4 OR 5 SCATTERS AWARD 10, 12 OR 15 FREE SPINS',
  'EXACTLY 2 SCATTERS BRING THE HIGH NOON RESPIN',
  'A GUNSLINGER ON THE REELS COLLECTS EVERY BOUNTY POSTER',
  'SCARLETT MULTIPLIES HER COLLECT BY 2, 3 OR 5',
  'DELILAH COLLECTS, STAYS, AND SHOOTS AGAIN',
  'BOTH GUNSLINGERS PLAY AT THE SAME RTP',
  '30 FIXED LINES, LEFT TO RIGHT',
 ];
 let tick = $state(0), introDone = $state(false), reducedMotion = $state(false);
 let progress = $state(0);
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
 const SHADOW = { color: 0x000000, alpha: 0.85, blur: 5, angle: Math.PI / 2, distance: 2 };
 const logoH = $derived(Math.min(layout.height * (portrait ? 0.17 : 0.25), layout.width * 0.8 / 1.8425));
 const tipTime = $derived(tick * 40);
 const tipIndex = $derived(Math.floor(tipTime / 3400) % TIPS.length);
 const tipAlpha = $derived(reducedMotion ? 1 : Math.min(1, (tipTime % 3400) / 300, (3400 - tipTime % 3400) / 300));
</script>

<LoadingPoster heroAspect={0.6282} showHero={!context.stateApp.loaded} {reducedMotion} />
<MainContainer>
 <!-- the game logo, 1100x597 -->
 <Sprite key="bloomLogo" anchor={0.5} x={layout.width / 2} y={layout.height * (portrait ? 0.125 : 0.135)}
  height={logoH} width={logoH * 1.8425} />
</MainContainer>

<FadeContainer show={!context.stateApp.loaded}>
 <MainContainer>
  <!-- the belt hangs to the right of the gunslingers on a wide screen and below their boots on a tall one -->
  <Container x={layout.width * (portrait ? 0.5 : 0.72)} y={layout.height * (portrait ? 0.87 : 0.56)} scale={1}>
   <Text text={`${config.numReels}X${config.numRows[0]}, ${Object.keys(config.paylines).length} LINES — MAX WIN ${maxWin.toLocaleString()}X`}
    anchor={0.5} y={-layout.width * (portrait ? 0.095 : 0.05) - 14} style={{ fontFamily: BODY_FONT, fontSize: 16, fontWeight: '700', letterSpacing: 2, fill: 0xffe2a8, dropShadow: SHADOW }} />
   <LoadingGauge label="THE SALOON DOORS ARE OPENING" {progress} {reducedMotion} x={0} y={0} width={layout.width * (portrait ? 0.8 : 0.4)} />
   <Text text={TIPS[tipIndex]} anchor={0.5} y={layout.width * (portrait ? 0.095 : 0.05) + 40} alpha={tipAlpha}
    style={{ fontFamily: BODY_FONT, fontSize: 14, fontWeight: '700', letterSpacing: 1, fill: 0xf6e2c4, align: 'center', wordWrap: true, wordWrapWidth: layout.width * (portrait ? 0.75 : 0.3), dropShadow: SHADOW }} />
  </Container>
 </MainContainer>
</FadeContainer>

{#if context.stateApp.loaded}
 <FeatureIntro ondone={() => (introDone = true)} {reducedMotion} />
{/if}
{#if context.stateApp.loaded && !props.entering}
 <PressToContinue showLabel={introDone} onpress={props.oncontinue} />
{/if}
