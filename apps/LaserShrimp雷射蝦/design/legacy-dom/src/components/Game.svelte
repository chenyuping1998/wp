<script>
  import { onMount } from 'svelte';
  import { assets } from '$app/paths';
  import { App } from 'pixi-svelte';
  import { UI } from 'components-ui-pixi';
  import { stateBet, stateBetDerived, stateConfig, stateModal, stateSound } from 'state-shared';
  import { eventEmitter } from '../game/eventEmitter';
  import EnableGameActor from './EnableGameActor.svelte';
  import BuyMenuBetPill from './ui/BuyMenuBetPill.svelte';
  import { stateLayoutDerived } from '../game/stateLayout';
  import '../game/uiTheme';
  import { mountRoundScreen } from '../game/laser-shrimp.js';
  import { BET_MODES, MAX_WIN_MULTIPLIER, MAX_WIN_POINTS, POINTS_PER_BET } from '../game/math-config.js';
  import { BONUS_SCANS, COLUMN_COUNT, MAX_FACTOR, ROW_COUNT, paylines, symbols } from '../game/round.js';
  import mathReport from '../../../../../math-sdk/games/LaserShrimp雷射蝦/library/statistics_summary.json';
  import '../game/game.css';

  const captain = `${assets || '.'}/assets/brine-captain.png`;
  const art = `${assets || '.'}/assets/game-art`;
  const backpack = `${art}/backpack-canister.png`;
  const texture = (name) => `url("${art}/${name}.webp")`;
  const activations = BET_MODES.filter(({ cost, startingScans }) => cost > 1 && !startingScans);
  const buys = BET_MODES.filter(({ startingScans }) => startingScans);
  const triggerPercent = (name) => (mathReport.modes[name].published.freeGameRate * 100).toFixed(2);
  const bubbles = [
    { x: 6, size: 9, delay: -7.2 },
    { x: 11, size: 5, delay: -2.8 },
    { x: 21, size: 7, delay: -8.1 },
    { x: 87, size: 10, delay: -5.1 },
    { x: 92, size: 6, delay: -1.3 },
    { x: 96, size: 8, delay: -10.4 },
  ];
  const guideCells = Array.from({ length: ROW_COUNT * COLUMN_COUNT }, (_, index) => index);
  // Background motion layers, positioned in % of the 1672x941 scene art (measured from the light
  // sources in the painting) inside a box that reproduces the backdrop's cover crop.
  const yardLamps = [
    { x: 9.3, y: 17, s: 9, d: -1.2, t: 5.3 }, { x: 9.3, y: 66.2, s: 8, d: -3.9, t: 6.1 },
    { x: 33.4, y: 69.4, s: 6.5, d: -2.2, t: 4.7 }, { x: 19.8, y: 20.5, s: 3.2, d: -.6, t: 3.9 },
    { x: 33.2, y: 14.3, s: 3.4, d: -2.8, t: 4.4 }, { x: 93.5, y: 23.5, s: 8, d: -4.4, t: 5.8 },
    { x: 92, y: 74, s: 9.5, d: -.3, t: 6.4 },
  ];
  const yardWindows = [
    { x: 25.8, y: 21.5, d: -1.4 }, { x: 30.7, y: 24.4, d: -3.1 }, { x: 32.3, y: 25.4, d: -.2 },
  ];
  const yardShafts = [
    { x: 47, w: 7, tilt: 17, t: 9.5, d: -2 }, { x: 55, w: 11, tilt: 9, t: 12, d: -6 },
    { x: 64, w: 6, tilt: 2, t: 8.2, d: -4 }, { x: 72, w: 9, tilt: -7, t: 10.6, d: -1 },
  ];
  const yardStreams = [{ x: 20.5, y: 42, d: -1 }, { x: 31, y: 62, d: -3.2 }, { x: 89.5, y: 36, d: -2.1 }, { x: 73, y: 82, d: -.4 }];
  const deepPorts = [
    { x: 18.2, y: 39.3, s: 6, d: -1 }, { x: 24, y: 38.8, s: 9, d: -2.6 }, { x: 28.9, y: 41.6, s: 4, d: -.4 },
    { x: 86.5, y: 48.2, s: 4, d: -3.1 }, { x: 90.1, y: 44.5, s: 7.5, d: -1.8 },
  ];
  const deepStrips = [
    { x: 14.4, y: 41.1 }, { x: 10, y: 50.8 }, { x: 23.3, y: 28.2 }, { x: 37.2, y: 55 }, { x: 44.9, y: 53.8 },
    { x: 51.8, y: 54.4 }, { x: 83.3, y: 55.5 }, { x: 83.8, y: 44.4 }, { x: 91.2, y: 32 },
  ];
  const deepShafts = [
    { x: 58, w: 6, tilt: 9, t: 9, d: -3 }, { x: 64.5, w: 9, tilt: 0, t: 11.5, d: -7 }, { x: 71, w: 6, tilt: -9, t: 8.6, d: -1 },
  ];
  const deepStreams = [{ x: 9.5, y: 40, d: -2.4 }, { x: 37, y: 30, d: -.8 }, { x: 78, y: 40, d: -3.6 }];
  const schools = [
    { y: 17, scale: 1, t: 54, d: -18, dir: 1 },
    { y: 31, scale: .62, t: 72, d: -50, dir: -1 },
  ];
  const fish = [[0, 0], [24, -9], [30, 10], [52, 1], [58, -15], [76, 12], [88, -4]];
  let interactive = $state(false);
  let actor = $state.raw(null);
  const standard = $derived(stateLayoutDerived.mainLayoutStandard());
  const portrait = $derived(standard.height > standard.width);
  const hudReserve = $derived(14 + standard.scale * (portrait ? 414 : 320));
  const betLevels = $derived(stateConfig.betAmountOptions);
  const betMenu = $derived(stateModal.modal?.name === 'betAmountMenu');
  const settingsMenu = $derived(stateModal.modal?.name === 'settings');
  const insufficient = $derived(stateModal.modal?.name === 'message');
  let splitModal = $state(null);
  $effect(() => { if (splitModal && !splitModal.open) splitModal.showModal(); });
  function handleKey(event) {
    if (event.key === 'Escape') eventEmitter.broadcast({ type: 'hotKey', key: 'Escape', action: 'keyDown' });
  }
  onMount(() => {
    const round = mountRoundScreen(art);
    actor = round;
    const boot = document.querySelector('#boot-screen');
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!boot) {
      document.body.removeAttribute('data-booting');
      interactive = true;
      return round.dispose;
    }
    boot.querySelectorAll('[data-boot="spins"]').forEach((node) => { node.textContent = String(BONUS_SCANS); });
    boot.querySelectorAll('[data-boot="max-factor"]').forEach((node) => { node.textContent = `×${MAX_FACTOR}`; });
    if (reduced) boot.querySelector('.boot-orbits')?.pauseAnimations?.();
    const progress = boot.querySelector('#boot-progress');
    const meter = boot.querySelector('.boot-meter');
    const percent = boot.querySelector('#boot-percent');
    const startButton = boot.querySelector('#boot-start');
    const textures = [
      ...symbols.flatMap(({ art }) => [`symbol-${art}`, `reel-trail-${art}`]),
      'salvage-yard', 'deep-chamber', 'laser-shrimp-wordmark',
      'pistol-assembly', 'arm-upper', 'arm-fore',
      'panel-console', 'panel-scan', 'panel-utility', 'panel-score', 'panel-free', 'panel-status',
      'emblem-score', 'emblem-bonus', 'emblem-haul',
      'fx-muzzle', 'fx-ring', 'fx-impact', 'fx-pressure-burst', 'fx-wild', 'fx-wild-overload',
    ];
    const urls = [captain, backpack, ...textures.map((name) => `${art}/${name}.webp`)];
    let active = true;
    let completed = 0;
    let shown = 0;
    let frame = 0;
    progress.max = urls.length;
    // The live backdrop sits under the start screen; once its image is decoded the static copy can go.
    const yard = new Image();
    yard.src = `${art}/salvage-yard.webp`;
    yard.decode().then(() => { if (active) boot.dataset.live = ''; }).catch(() => {});
    const loading = Promise.allSettled(urls.map(async (url) => {
      const image = new Image();
      image.src = url;
      try {
        await image.decode();
      } finally {
        if (active) progress.value = ++completed;
      }
    }));
    // The dial eases toward the decoded share instead of jumping file by file.
    const drawDial = () => {
      const target = completed / urls.length * 100;
      shown = reduced ? target : shown + (target - shown) * .14;
      if (target - shown < .4) shown = target;
      meter.style.setProperty('--charge', `${shown.toFixed(1)}%`);
      const nextPercent = `${Math.floor(shown)}%`;
      if (percent.textContent !== nextPercent) percent.textContent = nextPercent;
      if (active && boot.dataset.phase === 'loading') frame = requestAnimationFrame(drawDial);
    };
    frame = requestAnimationFrame(drawDial);

    function start() {
      if (!active || boot.dataset.phase !== 'ready') return;
      boot.dataset.phase = 'exit';
      round.start();
      const logo = boot.querySelector('.boot-logo');
      const mark = logo.querySelector('img');
      const target = document.querySelector('.wordmark img');
      document.body.removeAttribute('data-booting');
      if (reduced || !target) {
        boot.remove();
        interactive = true;
        return;
      }
      // Like the competitor, the splash logo travels into the in-game corner wordmark.
      const bob = getComputedStyle(mark).transform;
      logo.style.animation = 'none';
      mark.style.animation = 'none';
      const from = mark.getBoundingClientRect();
      const to = target.getBoundingClientRect();
      const container = logo.getBoundingClientRect();
      const dx = to.left + to.width / 2 - (from.left + from.width / 2);
      const dy = to.top + to.height / 2 - (from.top + from.height / 2);
      const scale = to.width / Math.max(1, from.width);
      logo.style.transformOrigin = `${from.left + from.width / 2 - container.left}px ${from.top + from.height / 2 - container.top}px`;
      document.body.dataset.logoHandoff = '';
      mark.animate([{ transform: bob }, { transform: 'none' }], { duration: 340, easing: 'ease-out' });
      const landing = logo.animate([
        { transform: 'none' },
        { transform: `translate(${dx * .53}px, ${dy * .52 - 18}px) scale(${(1 + scale) * .5})`, offset: .55 },
        { transform: `translate(${dx}px, ${dy}px) scale(${scale})` },
      ], { duration: 680, easing: 'cubic-bezier(.45,0,.2,1)', fill: 'forwards' });
      logo.querySelector('.boot-orbits').animate([{ opacity: 1 }, { opacity: 0 }], { duration: 300, fill: 'forwards' });
      landing.finished.catch(() => {}).then(() => {
        if (!active) return;
        delete document.body.dataset.logoHandoff;
        boot.remove();
        target.animate([
          { filter: 'brightness(1.18) drop-shadow(0 0 8px #a0ffe9c0)' },
          { filter: 'none' },
        ], { duration: 280, easing: 'ease-out' });
        interactive = true;
      });
    }
    const onKey = (event) => {
      if (event.repeat || (event.code !== 'Space' && event.key !== 'Enter')) return;
      if (boot.dataset.phase !== 'ready') return;
      event.preventDefault();
      event.stopPropagation();
      start();
    };

    let minimumTimer, deadlineTimer;
    const minimum = new Promise((resolve) => { minimumTimer = setTimeout(resolve, Math.max(0, 1600 - performance.now())); });
    const deadline = new Promise((resolve) => { deadlineTimer = setTimeout(resolve, 8500); });
    Promise.all([minimum, Promise.race([loading, deadline])]).then(() => {
      if (!active) return;
      clearTimeout(deadlineTimer);
      completed = urls.length;
      boot.dataset.phase = 'ready';
      cancelAnimationFrame(frame);
      meter.style.setProperty('--charge', '100%');
      percent.textContent = '100%';
      startButton.disabled = false;
      boot.addEventListener('click', start);
      window.addEventListener('keydown', onKey, true);
      startButton.focus({ preventScroll: true });
    });
    return () => {
      active = false;
      cancelAnimationFrame(frame);
      clearTimeout(minimumTimer);
      clearTimeout(deadlineTimer);
      delete document.body.dataset.logoHandoff;
      window.removeEventListener('keydown', onKey, true);
      boot.remove();
      round.dispose();
    };
  });
