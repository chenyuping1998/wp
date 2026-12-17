import assert from 'node:assert/strict';
import { readFile, stat } from 'node:fs/promises';
import books from '../src/dev/pulseBooks.ts';
import { cellKey, planPulse } from '../src/game/pulse.ts';
import { ARC_CONTACT, ARC_RELEASE, arcPoint, impactPose, pulseCenter, pulsePointAt, pulseFronts, pulseJunctionPose, PULSE_JUNCTION, PULSE_LANE_RELEASE, PULSE_RELEASE, tracePulse } from '../src/game/pulseMotion.ts';
import { diamondIrisEdge, transitionPose, transitionTiming } from '../src/game/transitionMotion.ts';
import { sparkPose, LOCK_SPARKS, REFILL_SPARKS } from '../src/game/sparkMotion.ts';
import { sceneDrive } from '../src/game/sceneMotion.ts';
import { magneticTitleAnchor, STARTUP_COVER_MS, STARTUP_ENTRY_MS, STARTUP_RELEASE_MS, startupEntryPose } from '../src/game/startupMotion.ts';
import { gauntletEligible, gauntletChargePose, gauntletRiseMs } from '../src/game/gauntletAnticipation.ts';
import { gauntletArcFrame } from '../src/game/gauntletElectric.ts';
import { createReelContactSchedule, reelFallIn, reelFallOut, reelSeat } from '../src/game/reelMotion.ts';
import { planCascadeColumn, recordSymbolTravel, reelLandingLight, symbolLandingPose, symbolLandProgress, symbolLandTime, symbolMechanics, symbolTravelBlur } from '../src/game/symbolMotion.ts';
import { CLEAR_FINISH_START, CLEAR_TIMING, clearCharge, clearDebrisRelease, clearFinishBeats, clearFinishPose, clearGroupWaves, clearPose, clearRelease, clearSoundBeats, refillBeats, FRACTURE_FRAMES, FRACTURE_FRAME_SIZE, FRACTURE_SYMBOLS, TILE_PIECES } from '../src/game/clearMotion.ts';
import { clearChipPose, clearChips } from '../src/game/clearCurl.ts';
import { CAST_AWARD_CONTACT, CAST_CLEAR_CONTACT, castPulseStages, castVisorLevel, createCastMotion, idleCast, isCastCharge, isCastStrike } from '../src/game/castMotion.ts';
import { castBracePoint, castCrouchPoint, castRig, castTextureFile, CAST_BODY_GRID } from '../src/game/castRig.ts';
import { AWARD_FLOW, SYMBOL_WIN, symbolAwardLight, symbolWinDelay, symbolWinDuration, symbolWinPose } from '../src/game/symbolWinMotion.ts';

assert.deepEqual(startupEntryPose(0),{door:0,sceneOpen:false,flight:0,board:0,title:0,hud:0,seam:0,sparks:0,titleFlash:0});
const coveredEntry=startupEntryPose(STARTUP_COVER_MS);
assert(coveredEntry.sceneOpen&&coveredEntry.door===1&&coveredEntry.board===0);
assert(startupEntryPose(430).door>0&&startupEntryPose(430).board>0);
assert.equal(startupEntryPose(STARTUP_RELEASE_MS).door,1);
assert.equal(startupEntryPose(STARTUP_RELEASE_MS).board,0);
assert.equal(startupEntryPose(STARTUP_RELEASE_MS).sparks,0);
assert(startupEntryPose(STARTUP_RELEASE_MS+30).seam>.9);
assert(startupEntryPose(566).flight===1&&startupEntryPose(566).title>0&&startupEntryPose(566).title<1);
assert.deepEqual(startupEntryPose(STARTUP_ENTRY_MS),{door:0,sceneOpen:true,flight:1,board:1,title:1,hud:1,seam:0,sparks:1,titleFlash:0});
assert.deepEqual(magneticTitleAnchor(800,{y:700,height:490,scale:1.18},true),{x:400,y:77,fontSize:48});

