<script>
  import { onMount, tick } from 'svelte';
  import { assets } from '$app/paths';
  import { stateBet, stateBetDerived, stateConfig, stateModal, stateUrlDerived } from 'state-shared';
  import { closeRound, markEvent, openRound, readRound } from '../game/wallet.js';
  import { CAP, FEATURES, MODES, POINTS, ROWS, makeBook } from '../game/round.js';
  import { awardTimeline } from '../game/award-timeline.js';
  import DockIntro from '../game/DockIntro.svelte';
  import GameInfo from '../game/GameInfo.svelte';
  import { createHarborWater, createRod, CAST_CONTACT, FIGHT_DIPS, FIGHT_REBOUND, FIGHT_REEL_CATCH, FIGHT_RELEASE, FIGHT_SLAP_FRAME, FIGHT_TENSION } from '../game/rod.js';
  import { createGameAudio } from '../game/rod-audio.js';
  import { fallIce, landCatch, trailCatch } from '../game/dock-effects.js';
  import { loadFishCels, wagFish } from '../game/fish-motion.js';
  import replays from '../dev/mathBooks.json';
  import stats from '../dev/mathStats.json';
  import '../game/game.css';
  import '../game/dock-ui.css';

  const art = `${assets || '.'}/art`;
  const fish = { WHITE:'whitefish', PIKE:'pike', PERCH:'perch', BURBOT:'burbot', CHAR:'char' };
  const openingArt=['harbor-shore','harbor-boards','intro-rod','pike-cels','char-cels',...Object.values(fish)];
  const names = {
    WHITE:'Whitefish', PIKE:'Pike', PERCH:'Perch', BURBOT:'Burbot', CHAR:'Arctic char',
    NET:'Net', AUGER:'Ice auger', WILD:'Wild', SCATTER:'Beacon',
  };
  const marker = { NET:'⟐', AUGER:'✦', WILD:'W', SCATTER:'FS' };
  const replayNames = {ice:'Multi-slot ice break',loot:'LootLine',sticky:'Sticky ice & extra spins',
    deep:'Deep Drift',cap:'Max win',blank:'No win',...Object.fromEntries(MODES.slice(1).map(({name,label})=>[name,label]))};
  const rowSlots = Array.from({length:15},(_,i)=>i%5*ROWS+Math.floor(i/5));
  let { hosted=false } = $props();
  const remoteReplay=$derived(hosted && stateUrlDerived.replay());
  const betLevels=$derived(Array.from(new Set([...stateConfig.betAmountOptions,stateBet.betAmount])).filter(value=>value>0).sort((a,b)=>a-b));
  let walletRound=$state(null);
  let settleOnly=false;
  const money = (amount) => amount.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
  const fmt = (points) => money(points/POINTS*(hosted?stateBet.betAmount:1));
  const fmtValue = (points) => String(points/POINTS);
  const modeEffect = (mode) => mode.entry
    ? `${mode.spins} Free Spins · ×${mode.catchMultiplier} catches${mode.openingIce?' · 2 ice slots open on the first spin':mode.entry===5?' · Catch every spin':' · Open ice carries over'}`
    : mode.activeRule ?? `${(mode.scatterRate*100).toFixed(1)}% beacon chance per tile`;
  const rodBeats={
    cast:[[CAST_CONTACT,'bobber',.55]],
    nibble:[[145,'bobber',.35]],
    skim:[[273,'bobber',.47],[520,'crank',.58]],
    collect:[[496,'bobber',.62],[719,'line-pull',.55,1.04],[900,'crank',.64]],
    fight:[...FIGHT_DIPS.flatMap((at,i)=>[
      [at,'bobber',.52+i*.16],
      [FIGHT_TENSION[i],'line-pull',.50+i*.21,1.08-i*.09],
      [FIGHT_REBOUND[i],'crank',.61+i*.07],
    ]), [FIGHT_REEL_CATCH,'crank',.79]],
  };
  const awardCues={'BIG WIN':'award-big','MEGA WIN':'award-mega','MAX WIN':'award-max'};
  const impactSparks=[[-62,-15],[-44,-26],[-21,-21],[25,-24],[47,-14],[66,-8]];

  let stage = $state();
  let rod = $state();
  let harborWater = $state();
  let board = $state(replays.ice.events[0].input.board);
  let rack = $state(replays.ice.events[0].input.rackValues);
  let open = $state([]);
  let revealed = $state(5);
  let focus = $state([]);
  let traced=$state([]);
  let traceSerial=$state(0);
  let rackFocus = $state(-1);
  let beacons = $state(0);
  let catchDisplay = $state(null);
  let landedValue = $state(null);
  let activeMark = $state(-1);
  let iceMeter = $state(0);
  let landingSerial = 0;
  let pending = $state(false);
  let fast = $state(false);
  let muted = $state(false);
  let modeName = $state('base');
  let selectedMode = $derived(MODES.find(({name})=>name===modeName));
  let modeDialog = $state();
  let infoPanel=$state();
  let proposedMode = $state(null);
  let catchMultiplier = $state(1);
  let replayName = $state('ice');
  let score = $state(0);
  let posted=$state(0);
  let totalPosted=$state(false);
  let impactOrigin=$state(50);
  let balance = $state(100000);
  let bonus = $state(null);
  let callout = $state('The dock is ready');
  let award = $state(null);
  let loaded = $state(false);
  let entryPhase=$state('ready');
  let entered=$derived(entryPhase==='arriving' || entryPhase==='inside');
  let playable=$derived(entryPhase==='inside');
  let openingProgress=$state(0);
  let first = true;
  let active = true;
  let gesture = 'idle';
  let gestureStart = 0;
  let fightElapsed = 0;
  let fightFrame = 0;
  let fightReady;
  let finishFight;
  let sequenceSpeed = $state(1);
  let impactDuration=$derived(sequenceSpeed>1?310:430);
  let totalReadTime=$derived(sequenceSpeed>1?300:360);
  let frame;
  let reduced = $state(false);
  let audio;
  let nextBeat=0;

  onMount(() => {
    reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const name = new URL(location.href).searchParams.get('replay');
    if (name && Object.hasOwn(replays,name)) replayName=name;
    if (hosted) {
      if (!remoteReplay && stateBet.betToResume?.active) walletRound=stateBet.betToResume;
      const mode=(stateBet.betToResume?.mode ?? '').toLowerCase();
      if (MODES.some(item=>item.name===mode && !item.entry)) modeName=mode;
      if (stateModal.modal?.name==='error') callout=remoteReplay?'Replay unavailable':'Wallet connection failed';
    }
    audio=createGameAudio(`${assets || '.'}/audio`);
    const waterTexture=name=>{
      const image=new Image();
      image.src=`${art}/${name}.webp`;
      return image;
    };
    loadFishCels(art);
    const tailWater=waterTexture('tail-water');
    const crestWater=waterTexture('water-crest');
    const foam=['water-foam-a','water-foam-b'].map(waterTexture);
    const harbor=createHarborWater(harborWater,waterTexture('harbor-shore'));
    harbor.draw(0);
    const harborVisibility=()=>audio.setDockVisible(!document.hidden);
    document.addEventListener('visibilitychange',harborVisibility);
    harborVisibility();
    let dropTake=0, reelTake=0;
    const waterDrop=(volume,color)=>audio.play(dropTake++%2?'bobber-plop-b':'bobber-plop-a',volume,sequenceSpeed,1,color);
    const drop=force=>waterDrop(.19+force*.56);
    const ratchet=force=>audio.play(reelTake++%2?'reel-catch-b':'reel-catch-a',force*.61,sequenceSpeed);
    const draw = createRod(rod,{tailWater,crestWater,foam},(force,slap)=>{
      if (slap) audio.play('water-slap',.29+force*.46,sequenceSpeed,1.055,{type:'lowpass',hz:6400,tail:sequenceSpeed>1?.106:.147});
      else audio.play('water-slap',.33+force*.53,sequenceSpeed);
    },drop,(event,force)=>{
      if (event==='cast') audio.play('line-pull',force*.65,sequenceSpeed,1.12,{type:'highpass',hz:950,tail:.13});
      else if (event==='skim') audio.play('float-dip',force*.21,sequenceSpeed,1.09,{type:'lowpass',hz:1800,tail:.12});
      else if (event==='tail-drop') audio.play('tail-return',.125+force*.26,sequenceSpeed);
      else if (event==='droplet') waterDrop(.04+force*.28,{type:'lowpass',hz:3600+force*1700,tail:.057});
      else ratchet(force);
    });
    function animate(now) {
      const rate=gestureRate(gesture);
      let elapsed=Math.max(0,(now-gestureStart)*rate);
      if (gesture==='fight' && !reduced) {
        // Keep a dropped frame from skipping the coil between the two water contacts.
        const next=fightElapsed+Math.min(32,Math.max(0,now-fightFrame))*rate;
        fightElapsed=fightElapsed<FIGHT_SLAP_FRAME?Math.min(next,FIGHT_SLAP_FRAME):next;
        fightFrame=now;
        elapsed=fightElapsed;
      }
      const beats=rodBeats[gesture];
      while (beats && nextBeat<beats.length && beats[nextBeat][0]<=elapsed) {
        const [at,name,volume,pitch]=beats[nextBeat++];
        if (elapsed-at>=190) continue;
        if (name==='line-pull') audio.play(name,volume,sequenceSpeed,pitch);
        else if (reduced && name==='bobber') drop(volume);
        else if (reduced && name==='crank') ratchet(volume);
      }
      if (!reduced) {
        harbor.draw(now);
        draw(gesture,elapsed,now,gestureStart,rate);
      }
      else draw('idle',0,0,0);
      if (gesture==='fight' && elapsed>=FIGHT_RELEASE && finishFight) {
        finishFight();
        finishFight=null;
      }
      frame=requestAnimationFrame(animate);
    }
    frame=requestAnimationFrame(animate);
    let decoded=0;
    const ready=()=>{
      if (active) loaded=true;
    };
    const watchdog=setTimeout(ready,6500);
    const breathe=new Promise(resolve=>setTimeout(resolve,reduced?0:360));
    const images=openingArt.map(async name=>{
      const preview=new Image();
      preview.src=`${art}/${name}.webp`;
      try { await preview.decode(); }
      catch { /* A missing preview must not block the game. */ }
      if (active && !loaded) openingProgress=Math.round(++decoded/openingArt.length*100);
    });
    void Promise.all([breathe,...images]).then(()=>{
      clearTimeout(watchdog);
      ready();
    });
    return () => {
      active=false;
      clearTimeout(watchdog);
      cancelAnimationFrame(frame);
      finishFight?.();
      harbor.close();
      document.removeEventListener('visibilitychange',harborVisibility);
      audio.close();
    };
  });

  const wait = async (ms) => {
    await new Promise((resolve)=>setTimeout(resolve,ms/sequenceSpeed));
    if (!active) throw new Error('Screen closed');
  };
  function uiPress(volume=.41) {
    audio?.play('ui-press',volume);
  }

  function gestureRate(name) {
    return name==='fight' && !reduced?Math.min(sequenceSpeed,3):sequenceSpeed;
  }

  async function enterGame() {
    if (!loaded || entryPhase!=='ready') return;
    entryPhase='preparing';
    const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
    await Promise.race([audio.unlock(['ui-press','dock-enter']),pause(110)]);
    if (!active) return;
    entryPhase='departing';
    await tick();
    if (!reduced) {
      uiPress(.63);
      await pause(170);
    }
    if (!active) return;
    entryPhase='arriving';
    if (!reduced) await pause(280);
    if (!active) return;
    entryPhase='inside';
    await tick();
    audio.play('dock-enter',reduced?.37:.61);
    void audio.startHarbor();
    stage.querySelector('.spin')?.focus({preventScroll:true});
    if (walletRound) void play(false);
  }

  async function creditRound(points,sound,volume) {
    if (!points) return;
    posted=points;
    score+=points;
    await tick();
    audio.play(sound,volume,sequenceSpeed);
  }

  function cue(name,offset=0) {
    const begun=performance.now();
    gesture=name;
    gestureStart=begun-offset/gestureRate(name);
    if (name==='fight' && !reduced) {
      fightElapsed=offset;
      fightFrame=begun;
      fightReady=new Promise(resolve=>{finishFight=resolve;});
    }
    nextBeat=0;
    while (rodBeats[name]?.[nextBeat]?.[0]<offset) nextBeat++;
  }
  function node(area,index) {
    return stage.querySelector(`[data-area="${area}"][data-index="${index}"]`);
  }
  function wag(area,index,gesture,delay=0) {
    return wagFish(node(area,index)?.querySelector('img[data-fish]'),gesture,sequenceSpeed,delay);
  }
  async function fly(from,to,label,className,duration,onLaunch,origin) {
    const source=from?.getBoundingClientRect();
    const target=to?.getBoundingClientRect();
    if (!source || !target || reduced) { await wait(duration); return; }
    const catching=className==='cash-flight' || className==='catch-bank-flight';
    const banking=className==='bank-flight' || className==='catch-bank-flight';
    const total=className==='total-flight';
    if ((banking || total) && (target.top>=innerHeight || source.bottom<=0)) { await wait(duration); return; }
    const item=document.createElement('span');
    item.className=`flight ${className}`;
    item.textContent=label;
    item.setAttribute('aria-hidden','true');
    item.style.left=`${source.left+source.width/2}px`;
    item.style.top=`${source.top+source.height/2}px`;
    if (origin) {
      item.style.left=origin.x+'px';
      item.style.top=origin.y+'px';
    }
    stage.append(item);
    const dx=target.left+target.width/2-(origin?.x ?? source.left+source.width/2);
    const dy=target.top+target.height/2-(origin?.y ?? source.top+source.height/2);
    const minimum=catching?(banking?152:115):banking?92:0;
    const travel=Math.max(duration/sequenceSpeed,minimum);
    const lift=total?70:banking?Math.min(76,36+Math.abs(dx)*.12):36;
    const approach=Math.atan2(dy*.22+lift*.72,dx*.17);
    try {
      const frames=total?[
        {transform:'translate(-50%,-50%) scale(.92)',opacity:.85,offset:0},
        {transform:`translate(calc(-50% + ${dx*.22}px),calc(-50% + ${dy*.14-lift}px)) scale(1.23)`,opacity:1,offset:.29},
        {transform:`translate(calc(-50% + ${dx*.78}px),calc(-50% + ${dy*.67}px)) scale(1.04)`,opacity:1,offset:.76},
        {transform:`translate(calc(-50% + ${dx}px),calc(-50% + ${dy}px)) scale(.78,.55)`,opacity:1,offset:1},
      ]:catching?[
        {transform:'translate(-50%,-50%) scale(.64,.84)',opacity:.72,offset:0,easing:'ease-out'},
        {transform:`translate(calc(-50% + ${dx*.28}px),calc(-50% + ${dy*.24-lift}px)) scale(1.16)`,opacity:1,offset:.36,easing:'ease-in-out'},
        {transform:`translate(calc(-50% + ${dx*.83}px),calc(-50% + ${dy*.78-lift*.72}px)) scale(1.01)`,opacity:1,offset:.76,easing:'ease-in'},
        {transform:`translate(calc(-50% + ${dx}px),calc(-50% + ${dy}px)) scale(.76,.64)`,opacity:1,offset:1},
      ]:[
        {transform:'translate(-50%,-50%) scale(.75)',opacity:0},
        {transform:`translate(calc(-50% + ${dx*.48}px),calc(-50% + ${dy*.48-lift}px)) scale(1.13)`,opacity:1},
        {transform:`translate(calc(-50% + ${dx}px),calc(-50% + ${dy}px)) scale(${banking?.68:.85})`,opacity:1},
      ];
      if (catching) trailCatch(item,dx*.55,dy*.54+lift*.28,travel);
      const motion=item.animate(frames,{duration:travel,easing:catching?'linear':total?'cubic-bezier(.31,.18,.47,1)':'cubic-bezier(.22,.71,.4,1)'});
      onLaunch?.();
      await motion.finished;
      if (!active) throw new Error('Screen closed');
      return approach;
    } finally { item.remove(); }
  }

  async function bankFrom(from,points,duration,sound,volume) {
    const catching=sound==='catch-post';
    const target=stage.querySelector('.round-readout');
    if (points) {
      const angle=await fly(from,target,`+${fmt(points)}`,catching?'catch-bank-flight':'bank-flight',duration);
      if (catching && angle!==undefined) landCatch(target,angle,sequenceSpeed>1,true);
    }
    else await wait(duration);
    await creditRound(points,sound,volume);
  }

  async function playSpin(event,mode) {
    revealed=0;
    focus=[];
    traced=[];
    rackFocus=-1;
    beacons=0;
    catchDisplay=null;
    landedValue=null;
    cue(event.index===0?'cast':'idle');
    callout='Reels turning';
    board=event.input.board;
    activeMark=event.index===0 && mode.guarantee?board.findIndex(tile=>tile.symbol===mode.guarantee):-1;
    rack=event.input.rackValues;
    const thaw=event.index===1 && mode.openingIce && event.openStart.length>0;
    open=thaw?[]:[...event.openStart];
    let beaconTug=false;
    await tick();
    if (thaw) {
      callout='Opening Thaw';
      cue('iceDouble',455);
      for (const [index,slot] of event.openStart.entries()) {
        open=[...open,slot];
        rackFocus=slot;
        await tick();
        audio.play('ice-crack',.65,sequenceSpeed,index?1.09:.98);
        const acting=wag('rack',slot,'break');
        const target=node('rack',slot);
        if (target && !reduced) await fallIce(target,sequenceSpeed>1,()=>audio.play('ice-settle',.43,sequenceSpeed));
        else await wait(145);
        await acting;
      }
      rackFocus=-1;
      callout='Reels turning';
    }
    for (let column=1;column<=5;column++) {
      // Slow the next reel only once the player has actually seen two beacons.
      await wait(column===1?250:beacons>=2?330:125);
      revealed=column;
      const found=board.slice((column-1)*ROWS,column*ROWS).filter(({symbol})=>symbol==='SCATTER').length;
      if (found) {
        beacons+=found;
        callout=`${beacons} ${beacons===1?'beacon':'beacons'} spotted`;
        if (beacons===2 && column<5) beaconTug=true;
      }
      if (!found && activeMark>=0 && Math.floor(activeMark/ROWS)===column-1) {
        callout=mode.guarantee==='AUGER'?'Ice Drill · Auger landed':'Char Current · Arctic char landed';
      }
      if (beaconTug && column<5 && (gesture!=='cast' || (performance.now()-gestureStart)*sequenceSpeed>=CAST_CONTACT+110)) {
        cue('nibble',50);
        beaconTug=false;
      }
      await tick();
      const stopSound=(event.index+column)%2?'reel-stop-a':'reel-stop-b';
      audio.play(stopSound,column===5?.46:.31,sequenceSpeed);
      for (let row=0;row<ROWS;row++) wag('grid',(column-1)*ROWS+row,'land');
    }
    await wait(220);
    if (!event.actions.length && !event.entered) {
      if (event.index===0) {
        const quiet=event.input.rackValues[0]>=300;
        cue(quiet?'quiet':'escape',quiet?448:490);
      }
      callout='Quiet water';
      await wait(event.index===0?1250:370);
    }
    let toolHits=0;
    const openCount=event.actions.filter(({type})=>type==='open').length;
    for (const action of event.actions) {
      focus=action.cells ?? ('index' in action?[action.index]:[]);
      traced=[];
      rackFocus=-1;
      catchDisplay=null;
      landedValue=null;
      if (action.type==='line' || action.type==='loot') {
        traced=action.cells;
        traceSerial++;
        cue(action.type,action.type==='loot'?455:0);
        const acts=action.cells.map((index,order)=>wag('grid',index,'win',order*(fast?10:29)));
        callout=`${action.type==='line'?'Line win':'LootLine'}  +${fmt(action.paid)}`;
        const loot=action.type==='loot';
        await wait(loot?185:105);
        await bankFrom(node('grid',action.cells.at(-1)),action.paid,loot?265:205,'ui-credit',loot?.46:.34);
        await wait(loot?160:85);
        await Promise.all(acts);
      } else if (action.type==='open') {
        if (openCount>1 && toolHits<2) cue('iceDouble',toolHits===0?455:1005);
        else cue('ice',455);
        toolHits++;
        callout='Ice auger';
        await tick();
        await fly(node('grid',action.index),node('rack',action.slot),'✦','chisel',525);
        open=[...open,action.slot];
        rackFocus=action.slot;
        callout=`Ice slot ${action.slot+1} opened`;
        await tick();
        audio.play('ice-crack',toolHits===1?.77:1,sequenceSpeed,toolHits===1?1.07:.94);
        const acting=wag('rack',action.slot,'break');
        const iceSlot=node('rack',action.slot);
        if (iceSlot && !reduced) {
          await fallIce(iceSlot,sequenceSpeed>1,()=>audio.play('ice-settle',toolHits===1?.43:.51,sequenceSpeed));
        } else await wait(360);
        await acting;
      } else if (action.type==='collect') {
        const heavy=action.subtotal>=800 || action.points>=1200 || action.sources.length>=4;
        if (heavy) cue('fight');
        else if (action.sources.length===1) cue('skim',210);
        else cue('collect',445);
        catchDisplay={ index:action.index, subtotal:0, paid:null };
        callout='Line tight';
        await wait(150);
        let subtotal=0;
        for (const source of action.sources) {
          const origin=await wag(source.area,source.index,'catch');
          if (!active) throw new Error('Screen closed');
          const collector=node('grid',action.index);
          const angle=await fly(node(source.area,source.index),collector,fmtValue(source.value),'cash-flight',220,undefined,origin);
          subtotal+=source.value;
          catchDisplay={ index:action.index, subtotal, paid:null };
          landedValue=++landingSerial;
          callout=`Catch ${fmt(subtotal)}`;
          await tick();
          if (angle!==undefined) landCatch(collector,angle,sequenceSpeed>1,false);
          audio.play(landingSerial%2?'fish-credit-a':'fish-credit-b',.25,sequenceSpeed);
        }
        if (heavy) {
          if (reduced) {
            const remaining=FIGHT_RELEASE-(performance.now()-gestureStart)*sequenceSpeed;
            if (remaining>0) await wait(remaining);
            audio.play('water-slap',.75,sequenceSpeed);
          } else {
            await fightReady;
            if (!active) throw new Error('Screen closed');
          }
        }
        catchDisplay={ index:action.index, subtotal, paid:action.paid };
        landedValue=++landingSerial;
        callout=`${fmt(action.subtotal)} × ${action.factor}  →  ${fmt(action.paid)}`;
        await wait(110);
        const collector=node('grid',action.index);
        await bankFrom(collector?.querySelector('.catch-count') ?? collector,action.paid,265,'catch-post',.52);
        await wait(135);
      } else if (action.type==='extra') {
        iceMeter=4;
        cue('extra',250);
        callout=`+${action.count} Free Spins`;
        await wait(630);
      }
    }
    focus=[];
    traced=[];
    rackFocus=-1;
    catchDisplay=null;
    landedValue=null;
    if (event.entered) {
      cue('free',300);
      iceMeter=0;
      award={title:mode.openingIce?mode.label:FEATURES[event.entered].name,value:`${event.next.remaining} FREE SPINS`,image:'lantern'};
      await wait(960);
      award=null;
    }
    if (event.next && FEATURES[event.next.tier].meter) iceMeter=Math.min(4,event.next.meter);
    bonus=event.next;
  }

  async function finish(book) {
    const total=book.payoutMultiplier;
    if (total<600 && book.events.length===1) return;
    cue(total>=600?'big':'exit',200);
    const timeline=awardTimeline(total,fast);
    const stages=reduced?[{...timeline.at(-1),values:[total]}]:timeline;
    for (const [tier,{title,image,values}] of stages.entries()) {
      for (const [step,value] of values.entries()) {
        const opening=step===0;
        const final=value===total;
        const progress=(step+1)/values.length;
        award={title,value:fmt(value),image,progress,final,releasing:false};
        await tick();
        if (opening && awardCues[title]) {
          audio.play(awardCues[title],title==='MAX WIN'?.88:.74,sequenceSpeed);
        } else if (final && total>0) {
          audio.play('award-lock',.57,sequenceSpeed);
        } else if (value>0) {
          audio.play(step%2?'tally-a':'tally-b',tier>0?.25:.20,sequenceSpeed);
        }
        if (!final) {
          const beat=opening ? Math.max(355,125*sequenceSpeed)
            : Math.max(57+52*(2*progress-1)**2,51*sequenceSpeed);
          await wait(beat);
        }
      }
    }
    await wait(reduced?270:total===CAP?Math.max(650,210*sequenceSpeed):Math.max(430,147*sequenceSpeed));
    if (total>0) {
      const from=stage.querySelector('.award-value');
      const destination=stage.querySelector('.round-readout');
      award={...award,releasing:true};
      await tick();
      if (!reduced) {
        await fly(from,destination,fmt(total),'total-flight',Math.max(525,190*sequenceSpeed),()=>{
          audio.play('award-launch',.51,sequenceSpeed);
        });
      }
      const readout=destination?.getBoundingClientRect();
      const dock=destination?.closest('.bar')?.getBoundingClientRect();
      if (readout && dock?.width) impactOrigin=(readout.left+readout.width*.5-dock.left)/dock.width*100;
      posted=0;
      totalPosted=true;
    }
    award=null;
    await tick();
    if (total>0) audio.play('award-post',total===CAP?.90:.77,sequenceSpeed);
  }

  function openModes() {
    uiPress();
    proposedMode=null;
    modeDialog.showModal();
  }

  function confirmMode() {
    const mode=proposedMode;
    if (!mode) return;
    modeDialog.close();
    if (mode.entry) void play(false,mode);
    else {
      uiPress(.52);
      modeName=mode.name;
    }
  }

  async function play(replay,mode=selectedMode) {
    if (pending || !playable) return;
    if (hosted && (stateModal.modal?.name==='error' || (remoteReplay && !replay))) return;
    const cost=replay?0:mode.cost*POINTS;
    if (!walletRound && !replay && !canPay(mode)) { callout='Insufficient balance'; return; }
    if (hosted && mode.entry && stateConfig.jurisdiction?.disabledBuyFeature && !walletRound && !replay) return;
    audio.unlock();
    uiPress(.52);
    pending=true;
    sequenceSpeed=(fast && !stateConfig.jurisdiction?.disabledTurbo) || reduced ? 4 : 1;
    if (hosted && settleOnly) {
      try {
        await closeRound();
        walletRound=null;
        settleOnly=false;
        callout='Haul complete';
      } catch (error) {
        if (active) { console.error(error); callout='Settlement pending. Press Spin to retry.'; }
      } finally { pending=false; }
      return;
    }
    score=0;
    posted=0;
    totalPosted=false;
    bonus=null;
    iceMeter=0;
    try {
      const started=performance.now();
      if (hosted && !replay && !walletRound) walletRound=await openRound(mode);
      const book=hosted
        ? readRound(remoteReplay?stateBet.betToResume:walletRound,mode.name)
        : replay ? replays[replayName] : first && mode.name==='base' ? replays.ice : makeBook(Math.random,mode);
      catchMultiplier=MODES.find(({name})=>name===book.mode)?.catchMultiplier ?? 1;
      if (!replay && mode.name==='base') first=false;
      const roundMode=MODES.find(({name})=>name===book.mode);
      for (const event of book.events) {
        await playSpin(event,roundMode);
        if (hosted && !replay && walletRound.active && event.index>Number(walletRound.event ?? -1)) {
          await markEvent(event.index);
          walletRound.event=String(event.index);
        }
      }
      await finish(book);
      if (!hosted && !replay) balance+=book.payoutMultiplier-cost;
      score=book.payoutMultiplier;
      if (totalPosted) await wait(((reduced?0:impactDuration)+totalReadTime)*sequenceSpeed);
      if (hosted && !replay) {
        if (walletRound.active) {
          const remaining=(stateConfig.jurisdiction?.minimumRoundDuration ?? 0)-(performance.now()-started);
          if (remaining>0) await wait(remaining*sequenceSpeed);
          settleOnly=true;
          await closeRound();
          settleOnly=false;
        }
        walletRound=null;
      }
      callout=replay?'Replay complete':'Haul complete';
    } catch (error) {
      if (active) {
        console.error(error);
        callout=settleOnly?'Settlement pending. Press Spin to retry.':'Round could not be displayed';
      }
    } finally {
      pending=false;
      revealed=5;
      traced=[];
      award=null;
      bonus=null;
      catchMultiplier=1;
      catchDisplay=null;
      landedValue=null;
    }
  }
  function canPay(mode) {
    return hosted ? stateBet.betAmount>0 && mode.cost*stateBet.betAmount<=stateBet.balanceAmount
      : mode.cost*POINTS<=balance;
  }
