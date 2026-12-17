import audio from './audio-cues.generated.json';
// Ported from the original DOM build. One effects sprite + three music loops.

const EFFECTS_LEVEL = .86;
const MUSIC_LEVEL = .68;
const VARIED = new Set(['reel', 'reelWeighted', 'reelContact', 'seat', 'rebound', 'impact', 'gateContact', 'quiet']);

function cueFor(name, variant) {
  switch (name) {
    case 'fire':
    case 'impact':
    case 'beamTail':
    case 'lockOn':
      return name + Number(Boolean(variant));
    case 'charge':
      return 'charge' + Number(variant.overload);
    case 'rebound':
      return 'rebound' + variant.art;
    case 'reel':
    case 'reelWeighted':
    case 'reelContact':
    case 'seat':
    case 'beaconLink':
    case 'gateContact':
    case 'ammoFire':
    case 'ammoImpact':
    case 'ammoExtra':
    case 'ammoRelease':
    case 'factor':
    case 'tallyLock':
    case 'line':
    case 'tier':
      return name + variant;
    case 'beacon':
      return 'beacon' + Math.min(4, variant);
    case 'settlement':
      return 'settlement' + (variant ?? 0);
    case 'tick':
      return 'tick' + Math.min(4, Math.floor(variant.progress * 5));
    case 'consoleSelect':
      return 'consoleSelect' + (variant === 10 ? 2 : variant === 5 ? 1 : 0);
    default:
      return name;
  }
}

