<script lang="ts">
import {setContextApp,createContextParent,Container,Sprite,Graphics} from 'pixi-svelte';import {onMount,tick} from 'svelte';
import CountActor from '../../src/components/CountActor.svelte';import {COUNT_CLIPS,type CountClip} from '../../src/game/countPerformance';
import FangTransitionActor from '../../src/components/FangTransitionActor.svelte';
import FangScene from '../../src/components/FangScene.svelte';import FangSymbolWin from '../../src/components/FangSymbolWin.svelte';import WinLines from '../../src/components/WinLines.svelte';import TransitionAnimation from '../../src/components/TransitionAnimation.svelte';import FxBurst from '../../src/components/FxBurst.svelte';import BoardContainer from '../../src/components/BoardContainer.svelte';
import {SYMBOL_SIZE,REEL_PADDING,SYMBOL_INFO_MAP} from '../../src/game/constants';import {dimensions,eventEmitter,stateBet,stateGame} from './fixture.svelte';
const {app,assets}:{app:any;assets:any}=$props();setContextApp({stateApp:{pixiApplication:app,loadedAssets:assets,loaded:true}} as any);createContextParent(app.stage);
let showCount=$state(true),countAnimation=$state<CountClip>('wave'),countTime=$state<number|undefined>(undefined),countKey=$state(0);
let transitionPose=$state<number|null>(null);let inspect=$state(true),previewPhase=$state<number|null>(null);const focusNames=['H1','H2','H3','H4','W','S','L1','L2','L3','L4','L5'];
let mode=$state<'base'|'feature'|'hold'>('base'),transition=$state(false),act=$state<Record<string,number>>({}),burst=$state(false);let id=0;
const names=[['H4','H1','H3','L1','S'],['H2','H4','L3','S','L1'],['H1','H4','H4','H3','W'],['L3','W','H2','H4','L2'],['S','H3','L5','H2','H4']];
const diagonal={lineIndex:14,symbol:'H4',kind:5,win:800,positions:[0,1,2,3,4].map(reel=>({reel,row:reel+1})),symbolCount:5};
const shortLine={lineIndex:28,symbol:'H4',kind:3,win:200,positions:[1,2,2].map((row,reel)=>({reel,row})),symbolCount:3};
let linePass=0;let landMode=$state(false);
async function play(multiple=false){
 const pass=++linePass;
 showCount=false;inspect=false;previewPhase=null;transitionPose=null;await tick();
 if(pass!==linePass)return;
 act={};
 await eventEmitter.broadcastAsync({type:'winLinesShow',wins:multiple?[shortLine,diagonal]:[diagonal]});
 if(pass===linePass)eventEmitter.broadcast({type:'winLinesHide'});
}
function all(){showCount=false;inspect=true;previewPhase=null;transitionPose=null;act=Object.fromEntries(names.flatMap((col,r)=>col.map((_,i)=>[r+','+(i+1),++id])));for(const n of focusNames)act={...act,['focus,'+n]:++id};}
function change(){if(transition)return;transitionPose=null;transition=true;}
eventEmitter.subscribeOnMount({boardWithAnimateSymbols:({symbolPositions}:any)=>{for(const p of symbolPositions)act={...act,[p.reel+','+p.row]:++id};}});
onMount(()=>{const buttons={land:async()=>{linePass++;showCount=false;inspect=false;landMode=true;await tick();act=Object.fromEntries(names.flatMap((col,r)=>col.map((_,i)=>[r+','+(i+1),++id])));},play:()=>{landMode=false;play();},multi:()=>play(true),all,character:()=>{showCount=true;transitionPose=null;countTime=undefined;countKey++;},change,clear:()=>{linePass++;eventEmitter.broadcast({type:'winLinesClear'});},turbo:()=>stateBet.isTurbo=!stateBet.isTurbo,burst:()=>burst=true};const handler=(e:Event)=>buttons[(e as CustomEvent).detail as keyof typeof buttons]?.();const pose=(e:Event)=>{inspect=true;const value=String((e as CustomEvent).detail);if(value==='play'){if(showCount){countTime=undefined;countKey++;}else all();return;}if(showCount&&!value.startsWith('t:')){countTime=Number(value)*COUNT_CLIPS[countAnimation];return;}transitionPose=value.startsWith('t:')?Number(value.slice(2)):null;previewPhase=transitionPose!==null?0:Number(value);};const chooseCount=(e:Event)=>{showCount=true;transitionPose=null;countAnimation=(e as CustomEvent).detail;countTime=undefined;countKey++;const poseField=document.querySelector<HTMLSelectElement>('#pose');if(poseField)poseField.value='play';};window.addEventListener('fang-count-clip',chooseCount);window.addEventListener('fang-preview-phase',pose);window.addEventListener('fang-preview',handler);return()=>{window.removeEventListener('fang-preview',handler);window.removeEventListener('fang-preview-phase',pose);window.removeEventListener('fang-count-clip',chooseCount);};});
</script>
<FangScene {mode} x={0} y={0} width={dimensions.width} height={dimensions.height} active={true}/>
{#if showCount}
 <Container x={dimensions.width*.5} y={dimensions.height*.92} scale={Math.min(dimensions.height*.80/800,dimensions.width*.65/420)}>
  {#key countKey}<CountActor animationName={countAnimation} loop={["idle","dance","point_hold"].includes(countAnimation)} previewTime={countTime} onpoint={()=>{if(countAnimation==='point'&&countTime===undefined){countAnimation='point_hold';const field=document.querySelector<HTMLSelectElement>('#count-clip');if(field)field.value='point_hold';document.querySelector('#status')?.setAttribute('data-count-hold','living');}}} onrelease={point=>{const status=document.querySelector('#status');status?.setAttribute('data-count-release',String(Number(status.getAttribute('data-count-release')??0)+1));status?.setAttribute('data-release-point',JSON.stringify(point));}}/>{/key}
 </Container>
{:else if !inspect}
<BoardContainer>
 <Graphics draw={g=>{g.clear();g.roundRect(-16,-16,622,622,25).fill({color:0x231a3a,alpha:.96});}}/>
 <Sprite key="gbFrameEdge" anchor={.5} x={295} y={295} width={650} height={650}/>
 {#each names as column,reel}{#each column as name,index}
  {@const info=SYMBOL_INFO_MAP[name as keyof typeof SYMBOL_INFO_MAP].win}{@const key=reel+','+(index+1)}
  <Container x={SYMBOL_SIZE*(reel+REEL_PADDING)} y={SYMBOL_SIZE*(index+.5)}>
   {#if act[key]}{#key act[key]}<FangSymbolWin symbolName={name} symbolInfo={info} landing={landMode}/>{/key}{:else}<Sprite key={info.assetKey} anchor={.5} width={SYMBOL_SIZE*info.sizeRatios.width} height={SYMBOL_SIZE*info.sizeRatios.height}/>{/if}
  </Container>
 {/each}{/each}
</BoardContainer>
<WinLines/>
{:else}
 {#each focusNames as name,i (name)}
  {@const portrait=dimensions.width<dimensions.height}{@const cols=portrait?3:4}{@const info=SYMBOL_INFO_MAP[name as keyof typeof SYMBOL_INFO_MAP].win}
  <Container x={dimensions.width*((i%cols)+.5)/cols} y={dimensions.height*(.24+Math.floor(i/cols)*(portrait?.19:.28))} scale={portrait?1.5:1.62}>
   {#if previewPhase!==null}<FangSymbolWin symbolName={name} symbolInfo={info} previewProgress={previewPhase}/>{:else}{#key act["focus,"+name]}<FangSymbolWin symbolName={name} symbolInfo={info}/>{/key}{/if}
  </Container>
 {/each}
{/if}
{#if burst}<Container x={dimensions.width/2} y={dimensions.height*.5}><FxBurst scale={2} oncomplete={()=>burst=false}/></Container>{/if}
{#if transition}<TransitionAnimation oncover={()=>{mode=mode==='base'?'feature':mode==='feature'?'hold':'base';stateGame.gameType=mode==='feature'?'freegame':'basegame';}} oncomplete={()=>transition=false}/>{/if}

{#if transitionPose!==null}<FangTransitionActor progress={transitionPose}/>{/if}