const [hintHit,hintMiss]=books.anticipation;
assert.deepEqual(hintHit.state[0].board.slice(0,-1),hintMiss.state[0].board.slice(0,-1));
assert(gauntletEligible(hintHit.state[0].board,'BASE')&&gauntletEligible(hintMiss.state[0].board,'BASE'));
assert(hintHit.payoutMultiplier>0&&hintMiss.payoutMultiplier===0);
assert(!gauntletEligible(books.quiet[0].state[0].board,'BASE'));
for(const turbo of [false,true]){
 const rise=gauntletRiseMs(turbo);
 assert.deepEqual(gauntletChargePose(rise/2,rise),gauntletChargePose(rise/2,rise,0,true));
 assert(gauntletChargePose(rise,rise,.2,true).contact>0);
 assert.equal(gauntletChargePose(rise,rise,.2,false).contact,0);
 assert.equal(gauntletChargePose(rise,rise,.2,false,true).escape,.2);
 assert.equal(gauntletChargePose(rise,rise,1,true).energy,0);
}
assert.deepEqual(gauntletArcFrame(0,1,0,0),[]);
const arcOnset=gauntletArcFrame(.16,1,0,0);
assert.equal(arcOnset.length,2);
assert.equal(arcOnset[0].forks.length,0);
const arcPeak=gauntletArcFrame(1,1,0,0);
assert.equal(arcPeak.length,3);
assert(arcPeak[0].spine.at(-1).x<-90&&arcPeak[0].forks.length===2);
assert(arcPeak[0].spine.at(-1).y<-30);
assert(arcPeak[1].spine.at(-1).x<-70&&arcPeak[1].forks.length===2);
const rotatedRoot=gauntletArcFrame(1,1,0,Math.PI)[0].spine[0];
assert(Math.hypot(rotatedRoot.x-7,rotatedRoot.y-4)<1e-8);

let checked = 0;
assert.equal(books.cascade[0].state.filter(event=>event.type==='tumbleBoard').length,4);
assert.equal(books.cascade[0].state.filter(event=>event.type==='winInfo').length,4);
const cornerCells=[{reel:0,row:1},{reel:5,row:5}];
assert.deepEqual(clearSoundBeats(clearGroupWaves(cornerCells,[cornerCells],'right')).first,
 {...cornerCells[1],delay:0});
assert.deepEqual(clearSoundBeats(clearGroupWaves(cornerCells,[cornerCells],'top')).first,
 {...cornerCells[0],delay:0});
for (const [name, book] of Object.entries(books).flatMap(([group,list])=>list.map(book=>[group,book]))) {
 let board, meter=1, won=0, gameType, pulse, afterRefill=false, feature=false;
 for(const [index,event] of book.state.entries()){
  assert.equal(event.index,index);
  if(event.type==='reveal'){
   assert.equal(event.board.length,6);
   assert(event.board.every(column=>column.length===7));
   board=event.board;
   gameType=event.gameType;
   if(gameType==='basegame') meter=1;
   pulse=undefined;
   afterRefill=false;
  }else if(event.type==='magneticPulse'){
   assert(!pulse,'there is only one wave per reveal');
   assert.equal(event.before,meter);
   const {index,type,...data}=event;
   assert.deepEqual(data,planPulse(board,event.intersection,meter));
   const {trigger,intersection,cold,deposits}=event;
   assert.equal(board[trigger.reel][trigger.row].name,'P');
   assert(cold.some(hit=>cellKey(hit)===cellKey(intersection)&&hit.after.value===hit.before.value*2&&hit.after.kind==='add'));
   let sawMultiplier=false;
   for(const deposit of deposits){
    assert.match(board[deposit.reel][deposit.row].name,/^L[1-4]$/);
    assert.equal(deposit.before,meter);
    if(deposit.modifier.kind==='add'){
     assert(!sawMultiplier);
     meter+=deposit.modifier.value;
    }else{
     sawMultiplier=true;
     meter*=deposit.modifier.value;
    }
    assert.equal(deposit.after,meter);
   }
   assert.equal(event.after,meter);
   pulse=event;
   afterRefill=false;
   checked++;
  }else if(event.type==='tumbleBoard'){
   if(pulse&&!afterRefill){
    assert.deepEqual(event.explodingSymbols.map(cellKey).sort(),[pulse.trigger,...pulse.deposits].map(cellKey).sort());
    afterRefill=true;
   }
   board=board.map((column,reel)=>planCascadeColumn(column,event.explodingSymbols.filter(p=>p.reel===reel).map(p=>p.row),event.newSymbols[reel]).column);
  }else if(event.type==='winInfo'){
   assert(!pulse||afterRefill);
   for(const win of event.wins){
    assert(win.positions.length>=8);
    assert(win.positions.every(p=>board[p.reel][p.row].name===win.symbol));
    assert.equal(win.meta.globalMult,meter);
    assert.equal(win.win,win.meta.winWithoutMult*meter);
   }
   won+=event.totalWin;
   assert.equal(event.totalWin,event.wins.reduce((sum,win)=>sum+win.win,0));
  }else if(event.type==='freeSpinTrigger'){
   feature=true;
   assert.equal(event.totalFs,12);
   assert(event.positions.length>=4);
  }else if(event.type==='freeSpinRetrigger'){
   assert(feature&&gameType==='freegame');
   assert.equal(event.totalFs,17);
   assert(event.positions.length>=3);
  }else if(event.type==='volumeStart'){
   assert.equal(event.volume,1);
   meter=event.volume;
  }else if(event.type==='finalWin'){
   assert.equal(event.amount,won);
   assert.equal(Math.round(book.payoutMultiplier*100),won);
  }
 }
 if(name==='pulse'){
  const onset=book.state.find(event=>event.type==='reveal');
  const refill=book.state.find(event=>event.type==='tumbleBoard');
  const beforePulse=onset.board.map((column,reel)=>planCascadeColumn(column,refill.explodingSymbols.filter(p=>p.reel===reel).map(p=>p.row),refill.newSymbols[reel]).column);
  assert.equal(book.state.find(event=>event.type==='winInfo').wins[0].meta.globalMult,1);
  const calibration=planPulse(beforePulse,{reel:2,row:3},2);
  assert.deepEqual(calibration.deposits.map(deposit=>deposit.after),[6,18]);
  assert.equal(planPulse(beforePulse,{reel:4,row:3},2),undefined);
 }
 console.log(name+' '+book.state.length+' events · '+won+' book units');
}
assert.equal(checked,4);

