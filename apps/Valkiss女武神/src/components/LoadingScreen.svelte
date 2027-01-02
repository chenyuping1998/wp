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
  'EXACTLY 2 SCATTERS BRING THE GATE RESPIN',
  'CHOOSE SIGRUN: HER SPEARS TURN CELLS WILD',
  'CHOOSE FREYA: HER SHIELDS MULTIPLY LINE WINS',
  'BOTH VALKYRIES PLAY AT THE SAME RTP',
  '3 OR MORE SHIELDS SIDE BY SIDE FORM A SHIELD WALL',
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
 const SHADOW = { color: 0x000000, alpha: 0.8, blur: 5, angle: Math.PI / 2, distance: 2 };
 const logoH = $derived(Math.min(layout.height * (portrait ? 0.15 : 0.22), layout.width * 0.8 / 2.1912));
 const tipTime = $derived(tick * 40);
 const tipIndex = $derived(Math.floor(tipTime / 3400) % TIPS.length);
 const tipAlpha = $derived(reducedMotion ? 1 : Math.min(1, (tipTime % 3400) / 300, (3400 - tipTime % 3400) / 300));
</script>

<LoadingPoster heroAspect={0.912} showHero={!context.stateApp.loaded} {reducedMotion} />
<MainContainer>
 <!-- 12-20 the game logo (design/build_valkiss_ui.py), 1100x502 -->
 <Sprite key="bloomLogo" anchor={0.5} x={layout.width / 2} y={layout.height * (portrait ? 0.13 : 0.125)}
  height={logoH} width={logoH * 2.1912} />
</MainContainer>

<FadeContainer show={!context.stateApp.loaded}>
 <MainContainer>
  <!-- the valkyries stand in the middle: the spear takes the right side on landscape, the ground below their feet on portrait -->
  <Container x={layout.width * (portrait ? 0.5 : 0.8)} y={layout.height * (portrait ? 0.87 : 0.57)} scale={portrait ? 0.85 : 1}>
   <Text text={`${config.numReels}X${config.numRows[0]}, ${Object.keys(config.paylines).length} LINES — MAX WIN ${maxWin.toLocaleString()}X`}
    anchor={0.5} y={-92} style={{ fontFamily: BODY_FONT, fontSize: 16, fontWeight: '700', letterSpacing: 2, fill: 0xffffff, dropShadow: SHADOW }} />
   <LoadingGauge label="LIGHTING THE GATE" {progress} {reducedMotion} x={0} y={0} />
   <Text text={TIPS[tipIndex]} anchor={0.5} y={96} alpha={tipAlpha}
    style={{ fontFamily: BODY_FONT, fontSize: 14, fontWeight: '700', letterSpacing: 1, fill: 0xf3dcb0, align: 'center', wordWrap: true, wordWrapWidth: layout.width * (portrait ? 0.75 : 0.3), dropShadow: SHADOW }} />
  </Container>
 </MainContainer>
</FadeContainer>

{#if context.stateApp.loaded}
 <FeatureIntro ondone={() => (introDone = true)} {reducedMotion} />
{/if}
{#if context.stateApp.loaded && !props.entering}
 <PressToContinue showLabel={introDone} onpress={props.oncontinue} />
{/if}