</script>

<svelte:head><title>冰灣大漁 · Fjord Haul</title></svelte:head>
{#if !entered}
  <DockIntro {art} progress={openingProgress} ready={loaded} {reduced} phase={entryPhase} onenter={enterGame}/>
{/if}
<main bind:this={stage} class:arriving={entryPhase==='arriving'} class:docked={playable}
  style:--background={`url("${art}/harbor-shore.webp")`} style:--boards={`url("${art}/harbor-boards.webp")`}
  style:--ice-fragment={`url("${art}/ice-fragment.webp")`} style:--catch-water={`url("${art}/catch-water.webp")`}>
  <div class="fishing-scene" inert={!playable}>
    <canvas class="harbor-water" width="960" height="80" aria-hidden="true" bind:this={harborWater}></canvas>
    <header class="brand"><span>FJORD</span> <span>HAUL</span></header>
    <div class="game-stage" class:showcase={award!==null} style:--beat-ms={`${360/sequenceSpeed}ms`}>
      <section class="cabinet" aria-label="Fjord Haul game board">
        <div class="rack" aria-label="Ice fish">
          {#each rack as price,index}
            <div class="ice-slot" class:open={open.includes(index)} class:impact={rackFocus===index} data-area="rack" data-index={index}>
              <img data-fish="CHAR" src={`${art}/char.webp`} alt={open.includes(index)?'Open Arctic char':'Frozen Arctic char'} />
              <strong class:high={price>=800}>{fmtValue(price)}×</strong>
            </div>
          {/each}
        </div>
        <div class="reels" aria-label="Five reels, three rows">
          {#each rowSlots as index}
            {@const tile=board[index]}
            {@const column=Math.floor(index/ROWS)}
            <div class="tile" class:turning={column>=revealed} class:waiting={beacons>=2 && column===revealed}
              class:beacon={tile.symbol==='SCATTER' && column<revealed} class:win={focus.includes(index)}
              class:active-mark={index===activeMark && column<revealed}
              class:landing={pending && column===revealed-1} data-area="grid" data-index={index}>
              {#if fish[tile.symbol]}
                <img data-fish={tile.symbol} src={`${art}/${fish[tile.symbol]}.webp`} alt={names[tile.symbol]} />
              {:else}
                <span class="symbol" data-symbol={tile.symbol} aria-label={names[tile.symbol] ?? tile.symbol}>{marker[tile.symbol] ?? tile.symbol}</span>
              {/if}
              {#if tile.value}<strong>{fmtValue(tile.value)}×</strong>{/if}
              {#if tile.factor}<strong>×{tile.factor*(bonus ? catchMultiplier : 1)}</strong>{/if}
              {#if traced.includes(index)}
                {#key traceSerial}
                  <span class="line-trace" aria-hidden="true" style:--trace-delay={`${traced.indexOf(index)*29/sequenceSpeed}ms`}></span>
                {/key}
              {/if}
              {#if catchDisplay?.index===index && catchDisplay.subtotal}
                {#key landedValue}
                  <output class="catch-count" class:paid={catchDisplay.paid!==null} aria-hidden="true">
                    {fmt(catchDisplay.paid??catchDisplay.subtotal)}
                  </output>
                {/key}
              {/if}
            </div>
          {/each}
        </div>
        {#if bonus && FEATURES[bonus.tier].meter}
          <div class="ice-meter" aria-label={`Ice Meter ${iceMeter} of 4. Full meter adds 3 spins once.`}>
            <span>Ice Meter</span>
            {#each [1,2,3,4] as mark}<i class:filled={iceMeter>=mark} aria-hidden="true"></i>{/each}
            <strong>{iceMeter===4?'+3 added':'+3 spins'}</strong>
          </div>
        {/if}
        {#if bonus}<div class="remaining">{FEATURES[bonus.tier].name} · {bonus.remaining} left{catchMultiplier>1 ? ` · ×${catchMultiplier} catch` : ''}</div>{/if}
      </section>
      <figure class="rod"><canvas width="257" height="661" aria-label="Animated fishing rod" bind:this={rod}></canvas></figure>
      {#if award}
        <div class="award" class:award-mega={award.title==='MEGA WIN'} class:award-max={award.title==='MAX WIN'}
          class:award-locked={award.final} class:award-releasing={award.releasing} style:--count-beat={`${Math.max(66,145/sequenceSpeed)}ms`}>
          {#key award.title}<h2>{award.title}</h2>{/key}
          <div class="award-art">
            {#key award.title}
              <span class="award-rays" aria-hidden="true"><i></i><i></i><i></i><i></i></span>
              <img class="award-illustration" style:animation-duration={`${440/sequenceSpeed}ms`} src={`${art}/${award.image}.webp`} alt="" />
            {/key}
          </div>
          <div class="award-value">
            {#key award.value}<strong>{award.value}</strong>{/key}
            {#if award.progress}
              {#key award.title}<span class="award-meter" aria-hidden="true" style:--fill={award.progress}></span>{/key}
            {/if}
          </div>
        </div>
      {/if}
    </div>
  </div>
  <div class="dock-controls" inert={!playable} style:--readout-beat={`${Math.max(158,440/sequenceSpeed)}ms`}
    style:--impact-beat={`${impactDuration}ms`}>
    <div class="dock-edge" aria-hidden="true"></div>
    <div class="bar" class:total-hit={totalPosted} class:max-hit={totalPosted && score===CAP}
      style:--impact-origin={`${impactOrigin}%`}>
      <div class="readout"><small>{hosted?(remoteReplay?'BET':'BALANCE'):'DEMO POINTS'}</small>
        <strong>{hosted?money(remoteReplay?stateBet.betAmount:stateBet.balanceAmount)+' '+stateBet.currency:fmt(balance)}</strong></div>
      <div class="readout round-readout">
        <small class:total-caption={totalPosted}>{totalPosted?'TOTAL':'ROUND WIN'}</small>
        {#key score}
          <strong class:banked={posted>0} data-score={score}>{fmt(score)}</strong>
          {#if posted}
            <span class="credit-change" aria-hidden="true">+{fmt(posted)}</span>
            <span class="bank-seal" aria-hidden="true"></span>
          {/if}
        {/key}
        {#if totalPosted}
          <span class="total-impact" aria-hidden="true"></span>
          <span class="impact-sparks" aria-hidden="true">
            {#each impactSparks as [x,y]}
              <i style:--spark-x={`${x}px`} style:--spark-y={`${y}px`}></i>
            {/each}
          </span>
        {/if}
      </div>
      <button class="spin" class:spinning={pending && revealed<5} onclick={()=>play(remoteReplay)} disabled={!playable || pending}
        aria-busy={pending} aria-label={remoteReplay?'Replay':'Spin'}><span aria-hidden="true">↻</span></button>
      <nav class="bar-tools" aria-label="Game controls">
        {#if !remoteReplay}
          <button class="mode-toggle" onclick={openModes} disabled={pending || !!walletRound} aria-haspopup="dialog"><small>Mode</small><strong>{selectedMode.label} · {selectedMode.cost}×</strong></button>
        {/if}
        {#if hosted && !remoteReplay && betLevels.length>0}
          <label class="stake-control">Bet
            <select value={stateBet.betAmount} onchange={event=>stateBetDerived.setBetAmount(Number(event.currentTarget.value))}
              disabled={pending || !!walletRound}>
              {#each betLevels as amount}<option value={amount}>{money(amount)} {stateBet.currency}</option>{/each}
            </select>
          </label>
        {/if}
        {#if !hosted || !stateConfig.jurisdiction?.disabledTurbo}
          <label class="speed"><input type="checkbox" bind:checked={fast} onchange={()=>uiPress(.33)} disabled={pending}/> Quick play</label>
        {/if}
        <button aria-label="Sound" aria-pressed={!muted} onclick={()=>{muted=!muted;audio?.setMuted(muted);if (!muted) uiPress(.34);}}>
          Sound {muted?'off':'on'}
        </button>
        <button aria-haspopup="dialog" onclick={()=>{uiPress();infoPanel.open();}}>Game Info</button>
      </nav>
      {#if totalPosted}
        <span class="total-sweep" aria-hidden="true">
          <span class="total-sweep-rim"></span>
          <span class="rim-flecks"><i></i><i></i><i></i></span>
          <span class="rim-flecks right"><i></i><i></i><i></i></span>
        </span>
      {/if}
    </div>
    <p class="callout" aria-live="polite">{callout}</p>
    {#if !hosted}<div class="settings">
      <label>Fixed round <select bind:value={replayName} disabled={pending}>
        {#each Object.entries(replayNames) as [name,label]}<option value={name}>{label}</option>{/each}
      </select></label>
      <button onclick={()=>play(true)} disabled={!playable || pending}>Replay</button>
    </div>{/if}
    <dialog class="mode-dialog" bind:this={modeDialog} aria-labelledby="mode-title">
      <header>
        <h2 id="mode-title">{proposedMode?.label ?? 'Play modes'}</h2>
        <button type="button" aria-label="Close play modes" onclick={()=>{uiPress(.33);modeDialog.close();}}>×</button>
      </header>
      {#if proposedMode}
        <p>{hosted?money(proposedMode.cost*stateBet.betAmount)+' '+stateBet.currency:proposedMode.cost+' demo points'} {proposedMode.entry ? 'for this round' : 'per spin'}.</p>
        <p>{modeEffect(proposedMode)}</p>
        <div class="mode-actions">
          <button onclick={()=>{uiPress(.33);proposedMode=null;}}>Back</button>
          <button class="mode-confirm" onclick={confirmMode} disabled={!canPay(proposedMode)}>
            {proposedMode.entry ? 'Buy & play' : proposedMode.name==='base' ? 'Use Standard' : 'Activate'}
          </button>
        </div>
        {#if !canPay(proposedMode)}<p>Insufficient balance.</p>{/if}
      {:else}
        {#each [{title:'Spin modes',buy:false},{title:'Buy Free Spins',buy:true}] as group}
          {#if !group.buy || !hosted || !stateConfig.jurisdiction?.disabledBuyFeature}
            <section class="mode-list">
              <h3>{group.title}</h3>
              {#each MODES.filter(mode=>Boolean(mode.entry)===group.buy).sort((a,b)=>a.cost-b.cost) as mode}
                <button class:mode-active={mode.name===modeName} onclick={()=>{uiPress(.37);proposedMode=mode;}}>
                  <strong>{mode.label}</strong>
                  <b>{mode.cost}×</b>
                  <small>{modeEffect(mode)}</small>
                </button>
              {/each}
            </section>
          {/if}
        {/each}
      {/if}
    </dialog>
    <GameInfo bind:this={infoPanel} {names} onpress={()=>uiPress(.34)} rtp={(stats.reports.base.rtp*100).toFixed(2)} maxWin={(CAP/POINTS).toLocaleString('en-US')}/>
  </div>
</main>