const dense=books.burst[0];
const wave=dense.state.find(event=>event.type==='magneticPulse');
assert.equal(wave.deposits.length,6);
assert.deepEqual(wave.deposits.map(deposit=>deposit.after),[3,7,9,27,81,243]);
const punchBoard=Array.from({length:6},()=>Array.from({length:7},()=>({name:'H1'})));
for(const [reel,row] of [[1,3],[2,3],[2,2],[2,4],[3,2],[3,4]])punchBoard[reel][row]={name:'L1'};
punchBoard[0][5]={name:'P'};
const punchPivot={reel:2,row:3};
const stockPunch=planPulse(punchBoard,punchPivot,1,2,2,243);
const echoPunch=planPulse(punchBoard,punchPivot,1,2,2,243,'echo');
const arcPunch=planPulse(punchBoard,punchPivot,1,2,2,243,'arc');
const overloadPunch=planPulse(punchBoard,punchPivot,1,2,2,243,'overload');
assert.deepEqual([stockPunch,echoPunch,arcPunch,overloadPunch].map(pulse=>pulse.after),[28,36,56,42]);
assert.equal(echoPunch.cold.find(hit=>hit.before).after.value,6);
assert.deepEqual(arcPunch.cold.at(-1),{reel:3,row:2,after:{kind:'multiply',value:2}});
assert.equal(arcPunch.deposits.length,stockPunch.deposits.length+1);
assert.deepEqual(overloadPunch.cold[0],{reel:2,row:2,after:{kind:'multiply',value:3}});
assert.equal(planPulse(punchBoard,punchPivot,240,2,3,243,'overload').after,243);
const arcFrom=pulseCenter(punchPivot,98),arcTo=pulseCenter(arcPunch.cold.at(-1),98);
assert.deepEqual(arcPoint(arcFrom,arcTo,0),arcFrom);
const arcEnd=arcPoint(arcFrom,arcTo,1);
assert(Math.hypot(arcEnd.x-arcTo.x,arcEnd.y-arcTo.y)<1e-8);
assert(ARC_RELEASE>.655&&ARC_CONTACT-ARC_RELEASE>.12&&1-ARC_CONTACT>.20);
const onlyCross=punchBoard.map((column,reel)=>column.map((symbol,row)=>
 reel===punchPivot.reel||row===punchPivot.row||symbol.name==='P'?symbol:{name:'H1'}));