export function createSound(audioRoot) {
  const root = new URL(audioRoot.endsWith('/') ? audioRoot : audioRoot + '/', document.baseURI);
  const requests = new AbortController();
  const decoded = new Map();
  const musicTracks = new Map();
  let context;
  let effectsBus;
  let musicBus;
  let musicDuck;
  let effectsReady;
  let musicBlend;
  let musicFade = .48;
  let countTrack;
  let counting = false;
  let effectsLevel = 1;
  let musicLevel = 1;
  let mode = null;

  function loop(buffer, destination, level, fade) {
    const now = context.currentTime;
    const gain = context.createGain();
    const source = context.createBufferSource();
    source.buffer = buffer;
    source.loop = true;
    source.connect(gain).connect(destination);
    gain.gain.setValueAtTime(fade ? 0 : level, now);
    if (fade) gain.gain.linearRampToValueAtTime(level, now + fade);
    source.start(now);
    return { source, gain, startedAt: now };
  }

  function fadeOut(track, length) {
    if (!track || !context || context.state === 'closed') return;
    const now = context.currentTime;
    const gain = track.gain.gain;
    if (gain.cancelAndHoldAtTime) gain.cancelAndHoldAtTime(now);
    else gain.cancelScheduledValues(now);
    gain.linearRampToValueAtTime(0, now + length);
    track.source.stop(now + length + .01);
  }

  function syncMusic() {
    if (context?.state !== 'running' || !decoded.has(mode) || musicBlend?.name === mode) return;
    const now = context.currentTime;
    const to = mode === 'free' ? Math.PI / 2 : 0;
    const main = mode === 'main' ? musicTracks.get('main') : undefined;
    let start = now;
    if (main) {
      const beat = main.source.buffer.duration / audio.musicBeats;
      start = main.startedAt + Math.ceil((now - main.startedAt) / beat) * beat;
    }
    if (!musicTracks.has(mode)) {
      const initial = musicTracks.size === 0;
      musicTracks.set(mode, loop(decoded.get(mode), musicDuck, Number(initial), initial ? .30 : 0));
    }
    if (!musicBlend) {
      musicBlend = { name: mode, from: to, to, start: now, duration: musicFade };
      return;
    }
    const progress = Math.max(0, Math.min(1, (now - musicBlend.start) / musicBlend.duration));
    const from = musicBlend.from + (musicBlend.to - musicBlend.from) * progress;
    musicBlend = { name: mode, from, to, start, duration: musicFade };
    // Let each loop keep its place while muted. Paired gain ramps avoid a dip at the crossfade midpoint.
    for (const [name, track] of musicTracks) {
      const valueAt = name === 'free' ? Math.sin : Math.cos;
      const gain = track.gain.gain;
      gain.cancelScheduledValues(now);
      gain.setValueAtTime(valueAt(from), now);
      if (start > now) gain.setValueAtTime(valueAt(from), start);
      for (let step = 1; step <= 12; step++) {
        const portion = step / 12;
        gain.linearRampToValueAtTime(valueAt(from + (to - from) * portion), start + musicFade * portion);
      }
    }
  }

  function syncCount() {
    if (!counting || effectsLevel === 0) {
      fadeOut(countTrack, .08);
      countTrack = null;
      return;
    }
    if (!countTrack && context?.state === 'running' && decoded.has('count')) {
      countTrack = loop(decoded.get('count'), effectsBus, .75, .12);
    }
  }

  function prepare() {
    if (context || typeof AudioContext !== 'function') return;
    try {
      context = new AudioContext();
    } catch {
      return;
    }
    const limiter = context.createDynamicsCompressor();
    limiter.threshold.value = -11;
    limiter.knee.value = 12;
    limiter.ratio.value = 4;
    limiter.attack.value = .003;
    limiter.release.value = .16;
    limiter.connect(context.destination);
    effectsBus = context.createGain();
    effectsBus.gain.value = EFFECTS_LEVEL * effectsLevel;
    effectsBus.connect(limiter);
    musicBus = context.createGain();
    musicBus.gain.value = MUSIC_LEVEL * musicLevel;
    musicDuck = context.createGain();
    musicDuck.connect(musicBus).connect(limiter);

    const load = async (name) => {
      const url = new URL(`${name}.wav`, root);
      if (name === 'effects') url.searchParams.set('v', audio.effectsVersion);
      const response = await fetch(url, { signal: requests.signal });
      if (!response.ok) throw new Error(`Unable to load ${name} audio`);
      const samples = await context.decodeAudioData(await response.arrayBuffer());
      if (requests.signal.aborted) return;
      decoded.set(name, samples);
      syncMusic();
      syncCount();
    };
    effectsReady = load('effects').catch(() => {});
    load('main').catch(() => {});
    effectsReady.then(() => {
      if (!requests.signal.aborted) {
        for (const name of ['free', 'count']) load(name).catch(() => {});
      }
    });
  }

  async function unlock() {
    prepare();
    if (!context || context.state === 'closed') return;
    const resume = context.state === 'running' ? Promise.resolve() : context.resume();
    let deadline;
    await Promise.race([
      resume.catch(() => {}).then(() => {
        syncMusic();
        syncCount();
        return effectsReady;
      }),
      new Promise((resolve) => { deadline = setTimeout(resolve, 350); }),
    ]);
    clearTimeout(deadline);
  }

  function play(name, variant) {
    const buffer = decoded.get('effects');
    if (effectsLevel === 0 || context?.state !== 'running' || !buffer) return;
    const shortCharge = name === 'charge' && variant.duration < 90;
    const cue = audio.cues[shortCharge ? 'lockOn0' : cueFor(name, variant)];
    if (!cue) return;
    const length = cue.length / audio.sampleRate;
    const source = context.createBufferSource();
    source.buffer = buffer;
    if (shortCharge) source.playbackRate.value = 2.4;
    else if (name === 'charge' || name === 'wildGather') {
      const duration = (name === 'charge' ? variant.duration : variant) / 1000;
      source.playbackRate.value = length / Math.max(.055, duration);
    } else if (VARIED.has(name)) {
      // Reel stops, landings and hits repeat many times a spin; a small random detune keeps
      // a column of them from sounding like one sample machine-gunned.
      source.playbackRate.value = 1 + (Math.random() - .5) * .05;
    }
    source.connect(effectsBus);
    source.start(context.currentTime + .004, cue.offset / audio.sampleRate, length);
  }

  return {
    prepare,
    unlock,
    play,
    music(next, fade = .48) {
      if (mode !== next) {
        mode = next;
        musicFade = fade;
      }
      syncMusic();
    },
    counting(active) {
      counting = active;
      syncCount();
    },
    duck(amount, seconds = .12, afterMusicStart = false) {
      if (!context) return;
      const now = context.currentTime;
      const start = afterMusicStart && musicBlend?.name === mode
        ? Math.max(now, musicBlend.start + musicBlend.duration * .3)
        : now;
      musicDuck.gain.cancelScheduledValues(now);
      musicDuck.gain.setTargetAtTime(amount, start, seconds);
    },
    setLevels(effects, music) {
      effectsLevel = effects;
      musicLevel = music;
      if (effectsBus) effectsBus.gain.setTargetAtTime(EFFECTS_LEVEL * effectsLevel, context.currentTime, .02);
      if (musicBus) musicBus.gain.setTargetAtTime(MUSIC_LEVEL * musicLevel, context.currentTime, .035);
      syncCount();
    },
    close() {
      requests.abort();
      if (context && context.state !== 'closed') context.close().catch(() => {});
      decoded.clear();
      musicTracks.clear();
    },
  };
}
