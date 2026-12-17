import assert from 'node:assert/strict';
import {createWriteStream} from 'node:fs';
import {mkdir,mkdtemp,rename,rm,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {Readable} from 'node:stream';
import {pipeline} from 'node:stream/promises';
import {setTimeout as delay} from 'node:timers/promises';
import {createZstdCompress} from 'node:zlib';
import {CAP,MODES,makeBook,seededRandom} from '../src/game/round.js';
import {auditMode,library,modes,verifyBook} from './verify.mjs';
import {makeWeights} from './weights.mjs';

const count=Number(process.argv[2] ?? 10000);
const seed=Number(process.argv[3] ?? 71827);
assert(Number.isInteger(count) && count>=1000 && count<=500000);
assert(Number.isInteger(seed) && seed>0 && seed+MODES.length<2**32);
const cases={};
const reports={};
const files=['index.json',...modes.flatMap(({events,weights})=>[events,weights])];
await mkdir(library,{recursive:true});
const staging=await mkdtemp(join(library,'build-'));

async function publishFile(file, directory) {
  for (let attempt=0; ; attempt++) {
    try {
      await rename(join(staging,file),join(directory,file));
      return;
    } catch (error) {
      if (!['EPERM','EBUSY'].includes(error.code) || attempt===5) throw error;
      await delay(100*(attempt+1));
    }
  }
}

function select(book) {
  if (book.mode!=='base') {
    if (book.criteria==='freegame') cases[book.mode]??=book;
    return;
  }
  if (book.criteria==='0') cases.blank??=book;
  if (book.criteria==='wincap') cases.cap??=book;
  if (book.events[0].actions.some(({type,paid})=>type==='loot' && paid)) cases.loot??=book;
  const first=book.events[0];
  if (book.events.length===1 && first.actions.filter(({type})=>type==='open').length>=2 &&
      first.input.rackValues.some((value,index)=>value>=800 && !first.openEnd.includes(index))) cases.ice??=book;
  if (book.events[0].entered===4 && book.events.some(({openStart})=>openStart.length) &&
      book.events.some(({actions})=>actions.some(({type})=>type==='extra'))) cases.sticky??=book;
}

try {
  for (const [i,mode] of modes.entries()) {
    const config=MODES[i];
    const random=seededRandom(seed+i);
    const payouts=new Uint32Array(count), groups=new Uint8Array(count);
    const capSamples=Math.floor(count/1000);
    function* books() {
      for (let index=0;index<count;index++) {
        const capped=index>=count-capSamples;
        let book;
        if (capped) {
          book=makeBook(random,config,{entry:config.entry || 4,enriched:true});
          assert.equal(book.payoutMultiplier,CAP);
        } else {
          // Stratify base features for coverage, then solve their published weight.
          const entry=config.entry || (index>=count-capSamples-Math.floor(count/10)
            ? index%100===0?5:index%10===0?4:3 : 0);
          do { book=makeBook(random,config,{entry}); } while (book.payoutMultiplier===CAP);
        }
        book.id=index+1;
        select(book);
        const payout=book.payoutMultiplier;
        payouts[index]=payout;
        groups[index]=capped?2:Number(config.entry?payout>config.cost*config.rtpBp/100:book.events.length>1);
        yield JSON.stringify(book)+'\n';
      }
    }
    await pipeline(Readable.from(books()),createZstdCompress(),createWriteStream(join(staging,mode.events)));
    const {weights}=makeWeights(payouts,groups,config);
    await writeFile(join(staging,mode.weights),Array.from(payouts,(payout,index)=>`${index+1},${weights[index]},${payout}\n`).join(''));
    reports[mode.name]=await auditMode(staging,mode);
    console.log(mode.name,JSON.stringify(reports[mode.name]));
  }
  for (const name of ['blank','ice','loot','sticky','cap',...MODES.slice(1).map(({name})=>name)]) {
    assert(cases[name],`Missing replay ${name}`);
  }
  cases.deep=makeBook(seededRandom(seed+12),MODES[0],{entry:5});
  verifyBook(cases.deep,MODES[0]);
  const publish=join(library,'publish_files');
  await mkdir(publish,{recursive:true});
  await writeFile(join(staging,'index.json'),JSON.stringify({modes},null,2)+'\n');
  for (const file of files.slice(1)) await publishFile(file,publish);
  await writeFile(join(library,'statistics_summary.json'),JSON.stringify({seed,reports},null,2)+'\n');
  await writeFile(new URL('../src/game/math-replays.generated.json',import.meta.url),JSON.stringify(cases)+'\n');
  await publishFile(files[0],publish);
} finally {
  for (const file of files) await rm(join(staging,file),{force:true});
  const {rmdir}=await import('node:fs/promises');
  await rmdir(staging);
}
