import assert from 'node:assert/strict';
import { createReadStream } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createInterface } from 'node:readline';
import { createZstdDecompress } from 'node:zlib';
import { CAP, COLS, FEATURES, MAX_WIN_ODDS, MODES, PAYS, POINTS, ROWS, resolveSpin } from '../src/game/round.js';

export const library=fileURLToPath(new URL('./library/',import.meta.url));
export const modes=MODES.map(({name,cost})=>({name,cost,events:`books_${name}.jsonl.zst`,weights:`lookUpTable_${name}_0.csv`}));

function checkInput({ board,rackValues,tools },bonus) {
  assert.equal(board.length,COLS*ROWS);
  assert.equal(rackValues.length,4);
  assert(rackValues.every(value=>[80,120,300,800,2000].includes(value)));
  const augers=[];
  for (const [index,{symbol,value,factor}] of board.entries()) {
    assert(Object.hasOwn(PAYS,symbol) || ['CHAR','NET','AUGER','WILD','SCATTER'].includes(symbol));
    if (bonus) assert.notEqual(symbol,'SCATTER');
    if (symbol==='CHAR') assert([60,150,400,1200].includes(value));
    if (symbol==='NET') assert([1,2].includes(factor));
    if (symbol==='AUGER') {
      assert([1,3].includes(factor));
      augers.push(index);
    }
  }
  assert.deepEqual(tools.map(({index})=>index),augers);
  for (const {slots,count} of tools) {
    assert.deepEqual([...slots].sort(),[0,1,2,3]);
    assert([1,2,3].includes(count));
  }
  if (bonus?.tier===5) {
    assert(board.some(({symbol})=>symbol==='CHAR'));
    assert(board.some(({symbol})=>symbol==='NET' || symbol==='AUGER'));
  }
}

export function verifyBook(book,config) {
  assert(book.events.length>0);
  let bonus=null, payout=0;
  for (const [position,event] of book.events.entries()) {
    const {index,type,...result}=event;
    assert.equal(index,position);
    assert.equal(type,'spin');
    assert(position===0 || bonus,'spin after feature ended');
    checkInput(result.input,bonus);
    const expected=resolveSpin(result.input,bonus,payout,config);
    assert.deepEqual(result,expected);
    assert.equal(result.paid,result.actions.reduce((sum,{paid})=>sum+paid,0));
    if (position===0 && config.entry) {
      assert.equal(result.entered,config.entry);
      assert.equal(result.next.remaining,config.spins ?? FEATURES[config.entry].count);
    }
    payout+=result.paid;
    bonus=result.next;
  }
  assert.equal(bonus,null,'truncated free spins');
  assert.equal(book.mode,config.name);
  assert.equal(book.payoutMultiplier,payout);
  assert.equal(book.baseGameWins,book.events[0].paid);
  assert.equal(book.freeGameWins,payout-book.baseGameWins);
  assert.equal(book.criteria,payout===CAP?'wincap':book.events.length>1?'freegame':payout?'basegame':'0');
  return payout;
}

export async function auditMode(directory,mode) {
  const config=MODES.find(({name})=>name===mode.name);
  const weights=(await readFile(join(directory,mode.weights),'utf8')).trimEnd().split('\n');
  const file=createReadStream(join(directory,mode.events));
  const books=createZstdDecompress();
  file.on('error',(error)=>books.destroy(error));
  const lines=createInterface({input:file.pipe(books),crlfDelay:Infinity});
  let id=0, weightTotal=0n, weightedPay=0n, hitWeight=0n, freeWeight=0n, capWeight=0n, extraWeight=0n;
  let samplePay=0;
  try {
    for await (const line of lines) {
      id++;
      assert(Buffer.byteLength(line)<=1024**2);
      const row=weights[id-1];
      assert.match(row,/^\d+,\d+,\d+$/);
      const [rowId,weight,payout]=row.split(',').map(BigInt);
      const book=JSON.parse(line);
      const paid=verifyBook(book,config);
      assert.equal(rowId,BigInt(id));
      assert.equal(book.id,id);
      assert(weight>0n && payout<=BigInt(CAP) && payout%10n===0n);
      assert.equal(payout,BigInt(paid));
      weightTotal+=weight;
      weightedPay+=weight*payout;
      samplePay+=paid;
      if (paid) hitWeight+=weight;
      if (book.events.length>1) freeWeight+=weight;
      if (paid===CAP) capWeight+=weight;
      if (book.events.some(({actions})=>actions.some(({type})=>type==='extra'))) extraWeight+=weight;
    }
  } finally {
    lines.close(); books.destroy(); file.destroy();
  }
  assert(id>0 && id===weights.length);
  assert.equal(weightedPay*100n,weightTotal*BigInt(config.cost*config.rtpBp));
  assert.equal(capWeight*BigInt(MAX_WIN_ODDS),weightTotal*BigInt(config.cost));
  const rate=(n)=>Number(n)/Number(weightTotal);
  return {books:id,rtp:rate(weightedPay)/(POINTS*config.cost),sampleRtp:samplePay/id/(POINTS*config.cost),
    hitRate:rate(hitWeight),freeRate:rate(freeWeight),extraRate:rate(extraWeight),capRate:rate(capWeight)};
}

if (process.argv[1] && fileURLToPath(import.meta.url)===resolve(process.argv[1])) {
  const directory=join(library,'publish_files');
  assert.deepEqual(JSON.parse(await readFile(join(directory,'index.json'),'utf8')),{modes});
  for (const mode of modes) console.log(mode.name,await auditMode(directory,mode));
}