</script>

<svelte:head>
  <title>Laser Shrimp</title>
  <meta name="description" content="Six reels and twin blasters that upgrade symbols.">
  <link rel="icon" href={`${art}/emblem-score.webp`} type="image/webp">
  <link rel="stylesheet" href={`${art}/type.css`}>
</svelte:head>
<svelte:window onkeydown={handleKey} />

  <div class="ocean-backdrop" aria-hidden="true"
    style:--ocean-image={`url("${art}/salvage-yard.webp")`}
    style:--bonus-image={`url("${art}/deep-chamber.webp")`}>
    <div class="scene">
      <div class="scene-layer scene-main">
        {#each yardShafts as shaft}
          <i class="shaft" style:--x={`${shaft.x}%`} style:--w={`${shaft.w}%`} style:--tilt={`${shaft.tilt}deg`} style:--t={`${shaft.t}s`} style:--d={`${shaft.d}s`}></i>
        {/each}
        {#each schools as school}
          <svg class="school" class:leftward={school.dir < 0} viewBox="-10 -24 110 48" style:--y={`${school.y}%`} style:--k={school.scale} style:--t={`${school.t}s`} style:--d={`${school.d}s`} style:--dir={school.dir}>
            {#each fish as [x, y], index}
              <g transform={`translate(${x} ${y}) scale(${1 - index % 3 * .14})`}>
                <path d="M0 0c4-4 10-5 15-3l5-4v14l-5-4c-5 2-11 1-15-3z" class="fish" style:--f={`${-index * .37}s`} />
              </g>
            {/each}
          </svg>
        {/each}
        {#each yardLamps as lamp}
          <i class="lamp" style:--x={`${lamp.x}%`} style:--y={`${lamp.y}%`} style:--s={`${lamp.s}%`} style:--t={`${lamp.t}s`} style:--d={`${lamp.d}s`}></i>
        {/each}
        {#each yardWindows as glass}
          <i class="lamp window" style:--x={`${glass.x}%`} style:--y={`${glass.y}%`} style:--s="2.6%" style:--t="7s" style:--d={`${glass.d}s`}></i>
        {/each}
        {#each yardStreams as stream}
          <span class="stream" style:--x={`${stream.x}%`} style:--y={`${stream.y}%`} style:--d={`${stream.d}s`}><i></i><i></i><i></i><i></i></span>
        {/each}
        <span class="caustics deck"><i></i></span>
      </div>
      <div class="scene-layer scene-free">
        {#each deepShafts as shaft}
          <i class="shaft cool" style:--x={`${shaft.x}%`} style:--w={`${shaft.w}%`} style:--tilt={`${shaft.tilt}deg`} style:--t={`${shaft.t}s`} style:--d={`${shaft.d}s`}></i>
        {/each}
        {#each deepPorts as port}
          <i class="lamp port" style:--x={`${port.x}%`} style:--y={`${port.y}%`} style:--s={`${port.s}%`} style:--t="4.6s" style:--d={`${port.d}s`}></i>
        {/each}
        {#each deepStrips as strip, index}
          <i class="strip" style:--x={`${strip.x}%`} style:--y={`${strip.y}%`} style:--d={`${index * .32}s`}></i>
        {/each}
        {#each deepStreams as stream}
          <span class="stream" style:--x={`${stream.x}%`} style:--y={`${stream.y}%`} style:--d={`${stream.d}s`}><i></i><i></i><i></i><i></i></span>
        {/each}
        <span class="caustics floor"><i></i></span>
      </div>
    </div>
    <div class="water-bubbles">
      {#each bubbles as bubble}
        <i style:--bubble-x={`${bubble.x}%`} style:--bubble-size={`${bubble.size}px`} style:--bubble-delay={`${bubble.delay}s`}></i>
      {/each}
    </div>
    <div class="deep-currents"><i></i><i></i></div>
  </div>
  <main class="game" aria-label="Laser Shrimp" inert={!interactive} style:--hud-reserve={`${hudReserve}px`}
    style:--hud-floor={`${standard.scale * (portrait ? 24 : 18)}px`} style:--hud-win-height={`${standard.scale * (portrait ? 110 : 96)}px`}
    style:--utility-surface={texture('panel-utility')}
    style:--console-surface={texture('panel-console')}
    style:--pistol-surface={texture('pistol-assembly')}
    style:--scan-surface={texture('panel-scan')}
    style:--status-surface={texture('panel-status')}
    style:--score-surface={texture('panel-score')}
    style:--free-surface={texture('panel-free')}
    style:--upper-art={texture('arm-upper')}
    style:--fore-art={texture('arm-fore')}>
    <header class="masthead">
      <h1 class="wordmark" style:--wordmark={texture('laser-shrimp-wordmark')}>
        <svg class="mark-orbit" viewBox="0 0 400 200" aria-hidden="true">
          <path id="mark-orbit-path" d="M24 100a176 62 0 1 1 352 0a176 62 0 1 1 -352 0" fill="none" transform="rotate(10 200 100)"/>
          <ellipse cx="200" cy="100" rx="176" ry="62" transform="rotate(10 200 100)"/>
          <circle r="6"><animateMotion dur="9s" repeatCount="indefinite"><mpath href="#mark-orbit-path"/></animateMotion></circle>
          <circle class="warm" r="4.5"><animateMotion dur="9s" begin="-4.5s" repeatCount="indefinite"><mpath href="#mark-orbit-path"/></animateMotion></circle>
        </svg>
        <img src={`${art}/laser-shrimp-wordmark.webp`} alt="Laser Shrimp">
      </h1>
    </header>

    <section class="stage" aria-label="Salvage deck">
      <div class="operator" aria-hidden="true">
        <div class="operator-ring"></div>
        <div class="figure">
          <div class="rig">
            <div class="actor-lower">
              <div class="actor-stance">
                <div class="actor-hips">
                  <img class="robot actor-body" src={captain} alt="" draggable="false">
                </div>
                <img class="robot actor-knee knee-near" src={captain} alt="" draggable="false">
                <img class="robot actor-knee knee-far" src={captain} alt="" draggable="false">
              </div>
              <img class="robot actor-foot foot-near" src={captain} alt="" draggable="false">
              <img class="robot actor-foot foot-far" src={captain} alt="" draggable="false">
            </div>
            <div class="actor-action">
              <div class="actor-breath">
                <div class="limb limb-far"></div>
                <img class="actor-tank" src={backpack} alt="" draggable="false">
                <img class="robot actor-pack" src={captain} alt="" draggable="false">
              </div>
              <div class="actor-waist">
                <img class="robot" src={captain} alt="" draggable="false">
              </div>
              <div class="actor-upper">
                <img class="robot actor-body" src={captain} alt="" draggable="false">
              </div>
              <div class="actor-breath">
                <div class="actor-head">
                  <div class="head-breath">
                    <img class="robot" src={captain} alt="" draggable="false">
                    <i class="eyelid eyelid-near"></i><i class="eyelid eyelid-far"></i>
                  </div>
                </div>
                <div class="limb limb-near"></div>
              </div>
            </div>
          </div>
        </div>
      </div>
      <div class="machine pressure-housing">
        <div class="pressure-lock pressure-lock-left" aria-hidden="true"><i></i><i></i></div>
        <div class="pressure-lock pressure-lock-right" aria-hidden="true"><i></i><i></i></div>
        <div class="machine-bar">
          <div id="machine-name" class="machine-name">Sonar Grid</div>
          <div class="machine-state">
            <span id="phase" role="status">Ready</span>
            <button id="stake-retry" class="utility" type="button" hidden>Retry</button>
            <div class="power" aria-hidden="true"><i></i><i></i><i></i></div>
          </div>
        </div>
        <div id="board" class="board" role="group" aria-label="Six reels with four rows"></div>
        <div class="machine-rail" aria-hidden="true"><i></i><i></i><i></i></div>
        <div id="reward" class="reward" data-kind="score" aria-hidden="true" hidden>
          <div class="reward-stamp">
            <img id="reward-emblem" class="reward-emblem" src={`${art}/emblem-score.webp`} alt="" draggable="false">
            <div class="reward-copy">
              <span id="reward-title">Salvage</span>
              <div class="reward-amount">
                <strong id="reward-number">+0</strong>
                <small id="reward-unit">pts</small>
              </div>
            </div>
          </div>
        </div>
      </div>
      <div class="dive-wash" id="dive-wash" aria-hidden="true" hidden></div>
      <div class="stage-halation" aria-hidden="true"><i></i><i></i></div>
      <canvas id="effects" class="effects" aria-hidden="true"></canvas>
    </section>

    <section class="console account-anchors" aria-hidden="true" inert>
      <span class="console-trace" aria-hidden="true"></span>
      <span class="bank-impact" aria-hidden="true"></span>
      <div class="readouts">
        <div><span>Win</span><strong id="last-score">0</strong></div>
        <div><span>Total</span><strong id="total-score">0</strong></div>
      </div>
    </section>
    <div id="feature-readout" class="feature-status" hidden>
      <span><strong id="feature-left">0</strong> Free Spins Left</span>
      <span class="beacon-readout"><img src={`${art}/symbol-beacon.webp`} alt=""><span id="beacon-meter">Beacons 0/3</span></span>
      <span>Subtotal <b id="feature-score">0</b></span>
    </div>
  </main>

  <div class="split-hud" class:entered={interactive} data-ui-bar="v4">
    <App>
      {#if interactive}
        <UI>
          {#snippet gameName()}{/snippet}
          {#snippet logo()}{/snippet}
        </UI>
      {/if}
    </App>
  </div>
  {#if interactive && actor}<EnableGameActor {actor} />{/if}

  {#if betMenu || settingsMenu || insufficient}
    <dialog bind:this={splitModal} onclose={() => { stateModal.modal = null; }} class="console-dialog split-modal" aria-label={betMenu ? 'Bet amounts' : settingsMenu ? 'Settings' : 'Insufficient balance'}
      style:--console-surface={texture('panel-console')} style:--utility-surface={texture('panel-utility')}>
      <header class="dialog-heading">
        <h2>{betMenu ? 'Bet Amount' : settingsMenu ? 'Settings' : 'Insufficient Balance'}</h2>
        <button class="utility dialog-close" type="button" aria-label="Close" onclick={() => { stateModal.modal = null; }}>×</button>
      </header>
      {#if betMenu}
        <div class="split-bet-levels">
          {#each betLevels as amount (amount)}
            <button class="utility" type="button" aria-pressed={stateBet.betAmount === amount}
              onclick={() => { stateBetDerived.setBetAmount(amount); stateModal.modal = null; }}>{amount} {stateBet.currency}</button>
          {/each}
        </div>
      {:else if settingsMenu}
        <label>Sound <input type="range" min="0" max="100" bind:value={stateSound.volumeValueSoundEffect}></label>
        <label>Music <input type="range" min="0" max="100" bind:value={stateSound.volumeValueMusic}></label>
      {/if}
    </dialog>
  {/if}

  <template id="arm-template">
    <i class="shoulder-origin"></i>
    <div class="arm-upper">
      <div class="arm-fore">
        <i class="fore-axis"></i>
        <div class="wrist">
          <div class="emitter">
            <img class="pistol-art" src={`${art}/pistol-assembly.webp`} alt="" draggable="false">
            <i class="barrel-axis"></i>
            <div class="muzzle"></div>
          </div>
        </div>
      </div>
    </div>
  </template>

  <dialog id="mode-menu" class="console-dialog" aria-labelledby="mode-title"
    style:--utility-surface={texture('panel-utility')} style:--console-surface={texture('panel-console')}>
    <header class="dialog-heading">
      <h2 id="mode-title">Modes</h2>
      <form method="dialog"><button type="submit" class="utility dialog-close" aria-label="Close Modes">×</button></form>
    </header>
    <p class="mode-note">Your selected mode sets the cost per spin. Choose Standard to deactivate.</p>
    <div class="activation-grid">
      {#each activations as mode (mode.name)}
        <button class="activation-card" type="button" data-mode-choice={mode.name} aria-pressed="false">
          <span class="activation-art" aria-hidden="true">
            <span class="sonar-ring"></span>
            <img src={`${art}/symbol-beacon.webp`} alt="">
          </span>
          <span class="activation-body">
            <span class="activation-name">{mode.label}</span>
            <span class="activation-cost"><strong>{mode.cost}×</strong> per spin</span>
            <span class="activation-rate">Free Spins chance <strong>{triggerPercent(mode.name)}%</strong></span>
            <span class="activation-action"><span class="mode-idle-label">Activate</span><span class="mode-active-label">Active</span></span>
          </span>
        </button>
      {/each}
    </div>
    <div class="mode-secondary">
      <button class="utility" type="button" data-mode-choice="base" aria-pressed="true">Standard · 1×</button>
      {#each buys as mode (mode.name)}
        <button class="utility" type="button" data-mode-choice={mode.name} aria-pressed="false">{mode.label} · {mode.cost}×</button>
      {/each}
    </div>
    <BuyMenuBetPill />
  </dialog>

  <dialog id="confirm-mode" class="console-dialog" aria-labelledby="confirm-mode-title"
    style:--utility-surface={texture('panel-utility')} style:--console-surface={texture('panel-console')}>
    <header class="dialog-heading"><h2 id="confirm-mode-title">Confirm Feature</h2></header>
    <p id="confirm-mode-cost"></p>
    <form method="dialog" class="mode-secondary">
      <button class="utility" value="cancel">Cancel</button>
      <button class="utility" value="play">Play Feature</button>
    </form>
  </dialog>

  <dialog id="help" class="console-dialog" aria-labelledby="rules-title"
    style:--utility-surface={texture('panel-utility')} style:--console-surface={texture('panel-console')}>
    <header class="dialog-heading">
      <h2 id="rules-title">Field Guide</h2>
      <form method="dialog"><button type="submit" class="utility dialog-close" aria-label="Close Field Guide">×</button></form>
    </header>
    <dl class="guide-stats">
      <div><dt>Paylines</dt><dd>{paylines.length}</dd></div>
      <div><dt>Free Spins</dt><dd>{BONUS_SCANS}</dd></div>
      <div><dt>Max Win</dt><dd>{MAX_WIN_MULTIPLIER.toLocaleString('en-US')}×</dd></div>
    </dl>
    <div class="guide-rules">
      <section>
        <img src={`${art}/symbol-crystal.webp`} alt="">
        <div><h3>Paylines</h3><p>Match 3 or more symbols from the leftmost reel. Wilds substitute for paying symbols. Multipliers on the same line add up.</p></div>
      </section>
      <section>
        <img src={`${art}/symbol-energy.webp`} alt="">
        <div><h3>Twin Blasters</h3><p>One Energy Cell fires two shots. Two or more add a third shot at the first target.</p>
          <div class="guide-hit"><span>First Hit <b>×2</b></span><span>Second Hit <b>×4 Wild</b></span></div>
        </div>
      </section>
      <section>
        <img src={`${art}/symbol-beacon.webp`} alt="">
        <div><h3>Free Spins</h3><p>Four Beacons award 7 Free Spins. Every spin fires and up to 3 Wilds stay locked. Collect 3 more Beacons for 2 extra spins.</p></div>
      </section>
    </div>
    <details>
      <summary>More Rules</summary>
      <p>Matches of 3 to 6 pay 1×, 2×, 4× or 8× the base score. Lines start at ×1. Further hits can upgrade Wilds to ×8 or ×{MAX_FACTOR}.</p>
      <p>The 5× and 10× modes make Free Spins more likely. The 200× and 300× modes start with 12 and 16 Free Spins, respectively. The first three spins prioritize repeat hits to lock Wilds.</p>
      <p>{POINTS_PER_BET} points equal 1×. The round ends at {MAX_WIN_POINTS.toLocaleString('en-US')} points.</p>
    </details>
    <details>
      <summary>Symbols and Base Scores</summary>
      <p class="symbol-guide-note">Tap a symbol to preview its hit animation.</p>
      <ul class="symbol-guide">
        {#each symbols as symbol (symbol.art)}
          <li><button class="guide-item" type="button" data-preview-symbol={symbol.art}>
            <img src={`${art}/symbol-${symbol.art}.webp`} alt="" loading="lazy">
            <span><strong>{symbol.name}</strong><small>{symbol.value ? `${symbol.value} base points` : symbol.effect}</small></span>
          </button></li>
        {/each}
      </ul>
    </details>
    <details>
      <summary>36 Paylines</summary>
      <ol class="line-guide">
        {#each paylines as rows, index}
          <li aria-label={`Payline ${index + 1}, rows ${rows.map((row) => row + 1).join(', ')} from left to right`}>
            <span class="guide-number" aria-hidden="true">{index + 1}</span>
            <span class="guide-grid" aria-hidden="true">
              {#each guideCells as gridIndex}
                <i class:guide-on={rows[gridIndex % COLUMN_COUNT] === Math.floor(gridIndex / COLUMN_COUNT)}></i>
              {/each}
            </span>
          </li>
        {/each}
      </ol>
    </details>
  </dialog>

