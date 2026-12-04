<script lang="ts">
 /**
  * The paying lines and the amount. A lit fuse (the painted spark, ttSpark) runs along every line from the
  * board's left edge and the painted fuse cord is laid in behind it; it reaches reel r as that reel's cells are lit
  * (game/symbolWin.svelte.ts: WIN_LEAD_MS + r * WIN_STAGGER_MS), so the winners pop in the spark's wake.
  */
 import { Container,Sprite,Text } from 'pixi-svelte';
 import WinRope from './WinRope.svelte';
 import {bookEventAmountToCurrencyString} from 'utils-shared/amount';
 import {fx} from '../game/stateFx.svelte';
 import {clock,easeOutCubic} from '../game/clock.svelte';
 import {stateBet} from 'state-shared';
 import {ink} from '../game/inkCentre';
 import {SYMBOL_SIZE,BOARD_SIZES,GREY} from '../game/constants';
 import {NUMBER_FONT} from '../game/fonts';
 import {WIN_LEAD_MS,WIN_STAGGER_MS} from '../game/symbolWin.svelte';
 import config from '../game/config';
 const now=$derived(clock.now);
 /** each line from the board's left edge through its five cell centres */
 const paths=$derived((fx.lines?.wins??[]).map(w=>{
  const rows=(config.paylines as Record<string,number[]>)[String(w.lineIndex)]??[1,1,1,1,1];
  const pts=rows.map((row,reel)=>({x:(reel+0.5)*SYMBOL_SIZE,y:(row+0.5)*SYMBOL_SIZE}));
  return [{x:0,y:pts[0].y},...pts];
 }));
 /** how far along the path the spark is: segment index and fraction (edge -> reel 1 in WIN_LEAD_MS, then one reel per WIN_STAGGER_MS) */
 const along=(t:number)=>{
  if(t<=0)return {i:0,f:0};
  if(t<WIN_LEAD_MS)return {i:0,f:t/WIN_LEAD_MS};
  const k=(t-WIN_LEAD_MS)/WIN_STAGGER_MS;
  return k>=4?{i:5,f:0}:{i:1+Math.floor(k),f:k-Math.floor(k)};
 };
 const t=$derived(fx.lines?now-fx.lines.start:-1);
 const pos=$derived(along(t));
 const lerp=(a:{x:number;y:number},b:{x:number;y:number},f:number)=>({x:a.x+(b.x-a.x)*f,y:a.y+(b.y-a.y)*f});
 const heads=$derived(paths.map(pts=>{
  const {i,f}=pos;
  if(i>=5)return {x:pts[5].x,y:pts[5].y,rot:Math.atan2(pts[5].y-pts[4].y,pts[5].x-pts[4].x)};
  const p=lerp(pts[i],pts[i+1],f);
  return {x:p.x,y:p.y,rot:Math.atan2(pts[i+1].y-pts[i].y,pts[i+1].x-pts[i].x)};
 }));
 const sparkAlpha=$derived(t<0?0:pos.i<5?1:Math.max(0,1-(t-(WIN_LEAD_MS+4*WIN_STAGGER_MS))/220));
 /** how much of each line is laid (0..1 of its length): the fuse cord runs out behind the spark (12-04: the
  *  painted cord, WinRope + ttFuseCord, replaces two stroked Graphics polylines; house-rules D8) */
 const laid=$derived(paths.map(pts=>{
  const seg=pts.slice(1).map((p,k)=>Math.hypot(p.x-pts[k].x,p.y-pts[k].y));
  const total=seg.reduce((a,b)=>a+b,0)||1;
  const {i,f}=pos;
  if(i>=5)return 1;
  return (seg.slice(0,i).reduce((a,b)=>a+b,0)+seg[i]*f)/total;
 }));
 const cordThick=$derived(paths.length>=6?11:paths.length>=3?13:15);
 const prize=$derived(fx.cellPrize??fx.winAmount);
 /** the amount stands on the row whose middle three cells hold the fewest winners (ties: middle, bottom, top),
  *  so it never sits on the cells whose win it is saying (v7: always the middle row, over the prize ore) */
 const plaqueRow=$derived.by(()=>{
  const lit=fx.cellPrize?fx.cellPrize.positions:(fx.lines?.wins??[]).flatMap(w=>w.positions);
  const count=(r:number)=>new Set(lit.filter(p=>p.row===r&&p.reel>=1&&p.reel<=3).map(p=>p.reel)).size;
  return [1,2,0].reduce((best,r)=>count(r)<count(best)?r:best,1);
 });
 const age=$derived(prize?(now-prize.start)/1000:0);
 const pop=$derived(age<0.18?0.72+0.28*Math.sin(Math.min(1,age/0.18)*Math.PI/2):1+0.045*Math.sin((age-0.18)*17)*Math.max(0,1-age));
 const SPARK_W=SYMBOL_SIZE*0.95;
 /** The amount counts up from zero inside its own beat (polish 12-04; Bounty Blade counts its board wins the
  *  same way): over the first COUNT_S of closeScoreAndLine's 0.7 s, easing out, so the figure stands still
  *  for the rest. It lands on the maths' own amount through the same formatter as before (sub-cent wins
  *  included). The plate and the type are sized and ink-centred on that final figure, so nothing breathes
  *  as digits are added. */
 const COUNT_S=$derived(stateBet.isTurbo?0.3:0.42);
 const prizeStyle={fontFamily:NUMBER_FONT,fontSize:64,fill:GREY.paper,stroke:{color:GREY.ink,width:3,join:'round' as const}};
 const finalText=$derived(prize?bookEventAmountToCurrencyString(prize.amount):'');
 const shownText=$derived(!prize?'':age>=COUNT_S?finalText:bookEventAmountToCurrencyString(Math.round(prize.amount*easeOutCubic(Math.max(0,age)/COUNT_S))));
 const fitText=$derived.by(()=>{
  const i=ink(finalText||' ',prizeStyle);
  const k=Math.min(1,300/Math.max(1,i.w));
  return {k,x:i.x*k,y:i.y*k};
 });
</script>
{#if fx.lines}
 <Container>
  {#each paths as pts,pi (`${fx.lines.start}-${pi}`)}
   <WinRope points={pts} color={0xffffff} progress={laid[pi]??0} thickness={cordThick} textureKey="ttFuseCord" />
  {/each}
 </Container>
 {#each heads as h,i (i)}
  <!-- the fuse's spark: the painted comet, head on the line, tail behind -->
  <Sprite key="ttSpark" anchor={{x:0.84,y:0.48}} x={h.x} y={h.y} rotation={h.rot} width={SPARK_W} height={SPARK_W*312/593} alpha={sparkAlpha} visible={sparkAlpha>0} />
 {/each}
{/if}
{#if prize}
 <Container x={BOARD_SIZES.width/2} y={(plaqueRow+0.5)*SYMBOL_SIZE} scale={pop} zIndex={36}>
  {#if fx.cellPrize}
   <Sprite key="ttFxSparkle" anchor={0.5} width={450} height={180} alpha={0.75} rotation={Math.sin(age*5)*0.05} />
  {/if}
  <Sprite key="ttPanelButton" anchor={0.5} width={360} height={112} />
  <!-- the count at the final figure's scale (fixed for the whole beat), centred on the plate -->
  <Text anchor={0.5} x={fitText.x} y={fitText.y} scale={fitText.k} text={shownText} style={prizeStyle} />
 </Container>
{/if}
