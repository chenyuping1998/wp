import {
  BEACON_SYMBOL, COLUMN_COUNT, ENERGY_SYMBOL, ROW_COUNT, WILD_SYMBOL,
  restingBoard, rollSymbol, symbols,
} from './round.js';
import { prepareBet } from './math-round.js';
import { BET_MODES, MAX_WIN_POINTS, POINTS_PER_BET } from './math-config.js';
import { createStakeSession, readStakeBook, WALLET_SCALE } from './stake-round.js';
import replayCases from './math-replays.generated.json';
import symbolMotion from './symbol-hit.generated.json';
import { createSound } from './sound.js';
import { stateBet, stateConfig, stateModal, stateReplay, stateUi } from 'state-shared';
import { eventEmitter } from './eventEmitter';
import { stateXstate } from './stateXstate';
import { drawSymbolWake } from './symbol-effects.js';
import { drawShotParticles } from './shot-particles.js';
import { drawEmitterHalation, drawGateRipple } from './ink-optics.js';
import beamStripUrl from './fx-effekseer-beam.webp?inline';
import beamAccentsUrl from './fx-effekseer-accents.webp?inline';

const symbolHitStrength = {
  crystal: 1.64, coil: 1.56, shell: 1.53, capsule: 1.62,
  coral: 1.66, energy: 1.58, beacon: 1.60, wild: 1.62,
};
const reelEntry = .30;

