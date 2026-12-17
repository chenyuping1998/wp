export const COLS = 5;
export const ROWS = 3;
export const POINTS = 100;
export const CAP = 10000 * POINTS;
export const MAX_WIN_ODDS = 2_000_000;
export const MODES = [
  { name: 'base', label: 'Standard', cost: 1, entry: 0, scatterRate: .025, rtpBp: 9600 },
  { name: 'activate5', label: 'Beacon Boost', cost: 5, entry: 0, scatterRate: .075, rtpBp: 9600 },
  { name: 'activate10', label: 'Beacon Surge', cost: 10, entry: 0, scatterRate: .10, rtpBp: 9600 },
  { name: 'bonus200', label: 'Breakwater Buy', cost: 200, entry: 4, spins: 12, catchMultiplier: 4, rtpBp: 9600 },
  { name: 'bonus300', label: 'Deep Drift Buy', cost: 300, entry: 5, spins: 16, catchMultiplier: 4, rtpBp: 9600 },
];
export const PAYLINES = [
  [1,1,1,1,1], [0,0,0,0,0], [2,2,2,2,2], [0,1,2,1,0], [2,1,0,1,2],
  [0,1,1,1,2], [2,1,1,1,0], [1,0,1,2,1], [1,2,1,0,1],
];
export const PAYS = {
  A: [10,20,50], K: [10,20,50], Q: [10,20,50], J: [10,20,50],
  WHITE: [20,50,140], PIKE: [20,50,140], PERCH: [40,90,250], BURBOT: [40,90,250],
};
export const FEATURES = {
  3: { name: 'Harbor', count: 8, persistent: false, meter: true },
  4: { name: 'Breakwater', count: 10, persistent: true, meter: true },
  5: { name: 'Deep Drift', count: 12, persistent: true, meter: false },
};
const regular = Object.keys(PAYS);
const isCollector = ({ symbol }) => symbol === 'NET' || symbol === 'AUGER';

export function seededRandom(seed) {
  let state = seed >>> 0 || 1;
  return () => {
    state ^= state << 13;
    state ^= state >>> 17;
    state ^= state << 5;
    return (state >>> 0) / 2 ** 32;
  };
}

function fishValue(random, rack, free) {
  const chance = random();
  if (rack) return chance < .015 ? 2000 : chance < .07 ? 800 : chance < .27 ? 300 : free ? 120 : 80;
  return chance < .012 ? 1200 : chance < .09 ? 400 : chance < .36 ? 150 : 60;
}

function drawTile(random, free, scatterRate) {
  const roll = random();
  const base = free ? 0 : scatterRate;
  if (roll < base) return { symbol: 'SCATTER' };
  if (roll < base + (free ? .085 : .042)) return { symbol: 'CHAR', value: fishValue(random, false, free) };
  if (roll < base + (free ? .108 : .049)) return { symbol: 'NET', factor: random() < .2 ? 2 : 1 };
  if (roll < base + (free ? .124 : .054)) return { symbol: 'AUGER', factor: random() < .22 ? 3 : 1 };
  if (roll < base + (free ? .156 : .072)) return { symbol: 'WILD' };
  return { symbol: regular[Math.floor(random() * regular.length)] };
}

function takeSlots(random, count, size) {
  const pool = Array.from({length:size}, (_,index) => index);
  return Array.from({length:count}, () => pool.splice(Math.floor(random()*pool.length),1)[0]);
}

function priorities(random, board, count) {
  return board.flatMap(({ symbol }, index) => symbol === 'AUGER'
    ? [{ index, slots: takeSlots(random,4,4), count: count ?? 1 + Math.floor(random()*3) }]
    : []);
}

export function makeInput(random, bonus, forcedEntry = 0, enriched = false, scatterRate = MODES[0].scatterRate) {
  const board = Array.from({length:COLS*ROWS}, () => drawTile(random,!!bonus,scatterRate));
  if (forcedEntry) {
    for (let i=0;i<board.length;i++) {
      if (board[i].symbol==='SCATTER') board[i]={ symbol:regular[i%regular.length] };
    }
    for (const index of takeSlots(random,forcedEntry,board.length)) board[index]={ symbol:'SCATTER' };
  }
  if (bonus?.tier===5) {
    const [first,second]=takeSlots(random,2,board.length);
    if (!board.some(isCollector)) {
      board[board[first].symbol==='CHAR'?second:first]={ symbol:'NET', factor:2 };
    }
    if (!board.some(({ symbol })=>symbol==='CHAR')) {
      board[isCollector(board[first])?second:first]={ symbol:'CHAR', value:fishValue(random,false,true) };
    }
  }
  if (enriched && bonus) {
    // A dedicated cap stratum uses legal draws with enriched fish and tool values.
    // All credits still flow through ordinary collections and cap arithmetic.
    for (let i=0;i<board.length;i++) board[i]=i%4===0
      ? {symbol:'AUGER',factor:3}
      : {symbol:'CHAR',value:1200};
  }
  const rackValues = Array.from({length:4}, () => enriched && bonus ? 2000 : fishValue(random,true,!!bonus));
  return { board, rackValues, tools:priorities(random,board,enriched?3:undefined) };
}