assert.deepEqual(planPulse(onlyCross,punchPivot,1,2,2,243,'arc'),stockPunch);
assert.equal(dense.state.find(event=>event.type==='setWin').winLevel,8);
for(const axis of ['warm','cold']){
 for(const from of [{x:700,y:560},{x:45,y:-70}]){
  const {path,hits}=tracePulse(axis,wave[axis],from,98);
  assert.deepEqual(pulsePointAt(path,PULSE_RELEASE),from);
  for(const [index,contact] of hits.entries()){
   const actual=pulsePointAt(path,contact.at),expected=pulseCenter(contact.hit,98);
   assert(Math.hypot(actual.x-expected.x,actual.y-expected.y)<1e-8);
   const previous=index?pulseCenter(hits[index-1].hit,98):from;
   assert.equal(contact.angle,Math.atan2(expected.y-previous.y,expected.x-previous.x));
   if(index>0)assert(contact.at>hits[index-1].at);
  }
  const first=hits[0].at;
  const mid=pulsePointAt(path,(PULSE_RELEASE+first)/2);
  assert(Math.abs(mid.x-(from.x+path.first.x)/2)<1e-8&&mid.y<(from.y+path.first.y)/2);
  assert.deepEqual(pulseFronts(path,first-.001).map(front=>front.kind),['entry']);
  assert.deepEqual(pulseFronts(path,(PULSE_JUNCTION+PULSE_LANE_RELEASE)/2).map(front=>front.kind),['entry']);
  const [entry]=pulseFronts(path,PULSE_JUNCTION+.025);
  const rail=pulseFronts(path,PULSE_LANE_RELEASE+.014).find(front=>front.kind==='lane');
  assert.deepEqual(entry.head,path.first);
  assert(rail);
  const cross=axis==='warm'?'y':'x';
  assert(rail.samples.every(s=>s.point[cross]===rail.head[cross]),'the wake follows the struck row or column');
  assert(rail.samples.every((s,i)=>i===0||s.fresh>=rail.samples[i-1].fresh));
  assert.deepEqual(pulseFronts(path,path.end).at(-1).head,path.last);
  assert.deepEqual(pulseFronts(path,1),[]);
 }
}
const single=tracePulse('warm',[wave.warm[0]],{x:630,y:70},98);
assert.deepEqual(pulsePointAt(single.path,single.path.end),pulseCenter(wave.warm[0],98));
const singleFronts=pulseFronts(single.path,single.path.end);
assert.equal(singleFronts.length,1);
assert.deepEqual(singleFronts[0].head,single.path.first);
assert.equal(pulseJunctionPose(PULSE_JUNCTION-.01).impact,0);
assert.equal(pulseJunctionPose(PULSE_JUNCTION).impact,1);
assert(pulseJunctionPose(PULSE_LANE_RELEASE).afterglow>.5);
assert.equal(impactPose(.30,true).flip,false);
assert.equal(impactPose(.38,true).flip,true);
assert.equal(impactPose(.36,true).flipFlash,0);
assert(impactPose(.38,true).flipFlash>.85);
assert.equal(impactPose(.38,false).flipFlash,0);
assert(Math.abs(impactPose(1,true).recoil)<1e-10);
assert(impactPose(.10,false).press>.9);
assert(impactPose(.43,true).scaleY>1.4);
assert(impactPose(.43,true).scaleY>impactPose(.43,false).scaleY);
assert.equal(impactPose(1,false).symbolAlpha,0);
assert.equal(impactPose(1,false).numberAlpha,1);
console.log('Six-hit timing, same-cell flip and landing arithmetic verified');

for(const entering of [false,true]){
 for(const [turbo,reduced] of [[false,false],[true,false],[false,true]]){
  const timing=transitionTiming(entering,turbo,reduced);
  const {close,hold,open}=timing;
  assert.equal(transitionPose(0,timing).aperture,1);
  assert(transitionPose(close-1,timing).aperture>0);
  assert.equal(transitionPose(close,timing).aperture,0);
  assert.equal(transitionPose(close+hold,timing).aperture,0);
  assert(transitionPose(close+hold+1,timing).aperture>0);
  assert.equal(transitionPose(close+hold+open,timing).aperture,1);
  assert.equal(transitionPose(close,timing).lock,1);
  assert.equal(transitionPose(close+hold+open*.6,timing).lock,0);
 }
}
for(const [halfWidth,halfHeight] of [[800,450],[195,422]]){
 for(const part of [0,.01,.18,.46,.72,.99,1]){
  const edge=diamondIrisEdge(halfWidth,halfHeight,part);
  const radius=(halfWidth+halfHeight)*part;
  assert(edge.innerX>=0&&edge.innerX<=edge.outerX&&edge.outerX<=halfWidth);
  assert(edge.innerY>=0&&edge.innerY<=edge.outerY&&edge.outerY<=halfHeight);
  assert(Math.abs(edge.innerX+edge.outerY-radius)<1e-9);
  assert(Math.abs(edge.outerX+edge.innerY-radius)<1e-9);
 }
}
const sceneCharge={charge:{at:1,duration:.56}};
assert.equal(sceneDrive(.9,sceneCharge).winding,0);
assert(sceneDrive(1.50,sceneCharge).winding>sceneDrive(1.2,sceneCharge).winding);
assert.equal(sceneDrive(1.8,sceneCharge).winding,0);
assert.equal(sceneDrive(2,{shot:{at:2,power:.8}}).strike,.8);
assert.equal(sceneDrive(3,{shot:{at:2,power:.8}}).strike,0);
assert.equal(sceneDrive(1.9,{}, {at:2,power:.8}).exhaust,0);
assert(sceneDrive(2.08,{}, {at:2,power:.8}).exhaust>.5);
assert.equal(sceneDrive(2.5,{}, {at:2,power:.8}).exhaust,0);
const sceneShot={shot:{at:2,power:.8}};
assert.equal(sceneDrive(1.99,sceneShot).flash,0);
assert.equal(sceneDrive(2,sceneShot).flash,.8);
assert.equal(sceneDrive(2,sceneShot).bloom,0);
assert(sceneDrive(2.065,sceneShot).bloom>.79);
assert(sceneDrive(2.17,sceneShot).bloom>sceneDrive(2.17,sceneShot,undefined,true).bloom);
assert.equal(sceneDrive(2.24,sceneShot,undefined,true).bloom,0);
assert.equal(sceneDrive(2.36,sceneShot).bloom,0);
for(const spark of [...LOCK_SPARKS,...REFILL_SPARKS]){
 const launch=sparkPose(spark,spark.delay+spark.life*.2);
 const tail=sparkPose(spark,spark.delay+spark.life*.7);
 assert.equal(sparkPose(spark,spark.delay).alpha,0);
 assert(launch.y<0&&launch.alpha>tail.alpha);
 assert(tail.x>launch.x&&tail.u<launch.u);
 assert.equal(sparkPose(spark,1).alpha,0);
}