export function mountRoundScreen(artRoot) {
  const game = document.querySelector('.game');
  const scene = document.querySelector('.ocean-backdrop');
  const stage = document.querySelector('.stage');
  const board = document.querySelector('#board');
  const phase = document.querySelector('#phase');
  const machineName = document.querySelector('#machine-name');
  const machineRail = document.querySelector('.machine-rail');
  const energy = [...document.querySelectorAll('.power i')];
  const rig = document.querySelector('.rig');
  const actorAction = rig.querySelector('.actor-action');
  const breathingLayers = [...rig.querySelectorAll('.actor-breath')];
  const stance = rig.querySelector('.actor-stance');
  const legs = ['near', 'far'].map((side) => ({
    knee: stance.querySelector(`.knee-${side}`),
    foot: rig.querySelector(`.foot-${side}`),
  }));
  const head = document.querySelector('.actor-head');
  const eyelids = [...head.querySelectorAll('.eyelid')];
  const bracedBreath = [
    ...breathingLayers.map((layer) => [layer, 'translate(.63%, -1.85%) rotate(-.95deg) scale(1.011)']),
    [rig.querySelector('.actor-upper .robot'), 'scale(1.055, 1.079)'],
    [rig.querySelector('.head-breath'), 'translateY(-.33%) rotate(-.78deg)'],
    [stance.querySelector('.actor-hips .robot'), 'scaleY(.993)'],
    [legs[0].knee, 'translateY(.32%) rotate(-.8deg) scaleY(.969)'],
    [legs[1].knee, 'translateY(.27%) rotate(.82deg) scaleY(.975)'],
    [legs[0].foot, 'rotate(0)'],
    [legs[1].foot, 'rotate(0)'],
  ];
  const armTemplate = document.querySelector('#arm-template');
  const arms = ['near', 'far'].map((side) => {
    const node = document.querySelector(`.limb-${side}`);
    node.append(armTemplate.content.cloneNode(true));
    return {
      node,
      breathLayer: node.closest('.actor-breath'),
      shoulder: node.querySelector('.shoulder-origin'),
      upper: node.querySelector('.arm-upper'),
      fore: node.querySelector('.arm-fore'),
      foreAxis: node.querySelector('.fore-axis'),
      wrist: node.querySelector('.wrist'),
      emitter: node.querySelector('.emitter'),
      muzzle: node.querySelector('.muzzle'),
      bend: side === 'near' ? [.67, -1.32] : [-.68, 1.24],
      compactBend: side === 'near' ? [1.04, -2.12] : [-1.03, 1.94],
    };
  });
  const retry = document.querySelector('#stake-retry');
  const consoleBar = document.querySelector('.account-anchors');
  const consoleTrace = consoleBar.querySelector('.console-trace');
  const bankImpact = consoleBar.querySelector('.bank-impact');
  const confirmMode = document.querySelector('#confirm-mode');
  const modeMenu = document.querySelector('#mode-menu');
  const modeChoices = [...modeMenu.querySelectorAll('[data-mode-choice]')];
  const help = document.querySelector('#help');
  const reward = document.querySelector('#reward');
  const rewardStamp = reward.querySelector('.reward-stamp');
  const rewardTitle = document.querySelector('#reward-title');
  const rewardNumber = document.querySelector('#reward-number');
  const rewardUnit = document.querySelector('#reward-unit');
  const rewardEmblem = document.querySelector('#reward-emblem');
  const diveWash = document.querySelector('#dive-wash');
  const lastScore = document.querySelector('#last-score');
  const totalScore = document.querySelector('#total-score');
  const featureReadout = document.querySelector('#feature-readout');
  const featureScore = document.querySelector('#feature-score');
  const featureLeft = document.querySelector('#feature-left');
  const beaconMeter = document.querySelector('#beacon-meter');
  const effects = document.querySelector('#effects');
  const fx = effects.getContext('2d');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const numbers = new Intl.NumberFormat('en-US', { maximumFractionDigits: 6 });
  const points = { format: (score) => numbers.format(
    stakeCurrency && wager ? score * wager / WALLET_SCALE / POINTS_PER_BET : score,
  ) };
  const scoreUnit = () => stakeCurrency && wager ? stakeCurrency : 'pts';
  const columns = [];
  const cells = [];
  const sfx = createSound(artRoot);
  const audioWarmup = setTimeout(sfx.prepare, 0);
  const params = new URLSearchParams(location.search);
  const stake = createStakeSession(params);
  const replayName = params.get('replay');
  let replayBook = !stake && Object.hasOwn(replayCases, replayName) ? replayCases[replayName] : null;
  const isReplay = Boolean(replayBook || stake?.replay);
  const replayMode = BET_MODES.find(({ name }) => name === replayBook?.mode) ?? BET_MODES[0];
  let mode = replayBook ? replayMode : BET_MODES[0];
  let showIntro = !replayBook;
  let pendingSpins = [];
  let stakeCurrency = '';
  let wager = 0;
  let balance = 0;
  let jurisdiction = {};
  let connected = false;
  let walletRound = false;
  let roundStarted = 0;
  let fastReels = false;
  let autoRunning = false;
  let buyChoice;
  stateXstate.value = 'rendering';
  stateReplay.enabled = isReplay;
  stateReplay.running = false;
  stateBet.winBookEventAmount = 0;
  stateBet.wageredBetAmount = stake ? 1 : POINTS_PER_BET;
  stateBet.balanceAmount = stake ? 0 : 1000;
  if (!stake && !isReplay) stateConfig.betAmountOptions = [.2, .5, 1, 2, 5, 10];
  if (isReplay) {
    phase.textContent = replayBook ? `Replay · #${replayBook.id}` : 'Stake Replay';
  }
  let total = 0;
  let isPlaying = false;
  let bonus = null;
  let bonusTotal = 0;
  let glance;
  let glanceTimer;
  let readoutReaction;
  let connecting;
  const listeners = new AbortController();
  // Big / Super / Mega: the card escalates while it counts, as in the competitor's big-win sequence.
  const winTiers = [
    { at: 600, title: 'Big Win' },
    { at: 1500, title: 'Super Win' },
    { at: 3000, title: 'Mega Win' },
  ];
  sfx.music('main');

  const symbolArt = symbols.map(({ art }) => loadTexture(`symbol-${art}`).src);
  const reelTrails = symbols.map(({ art }) => loadTexture(`reel-trail-${art}`).src);
  const rewardArt = {
    score: loadTexture('emblem-score'),
    bonus: loadTexture('emblem-bonus'),
    haul: loadTexture('emblem-haul'),
  };
  const beamStrip = new Image();
  beamStrip.src = beamStripUrl;
  const beamAccents = new Image();
  beamAccents.src = beamAccentsUrl;
  const textures = {
    muzzle: loadTexture('fx-muzzle'),
    contact: loadTexture('fx-impact'),
    ring: loadTexture('fx-ring'),
    pressure: loadTexture('fx-pressure-burst'),
    wild: loadTexture('fx-wild'),
    wildOverload: loadTexture('fx-wild-overload'),
    beamStrip,
  };
  const pulseColors = ['#6cffe3', '#7fd4ff', '#ffd17b'];
  const beamDuration = 482;
  const beamCollapse = 342;
  const tallyDuration = 910;
  const wildTallyDuration = 960;
  const wildTallyRead = 205;
  const wildAftershockDelay = 86;
  const firstChargeTime = 410;
  const nextChargeTime = 380;
  const shotInterval = 2200;

  function loadTexture(name) {
    const texture = new Image();
    texture.src = `${artRoot}/${name}.webp`;
    return texture;
  }

  function polygon(ctx, coords, fill, stroke = '#081623', width = 5) {
    ctx.beginPath();
    coords.forEach(([x, y], index) => index === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y));
    ctx.closePath();
    ctx.fillStyle = fill;
    ctx.fill();
    if (stroke) {
      ctx.strokeStyle = stroke;
      ctx.lineWidth = width;
      ctx.stroke();
    }
  }

  function oval(ctx, x, y, rx, ry, angle, fill, stroke, width = 3) {
    ctx.beginPath();
    ctx.ellipse(x, y, rx, ry, angle, 0, Math.PI * 2);
    if (fill) {
      ctx.fillStyle = fill;
      ctx.fill();
    }
    if (stroke) {
      ctx.lineWidth = width;
      ctx.strokeStyle = stroke;
      ctx.stroke();
    }
  }

  function segment(ctx, knots, color, width) {
    ctx.beginPath();
    knots.forEach(([x, y], index) => index === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y));
    ctx.lineWidth = width;
    ctx.strokeStyle = color;
    ctx.stroke();
  }

  function updateCellLabel(cell) {
    const { name, value } = symbols[cell.symbol];
    const score = value ? `, ${value} base points` : '';
    const charge = cell.multiplier > 1 ? `, ×${cell.multiplier} multiplier` : '';
    const lock = cell.node.hasAttribute('data-locked') ? ', locked between spins' : '';
    cell.node.setAttribute('aria-label', name + score + charge + lock);
  }

  function setSymbol(cell, symbol) {
    cell.symbol = symbol;
    cell.picture.src = symbolArt[symbol];
    cell.base.textContent = symbols[symbol].value;
    cell.node.dataset.symbol = symbol;
    cell.node.toggleAttribute('data-special', symbols[symbol].value === 0);
    cell.node.toggleAttribute('data-wild', symbol === WILD_SYMBOL);
    cell.node.toggleAttribute('data-beacon', symbol === BEACON_SYMBOL);
    updateCellLabel(cell);
  }

  function setMultiplier(cell, multiplier) {
    cell.multiplier = multiplier;
    cell.factor.hidden = multiplier === 1;
    cell.factor.textContent = multiplier > 1 ? `×${multiplier}` : '';
    if (multiplier > 1) cell.node.dataset.factor = multiplier;
    else delete cell.node.dataset.factor;
    updateCellLabel(cell);
  }

  function setLocked(cell, locked) {
    cell.node.toggleAttribute('data-locked', locked);
    cell.lock.hidden = !locked;
    updateCellLabel(cell);
  }

  for (let columnIndex = 0; columnIndex < COLUMN_COUNT; columnIndex++) {
    const column = document.createElement('div');
    column.className = 'column';
    const columnCells = [];
    for (let rowIndex = 0; rowIndex < ROW_COUNT; rowIndex++) {
      const node = document.createElement('div');
      node.className = 'cell';
      node.style.setProperty('--idle-phase', (columnIndex * .167 + rowIndex * .39) % 1);
      node.setAttribute('role', 'img');
      const art = document.createElement('div');
      art.className = 'reel-art';
      const picture = document.createElement('img');
      picture.alt = '';
      picture.draggable = false;
      art.append(picture);
      const wake = document.createElement('span');
      wake.className = 'reel-wake';
      wake.setAttribute('aria-hidden', 'true');
      const base = document.createElement('span');
      base.className = 'base';
      base.setAttribute('aria-hidden', 'true');
      const factor = document.createElement('span');
      factor.className = 'factor';
      factor.setAttribute('aria-hidden', 'true');
      factor.hidden = true;
      const fly = document.createElement('span');
      fly.className = 'multiplier-fly';
      fly.setAttribute('aria-hidden', 'true');
      fly.hidden = true;
      const lock = document.createElement('span');
      lock.className = 'lock-marker';
      lock.setAttribute('aria-hidden', 'true');
      lock.hidden = true;
      node.append(wake, art, base, factor, fly, lock);
      const cell = { node, art, picture, wake, base, factor, fly, lock, multiplier: 1 };
      setSymbol(cell, restingBoard[cells.length]);
      cells.push(cell);
      columnCells.push(cell);
      column.append(node);
    }
    const viewport = document.createElement('div');
    viewport.className = 'reel-window';
    viewport.setAttribute('aria-hidden', 'true');
    const band = document.createElement('div');
    band.className = 'reel-band';
    const slots = Array.from({ length: ROW_COUNT + 2 }, () => {
      const slot = document.createElement('div');
      slot.className = 'reel-slot';
      const art = document.createElement('div');
      art.className = 'reel-art';
      const image = document.createElement('img');
      image.alt = '';
      art.append(image);
      slot.append(art);
      band.append(slot);
      return { art, image };
    });
    viewport.append(band);
    const clutch = document.createElement('span');
    clutch.className = 'reel-clutch';
    clutch.setAttribute('aria-hidden', 'true');
    column.append(viewport, clutch);
    board.append(column);
    columns.push({ node: column, cells: columnCells, band, slots, clutch });
  }

  const wait = (ms) => new Promise((resolve) => setTimeout(resolve, reducedMotion.matches ? Math.min(35, ms) : ms));
  const animate = (node, keyframes, options) => reducedMotion.matches ? null : node.animate(keyframes, options);

  function braceBreath(chargeTime) {
    if (reducedMotion.matches) return [];
    // Preserve the idle phase underneath the firing pose so recovery returns to the same frame.
    stage.dataset.breathHold = '';
    const idle = bracedBreath.map(([node]) => getComputedStyle(node).transform);
    return bracedBreath.map(([node, transform], index) => ({
      node,
      idle: idle[index],
      hold: animate(node, [{ transform: idle[index] }, { transform }], {
        duration: chargeTime * .5, easing: 'cubic-bezier(.2,.67,.27,1)', fill: 'forwards',
      }),
    }));
  }

  function releaseBreath(breath) {
    if (!breath.length) return;
    const releases = breath.map(({ node, idle }) => animate(node, [
      { transform: getComputedStyle(node).transform }, { transform: idle },
    ], { duration: 350, easing: 'cubic-bezier(.34,.12,.37,1)', fill: 'both' })).filter(Boolean);
    breath.forEach(({ hold }) => hold?.cancel());
    return Promise.allSettled(releases.map((release) => release.finished)).then(() => {
      releases.forEach((release) => release.cancel());
      delete stage.dataset.breathHold;
    });
  }

  function showBonus(fade) {
    stateUi.freeSpinCounterShow = Boolean(bonus);
    game.toggleAttribute('data-bonus', Boolean(bonus));
    scene.toggleAttribute('data-free', Boolean(bonus));
    machineName.textContent = bonus ? (mode.startingScans ? mode.label : 'Deep Salvage') : 'Sonar Grid';
    featureReadout.hidden = bonus === null;
    featureLeft.textContent = String(bonus?.remaining ?? 0);
    beaconMeter.textContent = `Beacons ${bonus?.beacons ?? 0}/3`;
    sfx.music(bonus ? 'free' : 'main', fade);
  }

  // Character acting between shots: a ready dip on spin, a glance at the board while idle,
  // a nod for small wins and both pistols raised for big wins and the free-game trigger.
  function poseArmAt(arm, degrees) {
    const [bend, fore] = matchMedia('(max-width: 690px)').matches ? arm.compactBend : arm.bend;
    const aim = degrees * Math.PI / 180;
    arm.node.style.setProperty('--upper', `${aim + bend}rad`);
    arm.node.style.setProperty('--fore', `${fore}rad`);
    arm.node.style.setProperty('--wrist', `${-bend - fore}rad`);
  }

  function shiftFooting(lead, force, peak, duration) {
    legs.forEach(({ knee, foot }, index) => {
      const front = index === lead;
      const direction = index === 0 ? -1 : 1;
      const bend = force * (front ? 1 : .44);
      const toePivot = force * (front ? .6 : 3.8) * direction;
      // Keep the stance and paused breathing pose underneath each local joint accent.
      const options = { duration, composite: 'add' };
      animate(knee, [
        { transform: 'none', easing: 'ease-out' },
        { transform: `translateY(${bend * .42}%) rotate(${bend * direction * 2.1}deg) scaleY(${1 - bend * .037})`,
          offset: peak, easing: 'ease-out' },
        { transform: `rotate(${-bend * direction * .6}deg) scaleY(${1 + bend * .008})`, offset: .70, easing: 'ease-in-out' },
        { transform: 'none' },
      ], options);
      animate(foot, [
        { transform: 'none', easing: 'ease-out' },
        { transform: `rotate(${toePivot}deg)`, offset: peak + .09, easing: 'ease-in-out' },
        { transform: `rotate(${-toePivot * .13}deg)`, offset: .75, easing: 'ease-out' },
        { transform: 'none' },
      ], options);
    });
  }

  function readyForSpin() {
    const headStart = getComputedStyle(head).transform;
    const bodyStart = getComputedStyle(actorAction).transform;
    glance?.cancel();
    const scale = Math.min(1, rig.clientWidth / 272);
    shiftFooting(0, .92, .34, 560);
    animate(actorAction, [
      { transform: bodyStart, easing: 'cubic-bezier(.3,.6,.3,1)' },
      { transform: `translate(${4 * scale}px,${7 * scale}px) rotate(3.2deg) scale(1.016,.976)`,
        offset: .34, easing: 'ease-in-out' },
      { transform: `translate(${-1.2 * scale}px,${-1.5 * scale}px) rotate(-.85deg)`, offset: .72 },
      { transform: 'translate(0,0) rotate(0)' },
    ], { duration: 560 });
    animate(head, [
      { transform: headStart },
      { transform: `translate(${2 * scale}px,${2 * scale}px) rotate(5deg)`, offset: .4, easing: 'ease-out' },
      { transform: 'rotate(0)' },
    ], { duration: 640, easing: 'ease-in-out' });
  }

  function scheduleGlance() {
    clearTimeout(glanceTimer);
    glanceTimer = setTimeout(() => {
      if (!isPlaying && !document.hidden && !help.open && !modeMenu.open) {
        glance = animate(head, [
          { transform: 'rotate(0)' },
          { transform: 'translate(1.5px,1px) rotate(4.2deg)', offset: .2, easing: 'cubic-bezier(.3,.6,.3,1)' },
          { transform: 'translate(1.5px,1px) rotate(4.2deg)', offset: .58 },
          { transform: 'translate(-.6px,0) rotate(-1.4deg)', offset: .8, easing: 'ease-in-out' },
          { transform: 'rotate(0)' },
        ], { duration: 2400, easing: 'ease-in-out' });
      }
      scheduleGlance();
    }, 9000 + Math.random() * 6000);
  }

  function nod() {
    const scale = Math.min(1, rig.clientWidth / 272);
    shiftFooting(1, .58, .28, 640);
    animate(head, [
      { transform: 'rotate(0)' },
      { transform: `translateY(${4 * scale}px) rotate(7.6deg)`, offset: .26, easing: 'ease-out' },
      { transform: `translateY(${-2 * scale}px) rotate(-3.1deg)`, offset: .58, easing: 'ease-in-out' },
      { transform: 'rotate(0)' },
    ], { duration: 640 });
    animate(arms[0].upper, [
      { transform: 'none' },
      { transform: 'rotate(-5.3deg)', offset: .44, easing: 'ease-out' },
      { transform: 'rotate(1.15deg)', offset: .75, easing: 'ease-out' },
      { transform: 'none' },
    ], { duration: 640, composite: 'add' });
    animate(actorAction, [
      { transform: 'translate(0,0)' },
      { transform: 'translate(1px,3px) scale(1.01,.985)', offset: .3, easing: 'ease-out' },
      { transform: 'translate(0,-2px)', offset: .62 },
      { transform: 'translate(0,0)' },
    ], { duration: 640 });
  }

  function clearReadoutReaction() {
    const previous = readoutReaction;
    readoutReaction = null;
    previous?.forEach((motion) => motion.cancel());
    delete stage.dataset.readout;
  }

  function reactToReadout(kind) {
    if (reducedMotion.matches) return;
    clearReadoutReaction();
    const compact = Math.min(1, rig.clientWidth / 272);
    const poses = {
      signal: { length: 510, x: 6, y: -3, body: 3.2, head: 8, eyes: .33, knee: .977 },
      gate: { length: 410, x: 3, y: 4.5, body: -2.4, head: -7, eyes: .49, knee: .965 },
      empty: { length: 340, x: -3, y: 5, body: -3, head: -9, eyes: .87, knee: .96 },
      spent: { length: 420, x: 2.5, y: 4, body: 2.7, head: 9, eyes: .76, knee: .973 },
    };
    const pose = poses[kind];
    stage.dataset.readout = kind;
    const options = { duration: pose.length, easing: 'cubic-bezier(.23,.64,.31,1)' };
    const motion = [
      animate(actorAction, [
        { transform: 'none' },
        { transform: `translate(${pose.x * compact}px,${pose.y * compact}px) rotate(${pose.body}deg)`, offset: .39 },
        { transform: `translateY(${pose.y * compact * .28}px) rotate(${pose.body * -.38}deg)`, offset: .76 },
        { transform: 'none' },
      ], options),
      animate(stance, [
        { transform: 'none' },
        { transform: `translateY(${compact * 1.9}px) scaleY(${pose.knee})`, offset: .4 },
        { transform: 'none' },
      ], options),
      animate(head, [
        { transform: 'none' },
        { transform: `translateY(${compact * pose.y * .35}px) rotate(${pose.head}deg)`, offset: .38 },
        { transform: `rotate(${pose.head * .6}deg)`, offset: .61 },
        { transform: 'none' },
      ], options),
      ...animateEyes([
        { transform: 'scaleY(0)', opacity: 0 },
        { transform: `scaleY(${pose.eyes})`, opacity: .88, offset: .31 },
        { transform: 'scaleY(.13)', opacity: .42, offset: .61 },
        { transform: 'scaleY(0)', opacity: 0 },
      ], { duration: pose.length * .76, easing: 'ease-in-out' }),
    ];
    readoutReaction = motion;
    return Promise.allSettled(motion.map((step) => step?.finished)).then(() => {
      if (readoutReaction === motion) clearReadoutReaction();
    });
  }

  function cheer() {
    if (reducedMotion.matches) return { accent() {}, release() {} };
    glance?.cancel();
    const joints = [actorAction, head, stance];
    let poses = [];
    function replacePoses(tracks, options) {
      const previous = joints.map((joint) => getComputedStyle(joint).transform);
      poses.forEach((pose) => pose?.cancel());
      poses = joints.map((joint, index) => animate(joint, [
        { transform: previous[index], easing: 'ease-out' }, ...tracks[index],
      ], options));
    }
    return {
      accent(level) {
        const scale = Math.min(1, rig.clientWidth / 272);
        const compact = scale < .75;
        const angles = (compact ? [[-16, -32], [-21, -42], [-24, -51]] : [[-28, -37], [-38, -47], [-48, -58]])[level - 1];
        arms.forEach((arm, index) => {
          arm.node.dataset.cheer = String(level);
          poseArmAt(arm, angles[index]);
        });
        const lift = (5.5 + 2 * level) * scale;
        replacePoses([
          [
            { transform: 'translateY(3px) scale(1.015,.975)', offset: .12, easing: 'cubic-bezier(.16,.76,.25,1)' },
            { transform: `translateY(${-lift}px) rotate(${-1.4 * level}deg) scale(.998,1.015)`, offset: .38, easing: 'ease-in-out' },
            { transform: `translateY(${-lift * .38}px) rotate(-1deg)` },
          ],
          [
            { transform: `translateY(-2px) rotate(${-2.45 * level}deg)`, offset: .45, easing: 'ease-out' },
            { transform: 'rotate(-2deg)' },
          ],
          [
            { transform: 'scaleY(.956)', offset: .16, easing: 'ease-out' },
            { transform: 'scaleY(1.016)', offset: .45, easing: 'ease-in-out' },
            { transform: 'scaleY(.996)' },
          ],
        ], { duration: 545, fill: 'forwards' });
      },
      release() {
        arms.forEach((arm) => {
          delete arm.node.dataset.cheer;
          restArm(arm);
        });
        replacePoses(joints.map(() => [{ transform: 'none' }]), { duration: 350 });
      },
    };
  }

  function meter(level) {
    energy.forEach((light, index) => light.classList.toggle('lit', index < level));
  }

  async function landSymbol(cell, row, { timeScale, strength, entryDrop, onContact, onSeat }) {
    if (reducedMotion.matches) return;
    const { art } = symbols[cell.symbol];
    const clip = symbolMotion[art].settle;
    const duration = clip.duration * timeScale;
    const delay = row * 11 * timeScale;
    const frames = symbolKeyframes(clip, {
      strength,
      compact: cell.node.clientWidth < 58,
      entry: 100 * entryDrop / cell.art.getBoundingClientRect().height,
    });
    const contact = clip.contact === undefined ? duration : clip.contact * timeScale;
    const split = Math.round(contact / duration * (frames.length - 1));
    const falling = animate(cell.art, frames.slice(0, split + 1), { duration: contact, delay, fill: 'both' });
    cell.node.style.setProperty('--land-duration', `${duration}ms`);
    cell.node.style.setProperty('--land-delay', `${delay}ms`);
    function playSeat({ animationName }) {
      if (animationName === 'reel-seat') onSeat?.(art);
    }
    cell.node.dataset.landing = '';
    try {
      await falling?.finished;
      if (clip.contact === undefined || reducedMotion.matches || !cell.node.isConnected) return;
      // Keep the compressed pose through the contact frame, even after a late frame.
      const recovery = duration - contact;
      cell.node.style.setProperty('--land-recovery', `${recovery}ms`);
      if (clip.seat !== undefined) {
        cell.node.style.setProperty('--land-seat', `${(clip.seat - clip.contact) * timeScale}ms`);
        if (onSeat) cell.wake.addEventListener('animationstart', playSeat);
      }
      cell.node.dataset.contact = '';
      onContact?.(art);
      if (cell.symbol === BEACON_SYMBOL) {
        animate(cell.node, [
          { boxShadow: 'inset 0 0 16px #ffc86584, 0 0 12px #ffbe5870' },
          { boxShadow: 'inset 0 0 0 transparent, 0 0 0 transparent' },
        ], { duration: 280, easing: 'ease-out' });
      }
      const rebound = animate(cell.art, frames.slice(split), { duration: recovery, fill: 'backwards' });
      falling?.cancel();
      await rebound?.finished;
    } finally {
      falling?.cancel();
      cell.wake.removeEventListener('animationstart', playSeat);
      delete cell.node.dataset.landing;
      delete cell.node.dataset.contact;
      for (const timing of ['--land-duration', '--land-delay', '--land-recovery', '--land-seat']) {
        cell.node.style.removeProperty(timing);
      }
    }
  }

  function seatReel(column, index, weighted, timeScale) {
    sfx.play(weighted ? 'reelWeighted' : 'reel', index);
    const drop = weighted ? 3.8 : 2.7;
    animate(column.clutch, [
      { opacity: weighted ? .92 : .67, transform: `translateY(${drop}px) scaleY(.982)`, easing: 'ease-out' },
      { opacity: .46, transform: `translateY(${-drop * .25}px) scaleY(1.006)`, offset: .31, easing: 'ease-in-out' },
      { opacity: 0, transform: 'none' },
    ], { duration: 226 * timeScale });
  }

  function catchLockedWild(cell, row) {
    animate(cell.factor, [
      { transform: 'scale(1)', filter: 'brightness(1)' },
      { transform: 'scale(1.11,.94)', filter: 'brightness(1.34)', offset: .32 },
      { transform: 'scale(1)', filter: 'brightness(1)' },
    ], { duration: 245, delay: row * 12, easing: 'ease-out' });
    animate(cell.node, [
      { boxShadow: 'inset 0 0 0 transparent' },
      { boxShadow: 'inset 0 0 16px #ffcb7666', offset: .28 },
      { boxShadow: 'inset 0 0 0 transparent' },
    ], { duration: 240, delay: row * 12, easing: 'ease-out' });
  }

  function rollColumn(column, outcome, frameTime, startDelay, stopDelay, brakeTime) {
    if (reducedMotion.matches) return wait(stopDelay);
    const pickup = 72;
    const acceleration = 174;
    const cruise = stopDelay - startDelay - pickup - acceleration - brakeTime;
    const brakeCurve = 2.42;
    const travelTime = acceleration / 2 + cruise + brakeTime / brakeCurve;
    const finalRow = Math.round(travelTime / 63 + reelEntry);
    const speed = (finalRow - reelEntry) / travelTime;

    // Larger indices feed downwards behind the top edge. Keep both ends of the strip intact.
    const firstIndex = ROW_COUNT + 1;
    const strip = Array.from({ length: firstIndex + finalRow + 2 }, () => rollSymbol());
    for (let row = 0; row < ROW_COUNT; row++) {
      strip[firstIndex - row] = column.cells[row].symbol;
      strip[firstIndex + finalRow - row] = outcome[row];
    }
    let previousRow;
    function draw(distance, velocity) {
      const row = Math.floor(distance);
      if (row !== previousRow) {
        column.slots.forEach(({ art, image }, index) => {
          const symbol = strip[firstIndex + row + 1 - index];
          const source = symbolArt[symbol];
          if (image.src !== source) {
            image.src = source;
            art.style.setProperty('--reel-trail', `url("${reelTrails[symbol]}")`);
          }
        });
        previousRow = row;
      }
      column.band.style.transform = `translate3d(0,calc(var(--reel-step) * ${distance - row - 1}),0)`;
      column.band.style.setProperty('--reel-speed', velocity);
    }

    return new Promise((resolve) => {
      let spinning = false;
      let braking = false;
      function frame(now) {
        const elapsed = frameTime(now) - startDelay;
        if (elapsed >= stopDelay - startDelay || reducedMotion.matches || !board.isConnected) {
          resolve();
          return;
        }
        if (elapsed >= 0) {
          if (!spinning) {
            column.node.dataset.spin = '';
            spinning = true;
          }
          const move = elapsed - pickup;
          const steady = move - acceleration;
          if (move < 0) {
            const pull = Math.sin(Math.PI * elapsed / pickup);
            draw(-.09 * pull * pull, 0);
          } else if (steady < 0) {
            draw(speed * move * move / (2 * acceleration), move / acceleration);
          } else if (steady < cruise) {
            draw(speed * (acceleration / 2 + steady), 1);
          } else {
            const remaining = 1 - (steady - cruise) / brakeTime;
            if (!braking) {
              column.node.style.setProperty('--reel-brake', `${brakeTime}ms`);
              column.node.dataset.braking = '';
              braking = true;
            }
            draw(finalRow - reelEntry - speed * brakeTime * remaining ** brakeCurve / brakeCurve,
              remaining ** (brakeCurve - 1));
          }
        }
        requestAnimationFrame(frame);
      }
      requestAnimationFrame(frame);
    });
  }

  async function spinColumns(round) {
    const result = round.board;
    const hasShots = round.hits.length > 0;
    const weighted = !hasShots && round.score === 0;
    phase.textContent = 'Scanning';
    sfx.play('spin');
    const speed = stateBet.isTurbo ? .60 : 1;
    const spinTime = (hasShots ? 1690 : 1270) * speed;
    const stopGap = (hasShots ? 250 : 192) * speed;
    const landingTimeScale = (hasShots ? .72 : 1) * (stateBet.isTurbo ? .8 : 1);
    let previousFrame;
    let elapsed = 0;
    function frameTime(now) {
      // All columns share the same clock. A paused or late frame can't skip the brake.
      elapsed += Math.min(96, now - (previousFrame ?? now)) * (fastReels ? 3 : 1);
      previousFrame = now;
      return elapsed;
    }
    await Promise.all(columns.map(async (column, index) => {
      const outcome = result.slice(index * ROW_COUNT, (index + 1) * ROW_COUNT);
      const rolling = column.cells.filter((cell) => !cell.node.hasAttribute('data-locked'));
      await rollColumn(column, outcome, frameTime, index * 38, spinTime + index * stopGap,
        hasShots ? 204 : 196);
      delete column.node.dataset.spin;
      delete column.node.dataset.braking;
      column.node.style.removeProperty('--reel-brake');
      const last = index === columns.length - 1;
      if (last) phase.textContent = 'Reels Stopping';
      column.cells.forEach((cell, row) => {
        if (!cell.node.hasAttribute('data-locked')) setSymbol(cell, outcome[row]);
      });
      const beacon = rolling.find((cell) => cell.symbol === BEACON_SYMBOL);
      const lead = rolling.filter((cell) => symbolMotion[symbols[cell.symbol].art].settle.contact !== undefined).reduce((first, cell) => {
        const time = (item) => column.cells.indexOf(item) * 11 + symbolMotion[symbols[item.symbol].art].settle.contact;
        return !first || time(cell) < time(first) ? cell : first;
      }, null);
      const count = result.slice(0, (index + 1) * ROW_COUNT).filter((symbol) => symbol === BEACON_SYMBOL).length;
      if (reducedMotion.matches ? last : !lead) sfx.play(weighted ? 'reelWeighted' : 'reel', index);
      if (reducedMotion.matches && last && count) sfx.play('beacon', count);
      if (!bonus && !last && beacon && count === 3 && !machineRail.hasAttribute('data-signal')) {
        phase.textContent = 'Beacon 3/4';
        machineRail.dataset.signal = '';
        reactToReadout('signal');
      }
      if (last || count >= 4) delete machineRail.dataset.signal;
      const step = column.cells[1].node.getBoundingClientRect().top - column.cells[0].node.getBoundingClientRect().top;
      await Promise.all(column.cells.map((cell, row) => cell.node.hasAttribute('data-locked')
        ? catchLockedWild(cell, row)
        : landSymbol(cell, row, {
          timeScale: landingTimeScale,
          strength: weighted ? 1.68 : hasShots ? 1.43 : 1.55,
          entryDrop: -reelEntry * step,
          onContact: cell === lead || cell === beacon ? (art) => {
            if (cell === lead) seatReel(column, index, weighted, landingTimeScale);
            if (cell !== lead || !weighted) sfx.play('reelContact', art);
            if (cell === beacon) sfx.play('beacon', count);
          } : undefined,
          onSeat: cell === lead ? (art) => sfx.play('seat', art) : undefined,
        })));
    }));
  }

  const center = (element) => {
    const rect = element.getBoundingClientRect();
    return { x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 };
  };

  function muzzleOffset(arm) {
    const gripY = Number.parseFloat(getComputedStyle(arm.emitter).transformOrigin.split(' ')[1]);
    return Number.parseFloat(getComputedStyle(arm.muzzle).top) - gripY;
  }

  function aimDirection({ x: dx, y: dy }, offset) {
    const distance = Math.max(1, Math.hypot(dx, dy));
    return Math.atan2(dy, dx) - Math.asin(Math.min(.9, Math.max(-.9, offset / distance)));
  }

  function transformMatrix(node) {
    const transform = getComputedStyle(node).transform;
    return new DOMMatrixReadOnly(transform === 'none' ? undefined : transform);
  }

  function actorAxes(arm) {
    return transformMatrix(actorAction).multiply(transformMatrix(arm.breathLayer));
  }

  const jointAngle = ({ a, b }) => Math.atan2(b, a);
  const angleDelta = (from, to) => Math.atan2(Math.sin(to - from), Math.cos(to - from));
  const easeJoint = (t) => t * t * (3 - 2 * t);
  const vector = (matrix, x, y) => ({ x: matrix.a * x + matrix.c * y, y: matrix.b * x + matrix.d * y });
  function stageAngle(matrix, angle) {
    const direction = vector(matrix, Math.cos(angle), Math.sin(angle));
    return Math.atan2(direction.y, direction.x);
  }

  function trackTarget(arm, target, offset, restingUpper) {
    const start = center(arm.shoulder);
    const finish = center(target);
    const axes = actorAxes(arm);
    const [bend, fore] = matchMedia('(max-width: 690px)').matches ? arm.compactBend : arm.bend;
    const across = arm.upper.offsetWidth * .89 * Math.sin(bend)
      + arm.fore.offsetWidth * .86 * Math.sin(bend + fore)
      + offset;
    const aim = aimDirection(vector(axes.inverse(), finish.x - start.x, finish.y - start.y), across);
    arm.node.style.setProperty('--upper', `${restingUpper + angleDelta(restingUpper, aim + bend)}rad`);
    arm.node.style.setProperty('--fore', `${fore}rad`);
    arm.node.style.setProperty('--wrist', `${-bend - fore}rad`);
    return stageAngle(axes, aim);
  }

  function steerMuzzle(arm, target, offset, from, weight = 1) {
    const wrist = center(arm.wrist);
    const fore = center(arm.foreAxis);
    const world = actorAxes(arm);
    const local = world.inverse();
    const foreVector = vector(local, wrist.x - fore.x, wrist.y - fore.y);
    const targetVector = vector(local, target.x - wrist.x, target.y - wrist.y);
    const foreAngle = Math.atan2(foreVector.y, foreVector.x);
    const relative = aimDirection(targetVector, offset) - foreAngle;
    from ??= jointAngle(transformMatrix(arm.emitter));
    const wristAngle = from + angleDelta(from, relative) * weight;
    arm.node.style.setProperty('--wrist', `${wristAngle}rad`);
    return stageAngle(world, foreAngle + wristAngle);
  }

  function fitEffects() {
    const scale = Math.min(devicePixelRatio || 1, 2);
    const rect = stage.getBoundingClientRect();
    const width = Math.max(1, Math.round(rect.width * scale));
    const height = Math.max(1, Math.round(rect.height * scale));
    if (effects.width !== width) effects.width = width;
    if (effects.height !== height) effects.height = height;
    fx.setTransform(scale, 0, 0, scale, 0, 0);
    fx.clearRect(0, 0, rect.width, rect.height);
    fx.lineCap = 'round';
    return rect;
  }

  function symbolKeyframes(clip, { direction = 1, strength = 1, compact = false, entry } = {}) {
    // A steep shot has little horizontal drift, but still plays the symbol's full turn.
    const turn = direction < -.18 ? -1 : 1;
    const gain = compact ? 1 + (strength - 1) * .76 : strength;
    const clamp = (value, min, max) => Math.max(min, Math.min(max, value));
    const squash = (scale) => clamp(1 + (scale - 1) * gain, .55, compact ? 1.48 : 1.59);
    const height = (y) => clamp(y * gain, compact ? -61 : -72, 20);
    const [, firstY, firstXScale, firstYScale] = clip.frames[0];
    const drop = (entry ?? height(firstY)) - height(firstY);
    const preContact = (clip.contact ?? clip.duration * .21) / clip.duration * (clip.frames.length - 1);
    return clip.frames.map(([x, y, scaleX, scaleY, rotation], index) => {
      const push = clamp(x * direction * (1 + (gain - 1) * .72), -25, 25);
      const blend = entry === undefined ? 0 : Math.max(0, 1 - index / preContact) ** 2;
      const lift = height(y) + drop * blend;
      const sx = squash(scaleX) + (1 - squash(firstXScale)) * blend;
      const sy = squash(scaleY) + (1 - squash(firstYScale)) * blend;
      const angle = clamp(rotation * turn * (1 + (gain - 1) * .60), -85, 85);
      return {
        transform: `translate(${push}%,${lift}%) rotate(${angle}deg) scale(${sx},${sy})`,
      };
    });
  }

  function signalSymbol(cell, { strength = 1, rate = 1, delay = 0 } = {}) {
    if (reducedMotion.matches) return;
    const clip = symbolMotion[symbols[cell.symbol].art].signal;
    const frames = symbolKeyframes(clip, { strength, compact: cell.node.clientWidth < 58 });
    animate(cell.picture, frames, { duration: clip.duration * rate, delay });
  }

  function impact(cell, color, bearing, clip, hot) {
    phase.textContent = 'Hit';
    cell.node.classList.add('is-hit');
    board.dataset.focus = '';
    const bounce = animate(cell.art, symbolKeyframes(clip, {
      direction: Math.cos(bearing),
      strength: symbolHitStrength[symbols[cell.symbol].art],
      compact: cell.node.clientWidth < 58,
    }), { duration: clip.duration });
    animate(cell.node, [
      { boxShadow: `inset 0 0 42px ${color}, 0 0 22px ${color}` },
      { boxShadow: 'inset 0 0 0 transparent, 0 0 0 transparent' },
    ], { duration: 430, easing: 'ease-out' });
    sfx.play('impact', hot);
    return bounce;
  }

  function transformToWild(cell, symbol, bearing) {
    if (reducedMotion.matches) {
      setSymbol(cell, symbol);
      return;
    }
    const pressed = getComputedStyle(cell.picture).transform;
    const sectors = [
      ['polygon(0 0,52% 0,48% 29%,55% 51%,31% 54%,0 43%)', -53, -42, -38],
      ['polygon(52% 0,100% 0,100% 57%,72% 48%,55% 51%,48% 29%)', 52, -41, 46],
      ['polygon(55% 51%,72% 48%,100% 57%,100% 100%,56% 100%,61% 75%)', 58, 29, -31],
      ['polygon(0 43%,31% 54%,55% 51%,61% 75%,56% 100%,0 100%)', -46, 42, 31],
    ];
    for (const [cut, x, y, turn] of sectors) {
      const driftX = x * 1.17 + Math.cos(bearing) * 14;
      const driftY = y * 1.14 + Math.sin(bearing) * 10;
      const shard = cell.picture.cloneNode();
      shard.className = 'symbol-shard';
      shard.style.clipPath = cut;
      cell.art.append(shard);
      const drift = animate(shard, [
        { opacity: 1, transform: pressed, filter: 'brightness(1.72)', easing: 'cubic-bezier(.12,.58,.29,1)' },
        { opacity: .86, transform: `translate(${driftX * .54}%,${driftY * .51}%) rotate(${turn * .48}deg) scale(.93)`,
          filter: 'brightness(1.34)', offset: .27, easing: 'ease-out' },
        { opacity: 0, transform: `translate(${driftX}%,${driftY}%) rotate(${turn}deg) scale(.76)`, filter: 'brightness(1)' },
      ], { duration: 335, fill: 'both' });
      drift.onfinish = drift.oncancel = () => shard.remove();
    }
    setSymbol(cell, symbol);
    const conversion = symbolMotion.wild.convert;
    const poses = symbolKeyframes(conversion, { strength: 1.18, compact: cell.node.clientWidth < 58 });
    return animate(cell.picture, poses.map((pose, index) => {
      const progress = index / (poses.length - 1);
      const gleam = Math.max(0, 1 - Math.abs(progress - .22) / .25);
      return {
        ...pose,
        opacity: Math.min(1, .92 + progress * 2.8),
        filter: `brightness(${1 + .36 * gleam}) drop-shadow(0 4px 2px #001721bd)`,
      };
    }), { duration: conversion.duration });
  }

  function revealFactor(cell, { factor, symbol, locked }, crest, bearing = 0) {
    if (factor === cell.multiplier && symbol === cell.symbol) {
      setLocked(cell, locked);
      phase.textContent = `Multiplier holds at ×${factor}`;
      sfx.play('factorHold');
      animate(cell.factor, [
        { transform: 'scale(1)' },
        { transform: 'scale(1.12,.9)', offset: .28 },
        { transform: 'scale(1)' },
      ], { duration: 205, easing: 'ease-out' });
      return;
    }
    const becameWild = cell.symbol !== WILD_SYMBOL && symbol === WILD_SYMBOL;
    const isUpgrade = cell.multiplier > 1;
    let conversion;
    phase.textContent = becameWild ? (locked ? 'Wild Locked' : 'Wild Created') :
      isUpgrade ? `Multiplier ×${factor}` : 'Symbol Charged';
    if (becameWild) {
      cell.node.dataset.wildUpgrade = '';
      if (!reducedMotion.matches) cell.node.dataset.wildPhase = 'burst';
      conversion = transformToWild(cell, symbol, bearing);
    }
    setMultiplier(cell, factor);
    setLocked(cell, locked);
    sfx.play(becameWild ? 'wild' : 'factor', factor);
    if (!reducedMotion.matches) {
      cell.fly.textContent = cell.factor.textContent;
      cell.fly.hidden = false;
      cell.node.dataset.tallyFlying = '';
      if (becameWild) {
        const frame = stage.getBoundingClientRect();
        const origin = center(cell.node);
        cell.fly.classList.add('wild-flight');
        cell.fly.style.left = `${origin.x - frame.left}px`;
        cell.fly.style.top = `${origin.y - frame.top}px`;
        stage.append(cell.fly);
      }
      const launch = center(cell.fly);
      const corner = center(cell.factor);
      const apex = crest ?? center(cell.picture);
      const x = corner.x - launch.x;
      const y = corner.y - launch.y;
      const labelHeight = cell.fly.offsetHeight;
      const cornerStyle = getComputedStyle(cell.factor);
      const cornerScale = Number.parseFloat(cornerStyle.fontSize) / Number.parseFloat(getComputedStyle(cell.fly).fontSize);
      const crestX = apex.x - launch.x;
      const crestY = apex.y - launch.y;
      const bounds = board.getBoundingClientRect();
      const overshoot = becameWild ? 1.40 : 1.23;
      const marginX = Math.min(bounds.width / 2, cell.fly.offsetWidth * overshoot * .58 + 9);
      const padTop = becameWild ? .84 : .42;
      const lift = labelHeight * (becameWild ? .43 : .26);
      const topLimit = bounds.top + labelHeight * padTop - launch.y;
      const holdY = Math.max(topLimit, Math.min(-labelHeight * .48, crestY - lift));
      const towardSpace = launch.x < (bounds.left + bounds.right) / 2 ? 1 : -1;
      const desiredX = crestX * .46 + (becameWild && topLimit > crestY - lift ? towardSpace * labelHeight * .62 : 0);
      const holdX = becameWild
        ? Math.max(bounds.left + marginX - launch.x, Math.min(desiredX, bounds.right - marginX - launch.x))
        : desiredX;
      const hold = becameWild ? 1.20 : 1.06;
      const pose = (dx, dy, scale, turn) => ({
        transform: `translate(${dx}px,${dy}px) rotate(${turn}deg) scale(${scale})`,
      });
      const takeoff = becameWild ? [
        { ...pose(holdX * .70, holdY + labelHeight * .28, .46, -7), opacity: 0 },
        { ...pose(holdX * .70, holdY + labelHeight * .28, .46, -7), opacity: 0, offset: .112, easing: 'cubic-bezier(.18,.78,.24,1)' },
      ] : [{ ...pose(crestX, crestY, .58, -12), opacity: .25, easing: 'cubic-bezier(.15,.75,.28,1)' }];
      const tally = animate(cell.fly, [
        ...takeoff,
        { ...pose(holdX, holdY, overshoot, becameWild ? -3 : -7), opacity: 1, offset: becameWild ? wildTallyRead / wildTallyDuration : .20, easing: 'ease-out' },
        { ...pose(holdX, holdY + labelHeight * .06, hold, becameWild ? 0 : -2), opacity: 1, offset: .37 },
        { ...pose(holdX + labelHeight * .13, holdY + labelHeight * .025, hold * .95, 0),
          opacity: 1, offset: .54, easing: 'cubic-bezier(.45,0,.63,1)' },
        { ...pose((holdX + x) * .5 + labelHeight * .16, Math.min(holdY, y) - labelHeight * .09, (hold + cornerScale) * .50, 4),
          opacity: 1, offset: .76, easing: 'cubic-bezier(.32,.48,.29,1)' },
        { ...pose(x, y, cornerScale, 0), opacity: 1, textShadow: cornerStyle.textShadow },
      ], { duration: becameWild ? wildTallyDuration : tallyDuration, fill: 'both' });
      if (becameWild) {
        for (const motion of [tally, conversion]) {
          motion?.pause();
          if (motion) motion.currentTime = 0;
        }
        return { tally, conversion };
      }
      tally.onfinish = () => tuckTally(cell);
    }
  }

  function tuckTally(cell) {
    const wasFlying = cell.node.hasAttribute('data-tally-flying');
    cell.fly.hidden = true;
    delete cell.node.dataset.tallyFlying;
    delete cell.node.dataset.wildUpgrade;
    cell.fly.getAnimations().forEach((animation) => animation.cancel());
    if (cell.fly.classList.contains('wild-flight')) {
      cell.fly.classList.remove('wild-flight');
      cell.fly.style.removeProperty('left');
      cell.fly.style.removeProperty('top');
      cell.node.append(cell.fly);
    }
    if (wasFlying) {
      const wild = cell.node.hasAttribute('data-wild');
      const glow = wild ? '#ffae58' : '#66ffe3';
      sfx.play('tallyLock', cell.multiplier);
      animate(cell.factor, [
        { transform: 'scale(1)', filter: `drop-shadow(0 0 8px ${glow})` },
        { transform: wild ? 'translateY(1px) scale(1.19,.83)' : 'scale(1.11,.92)', filter: `drop-shadow(0 0 5px ${glow})`, offset: .22 },
        { transform: wild ? 'translateY(-1px) scale(.99,1.06)' : 'scale(1.02)', filter: `drop-shadow(0 0 3px ${glow})`, offset: .52 },
        { transform: 'scale(1)', filter: 'drop-shadow(0 0 0 transparent)' },
      ], { duration: 196, easing: 'ease-out' });
    }
  }

  function drawTexture(texture, point, width, angle, opacity, anchorX = .5) {
    if (!texture.complete || !texture.naturalWidth || opacity <= 0) return;
    const height = width * texture.naturalHeight / texture.naturalWidth;
    fx.save();
    fx.globalAlpha = Math.min(1, opacity);
    fx.globalCompositeOperation = 'screen';
    fx.translate(point.x, point.y);
    fx.rotate(angle);
    fx.drawImage(texture, -width * anchorX, -height / 2, width, height);
    fx.restore();
  }

  function drawPressureRim(x, rx, ry, color, strength, turn) {
    fx.globalAlpha = strength * .48;
    oval(fx, x, 0, rx, ry, 0, null, color, 2.6);
    fx.globalAlpha = strength;
    fx.beginPath();
    fx.ellipse(x, 0, rx, ry, 0, turn, turn + Math.PI * .84);
    fx.strokeStyle = '#fff9e7';
    fx.lineWidth = 1.1;
    fx.stroke();
  }

  function laserTint(color) {
    return color === '#ffd17b' ? 2 : color === '#7fd4ff' ? 1 : 0;
  }

  function drawLaserAccent(row, color, x, y, width, height) {
    if (!beamAccents.complete || !beamAccents.naturalWidth) return;
    const tile = beamAccents.naturalHeight / 2;
    fx.drawImage(beamAccents, laserTint(color) * tile, row * tile, tile, tile, x, y, width, height);
  }

  function drawMuzzleCharge(progress, from, angle, color, scale) {
    const gathered = (progress - .54) / .46;
    const size = Math.max(.61, scale);
    const radius = (28 - gathered * 18) * size;
    const axial = gathered ** 3;
    fx.save();
    fx.translate(from.x, from.y);
    fx.rotate(angle - gathered * .24);
    fx.globalAlpha = .17 + .41 * gathered;
    drawLaserAccent(1, color, -radius * .48, -radius * 1.14, radius * .96, radius * 2.28);
    fx.restore();
    fx.save();
    fx.globalAlpha = .18 + gathered * .62;
    fx.shadowBlur = 10;
    fx.shadowColor = color;
    oval(fx, from.x, from.y, radius * .6, radius, angle, null, color, 1.2);
    for (let i = 0; i < 5; i++) {
      const a = angle + gathered * 2.9 + i * Math.PI * .4;
      const x = Math.cos(a) * radius;
      const y = Math.sin(a) * radius;
      const bubble = size * (1.55 + (i % 3) * .42) * (1 - axial * .42);
      const point = { x: from.x + x, y: from.y + y };
      oval(fx, point.x, point.y, bubble, bubble * .87, a, null, color, 1);
      oval(fx, point.x - bubble * .33, point.y - bubble * .42, .7, .45, a, '#fff9e7');
    }
    const tip = (6 + axial * 19) * size;
    fx.globalAlpha = axial * .76;
    segment(fx, [[from.x, from.y], [from.x + Math.cos(angle) * tip, from.y + Math.sin(angle) * tip]], color, 1.7);
    fx.globalAlpha = .28 + gathered * .72;
    oval(fx, from.x, from.y, (4 + gathered * 6) * size, (2.4 + gathered * 2) * size, angle, '#f2fff4', color, 1.25);
    fx.restore();
  }

  function drawMuzzleLaunch(elapsed, from, angle, color, scale, overload) {
    if (elapsed >= 245) return;
    const size = Math.max(overload ? .78 : .66, scale);
    const flare = 1 - elapsed / 245;
    drawTexture(textures.muzzle, from, (29 + (overload ? 60 : 49) * flare) * size, angle, flare ** 1.4 * .85, .29);
    drawEmitterHalation(fx, from, (14 + (overload ? 23 : 15) * flare) * size, color, flare ** 1.9 * (overload ? .87 : .70), angle);
    fx.save();
    fx.translate(from.x, from.y);
    fx.rotate(angle);
    const rim = Math.max(0, 1 - elapsed / (overload ? 172 : 137));
    if (rim > 0) {
      const hood = 4.2 + rim * 3.7;
      const release = 1 - rim;
      const plume = size * (19 + release * 31) * (overload ? 1.17 : 1);
      fx.globalAlpha = rim ** 1.42 * .81;
      drawLaserAccent(1, color, size * (release * 28 - 5), -plume / 2, plume * .50, plume);
      fx.globalAlpha = rim ** 1.4 * .85;
      oval(fx, -2.5 * size, 0, size * 1.35, size * hood, 0, null, '#fff9d9', size * 1.18);
      fx.globalAlpha *= .52;
      oval(fx, -6.7 * size, 0, size * 1.1, size * hood * .79, 0, null, color, size);
    }
    fx.globalAlpha = flare ** 1.8;
    oval(fx, .8 * size, 0, 1.45 * size, (3.9 + 2.3 * flare) * size, 0, '#fffaf0', color, 1.15);
    const glint = Math.max(0, 1 - elapsed / 100);
    if (glint > 0) {
      const length = size * (10 + 16 * glint) * (overload ? 1.24 : 1);
      fx.globalAlpha = glint ** 1.4 * .83;
      polygon(fx, [
        [-length * .38, 0], [-size, -size * 2], [size * 2, -length * .66], [size * 5, -size * 2.5],
        [length, 0], [size * 5, size * 2.5], [size * 2, length * .51], [-size, size * 2],
      ], '#fffcea', null);
    }
    for (const delay of overload ? [0, 38] : [0]) {
      const progress = (elapsed - delay) / (overload ? 179 : 154);
      if (progress < 0 || progress >= 1) continue;
      const spread = 1 - (1 - progress) ** 2;
      const aperture = size * (5.5 + (overload ? 19 : 15) * spread);
      drawPressureRim(size * (2 + spread * 25), aperture * .31, aperture, color,
        (1 - progress) ** 1.6 * .83, -.7 + progress * .73);
    }
    if (overload && elapsed < 83) {
      const punch = 1 - elapsed / 83;
      const nose = (15 + (1 - punch) * 24) * size;
      fx.globalAlpha = punch ** 1.5 * .84;
      polygon(fx, [[-3 * size, 0], [6 * size, -5 * size], [nose, 0], [6 * size, 5 * size]], '#ffe299', null);
      fx.globalAlpha *= .91;
      segment(fx, [[0, 0], [nose * .73, 0]], '#fffbed', size * 1.8);
    }
    fx.restore();
  }

  function drawBeam(elapsed, flightTime, from, to, color, overload, actorScale) {
    if (elapsed >= beamDuration) return;
    const reach = Math.min(1, Math.max(0, (elapsed - 9) / (flightTime - 9)));
    const collapse = Math.max(0, (elapsed - beamCollapse) / (beamDuration - beamCollapse));
    const tail = collapse ** 1.7;
    const contact = Math.max(0, 1 - Math.abs(elapsed - flightTime) / 57);
    const energy = (1 - collapse) * (.90 + .05 * Math.cos(elapsed / 19) + .05 * contact);
    const dx = to.x - from.x;
    const dy = to.y - from.y;
    const span = Math.max(1, Math.hypot(dx, dy));
    const angle = Math.atan2(dy, dx);
    drawMuzzleLaunch(elapsed, from, angle, color, actorScale, overload);
    if (reach <= tail) return;

    const scale = Math.max(.72, actorScale);
    const surge = overload ? .24 * Math.max(0, 1 - elapsed / 190) : 0;
    const width = scale * (1 + surge + .09 * contact) * (1 - collapse * .76);
    const start = tail * span;
    const end = reach * span;
    const haloSize = (overload ? 22 : 18) * width;
    fx.save();
    fx.translate(from.x, from.y);
    fx.rotate(angle);
    const aura = fx.createLinearGradient(0, -haloSize, 0, haloSize);
    for (const [offset, alpha] of [[0, '00'], [.22, '32'], [.5, 'bb'], [.78, '32'], [1, '00']]) {
      aura.addColorStop(offset, color + alpha);
    }
    fx.globalAlpha = energy * .83;
    polygon(fx, [[start, -haloSize], [end, -haloSize * .72], [end, haloSize * .72], [start, haloSize]], aura, null);

    const strip = textures.beamStrip;
    if (strip.complete && strip.naturalWidth) {
      const row = laserTint(color);
      const rowHeight = strip.naturalHeight / 3;
      const stripHeight = width * (overload ? 23 : 18);
      fx.globalAlpha = energy * (overload ? .68 : .53);
      fx.drawImage(strip, 0, row * rowHeight, strip.naturalWidth, rowHeight,
        start, -stripHeight / 2, end - start, stripHeight);
    }
    if (end - start > 18 && energy > .06) {
      // Keep the moving refraction inside the same growing and retracting light path.
      fx.save();
      fx.beginPath();
      fx.rect(start, -haloSize, end - start, haloSize * 2);
      fx.clip();
      const packet = Math.min(178 * scale, Math.max(42, span * .39));
      const period = span + packet;
      for (let band = 0; band < 3; band++) {
        const x = (elapsed * (overload ? 2.8 : 2.3) + period * band / 3) % period - packet;
        fx.globalAlpha = energy * (overload ? .52 : .36);
        drawLaserAccent(0, color, x, -haloSize * .84, packet, haloSize * 1.68);
      }
      fx.restore();
    }

    const shoulder = 5.75 * width;
    const point = 3.4 * width;
    const core = fx.createLinearGradient(0, -shoulder, 0, shoulder);
    core.addColorStop(0, color + '60');
    core.addColorStop(.28, color);
    core.addColorStop(.5, '#fffef3');
    core.addColorStop(.72, color);
    core.addColorStop(1, color + '60');
    fx.globalAlpha = energy * .95;
    polygon(fx, [[start, -shoulder], [end, -point], [end, point], [start, shoulder]], core, null);
    segment(fx, [[start, 0], [end, 0]], '#fffefa', 1.45 * width);
    if (collapse > 0 && collapse < .88) {
      fx.globalAlpha = (1 - collapse) * .86;
      oval(fx, start, 0, 6.2 * width, 2.3 * width, 0, '#fff7e3', color, width);
    }

    const visibleLength = end - start;
    if (visibleLength > 15 * scale) {
      fx.globalAlpha = energy * (overload ? .68 : .50);
      const twist = elapsed * (overload ? .061 : .045);
      for (const side of [-1, 1]) {
        fx.beginPath();
        for (let step = 0; step <= 14; step++) {
          const fraction = step / 14;
          const x = start + visibleLength * fraction;
          const flare = Math.sin(Math.PI * fraction);
          const amplitude = width * (overload ? 6.6 : 4.4) * flare;
          const y = side * amplitude * (.7 + .3 * Math.cos(x / (overload ? 22 : 30) - twist));
          if (step) fx.lineTo(x, y);
          else fx.moveTo(x, y);
        }
        fx.strokeStyle = side < 0 ? color : overload ? '#ffe4a5' : '#b9fff3';
        fx.lineWidth = width * .93;
        fx.stroke();
      }
    }

    for (let i = 0; i < 4; i++) {
      const pulse = (elapsed * (overload ? 2.0 : 1.72) + span * i / 4) % span;
      if (pulse <= start || pulse >= end) continue;
      const wake = Math.max(start, pulse - 21 * scale);
      const side = i % 2 ? -1 : 1;
      const drift = side * width * (2.7 + .9 * Math.sin(pulse * .062 - elapsed * .027));
      fx.globalAlpha = energy * .66;
      segment(fx, [[wake, drift * .55], [pulse, drift]], i % 2 ? '#fffdf0' : color, 1.40 * width);
    }
    if (reach < 1) {
      const length = Math.min(end - start, (overload ? 34 : 26) * scale);
      fx.globalAlpha = .90;
      polygon(fx, [[end - length, 0], [end - length * .28, -3.9 * width], [end, 0], [end - length * .28, 3.9 * width]],
        '#fffef1', null);
      oval(fx, end - length * .23, 0, length * .19, 3.3 * width, 0, '#fff8d5', color, 1.05);
      fx.globalAlpha = .58;
      segment(fx, [[end - length * .78, -width * 2.8], [end - length * .30, -width * 1.75]], color, width);
      segment(fx, [[end - length * .78, width * 2.8], [end - length * .30, width * 1.75]], color, width);
    } else {
      fx.globalAlpha = energy * .48;
      oval(fx, end, 0, 4.8 * width, 1.85 * width, 0, '#fff8d5');
      const reflection = (elapsed - flightTime) / 112;
      if (reflection < 1) {
        const lead = span * (1 - reflection);
        fx.globalAlpha = .61 * (1 - reflection);
        segment(fx, [[lead, 0], [Math.min(span, lead + 27 * scale), 0]], overload ? '#fff4c3' : '#e4fff9', 2.2 * width);
      }
    }
    fx.restore();
  }

  function drawFlipbook(sheet, columns, count, fps, elapsed, to, size, bearing) {
    if (!sheet.complete || !sheet.naturalWidth) return;
    const frame = Math.min(count - 1, Math.floor(elapsed * fps / 1000));
    const tile = sheet.naturalWidth / columns;
    fx.save();
    fx.globalCompositeOperation = 'screen';
    fx.translate(to.x, to.y);
    fx.rotate(bearing);
    fx.drawImage(sheet, (frame % columns) * tile, Math.floor(frame / columns) * tile, tile, tile,
      -size / 2, -size / 2, size, size);
    fx.restore();
  }

  function drawImpact(elapsed, to, color, cellSize, bearing, overload = false) {
    const duration = overload ? 380 : 480;
    if (elapsed >= duration) return;
    const progress = elapsed / duration;
    const ease = 1 - (1 - progress) ** 2;
    const radius = cellSize * (.1 + ease * .81);
    drawTexture(textures.contact, to, cellSize * (.71 + ease * .88), bearing, 1 - elapsed / 315);
    drawTexture(textures.ring, to, cellSize * (.45 + ease * 1.25), -.25 + progress * .28, .26 * (1 - progress));
    drawFlipbook(textures.pressure, 4, 12, 24, elapsed, to, cellSize * (overload && cellSize < 58 ? 1.83 : 2.06), bearing);
    fx.save();
    fx.globalAlpha = (1 - progress) * .92;
    if (!textures.pressure.naturalWidth) oval(fx, to.x, to.y, radius, radius * .83, -.14, null, color, 3.5 - progress * 2.5);
    const contactRim = elapsed / 232;
    if (contactRim < 1) {
      const spread = 1 - (1 - contactRim) ** 3;
      const aperture = cellSize * (.16 + .45 * spread);
      fx.save();
      fx.translate(to.x, to.y);
      fx.rotate(bearing);
      fx.globalAlpha = (1 - contactRim) ** 2 * .68;
      drawLaserAccent(1, color, -aperture * .79, -aperture, aperture * 1.13, aperture * 2);
      drawPressureRim(-cellSize * spread * .16, aperture * .54, aperture, color, (1 - contactRim) ** 1.6 * .78, 1.88);
      fx.restore();
    }
    if (progress < .29) {
      const flash = 1 - progress / .29;
      fx.globalAlpha = flash * .89;
      fx.shadowColor = color;
      fx.shadowBlur = 22;
      const r = cellSize * (.14 + .18 * flash);
      polygon(fx, [[to.x-r,to.y],[to.x-5,to.y-4],[to.x,to.y-r],[to.x+5,to.y-4],[to.x+r,to.y],[to.x+4,to.y+5],[to.x,to.y+r],[to.x-4,to.y+5]], '#fdfff0', null);
    }
    fx.restore();
    drawShotParticles(fx, 'impact', elapsed, to, cellSize, bearing, color);
  }

  function drawLanding(elapsed, to, size, color) {
    const progress = elapsed / 290;
    if (progress >= 1) return;
    fx.save();
    fx.globalAlpha = (1 - progress) ** 2 * .78;
    const y = to.y + size * .32;
    const radius = size * (.16 + .55 * (1 - (1 - progress) ** 3));
    oval(fx, to.x, y, radius, radius * .24, 0, null, color, 2.1 - progress);
    if (progress >= .12) {
      const tail = (progress - .12) / .88;
      const trailRadius = size * (.12 + .46 * (1 - (1 - tail) ** 2));
      fx.globalAlpha = (1 - tail) ** 2 * .31;
      oval(fx, to.x, y - size * .018, trailRadius, trailRadius * .21, 0, null, '#e1fff3', 1.05);
    }
    fx.restore();
    drawShotParticles(fx, 'seat', elapsed, { x: to.x, y }, size, 0, color);
  }

  function drawWildCharge(progress, to, size) {
    const radius = size * (.80 - progress * .57);
    fx.save();
    fx.globalAlpha = .78 * Math.sin(progress * Math.PI * .57);
    fx.shadowBlur = 8;
    fx.shadowColor = '#ff9145';
    for (let index = 0; index < 6; index++) {
      const angle = index * Math.PI / 3 - progress * .65;
      const x = Math.cos(angle) * radius;
      const y = Math.sin(angle) * radius * .72;
      segment(fx, [[to.x + x * 1.22, to.y + y * 1.22], [to.x + x * .77, to.y + y * .77]], '#ffd78d', 1.8);
    }
    oval(fx, to.x, to.y, radius, radius * .77, progress * .45, null, '#fff1bc', 1.6);
    for (let index = 0; index < 4; index++) {
      const age = Math.max(0, (progress - index * .13) / (1 - index * .13));
      const radius = size * (.65 - age * .53);
      const angle = index * 1.53 + age * .81;
      const x = to.x + Math.cos(angle) * radius;
      const y = to.y + Math.sin(angle) * radius * .68;
      fx.globalAlpha = Math.sin(Math.PI * age) ** .7 * .76;
      oval(fx, x, y, 1.2 + age * .6, .95, angle, '#ffe5a6');
    }
    fx.restore();
  }

  function drawWildBurst(elapsed, to, size, bearing) {
    const compact = size < 58;
    fx.save();
    for (const [delay, duration, spread, tint] of [[0, 264, 1.17, '#fff0bc'], [wildAftershockDelay, 380, 1.26, '#ffac60']]) {
      const age = (elapsed - delay) / duration;
      if (age < 0 || age >= 1) continue;
      const radius = size * (.18 + spread * (1 - (1 - age) ** 2.2));
      fx.globalAlpha = (1 - age) ** 2 * .85;
      oval(fx, to.x, to.y, radius, radius * .72, bearing, null, tint, 3.1 - age * 1.7);
      if (delay === 0) {
        for (let index = 0; index < 8; index++) {
          const angle = bearing + (index + .25) * Math.PI / 4;
          const x = Math.cos(angle) * radius;
          const y = Math.sin(angle) * radius * .72;
          segment(fx, [[to.x + x * .89, to.y + y * .89], [to.x + x * 1.34, to.y + y * 1.34]],
            index % 2 ? '#fff8d4' : '#ffb55b', Math.max(1, size * .031) * (1 - age * .52));
        }
      }
    }
    fx.restore();
    // Keep the bright debris outside the Wild face, especially when the cell is small.
    fx.save();
    if (elapsed > 115) fx.globalAlpha = .62;
    drawFlipbook(textures.wildOverload, 6, 18, 30, elapsed, to, size * (compact ? 2.50 : 2.86), .16);
    fx.restore();
    const halo = (elapsed - 28) / 290;
    if (halo >= 0 && halo < 1) {
      const radius = size * (.29 + .82 * (1 - (1 - halo) ** 2));
      fx.save();
      fx.translate(to.x, to.y);
      fx.rotate(bearing * .20 - halo * .18);
      fx.scale(1, .68);
      fx.globalAlpha = (1 - halo) ** 1.8 * .82;
      fx.strokeStyle = '#fff2bb';
      fx.lineWidth = Math.max(1, size * .013);
      for (let i = 0; i < 4; i++) {
        const start = Math.PI * (.5 * i + .06 + halo * .09);
        fx.beginPath();
        fx.arc(0, 0, radius, start, start + Math.PI * .23 * (1 - halo * .55));
        fx.stroke();
      }
      fx.restore();
    }
    if (elapsed < 76) {
      const flash = 1 - elapsed / 76;
      fx.save();
      fx.globalAlpha = flash ** 1.65 * .78;
      fx.shadowBlur = 14;
      fx.shadowColor = '#ffb250';
      const blast = size * (.30 + (1 - flash) * .72);
      fx.translate(to.x, to.y);
      fx.rotate(bearing);
      segment(fx, [[-blast, 0], [blast, 0]], '#fff5d0', size * (.02 + .052 * flash));
      oval(fx, 0, 0, blast * .59, blast * .19, 0, '#fff6e0');
      fx.restore();
    }
    const flash = Math.max(0, 1 - elapsed / 145);
    drawTexture(textures.wild, to, size * (1.1 + (1 - flash) * .75), .1, flash * .43);
    drawShotParticles(fx, 'wild', elapsed, to, size, bearing, '#ffd47e');
  }

  function restArm(arm) {
    delete arm.node.dataset.active;
    delete arm.node.dataset.tracking;
    delete arm.node.dataset.kick;
    for (const joint of ['--upper', '--fore', '--wrist', '--kick', '--kick-compensation']) {
      arm.node.style.removeProperty(joint);
    }
  }

  function recoverArm(arm, duration) {
    if (reducedMotion.matches) {
      delete arm.node.dataset.braced;
      restArm(arm);
      return;
    }
    const joints = [arm.upper, arm.fore, arm.emitter];
    const from = joints.map(transformMatrix);
    arm.node.dataset.recovering = '';
    delete arm.node.dataset.braced;
    restArm(arm);
    const release = joints.map((joint, index) => {
      const rest = transformMatrix(joint);
      const sweep = angleDelta(jointAngle(from[index]), jointAngle(rest)) * 180 / Math.PI;
      const followThrough = Math.max(-1, Math.min(1, sweep / 28)) * [1.8, 2.8, 3.8][index];
      return animate(joint, [
        { transform: from[index].toString(), easing: 'cubic-bezier(.36,0,.28,1)' },
        { transform: rest.rotate(followThrough).toString(), offset: .78, easing: 'ease-in-out' },
        { transform: rest.toString() },
      ], { duration: duration - index * 18, delay: index * 30, fill: 'both' });
    });
    return Promise.allSettled(release.map((step) => step?.finished)).then(() => {
      release.forEach((step) => step?.cancel());
      delete arm.node.dataset.recovering;
    });
  }

  function animateEyes(keyframes, options) {
    return eyelids.map((lid, index) => animate(lid, keyframes, { ...options, delay: index * 16 }));
  }

  function reactToMultiplier(pose, transforms, recoilLook, recoilEyes) {
    if (reducedMotion.matches) return;
    const current = getComputedStyle(head).transform;
    const rise = (transforms ? -5.5 : -2.5) * pose.scale;
    animate(head, [
      { transform: current },
      { transform: `translate(${2 * pose.scale}px,${rise}px) rotate(${pose.lookTilt + (transforms ? -7 : 2.6)}deg)`,
        offset: .25, easing: 'ease-out' },
      { transform: pose.inspect, offset: .58, easing: 'ease-in-out' },
      { transform: 'none' },
    ], { duration: transforms ? 670 : 500, easing: 'cubic-bezier(.22,.57,.31,1)' });
    animateEyes([
      { transform: 'scaleY(.17)', opacity: .32 },
      { transform: `scaleY(${transforms ? .94 : .42})`, opacity: .95, offset: .19 },
      { transform: 'scaleY(0)', opacity: 0, offset: .59 },
      { transform: 'scaleY(0)', opacity: 0 },
    ], { duration: transforms ? 245 : 185, easing: 'ease-in-out' });
    recoilLook?.cancel();
    recoilEyes.forEach((eye) => eye?.cancel());
  }

  function chargeMuzzle(arm, cell, color, duration, offset, scale, overload) {
    if (reducedMotion.matches) return wait(duration);
    const started = performance.now();
    return new Promise((resolve) => {
      let lockStart;
      let wristAtLock;
      let lockedAt;
      function tick(now) {
        const progress = Math.min(1, (now - started) / duration);
        const frame = fitEffects();
        if (progress > .54) {
          if (lockStart === undefined) {
            lockStart = Math.min(progress, .92);
            wristAtLock = jointAngle(transformMatrix(arm.emitter));
            arm.node.style.setProperty('--wrist', `${wristAtLock}rad`);
            arm.node.dataset.tracking = '';
          }
          const weight = easeJoint(Math.min(1, (progress - lockStart) / (.97 - lockStart)));
          const angle = steerMuzzle(arm, center(cell.node), offset, wristAtLock, weight);
          const point = center(arm.muzzle);
          drawMuzzleCharge(progress, { x: point.x - frame.left, y: point.y - frame.top }, angle, color, scale);
          if (lockedAt === undefined && weight >= .94) {
            lockedAt = now;
            sfx.play('lockOn', overload);
          }
          if (lockedAt !== undefined) {
            const snap = Math.max(0, 1 - (now - lockedAt) / 94);
            const radius = (9 + 11 * (1 - snap)) * Math.max(.61, scale);
            fx.save();
            fx.globalAlpha = .68 * snap;
            oval(fx, point.x - frame.left, point.y - frame.top, radius * .58, radius, angle, null, '#f9fff0', 1.25);
            fx.restore();
          }
        }
        if (progress < 1) requestAnimationFrame(tick);
        else resolve();
      }
      requestAnimationFrame(tick);
    });
  }

  function recoilAt(elapsed) {
    if (elapsed <= 0 || elapsed >= 226) return 0;
    if (elapsed < 49) return easeJoint(elapsed / 49);
    if (elapsed < 155) return 1 - 1.14 * easeJoint((elapsed - 49) / 106);
    return -.14 * (1 - easeJoint((elapsed - 155) / 71));
  }

  async function firePulse(arm, cell, color, pose, hitEvent) {
    const motion = !reducedMotion.matches;
    const started = motion ? await new Promise(requestAnimationFrame) : performance.now();
    const { art } = symbols[cell.symbol];
    const clip = symbolMotion[art];
    const hot = hitEvent.symbol === WILD_SYMBOL;
    const transforms = cell.symbol !== WILD_SYMBOL && hot;
    const grows = hitEvent.factor > cell.multiplier;
    stage.dataset.shot = 'firing';
    phase.textContent = 'Laser Fired';
    if (!motion) {
      pose.windup?.cancel();
      pose.legWindup?.cancel();
      pose.look?.cancel();
      pose.eyes.forEach((eye) => eye?.cancel());
      releaseBreath(pose.breath);
      sfx.play('fire', hot && grows);
      await wait(35);
      impact(cell, color, 0, clip, hot && grows);
      await wait(35);
      revealFactor(cell, hitEvent);
      await wait(35);
      return started;
    }

    const target = center(cell.node);
    const muzzle = center(arm.muzzle);
    const shotAngle = Math.atan2(target.y - muzzle.y, target.x - muzzle.x);
    const shotDistance = Math.hypot(target.x - muzzle.x, target.y - muzzle.y);
    const flightTime = Math.round(Math.max(68, Math.min(115, 60 + shotDistance * .083)));
    const recoilForce = transforms ? 1.18 : 1;
    const kickX = -Math.cos(shotAngle) * 17 * pose.scale * recoilForce;
    const kickY = -Math.sin(shotAngle) * 12 * pose.scale * recoilForce;
    stage.dataset.gaze = 'recoil';
    arm.node.dataset.kick = '';
    shiftFooting(arms.indexOf(arm), recoilForce, .20, 470);
    animate(actorAction, [
      { transform: getComputedStyle(actorAction).transform, easing: 'cubic-bezier(.23,.35,.27,1)' },
      { transform: `translate(${kickX}px,${kickY + 2}px) rotate(-6.3deg) scale(1.023,.97)`, offset: .14, easing: 'ease-out' },
      { transform: `translate(${kickX * .31}px,3px) rotate(-3.2deg)`, offset: .43, easing: 'ease-out' },
      { transform: 'translate(2px,1px) rotate(1.4deg)', offset: .72, easing: 'ease-in-out' },
      { transform: 'translate(0,0) rotate(0)' },
    ], { duration: 470 });
    animate(stance, [
      { transform: getComputedStyle(stance).transform, easing: 'ease-out' },
      { transform: `translateY(${3 * pose.scale}px) rotate(-.85deg) scaleY(.956)`, offset: .19, easing: 'ease-out' },
      { transform: 'scaleY(.984)', offset: .55, easing: 'ease-in-out' },
      { transform: 'scaleY(1)' },
    ], { duration: 470 });
    const recoilLook = animate(head, [
      { transform: getComputedStyle(head).transform },
      { transform: `translate(${-3 * pose.scale}px,${3 * pose.scale}px) rotate(${(transforms ? 11 : 8) + pose.lookTilt * .5}deg)`,
        offset: .20, easing: 'ease-out' },
      { transform: `rotate(${pose.lookTilt - 2.6}deg)`, offset: .62 },
      { transform: pose.inspect },
    ], { duration: 450, easing: 'ease-out', fill: 'forwards' });
    const recoilEyes = animateEyes([
      { transform: 'scaleY(.27)', opacity: .76 },
      { transform: `scaleY(${transforms ? .65 : .42})`, opacity: .96, offset: .20 },
      { transform: 'scaleY(.17)', opacity: .32, offset: .63 },
      { transform: 'scaleY(.17)', opacity: .32 },
    ], { duration: 330, easing: 'ease-out', fill: 'both' });
    pose.windup?.cancel();
    pose.legWindup?.cancel();
    pose.look?.cancel();
    pose.eyes.forEach((eye) => eye?.cancel());

    return new Promise((resolve) => {
      let impactAt;
      let bearing;
      let bounce;
      let revealedAt;
      let landedAt;
      let burstAnchor;
      let wildMotion;
      let wildLabelRead = false;
      let pressure;
      let pressureAt;
      let burstAt;
      let wildTime = 0;
      let previousFrame = 0;
      let handReturn;
      let supportReturn;
      let breathReturn;
      let aftershockPlayed = false;
      let muzzleOrigin;
      let recoilSettled = false;
      let beamCutAt;
      const elbowDirection = arm === arms[0] ? -1 : 1;
      const gatherStart = clip.apex - .22;
      function tick(now) {
        const elapsed = now - started;
        if (beamCutAt === undefined && impactAt !== undefined && elapsed >= beamCollapse && elapsed < beamDuration) {
          beamCutAt = elapsed;
          sfx.play('beamTail', transforms);
        }
        const gatherAfter = (beamCutAt ?? beamCollapse) + 52;
        if (transforms && bounce) {
          // Keep separate visible beats for the burst and the landing when a frame is late.
          const next = wildTime + Math.min(42, elapsed - previousFrame);
          wildTime = elapsed < gatherAfter ? Math.min(next, clip.duration * gatherStart) : next;
          bounce.currentTime = Math.min(clip.duration, wildTime);
          if (pressure && !burstAnchor) pressure.currentTime = wildTime - pressureAt;
        }
        previousFrame = elapsed;
        const frame = fitEffects();
        const end = center(cell.node);
        const size = Math.min(cell.node.clientWidth, cell.node.clientHeight);
        if (!recoilSettled) {
          arm.node.style.setProperty('--kick', `${-12.6 * recoilForce * recoilAt(elapsed)}deg`);
          arm.node.style.setProperty('--kick-compensation', `${elbowDirection * 18.5 * recoilForce * recoilAt(elapsed - 12)}deg`);
          recoilSettled = elapsed >= 238;
        }
        if (elapsed < beamDuration) steerMuzzle(arm, end, pose.muzzleOffset);
        const start = center(arm.muzzle);
        const from = { x: start.x - frame.left, y: start.y - frame.top };
        const to = { x: end.x - frame.left, y: end.y - frame.top };
        muzzleOrigin ??= { x: from.x / Math.max(1, frame.width), y: from.y / Math.max(1, frame.height) };
        if (elapsed >= flightTime && impactAt === undefined) {
          stage.dataset.beamContact = '';
          if (transforms) board.dataset.wildFocus = '';
          impactAt = elapsed;
          bearing = Math.atan2(to.y - from.y, to.x - from.x);
          bounce = impact(cell, color, bearing, clip, hot && grows);
          if (transforms && bounce) {
            bounce.pause();
            bounce.currentTime = 0;
          }
        }
        const sinceImpact = impactAt === undefined ? -1 : elapsed - impactAt;
        const bounceProgress = transforms && bounce
          ? Math.min(1, wildTime / clip.duration)
          : bounce?.playState === 'finished' ? 1 : bounce ? bounce.effect.getComputedTiming().progress : sinceImpact / clip.duration;
        if (transforms && !pressure && !reducedMotion.matches && elapsed >= gatherAfter
          && bounceProgress >= gatherStart && bounceProgress < clip.apex) {
          const duration = (clip.apex - bounceProgress) * clip.duration;
          cell.node.style.setProperty('--wild-gather-time', `${duration}ms`);
          cell.node.dataset.wildPhase = 'compress';
          pressure = animate(cell.picture, [
            { transform: 'scale(1)', filter: 'brightness(1)', easing: 'ease-in' },
            { transform: 'scale(.91,1.05) rotate(2deg)', filter: 'brightness(1.18)', offset: .52, easing: 'ease-in' },
            { transform: 'scale(.69,.72) rotate(-5deg)', filter: 'brightness(1.64)' },
          ], { duration, fill: 'forwards' });
          pressure?.pause();
          if (pressure) pressure.currentTime = 0;
          pressureAt = wildTime;
          sfx.play('wildGather', duration);
        }
        if (bounceProgress >= clip.apex && revealedAt === undefined) {
          revealedAt = elapsed;
          const crest = center(cell.picture);
          stage.dataset.gaze = 'observe';
          if (grows) reactToMultiplier(pose, transforms, recoilLook, recoilEyes);
          if (transforms) {
            burstAnchor = { x: (crest.x - end.x) / size, y: (crest.y - end.y) / size };
            burstAt = wildTime;
          }
          wildMotion = revealFactor(cell, hitEvent, crest, bearing);
          pressure?.cancel();
        }
        const burstAge = burstAnchor ? wildTime - burstAt : Infinity;
        const conversion = wildMotion?.conversion;
        if (conversion) {
          const duration = conversion.effect.getTiming().duration;
          if (burstAge >= duration) {
            conversion.cancel();
            wildMotion.conversion = null;
          } else conversion.currentTime = burstAge;
        }
        const touchedDown = transforms
          ? Boolean(burstAnchor) && burstAge >= symbolMotion.wild.convert.contact
          : bounceProgress >= clip.landing;
        if (landedAt === undefined && touchedDown) {
          landedAt = elapsed;
          supportReturn = Promise.resolve(recoverArm(pose.support, transforms ? 404 : 355));
          if (transforms) {
            cell.node.dataset.wildPhase = 'seat';
            sfx.play('wildSeat');
          } else {
            sfx.play('rebound', { art: symbols[cell.symbol].art, hot });
          }
        }
        if (elapsed >= beamDuration && arm.node.hasAttribute('data-active')) {
          handReturn = Promise.resolve(recoverArm(arm, transforms ? 480 : 425));
          delete stage.dataset.shot;
        }
        if (!breathReturn && handReturn && supportReturn) {
          breathReturn = Promise.all([handReturn, supportReturn]).then(() => releaseBreath(pose.breath));
        }
        if (wildMotion) {
          const { tally } = wildMotion;
          if (tally) tally.currentTime = Math.min(wildTallyDuration, burstAge);
          if (!wildLabelRead && burstAge >= wildTallyRead) {
            wildLabelRead = true;
            sfx.play('wildRead');
          }
          if (burstAge >= wildTallyDuration) {
            tuckTally(cell);
            delete board.dataset.wildFocus;
            delete board.dataset.focus;
            wildMotion = null;
          }
        } else if (!transforms && revealedAt !== undefined && elapsed - revealedAt >= tallyDuration * .62) {
          delete board.dataset.focus;
        }
        const landingAge = landedAt === undefined ? Infinity : elapsed - landedAt;
        if (revealedAt === undefined || cell.node.hasAttribute('data-tally-flying') || bounceProgress < 1 || burstAge < 600 || landingAge < 290) {
          drawBeam(sinceImpact === 0 ? flightTime : elapsed, flightTime, from, to, color, transforms, pose.scale);
          if (now === started) sfx.play('fire', hot && grows);
          drawShotParticles(fx, 'muzzle', elapsed, {
            x: muzzleOrigin.x * frame.width, y: muzzleOrigin.y * frame.height,
          }, Math.max(32, 56 * pose.scale), shotAngle, color);
          if (sinceImpact >= 0 && (!transforms || revealedAt === undefined)) drawImpact(sinceImpact, to, color, size, bearing, transforms);
          const wakeEnd = transforms ? gatherStart : clip.apex + .075;
          if (bounceProgress > .075 && bounceProgress < wakeEnd) {
            const crest = center(cell.picture);
            drawSymbolWake(fx, art, { x: crest.x - frame.left, y: crest.y - frame.top }, size,
              (bounceProgress - .075) / (wakeEnd - .075), bearing);
          }
          if (burstAge < 600) {
            if (burstAge >= wildAftershockDelay && !aftershockPlayed) {
              aftershockPlayed = true;
              sfx.play('aftershock');
            }
            const point = { x: to.x + burstAnchor.x * size, y: to.y + burstAnchor.y * size };
            drawWildBurst(burstAge, point, size, bearing);
          } else if (pressure && revealedAt === undefined) {
            const crest = center(cell.picture);
            const point = { x: crest.x - frame.left, y: crest.y - frame.top };
            drawWildCharge((wildTime - pressureAt) / (clip.apex * clip.duration - pressureAt), point, size);
          }
          if (landingAge < 290) drawLanding(landingAge, to, size, color);
          requestAnimationFrame(tick);
        } else {
          if (transforms) bounce?.cancel();
          recoilLook?.cancel();
          recoilEyes.forEach((eye) => eye?.cancel());
          resolve(breathReturn?.then(() => started) ?? started);
        }
      }
      tick(started);
    });
  }

  async function aimAndFire(hit, sequence, previousShot) {
    const cell = cells[hit.index];
    const arm = arms[sequence % arms.length];
    const support = arms[(sequence + 1) % arms.length];
    const color = hit.symbol === WILD_SYMBOL ? '#ffd17b' : pulseColors[sequence];
    const overload = hit.symbol === WILD_SYMBOL && cell.symbol !== WILD_SYMBOL;
    const chargeTime = sequence === 0 ? firstChargeTime : nextChargeTime;
    if (previousShot !== undefined && !reducedMotion.matches) {
      await wait(Math.max(0, previousShot + shotInterval - chargeTime - performance.now()));
    }
    phase.textContent = 'Charging Blasters';
    sfx.duck(.42);
    cell.node.dataset.target = '';
    board.dataset.focus = '';
    stage.style.setProperty('--pulse', color);
    stage.style.setProperty('--charge-time', `${chargeTime}ms`);
    stage.toggleAttribute('data-overload', overload);
    stage.dataset.shot = 'charged';
    const breath = braceBreath(chargeTime);
    const restingUpper = jointAngle(transformMatrix(arm.upper));
    arm.node.dataset.active = '';
    support.node.dataset.braced = '';
    const offset = muzzleOffset(arm);
    const angle = trackTarget(arm, cell.node, offset, restingUpper);
    const scale = Math.min(1, rig.getBoundingClientRect().width / 310);
    const forward = Math.cos(angle);
    const body = `translate(${forward * 8 * scale}px,${(1 + Math.sin(angle) * 4.4) * scale}px) rotate(${3.7 * forward}deg) scale(1.022,.98)`;
    const knees = `translateY(${1.2 * scale}px) scaleY(.99)`;
    const lookTilt = -3.5 + Math.sin(angle) * 9;
    const look = `translate(${(1 + 2 * forward) * scale}px,${Math.sin(angle) * 2.5 * scale}px) rotate(${lookTilt}deg)`;
    const inspect = `translate(${3.5 * scale}px,${(1 + Math.sin(angle)) * scale}px) rotate(${lookTilt + 1.8}deg)`;
    const windup = animate(actorAction, [
      { transform: getComputedStyle(actorAction).transform, easing: 'ease-out' },
      { transform: `translate(${-4.8 * scale}px,${6.6 * scale}px) rotate(-3.2deg) scale(1.022,.971)`, offset: .28, easing: 'cubic-bezier(.18,.68,.27,1)' },
      { transform: body, offset: .70 }, { transform: body },
    ], { duration: chargeTime, fill: 'forwards' });
    const legWindup = animate(stance, [
      { transform: getComputedStyle(stance).transform, easing: 'ease-out' },
      { transform: `translateY(${1.6 * scale}px) scaleY(.956)`, offset: .22, easing: 'ease-out' },
      { transform: knees, offset: .7 }, { transform: knees },
    ], { duration: chargeTime, fill: 'forwards' });
    if (!reducedMotion.matches) shiftFooting(arms.indexOf(arm), .72, .25, chargeTime * .92);
    const headPose = animate(head, [
      { transform: getComputedStyle(head).transform, easing: 'cubic-bezier(.2,.76,.32,1)' },
      { transform: look, offset: .33 },
      { transform: look },
    ], { duration: chargeTime, fill: 'forwards' });
    if (!reducedMotion.matches) stage.dataset.gaze = 'aim';
    const eyes = animateEyes([
      { transform: 'scaleY(0)', opacity: 0 },
      { transform: 'scaleY(.18)', opacity: .54, offset: .32 },
      { transform: 'scaleY(.27)', opacity: .76, offset: .72 },
      { transform: 'scaleY(.27)', opacity: .76 },
    ], { duration: chargeTime, fill: 'forwards' });
    meter(sequence + 1);
    sfx.play('charge', { sequence, duration: reducedMotion.matches ? 35 : chargeTime, overload });
    if (sequence === 0) {
      cells.filter((source) => source.symbol === ENERGY_SYMBOL).forEach((source, index) => {
        signalSymbol(source, { strength: .84, rate: .86, delay: Math.min(index * 28, 112) });
      });
    }
    await chargeMuzzle(arm, cell, color, chargeTime, offset, scale, overload);
    const firedAt = await firePulse(arm, cell, color, {
      support, scale, lookTilt, inspect, windup, legWindup, breath,
      eyes, look: headPose, muzzleOffset: offset,
    }, hit);
    restArm(arm);
    delete support.node.dataset.braced;
    delete stage.dataset.shot;
    delete stage.dataset.beamContact;
    delete stage.dataset.overload;
    delete stage.dataset.gaze;
    stage.style.removeProperty('--charge-time');
    delete board.dataset.focus;
    delete board.dataset.wildFocus;
    delete cell.node.dataset.target;
    delete cell.node.dataset.wildPhase;
    cell.node.style.removeProperty('--wild-gather-time');
    cell.node.classList.remove('is-hit');
    tuckTally(cell);
    return firedAt;
  }

  function showWinLines(wins, smallWin) {
    if (!wins.length || reducedMotion.matches) return;
    phase.textContent = `${wins.length} winning ${wins.length === 1 ? 'line' : 'lines'}`;
    board.dataset.payout = '';
    const featured = [...wins].sort((first, second) => second.score - first.score).slice(0, smallWin ? 2 : 3).reverse();
    const featuredCells = new Set(featured.flatMap(({ indices }) => indices));
    const otherCells = [...new Set(wins.flatMap(({ indices }) => indices))]
      .filter((index) => !featuredCells.has(index));
    const lineGap = smallWin ? 112 : 140;
    const traceTime = smallWin ? 195 : 240;
    const echoTime = smallWin ? 110 : 150;
    const duration = (featured.length - 1) * lineGap + traceTime + (smallWin ? 160 : 340);
    return new Promise((resolve) => {
      let previous;
      let elapsed = 0;
      let width;
      let height;
      let paths;
      let sounded = 0;
      let footprint;
      let anchors;
      const lit = new Map();
      function traceLines(now) {
        elapsed += Math.min(42, now - (previous ?? now));
        previous = now;
        const frame = fitEffects();
        if (elapsed >= duration) {
          resolve();
          return;
        }
        if (width !== frame.width || height !== frame.height) {
          width = frame.width;
          height = frame.height;
          footprint = Math.min(cells[0].node.clientWidth, cells[0].node.clientHeight) * .63;
          anchors = new Map([...featuredCells].map((index) => {
            const point = center(cells[index].node);
            return [index, [point.x - frame.left, point.y - frame.top]];
          }));
          paths = featured.map((win) => {
            const path = win.indices.map((cellIndex) => anchors.get(cellIndex));
            let length = 0;
            const arrivals = path.map(([x, y], point) => {
              if (point) length += Math.hypot(x - path[point - 1][0], y - path[point - 1][1]);
              return length;
            });
            return { path, length, arrivals, indices: win.indices };
          });
        }
        paths.forEach(({ path, length, arrivals, indices }, index) => {
          const age = elapsed - index * lineGap;
          if (age <= 0) return;
          const progress = Math.min(1, age / traceTime);
          const travel = length * (1 - (1 - progress) ** 2);
          for (const [point, distance] of arrivals.entries()) {
            const cellIndex = indices[point];
            if (travel < distance || lit.has(cellIndex)) continue;
            lit.set(cellIndex, elapsed);
            signalSymbol(cells[cellIndex], { rate: smallWin ? .80 : .96 });
            animate(cells[cellIndex].node, [
              { borderColor: '#d9bc76', boxShadow: 'inset 0 0 14px #ffca6144' },
              { borderColor: '#fff1c0', boxShadow: 'inset 0 0 18px #ffd268a0', offset: .25 },
              { borderColor: '#d9bc76', boxShadow: 'inset 0 0 14px #ffca6144' },
            ], { duration: 270, easing: 'ease-out' });
          }
          fx.save();
          // Let the newest trace come forward while earlier lines recede from the symbols.
          const nextTrace = index + 1 < featured.length
            ? Math.min(1, Math.max(0, (age - lineGap) / traceTime))
            : 0;
          fx.globalAlpha = Math.min(1, (duration - elapsed) / 120) * (1 - .57 * nextTrace);
          fx.setLineDash([travel, length + 1]);
          segment(fx, path, '#173c3c', smallWin ? 6.8 : 9);
          fx.shadowBlur = smallWin ? 8 : 12;
          fx.shadowColor = '#ffd772';
          segment(fx, path, '#e8b455', smallWin ? 3.5 : 5);
          fx.shadowBlur = 0;
          segment(fx, path, '#fff7d2', smallWin ? 1.6 : 2.1);
          if (progress === 1 && age < traceTime + echoTime) {
            const [x, y] = path.at(-1);
            const fade = 1 - (age - traceTime) / echoTime;
            fx.globalAlpha *= fade;
            oval(fx, x, y, 4 + 12 * (1 - fade), 2.5 + 6 * (1 - fade), 0, null, '#ffe9a3', 1.4);
          }
          if (progress === 1 && sounded <= index) {
            sfx.play('line', index);
            if (index === 0) otherCells.forEach((cellIndex) => {
              const column = Math.floor(cellIndex / ROW_COUNT);
              signalSymbol(cells[cellIndex], { strength: .52, rate: .83, delay: column * 28 });
            });
            sounded = index + 1;
          }
          fx.restore();
        });
        for (const [index, arrival] of lit) {
          const age = elapsed - arrival - 64;
          const lifetime = Math.min(235, duration - arrival - 64);
          if (age <= 0 || age >= lifetime) continue;
          const [x, y] = anchors.get(index);
          drawSymbolWake(fx, symbols[cells[index].symbol].art, { x, y }, footprint, age / lifetime, -.8, true);
        }
        requestAnimationFrame(traceLines);
      }
      requestAnimationFrame(traceLines);
    });
  }

  function showCard(kind, title, number, unit, finalNumber = number) {
    reward.dataset.kind = kind;
    reward.toggleAttribute('data-wide-amount', finalNumber.length >= 7);
    rewardEmblem.src = rewardArt[kind].src;
    rewardTitle.textContent = title;
    rewardNumber.textContent = number;
    reward.style.setProperty('--score-progress', '0');
    rewardUnit.textContent = unit;
    reward.hidden = false;
    animate(reward, [{ opacity: 0 }, { opacity: 1 }], { duration: 185, easing: 'ease-out' });
    animate(rewardStamp, [
      { transform: 'translateY(15px) scale(.66) rotate(-10deg)', opacity: 0, easing: 'cubic-bezier(.18,.74,.28,1)' },
      { transform: 'translateY(-5px) scale(1.14) rotate(-3deg)', opacity: 1, offset: .41 },
      { transform: 'translateY(2px) scale(.98) rotate(-4deg)', offset: .74 },
      { transform: 'translateY(0) scale(1) rotate(-4deg)' },
    ], { duration: 425 });
    animate(rewardEmblem, [
      { transform: 'translateY(12px) scale(.7) rotate(-8deg)', opacity: 0 },
      { transform: 'translateY(-3px) scale(1.08) rotate(3deg)', opacity: 1, offset: .63 },
      { transform: 'translateY(0) scale(1)', opacity: 1 },
    ], { duration: 420, delay: 80, easing: 'ease-out', fill: 'backwards' });
  }

  function popStamp() {
    animate(rewardStamp, [
      { transform: 'scale(1) rotate(-4deg)' },
      { transform: 'scale(1.13) rotate(-2deg)', offset: .3, easing: 'ease-out' },
      { transform: 'scale(.97) rotate(-4.5deg)', offset: .66, easing: 'ease-in-out' },
      { transform: 'scale(1) rotate(-4deg)' },
    ], { duration: 380 });
  }

  function countReward(from, to, duration, tier = 0, final = to) {
    if (reducedMotion.matches || from === to) return;
    return new Promise((resolve) => {
      let start;
      let previous = from;
      let lastUpdate = -Infinity;
      let lastBeat = -Infinity;
      function count(now) {
        start ??= now;
        const progress = reducedMotion.matches ? 1 : Math.min(1, (now - start) / duration);
        if (progress === 1 || now - lastUpdate >= 40) {
          lastUpdate = now;
          const fraction = tier ? progress ** 1.05 : 1 - (1 - progress) ** 1.7;
          const value = from + Math.round((to - from) * fraction);
          if (value !== previous) {
            previous = value;
            rewardNumber.textContent = `+${points.format(value)}`;
            reward.style.setProperty('--score-progress', String(value / final));
            const interval = 66 + 112 * (progress - .44) ** 2;
            if (value < to && (1 - progress) * duration >= 84 && now - lastBeat >= interval) {
              sfx.play('tick', { progress, tier });
              lastBeat = now;
            }
          }
        }
        if (progress < 1) requestAnimationFrame(count);
        else resolve();
      }
      requestAnimationFrame(count);
    });
  }

  function sealScore(score, duration = 216) {
    rewardNumber.textContent = `+${points.format(score)}`;
    reward.style.setProperty('--score-progress', '1');
    if (reducedMotion.matches) return;
    sfx.play('scoreSeal');
    return animate(rewardNumber, [
      { transform: 'scale(1)' },
      { transform: 'scale(1.1,.96)', offset: .28 },
      { transform: 'scale(1)' },
    ], { duration, easing: 'ease-out' });
  }

  async function flyScore(amount, receiver, { tier = 0, summary = false, smallWin = false, credits = [[receiver, amount]] } = {}) {
    if (!reducedMotion.matches) {
      const frame = game.getBoundingClientRect();
      const source = rewardNumber.getBoundingClientRect();
      // A change in the previous readout can move the receiver on wide layouts.
      const previous = credits.map(([readout, value]) => {
        const displayed = readout.textContent;
        readout.textContent = value;
        return displayed;
      });
      const target = receiver.getBoundingClientRect();
      credits.forEach(([readout], index) => { readout.textContent = previous[index]; });
      const transfer = document.createElement('strong');
      const plus = document.createElement('i');
      transfer.className = 'score-transfer';
      transfer.setAttribute('aria-hidden', 'true');
      plus.textContent = summary ? '' : '+';
      transfer.append(plus, amount);
      const numberStyle = getComputedStyle(rewardNumber);
      const targetStyle = getComputedStyle(receiver);
      transfer.style.fontSize = numberStyle.fontSize;
      transfer.style.color = numberStyle.color;
      game.append(transfer);
      const width = transfer.getBoundingClientRect().width;
      const originX = source.right - width / 2;
      const originY = source.top + source.height / 2;
      const scale = Number.parseFloat(targetStyle.fontSize) / Number.parseFloat(numberStyle.fontSize);
      const x = target.left + width * scale / 2 - originX;
      const y = target.top + target.height / 2 - originY;
      transfer.style.left = `${originX - frame.left}px`;
      transfer.style.top = `${originY - frame.top}px`;
      consoleBar.dataset.banking = summary ? 'summary' : 'flight';
      sfx.play(summary ? 'haulLift' : 'scoreLift', tier);
      const pose = (dx, dy, size, angle) =>
        `translate(calc(-50% + ${dx}px),calc(-50% + ${dy}px)) rotate(${angle}deg) scale(${size})`;
      const duration = summary ? 500 : tier ? 470 : smallWin ? 355 : 410;
      const weighted = summary || tier > 0;
      transfer.style.setProperty('--flight-time', `${duration}ms`);
      const flight = animate(transfer, [
        { transform: pose(0, 0, 1, 0), easing: 'cubic-bezier(.31,.63,.35,1)' },
        { transform: pose(x * .33, y * .2 - 11, .78, -6), offset: .32, easing: 'ease-in' },
        { transform: pose(x * .88, y * .78, .25 + scale * .75, 2), offset: .71, easing: 'cubic-bezier(.18,.62,.24,1)' },
        ...(weighted ? [{
          transform: pose(x * .99, y * .985 - 1.5, scale * 1.02, 0),
          offset: .90,
          easing: 'cubic-bezier(.22,.61,.36,1)',
        }] : []),
        { transform: pose(x, y, scale, 0), color: targetStyle.color, textShadow: targetStyle.textShadow },
      ], { duration, fill: 'both' });
      animate(plus, [{ opacity: 1 }, { opacity: 0 }], { duration: duration * .42, delay: duration * .27, fill: 'both' });
      rewardNumber.style.visibility = 'hidden';
      animate(reward, [{ opacity: 1 }, { opacity: 0 }], { duration: 300, fill: 'forwards' });
      try {
        await flight?.finished.catch(() => {});
      } finally {
        transfer.remove();
        rewardNumber.style.removeProperty('visibility');
      }
    }
    reward.hidden = true;
    reward.getAnimations().forEach((animation) => animation.cancel());
    delete consoleBar.dataset.banking;
    for (const [readout, value] of credits) readout.textContent = value;
  }

  function lightBankedScore(readout, duration = 265) {
    return animate(readout, [
      { filter: 'brightness(1)' },
      { filter: 'brightness(1.35)', offset: .34 },
      { filter: 'brightness(1)' },
    ], { duration });
  }

  function strikeReadout(readout, tier) {
    if (reducedMotion.matches) return;
    const duration = 280;
    const hold = 24 / duration;
    const contact = 60 / duration; // The wooden latch in settlement and haulBank.
    const rebound = .48;
    const press = 'cubic-bezier(.38,.08,.68,.88)';
    const lift = 'cubic-bezier(.18,.60,.42,1)';
    const frame = consoleBar.getBoundingClientRect();
    const ink = document.createRange();
    ink.selectNodeContents(readout);
    const box = ink.getBoundingClientRect();
    bankImpact.style.left = `${box.left + box.width / 2 - frame.left}px`;
    bankImpact.style.top = `${box.bottom - frame.top - 1}px`;
    bankImpact.style.width = `${Math.min(frame.width * .44, box.width + 34 + tier * 12)}px`;
    const compression = Math.min(frame.width < 390 ? 2.7 : 3.6, 1.65 + tier * .64);
    animate(consoleBar, [
      { '--bank-deck': '0px' },
      { '--bank-deck': '0px', offset: hold, easing: press },
      { '--bank-deck': `${compression}px`, offset: contact, easing: lift },
      { '--bank-deck': `${-compression * .26}px`, offset: rebound, easing: 'ease-in-out' },
      { '--bank-deck': '0px' },
    ], { duration });
    bankImpact.getAnimations().forEach((animation) => animation.cancel());
    animate(bankImpact, [
      { opacity: .88, transform: 'scale(.45,.49)', easing: 'cubic-bezier(.17,.62,.29,1)' },
      { opacity: .89, transform: 'scale(1.01,.73)', offset: .22, easing: 'ease-out' },
      { opacity: .36, transform: 'scale(1.26,.96)', offset: .55, easing: 'ease-out' },
      { opacity: 0, transform: 'scale(1.43,1.28)' },
    ], { duration: 245 + tier * 25 });
    return animate(readout, [
      { transform: 'scale(1)', filter: 'brightness(1)' },
      { transform: 'scale(1)', filter: 'brightness(1)', offset: hold, easing: press },
      { transform: 'translateY(2px) scale(1.12,.82)', filter: 'brightness(1.43)', offset: contact, easing: lift },
      { transform: 'translateY(-1px) scale(1.03,1.04)', filter: 'brightness(1.18)', offset: rebound, easing: 'ease-in-out' },
      { transform: 'scale(1)', filter: 'brightness(1)' },
    ], { duration });
  }

  async function bankScore(score, tier, inBonus, smallWin = false) {
    const target = inBonus ? featureScore : totalScore;
    await flyScore(points.format(score), lastScore, { tier, smallWin });
    stateBet.winBookEventAmount = score;
    sfx.play('settlement', tier);
    if (tier) {
      strikeReadout(lastScore, tier);
    } else {
      nod();
      animate(lastScore, [
        { transform: 'scale(1)', filter: 'brightness(1)' },
        { transform: 'translateY(1px) scale(1.08,.91)', filter: 'brightness(1.48)', offset: .12, easing: 'ease-out' },
        { transform: 'translateY(-1px) scale(1.04,1.07)', filter: 'brightness(1.23)', offset: .34, easing: 'ease-in-out' },
        { transform: 'scale(1)', filter: 'brightness(1)' },
      ], { duration: 345 });
    }
    if (!reducedMotion.matches) {
      consoleBar.dataset.banking = 'relay';
      const { left, width } = consoleTrace.getBoundingClientRect();
      const mask = (x, spread) => `inset(0 ${Math.max(0, width - (x - left) - spread)}px 0 ${Math.max(0, x - left - spread)}px)`;
      const from = center(lastScore).x;
      const to = center(target).x;
      const relay = animate(consoleTrace, [
        { opacity: .9, clipPath: mask(from, 12) },
        { opacity: 1, clipPath: mask((from + to) / 2, 32), offset: .54 },
        { opacity: .76, clipPath: mask(to, 17) },
      ], { duration: tier ? 190 : 175, easing: 'cubic-bezier(.33,.28,.27,1)' });
      await relay?.finished.catch(() => {});
      delete consoleBar.dataset.banking;
      animate(consoleTrace, [{ opacity: .76, clipPath: mask(to, 17) }, { opacity: 0, clipPath: mask(to, 28) }],
        { duration: 150, easing: 'ease-out' });
    }
    target.textContent = points.format(inBonus ? bonusTotal : total);
    if (!reducedMotion.matches) sfx.play('scoreBank');
    lightBankedScore(target);
    delete board.dataset.payout;
  }

  async function bigWin(score, tierCount, inBonus) {
    const outcome = winTiers[tierCount - 1].title;
    const reaction = cheer();
    stage.dataset.bigwin = '';
    sfx.duck(.38, .18);
    const first = reducedMotion.matches ? tierCount : 1;
    const finalNumber = `+${points.format(score)}`;
    showCard('score', winTiers[first - 1].title, first === 1 ? '+0' : finalNumber, scoreUnit(), finalNumber);
    if (!reducedMotion.matches) sfx.counting(true);
    let from = 0;
    for (let level = first; level <= tierCount; level++) {
      const title = winTiers[level - 1].title;
      rewardTitle.textContent = title;
      reward.dataset.tier = String(level);
      phase.textContent = title;
      sfx.play('tier', level);
      reaction.accent(level);
      if (level !== first) popStamp();
      if (level === first) await wait(160);
      const to = level < tierCount ? winTiers[level].at : score;
      const distance = to - from;
      const countTime = Math.min(1340, 520 + Math.log2(Math.max(1, distance)) * 52);
      await countReward(from, to, countTime, level, score);
      from = to;
    }
    sfx.counting(false);
    const seal = sealScore(score, 274);
    await seal?.finished.catch(() => {});
    await bankScore(score, tierCount, inBonus);
    reaction.release();
    delete reward.dataset.tier;
    delete stage.dataset.bigwin;
    phase.textContent = `${outcome} · +${points.format(score)}`;
    await wait(195);
    sfx.duck(1, .3);
  }

  async function settle(round, featureTransition, inBonus, smallWin) {
    const { score } = round;
    if (score === 0) {
      lastScore.textContent = '0';
      phase.textContent = 'No Win';
      if (!featureTransition) {
        sfx.play('quiet');
        animate(machineRail, [{ opacity: 1 }, { opacity: .48, offset: .24 }, { opacity: 1 }],
          { duration: 270, easing: 'ease-out' });
        await reactToReadout(round.hits.length ? 'spent' : 'empty');
      }
      return;
    }
    const tierCount = winTiers.filter(({ at }) => score >= at).length;
    if (tierCount) return bigWin(score, tierCount, inBonus);
    phase.textContent = 'Salvage Tally';
    sfx.duck(.55, .15);
    showCard('score', 'Salvage', '+0', scoreUnit());
    sfx.play('scoreOpen');
    await wait(smallWin ? 95 : 145);
    await countReward(0, score, smallWin ? 300 + score * .55 : 680);
    const seal = sealScore(score, smallWin ? 170 : 216);
    await seal?.finished.catch(() => {});
    await bankScore(score, 0, inBonus, smallWin);
    phase.textContent = `Salvaged · +${points.format(score)}`;
    sfx.duck(1, .25);
    await wait(smallWin ? 150 : 265);
  }

  function linkBeacons() {
    const beacons = cells.filter((cell) => cell.symbol === BEACON_SYMBOL).slice(0, 4);
    const gap = 86;
    return new Promise((resolve) => {
      let previous;
      let elapsed = 0;
      let linked = 0;
      let arrived = 0;
      let lastArrival = -Infinity;
      function draw(now) {
        elapsed += Math.min(42, now - (previous ?? now));
        previous = now;
        const frame = fitEffects();
        if (reducedMotion.matches || elapsed >= (beacons.length - 1) * gap + 282) {
          resolve();
          return;
        }
        while (linked < beacons.length && elapsed >= linked * gap) {
          sfx.play('beaconLink', linked);
          signalSymbol(beacons[linked], { rate: .75 });
          animate(beacons[linked].node, [
            { boxShadow: 'inset 0 0 20px #ffde8ed4, 0 0 18px #ffbf54a0' },
            { boxShadow: 'inset 0 0 0 transparent, 0 0 0 transparent' },
          ], { duration: 315, easing: 'ease-out' });
          linked++;
        }
        const gate = center(board);
        while (arrived < linked && elapsed >= arrived * gap + 233) {
          arrived++;
          lastArrival = elapsed;
          sfx.play('gateContact', arrived);
          if (arrived === 3) reactToReadout('gate');
        }
        if (arrived) {
          const pulse = Math.max(0, 1 - (elapsed - lastArrival) / 145);
          const source = { x: gate.x - frame.left, y: gate.y - frame.top };
          drawEmitterHalation(fx, source, 11 + arrived * 6, '#ffc978', pulse * (.24 + arrived * .075), -.12);
          fx.save();
          fx.globalAlpha = .34 + pulse * .46;
          const radius = 9 + arrived * 4 + (1 - pulse) * 8;
          oval(fx, source.x, source.y, radius, radius * .54, -.12, null, '#ffd78f', 1.5);
          oval(fx, source.x, source.y, radius * .52, radius * .29, .12, null, '#fff3c8', 1.2);
          fx.restore();
        }
        beacons.slice(0, linked).forEach((cell, index) => {
          const age = (elapsed - index * gap) / 315;
          if (age >= 1) return;
          const from = center(cell.node);
          const travel = Math.min(1, age / .74);
          const at = (p) => [
            from.x + (gate.x - from.x) * p - frame.left,
            from.y + (gate.y - from.y) * p - Math.sin(p * Math.PI) * 24 - frame.top,
          ];
          const end = at(travel);
          fx.save();
          fx.globalAlpha = (1 - age) * .92;
          fx.shadowBlur = 11;
          fx.shadowColor = '#ffd583';
          segment(fx, [at(Math.max(0, travel - .20)), end], '#ffd583', 2.8);
          oval(fx, ...end, 3.7 + 5 * travel, 2.8 + 4 * travel, 0, null, '#fff1c6', 1.4);
          fx.restore();
        });
        requestAnimationFrame(draw);
      }
      requestAnimationFrame(draw);
    });
  }

  function chamberActing(entering, cueAt, duration) {
    const unit = Math.min(1, rig.clientWidth / 286);
    const pull = cueAt * .68;
    const answer = Math.min(.81, cueAt + .19);
    const turns = entering ? [[-27, 18, -7], [-22, 19, -9]] : [[21, -24, 9], [18, -20, 7]];
    const actors = [
      [rig, `translate(${-7 * unit}px,${5 * unit}px) rotate(-2.8deg)`,
        `translate(${(entering ? 8 : -5) * unit}px,${(entering ? 6 : -7) * unit}px) rotate(${entering ? 3.5 : -3.8}deg)`,
        `translate(${(entering ? 5 : 4) * unit}px,${(entering ? -10 : 5) * unit}px) rotate(${entering ? 1.2 : 1.8}deg)`],
      [head, 'rotate(-8deg)', `rotate(${entering ? 10 : -11}deg)`, `rotate(${entering ? 6 : 8}deg)`],
      [stance, 'scaleY(.962)', `scaleY(${entering ? .943 : .978})`, `scaleY(${entering ? 1.016 : .942})`],
      [actorAction, 'rotate(-1.7deg)', `rotate(${entering ? 2.1 : -1.8}deg)`, `rotate(${entering ? -1.4 : 1.8}deg)`],
    ].map(([node, anticipate, crest, recover]) => [node, getComputedStyle(node).transform, anticipate, crest, recover, 'none']);
    // The idle arm sway is held at the sampled pose while the water moves the whole rig.
    for (const [index, arm] of arms.entries()) {
      [arm.upper, arm.fore, arm.emitter].forEach((joint, axis) => {
        const rest = transformMatrix(joint);
        const angle = turns[index][axis] * (.68 + .32 * unit);
        actors.push([joint, rest.toString(), rest.rotate(-angle * .32).toString(),
          rest.rotate(angle).toString(), rest.rotate(angle * .52).toString(), rest.toString()]);
      });
    }
    clearReadoutReaction();
    const ease = 'cubic-bezier(.33,.0,.24,1)';
    return actors.map(([node, from, anticipate, crest, recover, end]) => animate(node, [
      { transform: from, easing: ease },
      { transform: anticipate, offset: pull, easing: ease },
      { transform: crest, offset: cueAt, easing: ease },
      { transform: recover, offset: answer, easing: ease },
      { transform: end },
    ], { duration, fill: 'both' }));
  }

  async function crossChamber(entering, onReveal) {
    const crossingCue = entering ? 'dive' : 'surface';
    function reveal() {
      meter(0);
      showBonus(entering ? .48 : .68);
      onReveal();
      sfx.play(entering ? 'bonus' : 'surfaceSeal');
    }
    if (reducedMotion.matches) {
      clearReadoutReaction();
      reveal();
      return;
    }
    glance?.cancel();
    stage.dataset.crossing = crossingCue;
    diveWash.hidden = false;
    const duration = entering ? 670 : 620;
    const cueAt = entering ? .43 : .46;
    const cueTime = cueAt * duration;
    const acting = chamberActing(entering, cueAt, duration);
    const stow = entering ? null : animate(featureReadout, [
      { opacity: 1, translate: '0 0' },
      { opacity: .85, translate: '0 1px', offset: .48 },
      { opacity: 0, translate: '0 7px' },
    ], { duration: cueTime, easing: 'ease-in-out', fill: 'both' });
    const motion = [...acting, stow].filter(Boolean);
    motion.forEach((track) => { track.pause(); track.currentTime = 0; });
    let switched = false;
    await new Promise((resolve) => {
      let previous;
      let elapsed = 0;
      const pulse = (time, delay) => Math.sin(Math.PI * Math.max(0, Math.min(1, (time - delay) / .82))) ** 2;
      function draw(now) {
        if (!board.isConnected) {
          resolve();
          return;
        }
        if (previous === undefined) {
          if (!entering) sfx.duck(.32, .105);
          sfx.play(crossingCue);
        }
        elapsed += Math.min(42, now - (previous ?? now));
        previous = now;
        // Paint the water crest and the matching actor pose before moving past the reveal.
        if (!switched && elapsed >= cueTime) elapsed = cueTime;
        const progress = Math.min(1, elapsed / duration);
        acting.forEach((track) => { if (track) track.currentTime = Math.min(elapsed, duration); });
        if (stow && !switched) stow.currentTime = Math.min(elapsed, cueTime);
        if (!switched && (elapsed >= cueTime || reducedMotion.matches)) {
          switched = true;
          stow?.cancel();
          reveal();
        }
        if (progress >= 1 || reducedMotion.matches) {
          resolve();
          return;
        }
        const frame = fitEffects();
        const surface = board.getBoundingClientRect();
        drawGateRipple(fx, {
          x: surface.left - frame.left, y: surface.top - frame.top,
          width: surface.width, height: surface.height,
        }, entering ? progress : 1 - progress);
        const wash = progress < cueAt ? progress / cueAt : (1 - progress) / (1 - cueAt);
        diveWash.style.opacity = String(easeJoint(wash) * .74);
        diveWash.style.transform = `translateY(${(entering ? 1 : -1) * (progress - cueAt) * 11}px) scaleX(${entering ? .48 + progress * .70 : 1.15 - progress * .54})`;
        stage.style.setProperty('--halo-left', String(pulse(progress, entering ? .03 : .15)));
        stage.style.setProperty('--halo-right', String(pulse(progress, entering ? .15 : .03)));
        requestAnimationFrame(draw);
      }
      requestAnimationFrame(draw);
    });
    motion.forEach((track) => track.cancel());
    fitEffects();
    diveWash.hidden = true;
    diveWash.style.removeProperty('opacity');
    diveWash.style.removeProperty('transform');
    delete stage.dataset.crossing;
    stage.style.removeProperty('--halo-left');
    stage.style.removeProperty('--halo-right');
  }

  async function dismissFeatureCard() {
    const exit = animate(reward, [
      { opacity: 1, transform: 'none' },
      { opacity: 0, transform: 'translateY(7px) scale(.98)' },
    ], { duration: 235, easing: 'ease-in', fill: 'forwards' });
    await exit?.finished.catch(() => {});
    reward.hidden = true;
    exit?.cancel();
  }

  async function bankHaul(title, score, { lastRoundScore, surfacing = false } = {}) {
    const cap = lastRoundScore !== undefined;
    const amount = points.format(score);
    if (!featureReadout.hidden) featureLeft.textContent = '0';
    showCard('haul', title, amount, scoreUnit());
    reward.toggleAttribute('data-cap', cap);
    sfx.duck(.43, .15);
    sfx.play(cap ? 'maxSalvage' : 'scoreOpen');
    await wait(cap ? 840 : 630);
    const windup = animate(rewardNumber, [
      { transform: 'none' },
      { transform: 'translateY(-3px) scale(1.08)', offset: .53, easing: 'ease-out' },
      { transform: 'none' },
    ], { duration: 156, easing: 'ease-in-out' });
    await windup?.finished.catch(() => {});
    const credits = [[totalScore, points.format(total)]];
    if (cap) {
      credits.push([lastScore, points.format(lastRoundScore)]);
      if (!featureReadout.hidden) credits.push([featureScore, points.format(bonusTotal)]);
    }
    await flyScore(amount, totalScore, { summary: true, credits });
    stateBet.winBookEventAmount = score;
    sfx.play('haulBank');
    const landed = strikeReadout(totalScore, cap ? 3 : 2);
    delete board.dataset.payout;
    delete reward.dataset.cap;
    // Start the outgoing wave once the console has rebounded and begun to settle.
    if (landed && surfacing) await wait(196);
    else await landed?.finished.catch(() => {});
  }

  async function surfaceFromFreeGame() {
    const readouts = [lastScore.parentElement, totalScore.parentElement];
    const positions = readouts.map((node) => node.getBoundingClientRect());
    await crossChamber(false, () => {
      cells.forEach((cell) => setLocked(cell, false));
      readouts.forEach((node, index) => {
        const address = node.getBoundingClientRect();
        const { left, top } = positions[index];
        animate(node, [
          { translate: `${left - address.left}px ${top - address.top}px` },
          { translate: '0 0' },
        ], { duration: 310, easing: 'cubic-bezier(.18,.67,.26,1)' });
      });
      phase.textContent = 'Ready';
      sfx.duck(.60, .22);
    });
    sfx.duck(1, .32, true);
  }

  async function enterFreeGame(scans) {
    phase.textContent = 'Beacons Syncing';
    sfx.duck(.33, .14);
    if (!reducedMotion.matches) await linkBeacons();
    await crossChamber(true, () => {
      phase.textContent = `${scans} Free Spins`;
      showCard('bonus', mode.startingScans ? mode.label : 'Free Spins', String(scans), 'Spins');
      sfx.duck(.65, .22);
      animate(featureReadout, [
        { transform: 'translateY(6px) scale(.92)', opacity: .45 },
        { transform: 'translateY(-2px) scale(1.04)', opacity: 1, offset: .58 },
        { transform: 'translateY(0) scale(1)', opacity: 1 },
      ], { duration: 430, easing: 'ease-out' });
    });
    await wait(295);
    await dismissFeatureCard();
    sfx.duck(1, .37);
  }

  function updateWallet(wallet) {
    if (!Number.isSafeInteger(wallet?.amount) || !wallet.currency) throw new Error('Invalid Stake balance');
    balance = wallet.amount;
    stakeCurrency = wallet.currency;
    stateBet.currency = stakeCurrency;
    stateBet.balanceAmount = balance / WALLET_SCALE;
  }

  function selectMode(nextMode) {
    mode = nextMode;
    stateBet.activeBetModeKey = mode.name.toUpperCase();
    modeChoices.forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.modeChoice === mode.name)));
  }

  function setWagerOptions(levels, selected) {
    wager = selected;
    const amounts = [...new Set([...levels, selected])].filter((amount) => Number.isSafeInteger(amount) && amount > 0);
    stateConfig.betAmountOptions = amounts.map((amount) => amount / WALLET_SCALE);
    stateBet.betAmount = selected / WALLET_SCALE;
    stateBet.wageredBetAmount = stakeCurrency && selected ? stateBet.betAmount : POINTS_PER_BET;
  }

  async function connectStake() {
    const data = await stake.load();
    const active = data.round?.active ? data.round : null;
    if (isReplay) {
      const events = readStakeBook(data.round);
      stakeCurrency = data.currency || '';
      if (stakeCurrency) stateBet.currency = stakeCurrency;
      setWagerOptions([], Number.isSafeInteger(data.amount) ? data.amount : 0);
      selectMode(BET_MODES.find(({ name }) => name === data.round.mode.toLowerCase()));
      replayBook = { events };
    } else {
      updateWallet(data.balance);
      jurisdiction = data.config?.jurisdiction ?? {};
      Object.assign(stateConfig.jurisdiction, jurisdiction);
      stateConfig.minBet = (data.config?.minBet ?? 0) / WALLET_SCALE;
      stateConfig.maxBet = (data.config?.maxBet ?? 0) / WALLET_SCALE;
      stateConfig.stepBet = (data.config?.stepBet ?? 0) / WALLET_SCALE;
      const levels = data.config?.betLevels ?? [];
      const selected = active?.amount ?? data.config?.defaultBetLevel ?? levels[0];
      if (!Number.isSafeInteger(selected) || selected <= 0) throw new Error('Missing Stake level');
      setWagerOptions(levels, selected);
      if (active) {
        const events = readStakeBook(active);
        const restoredMode = BET_MODES.find(({ name }) => name === active.mode?.toLowerCase());
        const cursor = Number(active.event ?? 0);
        if (!restoredMode || !Number.isInteger(cursor) || cursor < 0 || cursor >= events.length) {
          throw new Error('Invalid Stake progress');
        }
        selectMode(restoredMode);
        walletRound = true;
        roundStarted = performance.now();
        pendingSpins = events.slice(cursor);
        const previous = events[cursor - 1];
        total = events.slice(0, cursor).reduce((sum, spin) => sum + spin.score, 0);
        bonusTotal = total - (cursor ? events[0].score : 0);
        totalScore.textContent = points.format(total - bonusTotal);
        lastScore.textContent = points.format(previous?.score ?? 0);
        stateBet.winBookEventAmount = previous?.score ?? 0;
        featureScore.textContent = points.format(bonusTotal);
        bonus = previous?.nextBonus ?? null;
        if (previous) {
          previous.board.forEach((symbol, index) => setSymbol(cells[index], symbol));
          for (const hit of previous.hits) setSymbol(cells[hit.index], hit.symbol);
        }
        for (const lock of bonus?.locks ?? []) {
          setLocked(cells[lock.index], true);
          setMultiplier(cells[lock.index], lock.factor);
        }
        showBonus();
      }
      for (const choice of modeChoices) {
        choice.disabled = Boolean(jurisdiction.disabledBuyFeature && choice.dataset.modeChoice !== 'base');
      }
    }
    connected = true;
    retry.hidden = true;
  }

  function connectFromMenu() {
    if (!stake || connecting || connected) return;
    retry.hidden = true;
    stateXstate.value = 'rendering';
    phase.textContent = 'Connecting to Stake';
    connecting = connectStake().then(() => {
      phase.textContent = isReplay ? 'Replay Ready' : walletRound ? 'Resume Round' : 'Ready';
    }).catch(() => {
      phase.textContent = 'Stake Unavailable';
      retry.hidden = false;
    }).finally(() => {
      stateXstate.value = 'idle';
      connecting = null;
    });
  }

  async function closeStakeRound() {
    const delay = (jurisdiction.minimumRoundDuration ?? 0) - (performance.now() - roundStarted);
    if (delay > 0) await new Promise((resolve) => setTimeout(resolve, delay));
    const data = await stake.end();
    updateWallet(data.balance);
    walletRound = false;
    retry.hidden = true;
  }

  async function playRound() {
    if (isPlaying || help.open || modeMenu.open || confirmMode.open || game.inert) return false;
    isPlaying = true;
    stateXstate.value = 'bet';
    stateReplay.running = isReplay;
    fastReels = false;
    consoleBar.dataset.activity = 'scanning';
    const audioReady = sfx.unlock();
    try {
      if (stake && !connected) {
        await (connecting ??= connectStake().finally(() => { connecting = null; }));
        if (!connected) throw new Error('Stake session is unavailable');
      }
      if (walletRound && !pendingSpins.length) {
        await closeStakeRound();
        phase.textContent = 'Ready';
        return true;
      }
      if (!pendingSpins.length) {
        if (!isReplay) {
          selectMode(BET_MODES.find(({ name }) => name === stateBet.activeBetModeKey.toLowerCase()) ?? BET_MODES[0]);
          if (stake) {
            wager = Math.round(stateBet.betAmount * WALLET_SCALE);
            stateBet.wageredBetAmount = wager / WALLET_SCALE;
          }
        }
        if (stake && !isReplay && (balance < wager * mode.cost || (jurisdiction.disabledBuyFeature && mode.cost > 1))) {
          phase.textContent = balance < wager * mode.cost ? 'Insufficient Balance' : 'Mode Unavailable';
          if (balance < wager * mode.cost) stateModal.modal = { name: 'message', message: 'insufficientFunds' };
          return false;
        }
        if (replayBook || stake) {
          total = 0;
          totalScore.textContent = points.format(0);
          lastScore.textContent = points.format(0);
        }
        if (replayBook) pendingSpins = [...replayBook.events];
        else if (stake) {
          connected = false;
          const data = await stake.play({ amount: wager, currency: stakeCurrency, mode: mode.name });
          updateWallet(data.balance);
          pendingSpins = [...readStakeBook(data.round)];
          walletRound = data.round.active === true;
          roundStarted = performance.now();
          connected = true;
        } else {
          pendingSpins = prepareBet({ mode, intro: showIntro && mode.cost === 1 }).rounds;
          showIntro = false;
        }
      }
      const round = pendingSpins[0];
      stateBet.winBookEventAmount = 0;
      if (walletRound) await stake.mark(round.index);
      board.dataset.roundMotion = '';
      meter(0);
      const locks = new Map((bonus?.locks ?? []).map(({ index, factor }) => [index, factor]));
      cells.forEach((cell, index) => {
        setLocked(cell, locks.has(index));
        setMultiplier(cell, locks.get(index) ?? 1);
        delete cell.node.dataset.win;
      });
      const inBonus = Boolean(bonus);
      const hasShots = round.hits.length > 0;
      await audioReady;
      if (!reducedMotion.matches) readyForSpin();
      await spinColumns(round);
      consoleBar.dataset.activity = hasShots ? 'firing' : 'settling';
      clearReadoutReaction();
      delete machineRail.dataset.signal;
      let previousShot;
      for (const [sequence, hit] of round.hits.entries()) {
        previousShot = await aimAndFire(hit, sequence, previousShot);
      }
      consoleBar.dataset.activity = 'settling';
      if (hasShots) sfx.duck(1, .3);
      for (const index of round.winningCells) cells[index].node.dataset.win = '';
      const smallWin = round.score > 0 && round.score < 200;
      await showWinLines(round.wins, smallWin);
      const featureTransition = round.maxWin || round.awardedScans || round.extraScans || (inBonus && !round.nextBonus);
      total += round.score;
      if (inBonus) bonusTotal += round.score;
      if (!round.maxWin) await settle(round, featureTransition, inBonus, smallWin);
      bonus = round.nextBonus;
      if (round.maxWin) {
        phase.textContent = 'Max Win';
        await bankHaul('Max Win', MAX_WIN_POINTS, { lastRoundScore: round.score, surfacing: inBonus });
        if (inBonus) await surfaceFromFreeGame();
        else {
          cells.forEach((cell) => setLocked(cell, false));
          sfx.duck(1, .25);
        }
      } else if (round.awardedScans) {
        bonusTotal = 0;
        featureScore.textContent = '0';
        await enterFreeGame(round.awardedScans);
      } else if (round.extraScans) {
        phase.textContent = `Beacons Charged · +${round.extraScans} Spins`;
        showCard('bonus', 'Signal Boost', `+${round.extraScans}`, 'Spins');
        featureLeft.textContent = String(bonus.remaining - round.extraScans);
        await wait(285);
        showBonus();
        sfx.play('bonusRefill');
        animate(featureLeft, [
          { transform: 'scale(.92)', filter: 'brightness(.9)' },
          { transform: 'scale(1.24)', filter: 'brightness(1.48)', offset: .48 },
          { transform: 'scale(1)', filter: 'brightness(1)' },
        ], { duration: 355, easing: 'ease-out' });
        await wait(475);
        await dismissFeatureCard();
      } else if (inBonus && !bonus) {
        phase.textContent = 'Free Spins Complete';
        await bankHaul('Total Salvage', bonusTotal, { surfacing: true });
        await surfaceFromFreeGame();
      }
      showBonus();
      pendingSpins.shift();
      if (walletRound && !pendingSpins.length) await closeStakeRound();
      if (!pendingSpins.length && !isReplay && mode.startingScans) selectMode(BET_MODES[0]);
      return true;
    } catch (error) {
      if (!stake) throw error;
      phase.textContent = walletRound && !pendingSpins.length ? 'Retry Settlement' : 'Stake Unavailable · Retry';
      retry.hidden = connected && !walletRound;
      console.error(error?.message ?? 'Stake request failed');
      return false;
    } finally {
      sfx.counting(false);
      clearReadoutReaction();
      delete machineRail.dataset.signal;
      delete board.dataset.roundMotion;
      delete board.dataset.payout;
      delete stage.dataset.gaze;
      delete stage.dataset.beamContact;
      delete stage.dataset.overload;
      isPlaying = false;
      stateXstate.value = 'idle';
      stateReplay.running = false;
      eventEmitter.broadcast({ type: 'stopButtonEnable' });
      delete consoleBar.dataset.activity;
      delete consoleBar.dataset.banking;
    }
  }

  const listenerOptions = { signal: listeners.signal };
  retry.addEventListener('click', () => {
    if (walletRound && connected) playRound();
    else connectFromMenu();
  }, listenerOptions);
  let symbolPreview;
  help.addEventListener('click', (event) => {
    const item = event.target.closest('[data-preview-symbol]');
    if (!item) return;
    symbolPreview?.cancel();
    const art = item.dataset.previewSymbol;
    const clip = symbolMotion[art];
    const picture = item.querySelector('img');
    const preview = animate(picture, symbolKeyframes(clip, {
      direction: .24, strength: symbolHitStrength[art], compact: true,
    }), { duration: clip.duration });
    symbolPreview = preview;
    if (!preview) return;
    item.dataset.previewing = '';
    const canvas = document.createElement('canvas');
    canvas.className = 'symbol-preview-wake';
    canvas.setAttribute('aria-hidden', 'true');
    item.append(canvas);
    const ratio = Math.min(devicePixelRatio || 1, 2);
    canvas.width = canvas.clientWidth * ratio;
    canvas.height = canvas.clientHeight * ratio;
    const context = canvas.getContext('2d');
    const footprint = picture.clientWidth;
    context.scale(ratio, ratio);
    let frame;
    function paintWake() {
      const progress = preview.effect.getComputedTiming().progress;
      const bounds = canvas.getBoundingClientRect();
      const point = center(picture);
      context.clearRect(0, 0, canvas.clientWidth, canvas.clientHeight);
      drawSymbolWake(context, art, { x: point.x - bounds.left, y: point.y - bounds.top }, footprint,
        (progress - .075) / clip.apex, 0);
      frame = requestAnimationFrame(paintWake);
    }
    frame = requestAnimationFrame(paintWake);
    preview.onfinish = preview.oncancel = () => {
      cancelAnimationFrame(frame);
      canvas.remove();
      if (!picture.getAnimations().length) delete item.dataset.previewing;
    };
  }, listenerOptions);
  help.addEventListener('close', () => symbolPreview?.cancel(), listenerOptions);
  function openModes() {
    if (isPlaying || (stake && !connected) || bonus || isReplay || confirmMode.open || modeMenu.open || modeMenu.hasAttribute('data-confirming') || jurisdiction.disabledBuyFeature) {
      if (!modeMenu.open && stateModal.modal?.name === 'buyBonus') stateModal.modal = null;
      return;
    }
    stateModal.modal = { name: 'buyBonus' };
    modeMenu.showModal();
    sfx.play('consoleOpen');
  }
  modeMenu.addEventListener('close', () => {
    if (stateModal.modal?.name === 'buyBonus') stateModal.modal = null;
  }, listenerOptions);
  confirmMode.addEventListener('close', () => {
    const choice = buyChoice;
    buyChoice = null;
    if (stateModal.modal?.name === 'buyBonusConfirm') stateModal.modal = null;
    if (confirmMode.returnValue !== 'play' || !choice) return;
    selectMode(choice);
    playRound();
  }, listenerOptions);
  modeMenu.addEventListener('click', async (event) => {
    const choice = event.target.closest('[data-mode-choice]');
    if (!choice || choice.disabled || modeMenu.hasAttribute('data-confirming')) return;
    const next = BET_MODES.find(({ name }) => name === choice.dataset.modeChoice) ?? BET_MODES[0];
    if (next.startingScans) {
      buyChoice = next;
      modeMenu.close();
      confirmMode.returnValue = '';
      document.querySelector('#confirm-mode-cost').textContent = `Play ${next.startingScans} Free Spins for ${numbers.format(stateBet.betAmount * next.cost)} ${stateBet.currency}?`;
      stateModal.modal = { name: 'buyBonusConfirm' };
      confirmMode.showModal();
      return;
    }
    selectMode(next);
    sfx.play('consoleSelect', mode.cost);
    if (!reducedMotion.matches) {
      modeMenu.dataset.confirming = '';
      const confirmation = animate(choice, [
        { transform: 'scale(.97)' },
        { transform: 'scale(1.015)', offset: .58 },
        { transform: 'scale(1)' },
      ], { duration: 230, easing: 'cubic-bezier(.2,.76,.3,1)' });
      await confirmation?.finished.catch(() => {});
    }
    delete modeMenu.dataset.confirming;
    if (modeMenu.open) modeMenu.close();
  }, listenerOptions);
  if (!reducedMotion.matches) scheduleGlance();
  function openGuide() {
    if (help.open || modeMenu.open || confirmMode.open) return;
    help.showModal();
    sfx.play('consoleOpen');
  }
  help.addEventListener('close', () => {
    if (['gameRules', 'payTable'].includes(stateModal.modal?.name)) stateModal.modal = null;
  }, listenerOptions);
  document.addEventListener('keydown', (event) => {
    if (event.code !== 'Space' || event.repeat || jurisdiction.disabledSpacebar || stateModal.modal || help.open || modeMenu.open || confirmMode.open || event.target.closest('button, input, textarea, select, a')) return;
    event.preventDefault();
    playRound();
  }, listenerOptions);
  const dispose = () => {
    stateBet.autoSpinsCounter = 0;
    listeners.abort();
    clearTimeout(audioWarmup);
    clearTimeout(glanceTimer);
    glance?.cancel();
    clearReadoutReaction();
    symbolPreview?.cancel();
    sfx.close();
  };
  return {
    dispose,
    play: playRound,
    async auto() {
      if (autoRunning || jurisdiction.disabledAutoplay || isReplay) return;
      autoRunning = true;
      try {
        while (stateBet.autoSpinsCounter > 0 || (bonus && pendingSpins.length)) {
          if (!bonus && stateBet.autoSpinsCounter !== Infinity) stateBet.autoSpinsCounter--;
          if (!(await playRound())) break;
          if (stateBet.autoSpinsCounter === 0 && !bonus) break;
          await wait(100);
        }
      } finally {
        autoRunning = false;
        stateBet.autoSpinsCounter = 0;
      }
    },
    stop() {
      stateBet.autoSpinsCounter = 0;
      if (!jurisdiction.disabledSlamstop) fastReels = true;
    },
    openModes,
    openGuide,
    press: () => { sfx.unlock().then(() => sfx.play('consoleOpen')); },
    volume: (effects, music) => sfx.setLevels(effects / 100, music / 100),
    // Called from the start screen: the press is a user gesture, so audio unlocks and the music starts here.
    start() {
      sfx.unlock().then(() => sfx.play('consoleOpen'));
      stateXstate.value = 'idle';
      connectFromMenu();
    },
  };
}
