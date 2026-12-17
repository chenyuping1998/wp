import config from '../game/config.ts';
import { planPulse, type Cell } from '../game/pulse.ts';
import { planCascadeColumn } from '../game/symbolMotion.ts';
import type { BookEvent } from '../game/typesBookEvent';
import type { GameType, RawSymbol, SymbolName } from '../game/types';

type EventInput = BookEvent extends infer E ? E extends BookEvent ? Omit<E,'index'> : never : never;
type Mode = 'base' | 'bonus';
type Sample = { id: number; payoutMultiplier: number; state: BookEvent[]; mode: Mode };

const names: SymbolName[] = ['H1','H2','H3','H4','L1','L2','L3','L4'];
const raw = (name:SymbolName):RawSymbol => name==='S'?{name,scatter:true}:{name};
const visible = (board:RawSymbol[][]) => board.flatMap((column,reel)=>
 column.slice(1,6).map((symbol,i)=>({reel,row:i+1,name:symbol.name})),
);
const fresh = () => Array.from({length:6},(_,reel)=>
 Array.from({length:7},(_,row)=>raw(names[(reel*3+row)%names.length])),
);

// Seven L4s sit off the pulse axes. The P column's top buffer holds the eighth.
function pulseBoard(){
 const board=Array.from({length:6},(_,reel)=>Array.from({length:7},(_,row)=>raw(names[(reel+row*3)%4])));
 const held:Cell[]=[{reel:0,row:4},{reel:1,row:1},{reel:1,row:5},{reel:3,row:2},{reel:3,row:5},{reel:4,row:1},{reel:5,row:4}];
 for(const {reel,row} of held)board[reel][row]=raw('L4');
 board[0][0]=raw('L4');
 board[0][2]=raw('P');
 board[2][3]=raw('L3');
 board[2][1]=raw('L2');
 board[4][3]=raw('S');
 return board;
}

const amounts=config.symbols as unknown as Record<string,{paytable:Record<number,number>[]|null}>;
function createSample(id:number,mode:Mode){
 const state:BookEvent[]=[];
 let total=0,meter=1;
 const emit=(event:EventInput)=>state.push({...event,index:state.length} as BookEvent);

 function play(initial:RawSymbol[][],gameType:GameType,pulse=false,openingRefill?:RawSymbol[][],winLevel=1,
  scriptedRefills:RawSymbol[][][]=[]){
  if(gameType==='basegame')meter=1;
  let board=initial,roundWin=0,chain=0;
  emit({type:'reveal',board,paddingPositions:[0,0,0,0,0,0],anticipation:[0,0,0,0,0,0],gameType});
  function tumble(cells:Cell[]){
   const prescribed=scriptedRefills[chain-1]??(chain===1?openingRefill:undefined);
   const newSymbols=prescribed ? prescribed
    :board.map((_,reel)=>cells.filter(cell=>cell.reel===reel).map((_,i)=>raw(names[(reel+i+chain)%8])));
   openingRefill=undefined;
   emit({type:'tumbleBoard',explodingSymbols:cells,newSymbols});
   board=board.map((column,reel)=>planCascadeColumn(column,cells.filter(cell=>cell.reel===reel).map(cell=>cell.row),newSymbols[reel]).column);
  }
  function resolveWins(){
   for(let i=0;i<8;i++){
    const cells=visible(board);
    const wins=names.flatMap(symbol=>{
     const positions=cells.filter(cell=>cell.name===symbol).map(({reel,row})=>({reel,row}));
     const count=positions.length;
     const base=amounts[symbol]?.paytable?.find(tier=>count in tier)?.[count]??0;
     if(!base)return [];
     const cents=Math.round(base*100);
     return [{symbol,positions,win:cents*meter,meta:{globalMult:meter,clusterMult:1,winWithoutMult:cents,overlay:positions[Math.floor(count/2)]}}];
    });
    if(!wins.length)return;
    const totalWin=wins.reduce((a,win)=>a+win.win,0);
    roundWin+=totalWin;
    total+=totalWin;
    emit({type:'winInfo',wins,totalWin});
    emit({type:'updateTumbleWin',amount:roundWin});
    chain++;
    tumble(wins.flatMap(win=>win.positions));
   }
   throw new Error('Fixture never settled');
  }
  resolveWins();
  if(pulse){
   const data=planPulse(board,{reel:2,row:3},meter);
   if(!data)throw new Error('Fixture has no pulse intersection after wins');
   emit({type:'magneticPulse',...data});
   meter=data.after;
   tumble([data.trigger,...data.deposits.map(({reel,row})=>({reel,row}))]);
   resolveWins();
  }
  if(roundWin)emit({type:'setWin',amount:roundWin,winLevel});
  emit({type:'setTotalWin',amount:total});
  return visible(board).filter(cell=>cell.name==='S').map(({reel,row})=>({reel,row}));
 }

 function free(){
  const trigger=fresh();
  for(let reel=0;reel<4;reel++)trigger[reel][4]=raw('S');
  const positions=play(trigger,'basegame');
  let rounds=12;
  emit({type:'freeSpinTrigger',totalFs:rounds,positions});
  emit({type:'volumeStart',volume:1});
  for(let i=1;i<=rounds;i++){
   emit({type:'updateFreeSpin',amount:i,total:rounds});
   if(i===1){
    play(pulseBoard(),'freegame',true);
   }else if(i===2){
    const retrigger=fresh();
    for(let reel=0;reel<3;reel++)retrigger[reel][1]=raw('S');
    const signals=play(retrigger,'freegame');
    rounds+=5;
    emit({type:'freeSpinRetrigger',totalFs:rounds,positions:signals});
   }else if(i===3){
    const winners=fresh();
    for(let reel=0;reel<6;reel++)winners[reel][4]=raw('L4');
    winners[1][5]=raw('L4');winners[4][5]=raw('L4');
    play(winners,'freegame');
   }else{
    play(fresh(),'freegame');
   }
  }
  emit({type:'freeSpinEnd',amount:total,winLevel:1});
 }
 function finish():Sample{
  emit({type:'finalWin',amount:total});
  return {id,payoutMultiplier:total/100,state,mode};
 }
 return {play,free,finish};
}