const firstClear = {reel:0,row:1};
const lastClear = {reel:5,row:5};
for(const timing of Object.values(CLEAR_TIMING)){
 const snap=clearRelease(firstClear);
 assert(clearPose(firstClear,snap).flash>.9);
 assert(clearPose(lastClear,snap).fracture===0);
 assert(clearRelease(lastClear)>snap);
 assert.equal(clearPose(firstClear,snap).squashX,.76);
 assert(timing.breakup*snap<100);
 assert(clearPose(firstClear,.5).shardAlpha>.4);
 assert(clearPose(firstClear,snap+.025).snap>.65);
 assert.equal(clearPose(firstClear,snap-.02).shock,0);
 assert(clearPose(firstClear,snap+.03).shock>.65);
 assert(clearPose(firstClear,snap+.14).shock<.43);
 assert.equal(clearPose(firstClear,1).offsetY,0);
 const loaded=clearPose(firstClear,snap);
 const kicked=clearPose(firstClear,snap+.022);
 assert(loaded.offsetX*kicked.offsetX<0&&loaded.turn*kicked.turn<0,'loaded symbol kicks back across its starting position');
 assert(clearPose(firstClear,1).offsetX===0&&clearPose(firstClear,1).turn===0);
 assert.equal(clearPose(firstClear,snap+.025).dust,0);
 assert.equal(clearPose(firstClear,.53).snap,0);
 assert(clearPose(firstClear,.53).dust>.12);
 assert.equal(clearPose(firstClear,1).shardAlpha,0);
 assert(clearPose(lastClear,.53).fade>0);
 assert(clearPose(lastClear,1).fade===0);
 const beats=clearFinishBeats(timing);
 const {sweep,hold,decay}=timing.finish;
 assert.equal(clearPose(lastClear,CLEAR_FINISH_START).shardAlpha,0);
 assert.equal(clearPose(lastClear,CLEAR_FINISH_START).dust,0);
 assert.equal(clearFinishPose(-timing.breakup,timing).residue,0);
 assert(clearFinishPose(-10,timing).gather<clearFinishPose(0,timing).gather);
 assert.equal(clearFinishPose(0,timing).residue,1);
 assert.equal(clearFinishPose(0,timing).current,0);
 assert.equal(clearFinishPose(10,timing).residue,0);
 assert(clearFinishPose(sweep-4,timing).current>.8);
 assert(clearFinishPose(10,timing).spread>clearFinishPose(sweep-4,timing).spread);
 assert.equal(clearFinishPose(sweep,timing).lock,1);
 assert.equal(clearFinishPose(sweep,timing).strike,1);
 assert.equal(clearFinishPose(sweep+hold,timing).strike,0);
 assert.equal(clearFinishPose(sweep+22,timing).lock,1);
 assert.equal(clearFinishPose(sweep+hold+decay,timing).lock,0);
 assert(hold>=1000/30,'the core spans two 60 Hz frames at turbo speed');
 assert(beats.refill-beats.end>=24,'fully clear before refill starts');
 const ends=[1,2,3,4].map(step=>clearFinishBeats(timing,clearCharge(step)).end);
 assert(ends.every((end,index)=>index===0||end>ends[index-1]));
 assert.equal(clearCharge(9),1);
 assert.equal(clearFinishPose(sweep+45,timing,clearCharge(4)).lock,1);
 assert(clearFinishPose(sweep+22,timing,clearCharge(4)).wake>0);
 assert(clearPose(firstClear,clearDebrisRelease(firstClear)+.01).dust>0);
 for(const charge of [0,1]){
  const contact=clearFinishBeats(timing,charge).contact;
  const chips=clearChips(lastClear,timing.breakup,contact,charge);
  assert.equal(chips.length,charge===1?6:4);
  for(const chip of chips){
   assert(chip.start<chip.turn&&chip.turn<chip.seat&&chip.seat<=contact);
   assert(Math.abs(clearChipPose(chip,chip.turn).x)>Math.abs(clearChipPose(chip,chip.start).x));
   assert(clearChipPose(chip,(chip.turn+chip.seat)/2).alpha>.5);
   const locked=clearChipPose(chip,chip.seat);
   assert.equal(locked.alpha,0);
   assert(locked.x===0);
   assert.equal(locked.y,5);
  }
 }
}
const area=points=>Math.abs(points.reduce((sum,x,i)=>{
 if(i%2)return sum;
 const next=(i+2)%points.length;
 return sum+x*points[next+1]-points[next]*points[i+1];
},0))/2;
assert.equal(TILE_PIECES.reduce((sum,piece)=>sum+area(piece.mask),0),116**2);
console.log('Ordered fracture, full fade and empty beat verified at both speeds');

