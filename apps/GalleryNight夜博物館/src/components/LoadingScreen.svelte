<script lang="ts">
 import { Container,Graphics,Sprite,Text } from 'pixi-svelte';import { MainContainer } from 'components-layout';import { onMount } from 'svelte';import { stateUrlDerived } from 'state-shared';
 import { getContext } from '../game/context';import { BODY_FONT } from '../game/fonts';import theme from '../game/theme.json';import { featureTextVars } from '../game/featureRules';import { gameText,canvasLine } from '../game/i18nText';
 import PressToContinue from './PressToContinue.svelte';import TransitionAnimation from './TransitionAnimation.svelte';
 type Props={onloaded:()=>void};const props:Props=$props();const context=getContext();const layout=$derived(context.stateLayoutDerived.mainLayout());const portrait=$derived(layout.height>layout.width);let transition=$state(false);let elapsed=$state(0);let progress=$state(0);
 const panel=Number('0x'+theme.panel.slice(1));const colour=Number('0x'+theme.accent.slice(1));
 const vars=featureTextVars(stateUrlDerived.lang());const tips=[gameText('tipGrid',vars),gameText('tipLarge'),gameText('tipWild'),gameText('tipScatter',vars),gameText('tipLadder',{ladder:vars.ladderClimb})].map(canvasLine);
 const x=$derived(layout.width*(portrait?.5:.3));const logoY=$derived(layout.height*(portrait?.19:.29));const logoW=$derived(Math.min(layout.width*(portrait?.72:.38),510));const barY=$derived(layout.height*(portrait?.73:.58));const barW=$derived(layout.width*(portrait?.78:.36));
 onMount(()=>{let raf=0,last=performance.now();const tick=(now:number)=>{const dt=Math.min(.1,(now-last)/1000);last=now;elapsed+=dt;const target=context.stateApp.loaded?100:context.stateApp.loadingProgress;progress+=Math.max(0,target-progress)*(1-Math.exp(-dt*10));raf=requestAnimationFrame(tick);};raf=requestAnimationFrame(tick);return()=>cancelAnimationFrame(raf);});
</script>
<!-- Normal entry uses the DOM poster. Replays receive the same layout here. -->
{#if stateUrlDerived.replay()}
 {#if !transition}
 <MainContainer>
  <Sprite key="entryHero" anchor={{x:.5,y:1}} x={layout.width*(portrait?.74:.78)} y={layout.height*(portrait?.66:.96)} height={layout.height*(portrait?.46:.86)} width={layout.height*(portrait?.46:.86)*theme.hero_ratio}/>
  <Sprite key="waLogo" anchor={.5} {x} y={logoY} width={logoW} height={logoW*706/1853}/>
  <Container {x} y={barY}>
   <Graphics draw={g=>{g.clear();g.roundRect(-barW/2,-25,barW,72,12).fill({color:panel,alpha:.93});g.roundRect(-barW/2+16,-3,barW-32,7,4).fill({color:0xffffff,alpha:.15});const w=(barW-32)*progress/100;if(w>1)g.roundRect(-barW/2+16,-3,w,7,3).fill(colour);}}/>
   <Text anchor={.5} y={26} text={gameText('loadProgress',{pct:Math.round(progress)})} style={{fontFamily:BODY_FONT,fontSize:portrait?24:17,fill:0xfff1d9}}/>
   <Text anchor={{x:.5,y:0}} y={70} text={tips[Math.floor(elapsed/3.4)%tips.length]} style={{fontFamily:BODY_FONT,fontSize:portrait?24:19,fill:0xfff1d9,stroke:{color:panel,width:3},align:'center',wordWrap:true,wordWrapWidth:barW}}/>
  </Container>
 </MainContainer>
 {#if context.stateApp.loaded}<PressToContinue tone="light" onpress={()=>transition=true}/>{/if}
 {:else}<TransitionAnimation oncomplete={props.onloaded}/>{/if}
{/if}
