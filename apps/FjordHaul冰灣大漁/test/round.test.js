import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { CAP, MODES, POINTS, makeBook, makeInput, resolveSpin, seededRandom } from '../src/game/round.js';
import { verifyBook } from '../../../../math-sdk/games/FjordHaul冰灣大漁/verify.mjs';
import { awardTimeline } from '../src/game/award-timeline.js';

test('award counts advance exactly through tier boundaries at both speeds',()=>{
  for (const quick of [false,true]) {
    for (const total of [0,599,600,1499,1500,CAP-1,CAP]) {
      const tiers=awardTimeline(total,quick);
      const values=tiers.flatMap(({values})=>values);
      assert.equal(values.at(-1),total);
      assert(values.every((value,i)=>!i || value>values[i-1]));
      const expected=total<600?['TOTAL HAUL']:['BIG WIN'];
      if (total>=1500) expected.push('MEGA WIN');
      if (total===CAP) expected.push('MAX WIN');
      assert.deepEqual(tiers.map(({title})=>title),expected);
    }
  }
});

function input() {
  const board=Array.from({length:15},(_,index)=>({symbol:['A','K','J','Q'][index%4]}));
  return {board,rackValues:[80,300,800,120],tools:[]};
}

test('persistent slots carry their indices, with fresh values and ordered opens',()=>{
  const spin=input();
  spin.board[2]={symbol:'AUGER',factor:3};
  spin.board[5]={symbol:'CHAR',value:60};
  spin.tools=[{index:2,slots:[2,1,3,0],count:2}];
  const bonus={tier:4,remaining:4,open:[2],meter:0,retriggered:false};
  const result=resolveSpin(spin,bonus);
  assert.deepEqual(result.openStart,[2]);
  assert.deepEqual(result.openEnd,[2,1,3]);
  assert.deepEqual(result.actions.filter(({type})=>type==='open').map(({slot})=>slot),[1,3]);
  const collection=result.actions.find(({type})=>type==='collect');
  assert.equal(collection.points,(60+300+800+120)*3);
  const next=input();
  next.rackValues[2]=2000;
  next.board[2]={symbol:'NET',factor:1};
  const collected=resolveSpin(next,result.next).actions.find(({type})=>type==='collect');
  assert.equal(collected.sources.find(({index})=>index===2).value,2000);
});

test('last spin credits an extra-spin award before calculating exit',()=>{
  const spin=input();
  spin.board[4]={symbol:'NET',factor:1};
  const bonus={tier:3,remaining:1,open:[],meter:3,retriggered:false};
  const result=resolveSpin(spin,bonus);
  assert(result.actions.some(({type,count})=>type==='extra' && count===3));
  assert.equal(result.next.remaining,3);
  assert.equal(result.next.retriggered,true);
  assert.equal(resolveSpin(spin,{...result.next,remaining:1}).next,null);
});

test('the cap clips paid points and closes the feature',()=>{
  assert.equal(CAP,10_000*POINTS);
  const spin=input();
  spin.board[1]={symbol:'NET',factor:2};
  spin.board[2]={symbol:'CHAR',value:60};
  const result=resolveSpin(spin,{tier:4,remaining:3,open:[0],meter:0,retriggered:false},CAP-10);
  assert.equal(result.next,null);
  assert.equal(result.endedAtCap,true);
  assert.equal(result.paid,10);
  assert.equal(result.actions.reduce((sum,{paid})=>sum+paid,0),10);
});

test('beacon activation raises the per-tile chance on paid spins',()=>{
  const [,boost,surge]=MODES;
  assert.equal(makeInput(()=>.06,null,0,false,boost.scatterRate).board[0].symbol,'SCATTER');
  assert.notEqual(makeInput(()=>.085,null,0,false,boost.scatterRate).board[0].symbol,'SCATTER');
  assert.equal(makeInput(()=>.085,null,0,false,surge.scatterRate).board[0].symbol,'SCATTER');
  assert.notEqual(makeInput(()=>.085,{tier:3},0,false,surge.scatterRate).board[0].symbol,'SCATTER');
});

test('feature buys award their starting spins and apply the catch multiplier only in free spins',()=>{
  for (const mode of MODES.filter(({entry})=>entry)) {
    const book=makeBook(seededRandom(42),mode);
    assert.equal(book.events[0].entered,mode.entry);
    assert.equal(book.events[0].next.remaining,mode.spins);
    verifyBook(book,mode);

    const spin=input();
    spin.board[1]={symbol:'NET',factor:2};
    spin.board[2]={symbol:'CHAR',value:60};
    const paid=resolveSpin(spin,null,0,mode).actions.find(({type})=>type==='collect');
    const free=resolveSpin(spin,book.events[0].next,0,mode).actions.find(({type})=>type==='collect');
    assert.equal(paid.points,120);
    const openingValue=spin.rackValues.slice(0,mode.openingIce ?? 0).reduce((sum,value)=>sum+value,0);
    assert.equal(free.points,(60+openingValue)*2*mode.catchMultiplier);
    if (mode.openingIce) {
      assert.deepEqual(book.events[1].openStart,[0,1]);
      assert(book.events[1].input.board.some(tile=>tile.symbol==='CHAR'));
      assert(book.events[1].actions.some(action=>action.type==='collect' && [0,1].every(slot=>action.sources.some(({area,index})=>area==='rack' && index===slot))));
      assert.deepEqual(book.events[2].openStart,[]);
    }
  }
});

test('Char Current and Ice Drill guarantee their symbols on paid spins',()=>{
  const [char,drill]=MODES.filter(({guarantee})=>guarantee);
  const noSpecials=()=>.9;
  for (const mode of [char,drill]) {
    const opening=makeInput(noSpecials,null,0,false,mode.scatterRate,mode);
    assert.equal(opening.board.filter(({symbol})=>symbol===mode.guarantee).length,1);
    const free=makeInput(noSpecials,{tier:3},0,false,mode.scatterRate,mode);
    assert(!free.board.some(({symbol})=>symbol===mode.guarantee));
  }
  const book=makeBook(seededRandom(466),drill);
  const first=book.events[0];
  assert(first.input.tools.every(({count})=>count>=2));
  assert(first.actions.filter(({type})=>type==='open').length>=2);
  assert.equal(verifyBook(book,drill),book.payoutMultiplier);
});

test('every shipped fixed replay recomputes the same payout',()=>{
  const replays=JSON.parse(readFileSync(new URL('../src/dev/mathBooks.json',import.meta.url),'utf8'));
  assert.equal(replays.cap.payoutMultiplier,CAP);
  assert.equal(replays.cap.events.at(-1).endedAtCap,true);
  for (const replay of Object.values(replays)) {
    const mode=MODES.find(({name})=>name===replay.mode);
    assert.equal(verifyBook(replay,mode),replay.payoutMultiplier);
  }
});