for(const pace of ['normal','turbo']){
 const {fall,columnGap}=AWARD_FLOW[pace];
 const {minLandGap}=CLEAR_TIMING[pace];
 const beats=refillBeats([5,1,4,1,5,2],fall,columnGap,minLandGap);
 assert.equal(beats[0].start,0);
 for(const [i,beat] of beats.entries()){
  assert(beat.start>=i*columnGap);
  assert(Math.abs(beat.land-beat.start-beat.duration)<1e-8);
  if(i)assert(beat.land-beats[i-1].land>=minLandGap-1e-8);
 }
}
console.log('Refill starts and contact beats remain spaced across mixed drop heights');

for (const name of FRACTURE_SYMBOLS) {
 const base=new URL('../static/assets/pulse/fracture/'+name.toLowerCase(),import.meta.url);
 const sheet=JSON.parse(await readFile(new URL(base.href+'.json'),'utf8'));
 assert.equal(Object.keys(sheet.frames).length,FRACTURE_FRAMES);
 assert(Object.values(sheet.frames).every(({frame})=>frame.w===FRACTURE_FRAME_SIZE&&frame.h===FRACTURE_FRAME_SIZE));
 assert((await stat(new URL(sheet.meta.image,base))).size>4096);
}
console.log('All nine Blender fracture sheets verified');

const landingDurations=new Set();
for(const ease of [reelFallOut,reelFallIn]){
 assert.equal(ease(0),0);
 assert.equal(ease(1),1);
 assert(Array.from({length:100},(_,i)=>ease((i+1)/100)>ease(i/100)).every(Boolean));
}
assert(reelFallOut(.25)<.25&&reelFallOut(.9)-reelFallOut(.8)>.15);
assert(reelFallIn(.20)<.15&&reelFallIn(1)-reelFallIn(.9)<.04);
assert.deepEqual([0,.28,.67,1].map(reelSeat),[0,1.5,.82,1]);
assert(reelSeat(.12)>1&&reelSeat(.59)<1,'one brief compression and recoil');
assert.deepEqual([0,.12,.75,1].map(reelLandingLight),[0,1,0,0]);
assert(reelLandingLight(.36)>.5&&reelLandingLight(.56)<.23,'the sheen trails the impact');
const scheduleContact=createReelContactSchedule(3);
const [thirdContact,upperContact,secondContact,firstContact]=await Promise.all([
 scheduleContact(2,true,24,10),
 scheduleContact(1,false,24,10),
 scheduleContact(1,true,24,10),
 scheduleContact(0,true,24,10),
]);
assert(secondContact>=firstContact+24&&thirdContact>=secondContact+24&&upperContact>=secondContact+8,
 'contacts retain their order when frame arrivals overlap');
for(const name of [...FRACTURE_SYMBOLS,'S']){
 landingDurations.add(symbolLandTime(false,name));
 assert(symbolLandTime(false,name)>symbolLandTime(true,name));
 assert.deepEqual(symbolLandingPose(name,0),symbolLandingPose(name,1));
 assert(symbolLandingPose(name,.12).scaleY<1,'contact compresses '+name);
 assert(symbolLandingPose(name,.43).y<0,'rebound lifts '+name);
 assert(symbolLandingPose(name,.12,true).scaleY>symbolLandingPose(name,.12).scaleY);
 assert(symbolLandingPose(name,.43,true).y>symbolLandingPose(name,.43).y);
 const poses=Array.from({length:120},(_,index)=>symbolMechanics(name,index*41,37,0));
 assert(new Set(poses.map(pose=>JSON.stringify(pose))).size>=12,name+' animates with no win');
 assert(poses.every(pose=>Object.values(pose).every(Number.isFinite)));
 const resting=symbolMechanics(name,510,37,0);
 assert.deepEqual(symbolMechanics(name,510,37,1),resting);
 assert.notDeepEqual(symbolMechanics(name,510,37,.57),resting);
}
assert.equal(landingDurations.size,10);
assert(symbolLandingPose('H3',.43).y<symbolLandingPose('L1',.43).y);
const fallingTile={};
recordSymbolTravel(fallingTile,-98,294);
assert.equal(symbolTravelBlur(fallingTile,-98),0);
assert(symbolTravelBlur(fallingTile,240)>symbolTravelBlur(fallingTile,108));
assert.equal(symbolTravelBlur(fallingTile,294),0);
console.log('All ten symbols have both an independent idle loop and a landing beat');