const base=createSample(1,'base');
const target=pulseBoard();
const removeCounts=[1,2,2,1,1,1];
const openingRefill=target.map((column,reel)=>column.slice(0,removeCounts[reel]));
const opening=target.map((column,reel)=>{
 const count=removeCounts[reel];
 return [column[count],...Array.from({length:count},()=>raw('L1')),...column.slice(count+1)];
});
base.play(opening,'basegame',true,openingRefill);
const quiet=createSample(2,'base');
quiet.play(fresh(),'basegame');
const feature=createSample(3,'base');
feature.free();
const buy=createSample(4,'bonus');
buy.free();

// Six conductive cells across both axes with a protected beacon in the warm lane.
const burstBoard=pulseBoard();
burstBoard[0][3]=raw('L1');
burstBoard[5][3]=raw('L2');
burstBoard[2][4]=raw('L1');
burstBoard[2][5]=raw('L3');
const burst=createSample(5,'base');
burst.play(burstBoard,'basegame',true,undefined,8);

// Four spins show all eight paying-symbol animations, two different groups per board.
const awards=Array.from({length:4},(_,group)=>{
 const board=fresh();
 for(let i=0;i<16;i++){
  const slot=(i*11+group*3)%30;
  board[slot%6][1+Math.floor(slot/6)]=raw(names[group+(i<8?0:4)]);
 }
 const sample=createSample(6+group,'base');
 sample.play(board,'basegame');
 return sample.finish();
});

const anticipation=[true,false].map((won,index)=>{
 const board=fresh().map((column,reel)=>column.map((symbol,row)=>
  symbol.name==='L4'?raw(names[(reel+2*row)%7]):symbol));
 for(const {reel,row} of [{reel:0,row:1},{reel:0,row:4},{reel:1,row:3},{reel:2,row:2},
  {reel:3,row:1},{reel:3,row:5},{reel:4,row:3}])board[reel][row]=raw('L4');
 if(won)board[5][3]=raw('L4');
 const sample=createSample(10+index,'base');
 sample.play(board,'basegame');
 return sample.finish();
});

const cascadeBoard=fresh().map((column,reel)=>column.map((_,row)=>
 raw(reel<4&&row===0?'L2':reel<4&&(row===2||row===4)?'L1':names[(reel+row*3)%4])));
const scriptedRefills=['L2','L3','L4'].map((name,stage)=>cascadeBoard.map((_,reel)=>
 reel<4?[raw(stage===2?names[reel]:(stage===0?'L3':'L4')),raw(name as SymbolName)]:[]));
scriptedRefills.push(cascadeBoard.map((_,reel)=>reel<4?[raw(names[4+reel]),raw(names[4+(reel+2)%4])]:[]));
const cascade=createSample(12,'base');
cascade.play(cascadeBoard,'basegame',false,undefined,3,scriptedRefills);

export default {pulse:[base.finish()],quiet:[quiet.finish()],free:[feature.finish()],buy:[buy.finish()],burst:[burst.finish()],awards,anticipation,cascade:[cascade.finish()]};