function lineAwards(board) {
  const lineWins=[], lootWins=[];
  for (const [line,rows] of PAYLINES.entries()) {
    const cells=rows.map((row,col)=>col*ROWS+row);
    const tiles=cells.map((cell)=>board[cell]);
    const charStop=tiles.findIndex(({symbol})=>symbol!=='CHAR');
    const charCount=charStop===-1?COLS:charStop;
    if (charCount>=3) {
      lootWins.push({type:'loot', line, cells:cells.slice(0,charCount),
        points:tiles.slice(0,charCount).reduce((sum,tile)=>sum+tile.value,0)});
    }
    let best=null;
    for (const [symbol,pay] of Object.entries(PAYS)) {
      const stop=tiles.findIndex((tile)=>tile.symbol!==symbol && tile.symbol!=='WILD');
      const length=stop===-1?COLS:stop;
      if (length>=3 && (!best || best.points<pay[length-3])) {
        best={type:'line',line,symbol,cells:cells.slice(0,length),points:pay[length-3]};
      }
    }
    if (best) lineWins.push(best);
  }
  return [...lineWins,...lootWins];
}

export function resolveSpin(input, bonus, priorPoints = 0, mode = MODES[0]) {
  const {board,rackValues,tools}=input;
  const openStart=bonus && FEATURES[bonus.tier].persistent ? bonus.open : [];
  const open=new Set(openStart);
  let paid=0;
  const actions=[];
  function add(action) {
    const points=Math.min(action.points ?? 0,CAP-priorPoints-paid);
    paid+=points;
    actions.push({...action,paid:points});
  }
  for (const award of lineAwards(board)) add(award);
  const cash=board.flatMap((tile,index)=>tile.symbol==='CHAR'?[{area:'grid',index,value:tile.value}]:[]);
  for (const [index,tile] of board.entries()) {
    if (!isCollector(tile) || priorPoints+paid===CAP) continue;
    if (tile.symbol==='AUGER') {
      const tool=tools.find((entry)=>entry.index===index);
      for (const slot of tool.slots.filter((slot)=>!open.has(slot)).slice(0,tool.count)) {
        open.add(slot);
        add({type:'open',index,slot});
      }
    }
    const sources=[...cash,...[...open].sort((a,b)=>a-b).map((slot)=>({area:'rack',index:slot,value:rackValues[slot]}))];
    if (!sources.length) continue;
    const subtotal=sources.reduce((sum,source)=>sum+source.value,0);
    const factor=tile.factor*(bonus ? mode.catchMultiplier ?? 1 : 1);
    add({type:'collect',index,sources,subtotal,factor,points:subtotal*factor});
  }
  const tier=Math.min(5,board.filter(({symbol})=>symbol==='SCATTER').length);
  const endedAtCap=priorPoints+paid===CAP;
  let next=null;
  let entered=0;
  if (!endedAtCap && bonus) {
    const feature=FEATURES[bonus.tier];
    const meter=feature.meter ? bonus.meter+board.filter(isCollector).length : 0;
    const extra=feature.meter && !bonus.retriggered && meter>=4 ? 3 : 0;
    const remaining=bonus.remaining-1+extra;
    if (extra) add({type:'extra',count:extra,remaining});
    if (remaining) next={tier:bonus.tier,remaining,open:feature.persistent?[...open]:[],meter,retriggered:bonus.retriggered || !!extra};
  } else if (!endedAtCap && FEATURES[tier]) {
    entered=tier;
    next={tier,remaining:mode.spins ?? FEATURES[tier].count,open:[],meter:0,retriggered:false};
  }
  return {input,openStart,openEnd:[...open],actions,paid,entered,next,endedAtCap};
}

export function makeBook(random, mode=MODES[0], {entry=mode.entry,enriched=false}={}) {
  const events=[];
  let next=null, payoutMultiplier=0;
  do {
    const input=makeInput(random,next,events.length?0:entry,enriched,mode.scatterRate);
    const event=resolveSpin(input,next,payoutMultiplier,mode);
    events.push({index:events.length,type:'spin',...event});
    payoutMultiplier+=event.paid;
    next=event.next;
  } while (next);
  const baseGameWins=events[0].paid;
  return {
    mode:mode.name,payoutMultiplier,baseGameWins,freeGameWins:payoutMultiplier-baseGameWins,
    criteria:payoutMultiplier===CAP?'wincap':events.length>1?'freegame':payoutMultiplier?'basegame':'0',
    events,
  };
}
