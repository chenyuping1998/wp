import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { stripTypeScriptTypes } from 'node:module';
import { runInNewContext } from 'node:vm';
import config from '../src/game/config.ts';
import { cellKey, planPulse, punchTarget } from '../src/game/pulse.ts';
import { planCascadeColumn } from '../src/game/symbolMotion.ts';
import { gauntletEligible } from '../src/game/gauntletAnticipation.ts';

const read = path => readFile(new URL(path, import.meta.url), 'utf8');
const profiles = JSON.parse(await read('../src/dev/mathBooks.json'));
const handlerSource = (await read('../src/game/bookEventHandlerMap.ts')).replace(/^import .+$/gm, '');
const evaluateHandlers = stripTypeScriptTypes(handlerSource).replace('export const bookEventHandlerMap', 'const bookEventHandlerMap');
const modeSource=(await read('../src/game/betModeMeta.ts')).replace(/^import .+$/gm, '');
const meta=runInNewContext(stripTypeScriptTypes(modeSource)
 .replace('export const MAGNETIC_PULSE_BET_MODES','const MAGNETIC_PULSE_BET_MODES')+'\nMAGNETIC_PULSE_BET_MODES;',{
  config,assets:{mgP:{src:'core.webp'},mgS:{src:'beacon.webp'}},
 });
for(const [key,mode] of Object.entries(config.betModes)){
 const card=meta[key.toUpperCase()];
 assert.equal(card.costMultiplier,mode.cost);
 assert.equal(card.type,mode.activation?'activate':mode.buyBonus?'buy':'default');
 assert(card.text.title&&card.text.dialog&&card.text.button.includes(String(mode.cost)));
 assert(Object.values(profiles).flat().some(book=>book.mode===key));
}
const cap = config.betModes.base.max_win * 100;
const checkpoints = new Set(['reveal', 'magneticPulse', 'tumbleBoard', 'freeSpinTrigger', 'freeSpinRetrigger', 'wincap', 'freeSpinEnd']);

function createPlayer(turbo, modeKey) {
 const mode = config.betModes[modeKey];
 const stateBet = { isTurbo: turbo, winBookEventAmount: 0, activeBetModeKey: modeKey.toUpperCase() };
 const stateUi = {};
 const stateGame = { volume: 1, gameType: 'basegame' };
 const currentBoard = () => stateGame.board.map(reel => reel.reelState.symbols.map(symbol => symbol.rawSymbol));
 const setBoard = board => {
  stateGame.board = board.map(column => {
   const reel = { reelState: {} };
   reel.setSymbolsWithRawSymbols = items => {
    reel.reelState.symbols = Array.from(items, rawSymbol => ({rawSymbol}));
   };
   reel.setSymbolsWithRawSymbols(column);
   return reel;
  });
 };
 const asyncEvent = async event => {
  if (event.type === 'freeSpinIntroUpdate') {
   assert.equal(event.totalFreeSpins, mode.startSpins);
   assert.equal(event.initialMultiplier, mode.startMeter);
   assert.equal(stateGame.volume, mode.startMeter);
  }
  if (event.type === 'transition') stateGame.gameType = event.to;
  if (event.type === 'tumbleRun') {
   setBoard(currentBoard().map((column,reel) => planCascadeColumn(
    column, event.explodingSymbols.filter(cell => cell.reel === reel).map(cell => cell.row),
    event.newSymbols[reel], config.numRows[reel],
   ).column));
  }
  if (event.type === 'pulsePlay') {
   const { type, index, ...data } = event.data;
   assert.equal(stateGame.volume, data.before);
   const added = data.warm[0].after.value;
   const target = punchTarget(data);
   const multiplier = data.cold.find(hit => hit.after.kind === 'multiply');
   const boosted = data.punch === 'overload' && target && multiplier && cellKey(target) === cellKey(multiplier);
   const multiplied = multiplier ? multiplier.after.value - Number(Boolean(boosted)) : undefined;
   assert.deepEqual(planPulse(currentBoard(), data.intersection, data.before, added, multiplied, config.pulse.meterCap, data.punch), data);
   if (data.punch === 'overload') assert.equal(stateGame.gameType, 'freegame');
  }
  if (event.type === 'scatterWinsShow') {
   for (const win of event.wins) {
    assert.equal(win.multiplier, stateGame.volume);
    if (win.capped) assert(win.win < win.unmultiplied * win.multiplier);
    else assert.equal(win.win, win.unmultiplied * win.multiplier);
   }
  }
 };
 const handlers = runInNewContext(evaluateHandlers + '\nbookEventHandlerMap;', {
  config, planCascadeColumn, gauntletEligible, stateBet, stateUi, stateGame,
  stateGameDerived: {armGauntlet(){},resolveGauntlet(){},enhancedBoard:{spin:async ({revealEvent}) => setBoard(revealEvent.board), settle:setBoard}},
  eventEmitter: {broadcast(){}, broadcastAsync:asyncEvent}, recordBookEvent(){},
  checkIsMultipleRevealEvents: () => false, waitForTimeout: async () => {},
  winLevelMap: {}, featureTotal: (amount,winLevel) => ({amount,winLevel}),
 });
 return {handlers, snapshot: () => ({
  amount:stateBet.winBookEventAmount, volume:stateGame.volume, gameType:stateGame.gameType,
  board:currentBoard(), cascade:stateGame.tumbleChain, spinWin:stateGame.spinWin,
  activeFeature:stateUi.freeSpinCounterShow,
 })};
}

async function play(book, turbo, cursor = 0) {
 const player = createPlayer(turbo, book.mode);
 const bookEvents = book.state;
 if (cursor) await player.handlers.createBonusSnapshot({bookEvents:bookEvents.slice(0,cursor)});
 for (const event of bookEvents.slice(cursor)) await player.handlers[event.type](event, {bookEvents});
 assert.equal(player.snapshot().amount, Math.round(book.payoutMultiplier * 100));
 return player.snapshot();
}

const books = [...new Map(Object.values(profiles).flat().map(book => [book.mode+':'+book.id,book])).values()];
assert.deepEqual(new Set(books.flatMap(book => book.state.filter(event => event.type === 'magneticPulse' && event.punch).map(event => event.punch))),
 new Set(['echo','arc','overload']));
assert(books.some(book => book.state.some(event => event.type === 'freeSpinRetrigger')));
assert(books.some(book => book.state.some(event => event.type === 'magneticPulse' && event.after === config.pulse.meterCap)));
assert.deepEqual(new Set(books.filter(book => book.payoutMultiplier * 100 === cap).map(book=>book.mode)),
 new Set(Object.keys(config.betModes)));
let resumes = 0;
for (const book of books) {
 if(config.betModes[book.mode].activation){
  const first=book.state[0];
  assert(first.type==='reveal' && first.board.some(col=>col.slice(1,6).some(symbol=>symbol.name==='P')));
 }
 const normal = await play(book, false);
 assert.deepEqual(await play(book, true), normal);
 for (const event of book.state.filter(item => checkpoints.has(item.type))) {
  assert.deepEqual(await play(book, true, event.index+1), normal, 'resume after '+event.type);
  resumes++;
 }
}
console.log(books.length + ' generated books finish consistently at both speeds and across ' + resumes + ' resume checkpoints');
