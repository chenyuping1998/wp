<script lang="ts">
 // The entry page (DOM poster). 2026-11-27 redesign after Laser Shrimp's start screen (user): the full
 // unblurred scene under a vignette; the figure large on the left, breathing; the logo high in the centre
 // with its own motif (Spray Monkey paint drips, Gallery Night a swaying spotlight, Fjord Saga a turning rune
 // ring — no two games the same); a round loading dial in the middle with the theme's line; once loaded the
 // dial steps aside, three feature cards come up with LIVE demos made of the game's own art (blocks merging,
 // the game's own WILD conversion — paint / curtains / shield — and scatters lighting up), and a big round
 // start button on the right with pings; anywhere on the page starts. English only (the entry page rule);
 // fixed canvas scaled to fit (1600x900 landscape, 400x780 portrait), no scrolling; motion off under
 // prefers-reduced-motion.
 import { onMount } from 'svelte';
 import { brandHandoff } from '../../game/brandHandoff.svelte';
 import { base } from '$app/paths';
 import { stateUrlDerived } from 'state-shared';
 import { stateApp } from '../../game/stateApp';import { stateLayout } from '../../game/stateLayout';
 import theme from '../../game/theme.json';import config from '../../game/config';
 import { FEATURE_RULES,MAX_BLOCK,featureTextVars } from '../../game/featureRules';
 import { gameTextEn } from '../../game/i18nText';import { gameRulesText } from '../../game/rulesText';import { getSocialTerms } from '../../game/socialTerms';
 type Props={onclose?:()=>void};const props:Props=$props();let show=$state(true);let ready=$derived(stateApp.loaded);
 const G=gameRulesText('en',getSocialTerms(),stateUrlDerived.social());
 const vars={...featureTextVars('en'),max:MAX_BLOCK,ladder:FEATURE_RULES.ladder.slice(1).map(m=>'×'+m).join(' · ')};
 const cards=[{kind:'blocks',title:G.lightTitle,body:gameTextEn('introLarge',vars)},{kind:'wild',title:G.beamsTitle,body:gameTextEn('introWild')},{kind:'free',title:gameTextEn('freeSpins'),body:gameTextEn('introFree',vars)}];
 // social mode says play-, not pay- (Stake's restricted wording; check_social_words.mjs)
 const linesWord=stateUrlDerived.social()?'PLAYLINES':'PAY'+'LINES';
 const progress=$derived(stateApp.loaded?100:Math.max(0,Math.min(99,stateApp.loadingProgress)));
 // 11-28: on start the game begins underneath, everything here fades and the big logo flies along a low arc into
 // the corner logo's place (Laser Shrimp's hand-off), then the page goes
 let leaving=$state(false);let logoEl:HTMLImageElement|undefined=$state();
 const finish=()=>{brandHandoff.flying=false;if(show){show=false;props.onclose?.();}};
 const close=async()=>{if(!ready||leaving)return;
  // the game (and its corner logo) mounts only once the loading flag drops: drop it, then give the corner
  // logo a few frames to find its place before the flight
  leaving=true;stateLayout.showLoadingScreen=false;
  // never strand the player behind the page (a hidden tab pauses frames and transitions)
  setTimeout(finish,1800);
  const reduced=typeof matchMedia!=='undefined'&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  const t0=performance.now();
  while(!brandHandoff.rect&&performance.now()-t0<320)await new Promise((r)=>setTimeout(r,16));
  const rect=brandHandoff.rect;
  if(!rect||!logoEl||reduced||!logoEl.animate){finish();return;}
  brandHandoff.flying=true;
  const from=logoEl.getBoundingClientRect();
  const dx=(rect.x+rect.width/2-(from.left+from.width/2))/fit,dy=(rect.y+rect.height/2-(from.top+from.height/2))/fit;
  const sc=rect.width/Math.max(1,from.width);
  logoEl.style.animation='none';
  const flight=logoEl.animate([{transform:'none'},{transform:`translate(${dx*.53}px,${dy*.52-18}px) scale(${(1+sc)*.5})`,offset:.55},{transform:`translate(${dx}px,${dy}px) scale(${sc})`}],{duration:680,easing:'cubic-bezier(.45,0,.2,1)',fill:'forwards'});
  flight.finished.catch(()=>{}).then(finish);
 };
 onMount(()=>{if(stateUrlDerived.replay()){show=false;props.onclose?.();}});
 let vw=$state(1600),vh=$state(900);
 const portrait=$derived(vh>vw*1.05);
 const design=$derived(portrait?{w:400,h:780}:{w:1600,h:900});
 const fit=$derived(Math.min(vw/design.w,vh/design.h));
 const key=(e:KeyboardEvent)=>{if((e.key==='Enter'||e.key===' ')&&show&&ready){e.preventDefault();close();}};
 const sym=(f:string)=>`${base}/assets/sprites/wildAlchemy/symbols/${f}.png`;
 // the theme's line under the dial
 const charging=({spray:'SHAKING THE CANS',gallery:'OPENING THE HALL',fjord:'SHARPENING THE AXES'} as Record<string,string>)[theme.id]??'LOADING';
 const runes='ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃᛇᛈᛉᛊᛏᛒᛖᛗᛚᛜᛞᛟ';
 // each game's own cover art for the WILD demo, only referenced on the theme that has it
 const fx=(name:string)=>`${base}/assets/sprites/wildAlchemyFx/${name}.png`;
 const scenePart=(name:string)=>`${base}/assets/artBriefMotion/mg/images/${name}.png`;
