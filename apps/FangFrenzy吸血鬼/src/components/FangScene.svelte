<script lang="ts">
 import {onMount} from 'svelte';
 import {Container,Sprite,Graphics} from 'pixi-svelte';
 import type {Graphics as PixiGraphics} from 'pixi.js';
 import FangCurtain from './FangCurtain.svelte';
 import FangArtMesh from './FangArtMesh.svelte';
 import FangBatActor from './FangBatActor.svelte';
 import FangMoonlight from './FangMoonlight.svelte';
 import {getContext} from '../game/context';
 const bells=[{x:.16,y:.108,s:.135,phase:0},{x:.84,y:.108,s:.105,phase:2.1}];
 const haze = {
  base: { y: .83, color: 0x9b8ebb, opacity: .20, drift: 1 },
  feature: { y: .77, color: 0x8bcdcf, opacity: .24, drift: -1 },
  hold: { y: .81, color: 0xb689d6, opacity: .23, drift: 1 },
 };
 const ribbons = [
  { x: .06, y: .03, width: .46, height: .17, phase: 0 },
  { x: .30, y: .08, width: .61, height: .20, phase: 2.1 },
  { x: .65, y: .05, width: .63, height: .18, phase: 4.5 },
  { x: .94, y: .01, width: .45, height: .17, phase: 1.6 },
  { x: .13, y: -.16, width: .34, height: .22, phase: 3.2 },
  { x: .87, y: -.12, width: .37, height: .20, phase: 5.3 },
 ];
 const props:{mode:'base'|'feature'|'hold';x:number;y:number;width:number;height:number;active:boolean}=$props();
 const context=getContext();
 // a soft flutter as a background bat sets off across the hall, panned to the side it enters from (Sound.svelte bg_bat)
 function batCalls(before:number,now:number){
  FLYBYS.forEach((f,i)=>{if(i===1)return;const a=(before+f.offset)%f.period,b=(now+f.offset)%f.period;if(b<a||(a<.001&&b>0&&before===0))context.eventEmitter.broadcast({type:'soundAmbience',cue:'bat',pan:-.6*f.dir});});
 }
 let seconds=$state(0),reduced=$state(false);
 onMount(()=>{
  const media=matchMedia('(prefers-reduced-motion: reduce)');reduced=media.matches;
  const change=()=>reduced=media.matches;media.addEventListener('change',change);
  let previous=performance.now();
  const id=setInterval(()=>{
   const now=performance.now();
   if(props.active&&!reduced&&!document.hidden){const before=seconds;seconds+=Math.min(now-previous,80)/1000;batCalls(before,seconds);}
   previous=now;
  },32);
  return()=>{clearInterval(id);media.removeEventListener('change',change);};
 });
 const key=$derived(props.mode==='base'?'fangHallBase':props.mode==='feature'?'fangBgFeature':'fangBgHold');
 const atmosphere=$derived(haze[props.mode]);
 const wind=$derived(reduced?0:seconds);
 const w=$derived(props.width),h=$derived(props.height);
 const flames=$derived(props.mode==='base'
  ? [[99/1672,577/941],[125/1672,566/941],[151/1672,579/941],[1521/1672,577/941],[1548/1672,566/941],[1573/1672,579/941]]
  : props.mode==='feature'?[[151/1672,430/941],[1522/1672,430/941]]
  : [[98/1672,309/941],[126/1672,295/941],[155/1672,310/941],[300/1672,180/941],[329/1672,170/941],[358/1672,181/941],[1517/1672,309/941],[1546/1672,295/941],[1574/1672,309/941]]);
 const FLYBYS=[{period:18,offset:2.5,seconds:6.5,dir:1,y:.155,size:.075},{period:18,offset:1.5,seconds:6.5,dir:1,y:.21,size:.052},{period:27,offset:20,seconds:7,dir:-1,y:.115,size:.058}];
 function fire(g:PixiGraphics){
  g.clear();flames.forEach(([px,py],i)=>{
   const t=seconds*(3.1+i*.17)+i*2.1,f=reduced?1:1+.12*Math.sin(t*2.3)+.07*Math.sin(t*4.9);
   const x=px*w,y=py*h,fh=h*(props.mode==='feature'?.036:.021)*f,fw=Math.max(1.5,w*.0033),lean=Math.sin(t)*fw*.48;
   for(let r=5;r>=1;r--){g.ellipse(x,y-fh*.5,fw*(3+r*1.7),fh*(1+r*.3)).fill({color:0xff9f43,alpha:.014*f});}
   g.moveTo(x,y).bezierCurveTo(x-fw*1.4,y-fh*.2,x-fw+lean,y-fh*.6,x+lean,y-fh);
   g.bezierCurveTo(x+fw+lean,y-fh*.5,x+fw*1.2,y-fh*.15,x,y).fill({color:0xff9f43});
   g.ellipse(x,y-fh*.26,fw*.48,fh*.28).fill({color:0xfff1cc});
  });
 }
 function chain(g:PixiGraphics,length:number){
  g.clear();const gap=Math.max(5,h*.012),rw=Math.max(2,w*.0035);
  for(let y=0,i=0;y<length;y+=gap,i++)g.ellipse(0,y,rw*(i%2?.5:1),gap*.68).stroke({color:i%2?0x9fa5bc:0x66617a,width:Math.max(1,w*.0018)});
 }
