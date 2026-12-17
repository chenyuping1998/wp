import assert from 'node:assert/strict';
import {mkdir,readFile,writeFile} from 'node:fs/promises';

const studio=new URL('../../../library/sounds/lumina-sfx/',import.meta.url);
const directory=new URL('../static/audio/',import.meta.url);
const {renderRecording}=await import(new URL('engine/recording.ts',studio));
const ids={
  drawer:'wooden-drawer-shut', chest:'wooden-chest-shut', wood:'wood-platform-landing',
  steel:'steel-drawer-shut', coins:'coin-pile-drop', switch:'response-rocker', bell:'sheep-bell-jingle',
  drop:'water-drops-from-spout', splash:'milestone-smallwater', wash:'milestone-snapwater',
  ratchet:'isolated-milestone-ratchet', ice:'milestone-ice', shell:'eggshell-pinch', shore:'atlas-pebble',
};
const recordings=Object.fromEntries(await Promise.all(Object.entries(ids).map(async ([key,id])=>{
  const {default:clip}=await import(new URL(`recipes/_recordings/${id}.ts`,studio));
  assert.equal(clip.credit.license,'CC0-1.0',id);
  return [key,clip];
})));

const harp=await readFile(new URL('../cc0-raw/VCSL/KSHarp_D4_mf1.wav',studio));
let harpFormat, harpData;
for (let at=12;at+8<=harp.length;) {
  const tag=harp.toString('ascii',at,at+4);
  const length=harp.readUInt32LE(at+4);
  const chunk=harp.subarray(at+8,at+8+length);
  if (tag==='fmt ') harpFormat=chunk;
  if (tag==='data') harpData=chunk;
  at+=8+length+(length%2);
}
assert.equal(harpFormat.readUInt16LE(0),1);
assert.equal(harpFormat.readUInt16LE(2),2);
assert.equal(harpFormat.readUInt16LE(14),16);
const mono=Buffer.alloc(harpData.length/2);
for (let i=0;i<harpData.length;i+=4) {
  mono.writeInt16LE(Math.round((harpData.readInt16LE(i)+harpData.readInt16LE(i+2))*.5),i/2);
}
recordings.harp={sampleRate:harpFormat.readUInt32LE(4),takes:[mono.toString('base64')]};

// Source, take, offset in the mix, length, level, low-pass, and optional fade-out.
const rodCues={
  'bobber-plop-a':[.116,[['drop',0,0,.116,.67,6300,.022]]],
  'bobber-plop-b':[.137,[['drop',1,0,.137,.67,5500,.025]]],
  'water-slap':[.188,[['splash',0,0,.167,.72,7300,.040],['wash',1,.018,.170,.30,5100,.045]]],
  'tail-return':[.128,[['drop',1,0,.085,.44,5750,.021],['splash',0,.004,.124,.68,5250,.039]]],
  'reel-catch-a':[.036,[['ratchet',0,0,.036,.69,5500,.006]]],
  'reel-catch-b':[.039,[['ratchet',1,0,.039,.69,4900,.007]]],
  'ice-settle':[.154,[['ice',1,0,.139,.69,7600,.043],['shell',0,.010,.124,.35,6900,.036]]],
  'catch-post':[.268,[['drawer',0,0,.15,.46,4400],['coins',1,.012,.13,.29,6900],['harp',0,.005,.263,.50,5700,.088]]],
};
const cues={
  ...rodCues,
  'reel-stop-a': [.107,[['drawer',0,0,.107,.72,4100]]],
  'reel-stop-b': [.114,[['chest',1,0,.114,.72,3900]]],
  'fish-credit-a':[.091,[['coins',0,0,.091,.62,7100]]],
  'fish-credit-b':[.101,[['coins',1,0,.101,.63,7600]]],
  'tally-a':[.054,[['switch',0,0,.054,.66,5600]]],
  'tally-b':[.061,[['switch',1,0,.061,.63,4900]]],
  'award-big':[.3,[['chest',0,0,.27,.66,4500],['coins',0,.044,.21,.37,6900]]],
  'award-mega':[.56,[['bell',0,0,.53,.73,7200],['coins',1,.038,.25,.33,7100]]],
  'award-max':[.92,[['steel',0,0,.27,.60,4700],['bell',1,0,.87,.79,8300],['coins',0,.092,.54,.55,7500]]],
  'award-lock':[.273,[['wood',0,0,.20,.65,4300],['coins',1,.02,.22,.29,6500]]],
  'ui-press':[.082,[['switch',1,0,.069,.55,5300],['drawer',0,.012,.064,.28,3800]]],
  'dock-enter':[.318,[['wood',0,0,.24,.55,4000],['chest',1,.041,.25,.31,4300]]],
  'ui-credit':[.137,[['coins',1,0,.11,.55,6600],['switch',0,.019,.076,.23,4100]]],
  'award-launch':[.182,[['drawer',0,0,.115,.45,4600],['coins',0,.018,.144,.33,7200]]],
  'award-post':[.366,[['chest',0,0,.22,.79,3600],['steel',1,.008,.19,.44,6100],['coins',0,.047,.27,.48,7900]]],
};