const paidSymbols=FRACTURE_SYMBOLS.filter(name=>name!=='P');
const wideClear=Array.from({length:30},(_,i)=>({reel:i%6,row:Math.floor(i/6)+1})).reverse();
const {first,echo}=clearSoundBeats(wideClear);
assert.deepEqual(first,{reel:0,row:1});
assert(echo&&clearRelease(echo)-clearRelease(first)>=.072);
assert.equal(clearSoundBeats(wideClear.slice(0,3)).echo,undefined);
const closeClear=Array.from({length:8},(_,i)=>({reel:i%2,row:Math.floor(i/2)+1}));
assert.equal(clearSoundBeats(closeClear).echo,undefined);
const shownAwards=books.awards.flatMap(book=>book.state.find(event=>event.type==='winInfo').wins);
assert.deepEqual(new Set(shownAwards.map(win=>win.symbol)),new Set(paidSymbols));
assert(books.awards.every(book=>book.state.find(event=>event.type==='winInfo').wins.length>=2));
for(const book of books.awards){
 const groups=book.state.find(event=>event.type==='winInfo').wins.map(win=>win.positions);
 const cells=book.state.find(event=>event.type==='tumbleBoard').explodingSymbols;
 const staged=clearGroupWaves(cells,groups);
 const {first,second}=clearSoundBeats(staged);
 assert(first.wave===0&&second.wave===1);
 assert((clearRelease(second)-clearRelease(first))*CLEAR_TIMING.turbo.breakup>=24);
 assert(staged.every(cell=>clearPose(cell,CLEAR_FINISH_START).shardAlpha===0));
 assert.equal(clearGroupWaves(cells.slice(1),groups)[0].wave,undefined);
}
assert.equal(new Set(paidSymbols.map(name=>SYMBOL_WIN[name].cue)).size,8);
assert.equal(new Set(paidSymbols.map(name=>JSON.stringify(symbolWinPose(name,.33)))).size,8);
assert.deepEqual(symbolAwardLight(-1),{keyed:0,spark:0,sweep:0});
assert.equal(symbolAwardLight(25).spark,1);
assert.deepEqual(symbolAwardLight(132),{keyed:1,spark:0,sweep:1});
for(const turbo of [false,true]){
 const flow=turbo?AWARD_FLOW.turbo:AWARD_FLOW.normal;
 assert(flow.amount<flow.combine&&flow.combine<flow.clear&&flow.clear<flow.boostedClear);
 for(const name of paidSymbols){
  const duration=symbolWinDuration(name,turbo);
  const landing=symbolLandTime(turbo,name);
  const window={at:123,turbo,reel:true};
  assert.equal(symbolLandProgress(name,window,123+landing/2),.5);
  assert.equal(symbolLandProgress(name,window,123+landing+10),1);
  const last=symbolWinDelay({reel:5,row:5},turbo,2);
  assert(last+duration<=flow.clear,name+' completes its pose before clear');
  assert(last+duration*SYMBOL_WIN[name].accent<flow.amount,name+' accents before the score');
  const echo=SYMBOL_WIN[name].echo;
  if(echo)assert(echo.accent>SYMBOL_WIN[name].accent&&last+duration*echo.accent<flow.clear);
  assert.deepEqual(symbolWinPose(name,0),symbolWinPose(name,1));
 }
}
const awardCues=paidSymbols.flatMap(name=>[SYMBOL_WIN[name].cue,SYMBOL_WIN[name].echo?.cue].filter(Boolean));
const shortContacts=new Set(['uiTap','stakeTick','reelStop','reelStopEnd','clearCrackEcho','clearSeat','clearSeatHeavy','refillFoley','refillFoleyAlt','refillFoleySeat']);
for(const cue of [...awardCues,'awardRead','awardTotal','clearWind','clearFoley','clearFoleyHeavy','clearFoleyTail','refill',...shortContacts,'winCountBed','winCountLock','coilCharge','irisLock','startupDoorOpen','spinEngage','beamWarm','beamCold','hit','double']){
 const wav=await readFile(new URL('../static/assets/audio/pulse/'+cue+'.wav',import.meta.url));
 assert.equal(wav.toString('ascii',0,4),'RIFF');
 const limit=cue==='coilCharge'?35000:cue==='winCountBed'?34000:16600;
 assert(wav.length>(shortContacts.has(cue)?1400:4000)&&wav.length<limit,cue+' has a bounded tail');
 if(cue==='coilCharge')assert.equal((wav.length-44)/64000,.530);
 assert.equal(wav.readUInt32LE(24),32000);
 assert.equal(wav.readInt16LE(44),0);
 assert.equal(wav.readInt16LE(wav.length-2),0);
}
console.log('All eight pay-symbol awards, both speed profiles and cue assets verified');

