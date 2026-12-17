<script>
  import { onMount, tick } from 'svelte';
  import { assets } from '$app/paths';
  import { CAP, FEATURES, MODES, POINTS, ROWS, makeBook } from '../game/round.js';
  import { awardTimeline } from '../game/award-timeline.js';
  import DockIntro from '../game/DockIntro.svelte';
  import GameInfo from '../game/GameInfo.svelte';
  import { createHarborWater, createRod, CAST_CONTACT, FIGHT_DIPS, FIGHT_REBOUND, FIGHT_REGRIP, FIGHT_RELEASE, FIGHT_SLAP_FRAME, FIGHT_TENSION } from '../game/rod.js';
  import { createGameAudio } from '../game/rod-audio.js';
  import { fallIce, trailCatch } from '../game/dock-effects.js';
  import { wagFish } from '../game/fish-motion.js';
  import replays from '../game/math-replays.generated.json';
  import stats from '../../math/library/statistics_summary.json';
  import '../game/game.css';
  import '../game/dock-ui.css';

  const art = `${assets || '.'}/art`;
  const fish = { WHITE:'whitefish', PIKE:'pike', PERCH:'perch', BURBOT:'burbot', CHAR:'char' };
  const openingArt=['harbor-shore','harbor-boards','intro-rod',...Object.values(fish)];
  const names = {
    WHITE:'Whitefish', PIKE:'Pike', PERCH:'Perch', BURBOT:'Burbot', CHAR:'Arctic char',
    NET:'Net', AUGER:'Ice auger', WILD:'Wild', SCATTER:'Beacon',
  };
  const marker = { NET:'⟐', AUGER:'✦', WILD:'W', SCATTER:'FS' };
  const replayNames = {ice:'Multi-slot ice break',loot:'LootLine',sticky:'Sticky ice & extra spins',
    deep:'Deep Drift',cap:'Max win',blank:'No win',...Object.fromEntries(MODES.slice(1).map(({name,label})=>[name,label]))};
  const rowSlots = Array.from({length:15},(_,i)=>i%5*ROWS+Math.floor(i/5));
  const fmt = (points) => (points/POINTS).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
  const fmtValue = (points) => String(points/POINTS);
  const modeEffect = (mode) => mode.entry
    ? `${mode.spins} Free Spins · ×${mode.catchMultiplier} catch multiplier`
    : `${(mode.scatterRate*100).toFixed(1)}% beacon chance per tile`;
  const rodBeats={
    cast:[[CAST_CONTACT,'bobber',.55]],
    nibble:[[145,'bobber',.35]],
    skim:[[273,'bobber',.47],[520,'crank',.58]],
    collect:[[496,'bobber',.62],[719,'line-pull',.55,1.04],[900,'crank',.64]],
    fight:[...FIGHT_DIPS.flatMap((at,i)=>[
      [at,'bobber',.52+i*.16],
      [FIGHT_TENSION[i],'line-pull',.50+i*.21,1.08-i*.09],
      [FIGHT_REBOUND[i],'crank',.61+i*.07],
    ]), [FIGHT_REGRIP,'crank',.79]],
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
    audio=createGameAudio(`${assets || '.'}/audio`);
    const waterTexture=name=>{
      const image=new Image();
      image.src=`${art}/${name}.webp`;
      return image;
    };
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
    wagFish(node(area,index)?.querySelector('img[data-fish]'),gesture,sequenceSpeed,delay);
  }
  async function fly(from,to,label,className,duration,onLaunch) {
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
    stage.append(item);
    const dx=target.left+target.width/2-source.left-source.width/2;
    const dy=target.top+target.height/2-source.top-source.height/2;
    const minimum=catching?(banking?152:115):banking?92:0;
    const travel=Math.max(duration/sequenceSpeed,minimum);
    const lift=total?70:banking?Math.min(76,36+Math.abs(dx)*.12):36;
    try {
      const frames=total?[
        {transform:'translate(-50%,-50%) scale(.92)',opacity:.85,offset:0},
        {transform:`translate(calc(-50% + ${dx*.22}px),calc(-50% + ${dy*.14-lift}px)) scale(1.23)`,opacity:1,offset:.29},
        {transform:`translate(calc(-50% + ${dx*.78}px),calc(-50% + ${dy*.67}px)) scale(1.04)`,opacity:1,offset:.76},
        {transform:`translate(calc(-50% + ${dx}px),calc(-50% + ${dy}px)) scale(.78,.55)`,opacity:1,offset:1},
      ]:[
        {transform:'translate(-50%,-50%) scale(.75)',opacity:0},
        {transform:`translate(calc(-50% + ${dx*.48}px),calc(-50% + ${dy*.48-lift}px)) scale(1.13)`,opacity:1},
        {transform:`translate(calc(-50% + ${dx}px),calc(-50% + ${dy}px)) scale(${banking?.68:.85})`,opacity:1},
      ];
      if (catching) trailCatch(item,dx,dy,travel);
      const motion=item.animate(frames,{duration:travel,easing:total?'cubic-bezier(.31,.18,.47,1)':'cubic-bezier(.22,.71,.4,1)'});
      onLaunch?.();
      await motion.finished;
    } finally { item.remove(); }
  }

  async function bankFrom(from,points,duration,sound,volume) {
    if (points) await fly(from,stage.querySelector('.round-readout'),`+${fmt(points)}`,sound==='catch-post'?'catch-bank-flight':'bank-flight',duration);
    else await wait(duration);
    await creditRound(points,sound,volume);
  }

  async function playSpin(event) {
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
    rack=event.input.rackValues;
    open=[...event.openStart];
    let beaconTug=false;
    await tick();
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
        for (const [order,index] of action.cells.entries()) wag('grid',index,'win',order*(fast?10:29));
        callout=`${action.type==='line'?'Line win':'LootLine'}  +${fmt(action.paid)}`;
        const loot=action.type==='loot';
        await wait(loot?185:105);
        await bankFrom(node('grid',action.cells.at(-1)),action.paid,loot?265:205,'ui-credit',loot?.46:.34);
        await wait(loot?160:85);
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
        wag('rack',action.slot,'break');
        const iceSlot=node('rack',action.slot);
        if (iceSlot && !reduced) {
          await fallIce(iceSlot,sequenceSpeed>1,()=>audio.play('ice-settle',toolHits===1?.43:.51,sequenceSpeed));
        } else await wait(360);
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
          wag(source.area,source.index,'catch');
          await fly(node(source.area,source.index),node('grid',action.index),fmtValue(source.value),'cash-flight',250);
          subtotal+=source.value;
          catchDisplay={ index:action.index, subtotal, paid:null };
          landedValue=++landingSerial;
          callout=`Catch ${fmt(subtotal)}`;
          await tick();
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
      award={title:FEATURES[event.entered].name,value:`${event.next.remaining} FREE SPINS`,image:'lantern'};
      await wait(960);
      award=null;
    }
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
    const cost=replay?0:mode.cost*POINTS;
    if (cost>balance) { callout='Not enough demo points'; return; }
    audio.unlock();
    uiPress(.52);
    pending=true;
    sequenceSpeed=fast || reduced ? 4 : 1;
    score=0;
    posted=0;
    totalPosted=false;
    bonus=null;
    try {
      const book=replay ? replays[replayName] : first && mode.name==='base' ? replays.ice : makeBook(Math.random,mode);
      catchMultiplier=MODES.find(({name})=>name===book.mode)?.catchMultiplier ?? 1;
      if (!replay && mode.name==='base') first=false;
      for (const event of book.events) await playSpin(event);
      await finish(book);
      if (!replay) balance+=book.payoutMultiplier-cost;
      score=book.payoutMultiplier;
      if (totalPosted) await wait(((reduced?0:impactDuration)+totalReadTime)*sequenceSpeed);
      callout=replay?'Replay complete':'Haul complete';
    } catch (error) {
      if (active) { console.error(error); callout='Round could not be displayed'; }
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
</script>

<svelte:head><title>Fjord Haul</title></svelte:head>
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
      <div class="readout"><small>DEMO POINTS</small><strong>{fmt(balance)}</strong></div>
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
      <button class="spin" class:spinning={pending && revealed<5} onclick={()=>play(false)} disabled={!playable || pending}
        aria-busy={pending} aria-label="Spin"><span aria-hidden="true">↻</span></button>
      <nav class="bar-tools" aria-label="Game controls">
        <button class="mode-toggle" onclick={openModes} disabled={pending} aria-haspopup="dialog"><small>Mode</small><strong>{selectedMode.label} · {selectedMode.cost}×</strong></button>
        <label class="speed"><input type="checkbox" bind:checked={fast} onchange={()=>uiPress(.33)} disabled={pending}/> Quick play</label>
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
    <div class="settings">
      <label>Fixed round <select bind:value={replayName} disabled={pending}>
        {#each Object.entries(replayNames) as [name,label]}<option value={name}>{label}</option>{/each}
      </select></label>
      <button onclick={()=>play(true)} disabled={!playable || pending}>Replay</button>
    </div>
    <dialog class="mode-dialog" bind:this={modeDialog} aria-labelledby="mode-title">
      <header>
        <h2 id="mode-title">{proposedMode?.label ?? 'Play modes'}</h2>
        <button type="button" aria-label="Close play modes" onclick={()=>{uiPress(.33);modeDialog.close();}}>×</button>
      </header>
      {#if proposedMode}
        <p>{proposedMode.cost} demo points {proposedMode.entry ? 'for this round' : 'per spin'}.</p>
        <p>{modeEffect(proposedMode)}</p>
        <div class="mode-actions">
          <button onclick={()=>{uiPress(.33);proposedMode=null;}}>Back</button>
          <button class="mode-confirm" onclick={confirmMode} disabled={proposedMode.cost*POINTS>balance}>
            {proposedMode.entry ? 'Buy & play' : proposedMode.name==='base' ? 'Use Standard' : 'Activate'}
          </button>
        </div>
        {#if proposedMode.cost*POINTS>balance}<p>Not enough demo points.</p>{/if}
      {:else}
        <div class="mode-list">
          {#each MODES as mode}
            <button class:mode-active={mode.name===modeName} onclick={()=>{uiPress(.37);proposedMode=mode;}}>
              <strong>{mode.label}</strong>
              <b>{mode.cost}×</b>
              <small>{modeEffect(mode)}</small>
            </button>
          {/each}
        </div>
      {/if}
    </dialog>
    <GameInfo bind:this={infoPanel} {names} onpress={()=>uiPress(.34)} rtp={(stats.reports.base.rtp*100).toFixed(2)} maxWin={(CAP/POINTS).toLocaleString('en-US')}/>
  </div>
</main>