function wave(samples,level,sampleRate) {
  const file=Buffer.alloc(44+samples.length*2);
  file.write('RIFF',0);
  file.writeUInt32LE(file.length-8,4);
  file.write('WAVEfmt ',8);
  file.writeUInt32LE(16,16);
  file.writeUInt16LE(1,20);
  file.writeUInt16LE(1,22);
  file.writeUInt32LE(sampleRate,24);
  file.writeUInt32LE(sampleRate*2,28);
  file.writeUInt16LE(2,32);
  file.writeUInt16LE(16,34);
  file.write('data',36);
  file.writeUInt32LE(samples.length*2,40);
  for (const [i,sample] of samples.entries()) file.writeInt16LE(Math.round(sample*level*32767),44+i*2);
  return file;
}

await mkdir(directory,{recursive:true});
for (const [name,[duration,layers]] of Object.entries(cues)) {
  const sampleRate=Object.hasOwn(rodCues,name)?44100:22050;
  const samples=new Float32Array(Math.round(duration*sampleRate));
  for (const [key,seed,offset,length,level,cutoffHz,fadeOut=.027] of layers) {
    const source=renderRecording({sampleRate,frames:sampleRate*2},recordings[key],{seed,cutoffHz});
    const peak=source.reduce((max,x)=>Math.max(max,Math.abs(x)),0);
    assert(peak>.005,key+' source is too quiet');
    const leading=source.findIndex(x=>Math.abs(x)>.24*peak);
    const start=Math.max(0,leading-Math.round(.002*sampleRate));
    const at=Math.round(offset*sampleRate);
    const frames=Math.min(samples.length-at,Math.round(length*sampleRate),source.length-start);
    for (let i=0;i<frames;i++) {
      const edge=Math.min(1,i/(sampleRate*.001),(frames-1-i)/(sampleRate*fadeOut));
      samples[at+i]+=source[start+i]*edge*level/peak;
    }
  }
  const peak=samples.reduce((max,x)=>Math.max(max,Math.abs(x)),0);
  assert(peak>.03,name+' export has no useful transient');
  await writeFile(new URL(name+'.wav',directory),wave(samples,.76/peak,sampleRate));
  console.log(name,duration+'s',layers.map(([key])=>ids[key]??key).join(', '));
}

const sampleRate=44100;
const shore=recordings.shore;
const [first,second]=shore.takes.map((take,seed)=>renderRecording({sampleRate,
  frames:Math.floor(Buffer.from(take,'base64').length*sampleRate/(2*shore.sampleRate))},shore,{seed,cutoffHz:3400}));
const overlap=Math.round(.48*sampleRate);
const sea=new Float32Array(first.length+second.length-2*overlap);
let cursor=0;
for (const [before,after] of [[first,second],[second,first]]) {
  const middle=before.subarray(overlap,before.length-overlap);
  sea.set(middle,cursor);
  cursor+=middle.length;
  for (let i=0;i<overlap;i++) {
    const weight=(1-Math.cos(Math.PI*i/(overlap-1)))*.5;
    sea[cursor++]=before[before.length-overlap+i]*(1-weight)+after[i]*weight;
  }
}
assert.equal(cursor,sea.length);
const seaPeak=sea.reduce((max,x)=>Math.max(max,Math.abs(x)),0);
assert(seaPeak>.01);
await writeFile(new URL('harbor-laps.wav',directory),wave(sea,.58/seaPeak,sampleRate));
