<script lang="ts">
 /**
  * The paying lines and the amount. A lit fuse (the painted spark, ttSpark) runs along every line from the
  * board's left edge and the painted fuse cord is laid in behind it; it reaches reel r as that reel's cells are lit
  * (game/symbolWin.svelte.ts: WIN_LEAD_MS + r * WIN_STAGGER_MS), so the winners pop in the spark's wake.
  *
  * 12-11 (v22 rejected, Poor animations; Stone chose to tidy the win): a cord runs only to its last winning reel
  * (it ran on through the losing reels and the lines knotted into a net) and is thinner (part="cords", Board.svelte,
  * over the winning cards: under them it all but vanished, Stone picked B), the spark and the amount stay on top
  * (part="top", Game.svelte), and the amount stands on the board's bottom edge, off every line.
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
 import { onBeat, drawnTable, drawnCycle } from '../game/drawnTime';
 import config from '../game/config';
 let {part}:{part:'cords'|'top'}=$props();
 const now=$derived(clock.now);
 /** each line from the board's left edge through its five cell centres */
 const paths=$derived((fx.lines?.wins??[]).map(w=>{
  const rows=(config.paylines as Record<string,number[]>)[String(w.lineIndex)]??[1,1,1,1,1];
  const last=Math.max(2,...w.positions.map(p=>p.reel));
  const pts=rows.slice(0,last+1).map((row,reel)=>({x:(reel+0.5)*SYMBOL_SIZE,y:(row+0.5)*SYMBOL_SIZE}));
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
 // 12-14 (hand-drawn timing): the spark and the cord behind it are drawn on twos from the line's own start -
 // four places across the board, the comet's own tail carrying the smear - instead of sliding every frame
 const pos=$derived(along(t<0?t:onBeat(t/1000,2)*1000));
 const lerp=(a:{x:number;y:number},b:{x:number;y:number},f:number)=>({x:a.x+(b.x-a.x)*f,y:a.y+(b.y-a.y)*f});
 const heads=$derived(paths.map(pts=>{
  const {i,f}=pos;
  const n=pts.length-1;
  if(i>=n)return {x:pts[n].x,y:pts[n].y,rot:Math.atan2(pts[n].y-pts[n-1].y,pts[n].x-pts[n-1].x),end:WIN_LEAD_MS+(n-1)*WIN_STAGGER_MS};
  const p=lerp(pts[i],pts[i+1],f);
  return {x:p.x,y:p.y,rot:Math.atan2(pts[i+1].y-pts[i].y,pts[i+1].x-pts[i].x),end:WIN_LEAD_MS+(n-1)*WIN_STAGGER_MS};
 }));
 /** each spark burns out once it reaches its own line's last winning reel: one more drawing at full size, one
  *  small, gone (12-14: it faded over 220 ms) */
 const sparkSize=(end:number)=>{
  if(t<0)return 0;
  if(t<end)return 1;
  return drawnTable([1,0.55],(t-end)/1000,2,0); // 12-16: glided, not stepped
 };
 /** how much of each line is laid (0..1 of its length): the fuse cord runs out behind the spark (12-04: the
  *  painted cord, WinRope + ttFuseCord, replaces two stroked Graphics polylines; house-rules D8) */
 const laid=$derived(paths.map(pts=>{
  const seg=pts.slice(1).map((p,k)=>Math.hypot(p.x-pts[k].x,p.y-pts[k].y));
  const total=seg.reduce((a,b)=>a+b,0)||1;
  const {i,f}=pos;
  if(i>=seg.length)return 1;
  return (seg.slice(0,i).reduce((a,b)=>a+b,0)+seg[i]*f)/total;
 }));
 const cordThick=$derived(paths.length>=6?8:paths.length>=3?9:11);
 const prize=$derived(fx.orePrize??fx.winAmount);
 /** the amount stands on the board's bottom edge, astride the housing's bottom bar (12-11): off every line and
  *  every bottom-row card's middle (v22 put it on the row with the fewest winners, across the cords) */
 const PLAQUE_Y=BOARD_SIZES.height+40;
 const age=$derived(prize?(now-prize.start)/1000:0);
 // 12-14: the plaque lands as six drawings on twos (small, nearly, over, a touch over, a hair under, rest);
 // it eased in on a sine and wobbled on a decaying one
 const PLAQUE_DRAWN=[0.74,0.93,1.06,1.02,0.985];
 const pop=$derived(drawnTable(PLAQUE_DRAWN,Math.max(0,age),2,1)); // 12-16: glided between the drawings' sizes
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
{#if fx.lines&&part==='cords'}
 <Container>
  {#each paths as pts,pi (`${fx.lines.start}-${pi}`)}
   <WinRope points={pts} color={0xffffff} progress={laid[pi]??0} thickness={cordThick} textureKey="ttFuseCord" />
  {/each}
 </Container>
{/if}
{#if fx.lines&&part==='top'}
 {#each heads as h,i (i)}
  <!-- the fuse's spark: the painted comet, head on the line, tail behind -->
  <Sprite key="ttSpark" anchor={{x:0.84,y:0.48}} x={h.x} y={h.y} rotation={h.rot} width={SPARK_W*sparkSize(h.end)} height={SPARK_W*sparkSize(h.end)*312/593} visible={sparkSize(h.end)>0} />
 {/each}
{/if}
{#if prize&&part==='top'}
 <Container x={BOARD_SIZES.width/2} y={PLAQUE_Y} scale={pop} zIndex={36}>
  {#if fx.orePrize}
   <Sprite key="ttFxSparkle" anchor={0.5} width={450} height={180} alpha={0.75} rotation={drawnCycle([-0.05,0,0.05,0],Math.max(0,age),3)} />
  {/if}
  <Sprite key="ttPanelButton" anchor={0.5} width={360} height={112} />
  <!-- the count at the final figure's scale (fixed for the whole beat), centred on the plate -->
  <Text anchor={0.5} x={fitText.x} y={fitText.y} scale={fitText.k} text={shownText} style={prizeStyle} />
 </Container>
{/if}
