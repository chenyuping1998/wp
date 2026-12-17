import assert from 'node:assert/strict';
import { createReadStream } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { createInterface } from 'node:readline';
import { createZstdDecompress } from 'node:zlib';
import { gauntletEligible } from '../src/game/gauntletAnticipation.ts';

const published=new URL('../../../../math-sdk/games/MagneticPulse磁脈衝/library/publish_files/',import.meta.url);
for(const mode of ['base','charge','overdrive']){
 const weights=(await readFile(new URL(`lookUpTable_${mode}_0.csv`,published),'utf8')).trim().split(/\r?\n/);
 const input=createReadStream(new URL(`books_${mode}.jsonl.zst`,published)).pipe(createZstdDecompress());
 let row=0,total=0,shown=0,paid=0,opening=0;
 for await(const line of createInterface({input,crlfDelay:Infinity})){
  const book=JSON.parse(line);
  const [id,weight,payout]=weights[row++].split(',').map(Number);
  assert.equal(book.id,id);
  total+=weight;
  const index=book.events.findIndex(event=>event.type==='reveal');
  const reveal=book.events[index];
  if(reveal?.gameType!=='basegame'||reveal.anticipation.includes(1)||!gauntletEligible(reveal.board,mode))continue;
  shown+=weight;
  if(payout>0)paid+=weight;
  const next=book.events[index+1];
  if(next?.type==='winInfo'&&next.totalWin>0)opening+=weight;
 }
 assert.equal(row,weights.length);
 const percent=(value,denominator)=>`${(100*value/denominator).toFixed(2)}%`;
 console.log(`${mode}: cue in ${percent(shown,total)}, paid round after cue ${percent(paid,shown)}, opening win ${percent(opening,shown)}`);
 assert(Math.abs(paid/shown-.50)<.01,`${mode}: paid-round frequency must be within one percentage point of 50%`);
}
