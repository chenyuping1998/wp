import {readFileSync,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {FRAME_NAMES,FRAME_ACTS,FRAME_ACT_MS,frameActAt} from '../src/game/symbolFrameAct.ts';
const stems={H1:'h1',H2:'h2',H3:'h3',H4:'h4',H5:'h5',W:'w',S:'fs',SW:'sw'};
const registry=readFileSync(new URL('../src/game/assets.ts',import.meta.url),'utf8');
let count=0,bytes=0;
for(const name of FRAME_NAMES){
 const hashes=new Set();
 for(let i=2;i<=7;i++){
  const key=`ht${name}Frame${i}`,rel=`sprites/hardTimeSymbols/frames1127/${stems[name]}_f${i}.webp`;
  if(!registry.includes(key)||!registry.includes(rel))throw Error('Frame registry missing '+key);
  const p=new URL('../static/assets/'+rel,import.meta.url);if(!existsSync(p))throw Error('Missing '+rel);
  const b=readFileSync(p);if(b.toString('ascii',0,4)!=='RIFF'||b.toString('ascii',8,12)!=='WEBP')throw Error('Bad WebP '+rel);
  if(b.length>240000)throw Error('Oversized frame '+rel);
  hashes.add(createHash('sha256').update(b).digest('hex'));count++;bytes+=b.length;
 }
 if(hashes.size<5)throw Error('Too few distinct drawings for '+name);
 const sequence=[];for(let ms=0;ms<=FRAME_ACT_MS;ms+=5){const key=frameActAt(name,ms);if(sequence.at(-1)!==key)sequence.push(key)}
 if(JSON.stringify(sequence)!==JSON.stringify([null,...FRAME_ACTS[name].keys,null]))throw Error('Incomplete pose timeline '+name);
 if(frameActAt(name,-1)!==null||frameActAt(name,FRAME_ACT_MS+1)!==null)throw Error('Act does not return to source art');
}
console.log(`OK: ${FRAME_NAMES.length} symbol acts, ${count} distinct registered files, ${bytes} bytes; original at both ends`);