</script>

<Container x={props.x} y={props.y}>
 <Sprite {key} width={w} height={h}/>
 <FangMoonlight mode={props.mode} width={w} height={h} {seconds} {reduced}/>
 {#each ribbons as ribbon (ribbon.phase)}
  {@const phase=wind*.36*atmosphere.drift+ribbon.phase}
  <Sprite key="fangHaze" anchor={.5}
   x={w*(ribbon.x+.085*Math.sin(phase))}
   y={h*(atmosphere.y+ribbon.y+.012*Math.sin(phase*.71))}
   width={w*ribbon.width*(1+.14*Math.sin(phase+.8))}
   height={h*ribbon.height}
   alpha={atmosphere.opacity*(.83+.17*Math.sin(phase+1.5))}
   tint={atmosphere.color}/>
 {/each}
 <Graphics draw={fire}/>
 <!-- Bats cross the hall: a pair now and then, on a dipping path, far enough back to stay small. -->
 {#if !reduced}
  {#each FLYBYS as f,i (i)}
   {@const local=(seconds+f.offset)%f.period}
   {#if local<f.seconds}
    {@const u=local/f.seconds}
    <Container x={w*(f.dir>0?-.06+1.12*u:1.06-1.12*u)} y={h*(f.y+.07*Math.sin(u*Math.PI*2+i)-.05*Math.sin(u*Math.PI))} alpha={Math.min(1,u*8,(1-u)*8)*.9}>
     <FangBatActor width={h*f.size} height={h*f.size} time={seconds*1.25+i*.4} energy={1}/>
    </Container>
   {/if}
  {/each}
 {/if}
 {#if props.mode==='base'}
  <FangCurtain x={-w*.025} y={-h*.02} width={w*.155} height={h*1.03} {seconds} side={1}/>
  <FangCurtain x={w*.87} y={-h*.02} width={w*.155} height={h*1.03} {seconds} side={-1}/>
 {:else if props.mode==='feature'}
  {#each bells as p,i (i)}
   <Container x={p.x*w} y={p.y*h} rotation={reduced?0:Math.sin(seconds*1.2+p.phase)*.075}>
    <Graphics draw={g=>chain(g,h*.032)}/>
    <FangArtMesh assetKey="fangBell" kind="bell" x={0} y={h*.032+h*p.s*.34} width={h*p.s} height={h*p.s} time={seconds+p.phase} amount={reduced?0:1}/>
   </Container>
  {/each}
  {#each [0,1] as i (i)}
   <Container x={w*((i===0?.09:.91)+Math.sin(seconds*.37+i*2.8)*.048)} y={h*((i===0?.32:.26)+Math.sin(seconds*.66+i*3)*.023)}>
    <FangBatActor width={h*(i===0?.10:.08)} height={h*(i===0?.10:.08)} time={seconds+i*.31} energy={reduced?0:1} alpha={.85}/>
   </Container>
  {/each}
 {:else}
  {#each [.078,.922] as px,i (i)}
   {@const opening=reduced?0:Math.max(0,Math.sin(seconds*.58+i*2.6))**3}
   <Container x={px*w} y={h*.578} scale={{x:i===0?1:-1,y:1}}>
    <Sprite key="fangCoffinBody" width={w*.15} height={h*.32} anchor={.5} tint={0x87738e}/>
    <Container x={-w*.15*.22}>
     <Sprite key="fangCoffinLid" anchor={{x:.28,y:.5}} x={-w*.005*opening} width={w*.15*(1-.14*opening)} height={h*.32} rotation={-.035*opening} tint={0x87738e}/>
    </Container>
   </Container>
  {/each}
  {#each [.13,.87] as px,i (i)}
   <Container x={px*w} y={h*.075} rotation={reduced?0:Math.sin(seconds*1.1+i*1.9)*.048}>
    <Graphics draw={g=>chain(g,h*.19)}/>
   </Container>
  {/each}
  <!-- Reflection follows the glass and silver; no floating sparkle particles. -->
  <Graphics draw={g=>{
   g.clear();const a=reduced?.11:.08+.05*(.5+.5*Math.sin(seconds*1.4));
   g.ellipse(w*.955,h*.648,w*.015,h*.019).fill({color:0xb999eb,alpha:a});
   for(const px of [.137,.864])g.ellipse(w*px,h*.711,w*.019,h*.004).fill({color:0xcfe3e8,alpha:a*.6});
  }}/>
 {/if}
</Container>