</script>
<svelte:window onkeydown={key} bind:innerWidth={vw} bind:innerHeight={vh}/>
{#if show}
<!-- svelte-ignore a11y_click_events_have_key_events -->
<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<section class="entry" data-theme={theme.id} data-portrait={portrait?"1":"0"} data-phase={ready?'ready':'loading'} style={`--accent:${theme.accent};--panel:${theme.panel};--ink:${theme.text}`} aria-label={theme.name} data-exit={leaving?'1':'0'} onclick={close}>
 <div class="plate" style:background-image={`url('${base}/assets/entry/scene.jpg')`}></div>
 <div class="vignette"></div>
 <div class="stage" style={`width:${design.w}px;height:${design.h}px;transform:translate(-50%,-50%) scale(${fit})`}>
  <img class="hero" src={`${base}/assets/entry/hero.png`} alt=""/>
  <div class="logo-wrap">
   <!-- the logo's own motif, one per game -->
   {#if theme.id==='spray'}
    <div class="haze" aria-hidden="true"></div>
    <div class="drips" aria-hidden="true"><i></i><i></i><i></i><i></i></div>
   {:else if theme.id==='gallery'}
    <div class="spot" aria-hidden="true"></div>
   {:else}
    <svg class="runes" viewBox="0 0 400 400" aria-hidden="true">
     <circle cx="200" cy="200" r="186" class="r1"/><circle cx="200" cy="200" r="150" class="r2"/>
     <path id="rune-path" d="M200 32a168 168 0 1 1 -0.1 0" fill="none"/>
     <text class="glyphs"><textPath href="#rune-path">{runes}{runes}</textPath></text>
    </svg>
   {/if}
   <span class="studio"><i></i>SILVERSTARS STUDIO<i></i></span>
   <img class="logo" bind:this={logoEl} src={`${base}/assets/sprites/wildAlchemyScene/brand/logo.png`} alt={theme.name}/>
   <div class="facts"><span>{config.numReels}×{config.numRows[0]}</span><span>{Object.keys(config.paylines).length} {linesWord}</span><span>MAX WIN {config.betModes.base.max_win.toLocaleString('en-US')}×</span></div>
  </div>
  <div class="meter" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow={Math.round(progress)} aria-label="Loading progress">
   <div class="dial" style={`--charge:${progress}%`}><img src={sym('w_h1')} alt=""/><b>{Math.round(progress)}%</b></div>
   <span>{charging}</span>
  </div>
  <div class="cards">
   {#each cards as card, i}
    <article style={`--i:${i}`} data-kind={card.kind}>
     <div class="demo" aria-hidden="true">
      {#if card.kind==='blocks'}
       <div class="quad"><img src={sym('h1')} alt=""/><img src={sym('h1')} alt=""/><img src={sym('h1')} alt=""/><img src={sym('h1')} alt=""/></div>
       <img class="big" src={sym('h1')} alt=""/>
      {:else if card.kind==='wild'}
       <img class="before" src={sym('h2')} alt=""/>
       <img class="after" src={sym('w_h2')} alt=""/>
       {#if theme.id==='spray'}
        <i class="splat"></i>
       {:else if theme.id==='gallery'}
        <img class="drape l" src={fx('gn_drape_l')} alt=""/><img class="drape r" src={fx('gn_drape_r')} alt=""/>
       {:else}
        <img class="shield" src={scenePart('wall_shield_1')} alt=""/>
       {/if}
      {:else}
       <div class="scatters"><img src={sym('s')} alt=""/><img src={sym('s')} alt=""/><img src={sym('s')} alt=""/></div>
       <span class="award">{vars.fs} SPINS</span>
      {/if}
     </div>
     <div class="text"><h2>{card.title}</h2><p>{card.body}</p></div>
    </article>
   {/each}
  </div>
  <button class="start" disabled={!ready} onclick={(e)=>{e.stopPropagation();close();}} aria-label="Start game"><img src={sym('w_h1')} alt=""/></button>
  <p class="hint">PRESS ANYWHERE TO CONTINUE</p>
 </div>
</section>
{/if}
<style>
 .entry{position:fixed;inset:0;z-index:10000;overflow:hidden;color:var(--ink);font-family:var(--gb-body-font);background:#0c0907;user-select:none;
  --frame:var(--accent);--card:linear-gradient(180deg,#2b2119ee,#18110cee);--light:#ffb45a55;--ring:var(--accent);--ring2:#0008;--dial:#0e0a08}
 .entry[data-phase='ready']{cursor:pointer}
 .plate{position:fixed;inset:-3%;background-size:cover;background-position:center;animation:drift 26s ease-in-out infinite alternate}
 .vignette{position:fixed;inset:0;pointer-events:none;background:radial-gradient(ellipse 72% 64% at 50% 46%,transparent 50%,#000a 100%),linear-gradient(180deg,#0007,transparent 24%,transparent 62%,#000c)}
 .stage{position:absolute;left:50%;top:50%;transform-origin:center}
 /* ── figure (left, breathing) ─────────────────────────────────────────────── */
 .hero{position:absolute;left:10px;bottom:-250px;height:1060px;width:auto;transform-origin:50% 96%;pointer-events:none;
  filter:drop-shadow(10px 14px 0 #0006) drop-shadow(0 0 28px var(--light));animation:hero-in .7s .15s cubic-bezier(.2,.8,.3,1) both,breathe 4.9s 1s ease-in-out infinite;transition:translate .55s cubic-bezier(.3,.7,.25,1)}
 .entry[data-phase='ready'] .hero{translate:-6% 0}
 /* ── logo (top centre) ────────────────────────────────────────────────────── */
 .logo-wrap{position:absolute;left:52%;top:26px;width:640px;translate:-50% 0;display:grid;justify-items:center;animation:logo-in .7s cubic-bezier(.18,.82,.26,1.08) both}
 .studio{display:flex;align-items:center;gap:12px;font-size:11px;font-weight:800;letter-spacing:.3em;color:var(--accent);text-shadow:0 1px 2px #000}
 .studio i{display:block;height:1px;width:34px;background:linear-gradient(90deg,transparent,var(--accent))}.studio i:last-child{transform:scaleX(-1)}
 .logo{position:relative;z-index:1;display:block;width:100%;margin:10px 0 10px;filter:drop-shadow(0 6px 0 #0008) drop-shadow(0 14px 18px #000c);animation:bob 4.2s 1s ease-in-out infinite}
 .facts{display:flex;gap:8px;font-size:12px;font-weight:800;letter-spacing:.08em}
 .facts span{padding:5px 12px;border-radius:999px;border:1px solid color-mix(in srgb,var(--frame) 55%,transparent);background:#0008;box-shadow:inset 0 1px 0 #ffffff14}
 /* Spray Monkey: paint haze behind the logo and four drips running off its lower edge */
 .haze{position:absolute;left:8%;right:8%;top:16%;height:62%;border-radius:50%;background:radial-gradient(closest-side,#ff4f8b66,#2ec4e622 60%,transparent);filter:blur(10px);animation:haze 4.6s ease-in-out infinite}
 .drips{position:absolute;left:18%;right:18%;top:68%;height:90px;pointer-events:none}
 .drips i{position:absolute;top:0;width:9px;height:12px;border-radius:0 0 6px 6px;background:#ff4f8b;box-shadow:inset -2px 0 0 #0003;animation:drip 3.8s ease-in infinite}
 .drips i::after{content:'';position:absolute;left:-2px;bottom:-6px;width:13px;height:13px;border-radius:50%;background:inherit}
 .drips i:nth-child(1){left:6%;animation-delay:.2s}.drips i:nth-child(2){left:34%;background:#2ec4e6;animation-delay:1.4s}.drips i:nth-child(3){left:61%;background:#ffd23f;animation-delay:.8s}.drips i:nth-child(4){left:88%;animation-delay:2.3s}
 /* Gallery Night: a soft spotlight from above, swaying slowly over the logo */
 .spot{position:absolute;left:50%;top:-60px;width:520px;height:330px;translate:-50% 0;transform-origin:50% 0;background:radial-gradient(ellipse 50% 100% at 50% 0,#fff2c955,#ffe2a022 55%,transparent 75%);clip-path:polygon(40% 0,60% 0,100% 100%,0 100%);filter:blur(6px);animation:spot 7s ease-in-out infinite}
 /* Fjord Saga: a rune ring turning behind the logo */
 .runes{position:absolute;left:50%;top:50%;width:470px;height:470px;translate:-50% -54%;overflow:visible;animation:spin 40s linear infinite;opacity:.75}
 .runes .r1{fill:none;stroke:#edc470;stroke-width:2;opacity:.55}.runes .r2{fill:none;stroke:#8fd8ff;stroke-width:1.4;opacity:.4;stroke-dasharray:6 10}
 .runes .glyphs{fill:#edc470;font-size:22px;letter-spacing:6px;opacity:.8}
 /* ── loading dial (centre) ────────────────────────────────────────────────── */
 .meter{position:absolute;left:50%;top:52%;translate:-50% -50%;display:grid;justify-items:center;gap:14px;transition:opacity .3s ease-out,scale .3s ease-out}
 .dial{position:relative;width:160px;aspect-ratio:1;border-radius:50%;display:grid;place-items:center;background:conic-gradient(var(--ring) var(--charge),var(--ring2) var(--charge));box-shadow:0 0 0 5px #000a,0 0 0 8px var(--frame),0 0 0 11px #0009,0 0 34px color-mix(in srgb,var(--ring) 40%,transparent);transition:background .2s linear}
 .dial::before{content:'';position:absolute;inset:9%;border-radius:50%;background:radial-gradient(circle at 50% 40%,color-mix(in srgb,var(--panel) 70%,#fff 8%),var(--dial) 72%);box-shadow:inset 0 0 14px #000}
 .dial::after{content:'';position:absolute;inset:-2px;border-radius:50%;border:2px solid var(--ring);opacity:0;animation:ping 2.2s ease-out infinite}
 .dial img{position:relative;width:52%;translate:0 -10%;border-radius:8px;filter:drop-shadow(0 0 10px color-mix(in srgb,var(--ring) 50%,transparent))}
 .dial b{position:absolute;bottom:13%;font:400 24px/1 var(--hm-title-font);color:#fff;font-variant-numeric:tabular-nums;text-shadow:0 2px #000}
 .meter span{font:400 15px/1 var(--hm-title-font);letter-spacing:.14em;color:var(--accent);text-shadow:0 2px 0 #000,0 0 10px #000}
 .entry[data-phase='ready'] .meter{opacity:0;scale:.8}
 /* ── feature cards with live demos ────────────────────────────────────────── */
 .cards{position:absolute;left:50%;bottom:74px;translate:-50% 0;width:930px;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px;pointer-events:none}
 .cards article{position:relative;display:grid;grid-template-rows:150px auto;text-align:center;padding:14px 16px 18px;border-radius:12px;background:var(--card);border:1px solid color-mix(in srgb,var(--frame) 70%,transparent);box-shadow:inset 0 0 0 4px #0005,0 12px 24px #000a;opacity:0}
 .entry[data-phase='ready'] .cards article{animation:card-in .5s calc(var(--i) * .12s) cubic-bezier(.18,.8,.28,1.12) both}
 h2{font:400 19px/1.1 var(--hm-title-font);letter-spacing:.04em;margin:6px 0 6px;color:var(--accent);text-shadow:0 2px 0 #000}
 p{font-size:12.5px;line-height:1.4;font-weight:700;margin:0 4px;color:var(--ink);text-shadow:0 1px 2px #000}
 .demo{position:relative;overflow:visible}
 .demo img{position:absolute;filter:drop-shadow(0 4px 3px #000b)}
 /* card 1: four cards merge into one big card */
 .quad{position:absolute;left:50%;top:50%;width:120px;height:120px;translate:-50% -50%;display:grid;grid-template-columns:1fr 1fr;gap:4px;animation:quad 6s infinite}
 .quad img{position:static;width:100%;filter:none}
 .big{left:50%;top:50%;width:128px;translate:-50% -50%;opacity:0;animation:big 6s infinite}
 /* card 2: the game's own WILD conversion */
 .before,.after{left:50%;top:50%;width:112px;translate:-50% -50%}
 .before{animation:before 6s infinite}.after{opacity:0;animation:after 6s infinite}
 .splat{position:absolute;left:50%;top:50%;width:132px;height:132px;translate:-50% -50%;border-radius:46% 54% 50% 50%/52% 48% 52% 48%;background:radial-gradient(circle at 40% 38%,#ff86b0,#ff4f8b 60%,#d93a72);opacity:0;animation:cover 6s infinite}
 .splat::after{content:'';position:absolute;left:30%;top:80%;width:10px;height:34px;border-radius:0 0 6px 6px;background:#ff4f8b;box-shadow:26px 6px 0 #ff4f8b,46px -4px 0 #ff4f8b}
 .drape{top:50%;height:136px;width:76px;translate:0 -50%;opacity:0}
 .drape.l{left:calc(50% - 72px);transform-origin:0 50%;animation:drape-l 6s infinite}.drape.r{left:calc(50% - 4px);transform-origin:100% 50%;animation:drape-r 6s infinite}
 .shield{left:50%;top:50%;width:122px;translate:-50% -50%;opacity:0;animation:shield 6s infinite}
 /* card 3: three scatters light up, then the award */
 .scatters{position:absolute;inset:16% 6% 30%;display:grid;grid-template-columns:repeat(3,1fr);gap:6%;align-items:center}
 .scatters img{position:static;width:100%;opacity:.35;filter:grayscale(.7);animation:scatter 6s infinite}
 .scatters img:nth-child(2){animation-delay:.3s}.scatters img:nth-child(3){animation-delay:.6s}
 .award{position:absolute;left:50%;bottom:4%;translate:-50% 0;white-space:nowrap;font:400 22px/1 var(--hm-title-font);color:var(--accent);-webkit-text-stroke:.1em #000;paint-order:stroke fill;opacity:0;animation:award 6s infinite}
 /* ── start button (right) and hint ────────────────────────────────────────── */
 .start{position:absolute;right:70px;top:50%;translate:0 -50%;width:150px;aspect-ratio:1;padding:0;border:0;border-radius:50%;cursor:pointer;
  background:radial-gradient(circle at 50% 40%,color-mix(in srgb,var(--panel) 70%,#fff 12%),var(--dial) 72%);box-shadow:0 0 0 4px #000,0 0 0 9px var(--frame),0 0 0 12px #000a,0 12px 22px #000c;
  opacity:0;scale:.6;pointer-events:none;transition:opacity .3s ease-out,scale .45s cubic-bezier(.2,.9,.3,1.3),filter .15s}
 .start img{width:74%;margin:13%;display:block;border-radius:10px;filter:drop-shadow(0 3px 0 #000)}
 .start::before,.start::after{content:'';position:absolute;inset:-14px;border-radius:50%;border:2px solid var(--ring);opacity:0;animation:ping 2.4s ease-out infinite;pointer-events:none}
 .start::after{animation-delay:-1.2s}
 .start:hover{filter:brightness(1.15)}.start:focus-visible{outline:3px solid var(--accent);outline-offset:10px}
 .entry[data-phase='ready'] .start{opacity:1;scale:1;pointer-events:auto;transition-delay:.3s}
 .hint{position:absolute;left:0;right:0;bottom:22px;margin:0;text-align:center;font:400 16px/1 var(--hm-title-font);letter-spacing:.16em;color:#fff;text-shadow:0 2px 0 #000,0 0 12px #000;opacity:0}
 .entry[data-phase='ready'] .hint{animation:hint 1.6s .7s ease-in-out infinite both}
 /* ── 11-28 (user: make it like Laser Shrimp's): the big clean logo (no fact chips or studio line, as Laser
    Shrimp), three tall cards in three colours with a heavy frame and bigger type, the figure filling the left ── */
 .studio,.facts{display:none}
 /* the hand-off: all but the logo fades as it flies to the corner */
 .entry[data-exit='1']{background:transparent;pointer-events:none;cursor:default}
 .entry[data-exit='1'] .plate,.entry[data-exit='1'] .vignette,.entry[data-exit='1'] .hero,.entry[data-exit='1'] .cards,.entry[data-exit='1'] .start,.entry[data-exit='1'] .hint,.entry[data-exit='1'] .meter,.entry[data-exit='1'] .haze,.entry[data-exit='1'] .drips,.entry[data-exit='1'] .spot,.entry[data-exit='1'] .runes{opacity:0!important;transition:opacity .32s ease-out;animation-play-state:paused}
 .start{right:40px;width:160px}
 .logo{margin:0}
 .cards{width:930px;bottom:66px;gap:24px;left:50.5%}
 .cards article{grid-template-rows:200px auto;min-height:410px;padding:18px 18px 22px;border-radius:14px;border:4px solid var(--frame);
  background:linear-gradient(180deg,color-mix(in srgb,var(--c) 92%,#fff 6%),color-mix(in srgb,var(--c) 70%,#000));
  box-shadow:inset 0 0 0 3px #0006,inset 0 2px 0 4px #ffffff18,0 16px 30px #000b}
 .cards article::before,.cards article::after{content:'';position:absolute;top:8px;width:10px;height:10px;border-radius:50%;background:radial-gradient(circle at 35% 35%,#fff9,var(--frame) 45%,#0008);box-shadow:0 382px 0 0 var(--frame)}
 .cards article::before{left:8px}.cards article::after{right:8px}
 .cards article .demo{border-radius:10px;background:radial-gradient(ellipse at 50% 55%,#ffffff1c,transparent 70%)}
 h2{font-size:24px;margin:10px 0 8px;color:var(--t)}
 p{font-size:15px;line-height:1.42}
 .demo img{transform-origin:center}
 .quad{width:150px;height:150px}.big{width:160px}.before,.after{width:140px}.splat{width:160px;height:160px}.shield{width:150px}
 .scatters{inset:14% 4% 28%}
 .award{font-size:26px}
 /* each card its own colour, in the game's palette (Laser Shrimp: teal / blue / purple) */
 .entry[data-theme='spray'] .cards article:nth-child(1){--c:#7a1f48;--t:#ff8fb8}
 .entry[data-theme='spray'] .cards article:nth-child(2){--c:#0f5566;--t:#7fe7ff}
 .entry[data-theme='spray'] .cards article:nth-child(3){--c:#6b5208;--t:#ffe27a}
 .entry[data-theme='gallery'] .cards article:nth-child(1){--c:#1f5a45;--t:#9fe3c4}
 .entry[data-theme='gallery'] .cards article:nth-child(2){--c:#6a1d2c;--t:#ffb0bd}
 .entry[data-theme='gallery'] .cards article:nth-child(3){--c:#1e2f63;--t:#b9c8ff}
 .entry[data-theme='fjord'] .cards article:nth-child(1){--c:#2f4f2a;--t:#b8e3a1}
 .entry[data-theme='fjord'] .cards article:nth-child(2){--c:#1d3f5c;--t:#9fd6ff}
 .entry[data-theme='fjord'] .cards article:nth-child(3){--c:#6a2a12;--t:#ffbb8a}
 /* ── the three materials ──────────────────────────────────────────────────── */
 .entry[data-theme='fjord']{--frame:#c8973a;--card:repeating-linear-gradient(90deg,#ffffff05 0 2px,transparent 2px 9px),linear-gradient(180deg,#3a2a1cee,#1d140dee);--light:#ff9e4a4d;--ring:#8fd8ff;--ring2:#1c2a33;--dial:#130d08}
 .entry[data-theme='fjord'] .cards article{border:4px solid #9aa0a6;box-shadow:inset 0 0 0 3px #c8973a88,0 16px 30px #000b}
 .entry[data-theme='fjord'] .start{box-shadow:0 0 0 4px #000,0 0 0 9px #8a8f94,0 0 0 12px #c8973a,0 12px 22px #000c}
 .entry[data-theme='gallery']{--frame:#d6ae55;--card:linear-gradient(180deg,#1f3a30ee,#11231bee);--light:#ffd99a40;--ring:#f2d48a;--ring2:#1a2e26;--dial:#0c1a14}
 .entry[data-theme='gallery'] .cards article{border-radius:6px;border:4px solid #d6ae55;box-shadow:inset 0 0 0 4px #0006,inset 0 0 0 5px #f3dc9b66,0 16px 30px #000b}
 .entry[data-theme='spray']{--frame:#ffffff;--card:linear-gradient(180deg,#262a33ee,#1a1c22ee);--light:#ff4f8b40;--ring:#ff4f8b;--ring2:#22252c;--dial:#121418}
 .entry[data-theme='spray'] .cards article{border:4px solid #f2f2f2;border-radius:10px;box-shadow:6px 6px 0 #111,0 16px 30px #000b}
 .entry[data-theme='spray'][data-phase='ready'] .cards article{rotate:calc((var(--i) - 1) * .7deg)}
 .entry[data-theme='spray'] .start{background:#ffd23f;box-shadow:0 0 0 4px #111,6px 6px 0 4px #ff4f8b,0 12px 22px #000c}
 /* ── motion ───────────────────────────────────────────────────────────────── */
 @keyframes drift{from{transform:scale(1) translate(0,0)}to{transform:scale(1.05) translate(-1.2%,-.8%)}}
 @keyframes hero-in{from{opacity:0;transform:translateX(-30px)}to{opacity:1;transform:none}}
 @keyframes breathe{0%,100%{scale:1 1}38%,46%{scale:1.012 1.022}}
 @keyframes logo-in{from{opacity:0;transform:translateY(-24px) scale(.86)}to{opacity:1;transform:none}}
 @keyframes bob{50%{transform:translateY(-5px) rotate(-.5deg)}}
 @keyframes haze{0%,100%{opacity:.7;transform:scale(1)}50%{opacity:1;transform:scale(1.06)}}
 @keyframes drip{0%{height:10px;opacity:0}8%{opacity:1}70%{height:78px;opacity:1}100%{height:86px;opacity:0}}
 @keyframes spot{0%,100%{rotate:-6deg;opacity:.85}50%{rotate:6deg;opacity:1}}
 @keyframes spin{to{rotate:360deg}}
 @keyframes ping{0%{opacity:.75;transform:scale(.9)}100%{opacity:0;transform:scale(1.3)}}
 @keyframes card-in{from{opacity:0;transform:translateY(26px) scale(.9)}to{opacity:1;transform:none}}
 @keyframes hint{0%,100%{opacity:.45}50%{opacity:1}}
 @keyframes quad{0%,18%{opacity:1;scale:1;gap:4px}30%{opacity:1;scale:.92}36%,88%{opacity:0;scale:.9}96%,100%{opacity:1;scale:1}}
 @keyframes big{0%,30%{opacity:0;scale:.8}38%{opacity:1;scale:1.14}46%,86%{opacity:1;scale:1}94%,100%{opacity:0;scale:.9}}
 @keyframes before{0%,22%{opacity:1;scale:1}30%,88%{opacity:0}96%,100%{opacity:1}}
 @keyframes after{0%,46%{opacity:0;scale:.8}54%{opacity:1;scale:1.16}62%,88%{opacity:1;scale:1}96%,100%{opacity:0}}
 @keyframes cover{0%,16%{opacity:0;scale:.3}22%{opacity:1;scale:1.08}26%,44%{opacity:1;scale:1}52%,100%{opacity:0;scale:1.25}}
 @keyframes drape-l{0%,16%{opacity:0;transform:scaleX(.2)}24%,44%{opacity:1;transform:scaleX(1)}52%{opacity:1;transform:scaleX(.18)}58%,100%{opacity:0;transform:scaleX(.15)}}
 @keyframes drape-r{0%,16%{opacity:0;transform:scaleX(.2)}24%,44%{opacity:1;transform:scaleX(1)}52%{opacity:1;transform:scaleX(.18)}58%,100%{opacity:0;transform:scaleX(.15)}}
 @keyframes shield{0%,16%{opacity:0;transform:translateY(-40%) rotate(-30deg) scale(1.4)}22%{opacity:1;transform:none}26%,44%{opacity:1;transform:none}52%{opacity:0;transform:translateY(-60%) rotate(25deg) scale(1.2)}100%{opacity:0}}
 @keyframes scatter{0%,10%,92%,100%{opacity:.35;filter:grayscale(.7);transform:none}16%{opacity:1;filter:brightness(1.35);transform:translateY(-12%) scale(1.14)}24%,86%{opacity:1;filter:none;transform:none}}
 @keyframes award{0%,34%,92%,100%{opacity:0;transform:scale(.6)}40%{opacity:1;transform:scale(1.2)}46%,86%{opacity:1;transform:none}}
 @media (prefers-reduced-motion:reduce){.entry *,.plate{animation:none!important;transition:none!important}.entry[data-phase='ready'] .cards article{opacity:1}.after{opacity:1}.before{opacity:0}.big{opacity:1}.quad{opacity:0}.scatters img{opacity:1;filter:none}.award{opacity:1}}
 /* ── portrait canvas (400 x 780) ──────────────────────────────────────────── */
 .entry[data-portrait='1'] .hero{left:50%;bottom:120px;height:300px;translate:-50% 0;opacity:.9}
 .entry[data-portrait='1'][data-phase='ready'] .hero{opacity:0;translate:-50% 10%}
 .entry[data-portrait='1'] .logo-wrap{top:22px;width:330px}
 .entry[data-portrait='1'] .facts{font-size:9.5px;gap:5px}.entry[data-portrait='1'] .facts span{padding:4px 8px}
 .entry[data-portrait='1'] .runes{width:300px;height:300px}.entry[data-portrait='1'] .spot{width:330px;height:220px}
 .entry[data-portrait='1'] .meter{top:auto;bottom:420px;translate:-50% 0}
 .entry[data-portrait='1'] .dial{width:118px}.entry[data-portrait='1'] .meter span{font-size:12px}
 .entry[data-portrait='1'] .cards{width:372px;grid-template-columns:1fr;gap:10px;bottom:auto;top:200px}
 .entry[data-portrait='1'] .cards article{grid-template-rows:1fr;grid-template-columns:118px 1fr;text-align:left;align-items:center;padding:8px 10px;min-height:118px;border-width:2px}
 .entry[data-portrait='1'] .cards article::before,.entry[data-portrait='1'] .cards article::after{display:none}
 .entry[data-portrait='1'] .cards{left:50%;top:176px}
 .entry[data-portrait='1'] .start{width:84px;bottom:52px;right:auto}
 .entry[data-portrait='1'] .hero{height:300px;bottom:120px}
 .entry[data-portrait='1'] .demo{height:100px;transform:scale(.72)}
 .entry[data-portrait='1'] h2{font-size:15px;margin:0 0 4px}.entry[data-portrait='1'] p{font-size:11px;line-height:1.3}
 .entry[data-portrait='1'] .logo-wrap{left:50%}
 .entry[data-portrait='1'][data-theme='spray'][data-phase='ready'] .cards article{rotate:0deg}
 .entry[data-portrait='1'] .start{right:auto;left:50%;top:auto;bottom:62px;translate:-50% 0;width:104px}
 .entry[data-portrait='1'] .hint{font-size:12px;bottom:20px}
</style>