const strikes = new Set();
const signedArea=(a,b,c)=>(b.x-a.x)*(c.y-a.y)-(c.x-a.x)*(b.y-a.y);
const {columns,rows}=CAST_BODY_GRID;
for (const role of ['operator','supervisor']) {
 let minBrace=0,maxBrace=0;
 const aspect=role==='operator'?389/661:528/571;
 for (const hits of role==='operator'?[2,6]:[2]) {
  const stage=castPulseStages(role,hits);
  let pose=idleCast(role,0);
  const contacts=[];
  for(const move of [stage.charge,stage.warm,stage.recharge,stage.cold,'recover','scan','claim','confirm','vent','clearJab','clearDrive','follow','salute','celebrate','recover']){
   const frame=createCastMotion(move,role,pose);
   assert.deepEqual(frame(0),pose);
   if(isCastCharge(move)){
    assert(frame(.82).crouch>.62);
    assert(castVisorLevel(move,0)===0&&castVisorLevel(move,.82)===1);
   }
   if(move==='claim'||move==='confirm'){
    assert(frame(CAST_AWARD_CONTACT).x<0);
    assert.equal(frame(CAST_AWARD_CONTACT).flash>0,move==='confirm');
   }
   if(move==='vent')assert(frame(.24).wrist<0&&frame(.53).wrist>0&&frame(1).flash===0);
   if(move==='scan')assert(frame(.48).head>0&&frame(.48).x<0&&frame(1).flash===0);
   if(move==='clearJab'||move==='clearDrive'){
    assert(frame(.20).x>0&&frame(CAST_CLEAR_CONTACT).x<0);
    assert(frame(.20).crouch>frame(CAST_CLEAR_CONTACT).crouch+.49);
    assert(castVisorLevel(move,.28)===1&&castVisorLevel(move,.60)===0);
    assert.equal(frame(CAST_CLEAR_CONTACT).flash,move==='clearDrive'?1:.59);
   }
   if(isCastStrike(move)){
    strikes.add(move);
    assert.equal(frame(PULSE_RELEASE).flash,1);
    assert(frame(PULSE_RELEASE).crouch<frame(0).crouch*.4);
    assert(castVisorLevel(move,PULSE_RELEASE)===1&&castVisorLevel(move,.45)===0);
    assert.equal(frame(1).flash,0);
    const start=castRig(role,frame(0)).muzzle;
    const point=castRig(role,frame(PULSE_RELEASE)).muzzle;
    if(move==='hammer')assert(point.y>start.y+30,'hammer releases downward from the raised gauntlet');
    if(move==='cold')assert(point.y<start.y-25,'uppercut releases along an ascending fist path');
    if(move==='sweep')assert(point.x<start.x-55,'sweep travels across from the hip');
    contacts.push(point);
   }
   for(let i=0;i<=48;i++){
    const t=i/48,now=frame(t),rig=castRig(role,now);
    minBrace=Math.min(minBrace,now.brace);
    maxBrace=Math.max(maxBrace,now.brace);
    assert.equal(rig.layers.length,4);
    assert.equal(rig.layers[0].y,0);
    assert(Object.values(now).every(Number.isFinite));
    assert(rig.layers.every(layer=>layer.width>0&&layer.height>0&&Math.abs(layer.skew)<=.25));
    if(i>0){
     const before=castRig(role,frame((i-1)/48)).muzzle;
     assert(Math.hypot(rig.muzzle.x-before.x,rig.muzzle.y-before.y)<100);
    }
   }
   pose=frame(1);
  }
  if(role==='operator')assert(contacts[1].y<contacts[0].y-12,'the operator ends with a higher attack');
 }
 for(const brace of [minBrace,minBrace/2,maxBrace/2,maxBrace]){
  assert.deepEqual(castBracePoint(role,.55,.72,aspect,brace),{x:.55,y:.72});
  for(const crouch of [0,.5,1]){
   assert.deepEqual(castCrouchPoint(role,.20,.96,crouch),{x:.20,y:.96});
   assert.deepEqual(castCrouchPoint(role,.83,1,crouch),{x:.83,y:1});
   const point=(x,y)=>{
    const sleeve=castBracePoint(role,x/columns,y/rows,aspect,brace);
    return castCrouchPoint(role,sleeve.x,sleeve.y,crouch);
   };
   for(let y=0;y<rows;y++)for(let x=0;x<columns;x++){
    const a=point(x,y),b=point(x+1,y),c=point(x,y+1),d=point(x+1,y+1);
    assert(Math.min(signedArea(a,b,c),signedArea(b,d,c))*columns*rows>.24,`${role} sleeve or knee mesh folds`);
   }
  }
 }
 for(const name of ['body','head','sleeve','gauntlet']){
  const asset=new URL('../static/assets/pulse/'+castTextureFile(role,name)+'.webp',import.meta.url);
  assert((await stat(asset)).size>4096);
 }
}
assert.equal(strikes.size,4);
assert(impactPose(.37,true).scaleX<impactPose(.21,true).scaleX*.85,'the second-hit plate turns edge-on');
console.log('Pulse punches, clear punches, reel tracking and both back-sleeve meshes verified across 2205 keyframe samples');
