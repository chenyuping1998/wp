<script lang="ts" module>
  import { base } from "$app/paths";
  import type { MusicName, SoundEffectName, SoundName } from "../game/sound";
  import { DRAGON_AUDIO, type DragonCue } from "../game/audioManifest";

  // Character / pearl beats. The names are the template's (MedusaThrow emits them); the sounds
  // are Dragon Tide's (new-games/sea-dragon/音效需求單.md, delivery-v1).
  export type MedusaCue =
    | "gaze"
    | "gazeBeam"
    | "peek"
    | "orbFly"
    | "totalFly"
    | "orbHit"
    | "pearlShow"
    | "pearlAdd"
    | "orbCrack"
    | "totalUp"
    | "quake"
    | "plateBeam"
    | "glassesOn"
    | "hmm"
    | "annoyed"
    | "gasp"
    | "laugh";

  export type EmitterEventSound =
    | { type: "soundMusic"; name: MusicName }
    | { type: "soundOnce"; name: SoundEffectName; forcePlay?: boolean }
    | { type: "soundLoop"; name: SoundEffectName }
    | { type: "soundStop"; name: SoundName }
    | {
        type: "soundFade";
        name: SoundName;
        from: number;
        to: number;
        duration: number;
      }
    | { type: "soundMedusa"; cue: MedusaCue; value?: number;speed?:number;panFrom?:number;panTo?:number }
    | { type: "soundCue"; cue: DragonCue; loop?: boolean; rate?: number }
    | { type: "soundCueStop"; cue: DragonCue }
    | { type: "soundVoice"; line: "fgIn" | "fgEnd" | "fgEndBig" }
    | { type: "soundFreeGameBell" }
    | { type: "soundBigWinBlast"; tier?: 1 | 2 | 3 | 4 | 5 }
    | { type: "soundTumbleHit"; chain: number }
    | { type: "soundTransitionBlast" }
    | { type: "soundEntryReveal" }
    | { type: "soundReelTensionStart" }
    | { type: "soundReelTensionStop" }
    | { type: "soundScatterCounterIncrease" }
    | { type: "soundScatterCounterClear" };
</script>

<script lang="ts">
  import { onMount } from "svelte";
  import { stateModal, stateSoundDerived } from "state-shared";
  import { getContext } from "../game/context";
  import {
    AMBIENCE_MID_CUT,
    CAP_FADE_S,
    CUE_CAP,
    DUCK_ATTACK_S,
    DUCK_DB,
    DUCK_HOLD_S,
    DUCK_RELEASE_S,
    EFFECTS_LOW_SHELF_HZ,
    MUSIC_LOW_MID,
    MUSIC_MID,
    mixClass,
    type DuckTarget,
    type MixClass,
  } from "../game/mixPolicy";

  const context = getContext();
  // effects split by role (mixPolicy): hero beats, small ticks, character voices
  type Bus = "music" | "ambience" | "effects" | "ticks" | "voices";
  const TRANSIENT: Bus[] = ["effects", "ticks", "voices"];
  const transient = (bus: Bus) => TRANSIENT.includes(bus);
  type Voice = {
    source: AudioBufferSourceNode;
    gain: GainNode;
    cue: string;
    bus: Bus;
    loop: boolean;
    start: number;
    panner?:StereoPannerNode;
  };
  let engine: AudioContext | null = null;
  let buses: Record<Bus, GainNode> | null = null;
  let duckParams: Record<DuckTarget, AudioParam> | null = null;
  let disposed = false;
  let generation = 0;
  const buffers = new Map<string, Promise<AudioBuffer>>();
  const voices = new Set<Voice>();
  const pendingLoops = new Map<string, Bus>();
  let currentMusic = "";
  let currentAmbience = "";
  let musicRequest = 0;
  let activeTier = 1;
  // a big win ducks the music bed under its own celebration (audio README: start points)
  let ducked = false;
  const DUCK = 0.4;
  // 2.5 at db48fb50; +2 dB (3.1) since the music bells cut a little all the time (mixPolicy), so the
  // round plays as loud as before
  const MAKEUP = 3.1;

  function getEngine() {
    if (disposed || typeof window === "undefined") return null;
    if (!engine) {
      engine = new AudioContext();
      buses = {
        music: engine.createGain(),
        ambience: engine.createGain(),
        effects: engine.createGain(),
        ticks: engine.createGain(),
        voices: engine.createGain(),
      };
      // Short overlapping impacts can sum above any one file's measured peak.
      const limiter = engine.createDynamicsCompressor();
      limiter.threshold.value = -3;
      limiter.knee.value = 2;
      limiter.ratio.value = 16;
      limiter.attack.value = 0.002;
      limiter.release.value = 0.09;
      limiter.connect(engine.destination);
      // dev only: QA reads which cue played when, and can record the final mix
      if (import.meta.env.DEV) {
        const audioContext = engine;
        (globalThis as unknown as { __dragonAudio?: unknown }).__dragonAudio = {
          log: devLog,
          // ducking stages (dB or gain) and the limiter's gain reduction, for QA sampling
          stages: () => ({
            ...Object.fromEntries(Object.entries(duckParams ?? {}).map(([name, param]) => [name, +param.value.toFixed(3)])),
            limiter: +limiter.reduction.toFixed(2),
          }),
          tap: () => {
            const destination = audioContext.createMediaStreamDestination();
            limiter.connect(destination);
            return destination.stream;
          },
        };
      }
      // The delivery's start levels leave the mix near -11 dBFS peak at the default volume
      // (75 %); a make-up stage brings it to about -3 dBFS and the limiter holds the overlaps.
      const makeup = engine.createGain();
      makeup.gain.value = MAKEUP;
      makeup.connect(limiter);
      // Each bus reaches the make-up stage through its ducking stages (mixPolicy): the music
      // through two bells (low-mid, mid) and a gain, the ambience through a fixed mid cut and a
      // gain, the ticks through a gain, the hero effects through a low shelf; voices go straight.
      const audio = engine;
      const bell = (frequency: number, q: number, gain = 0) => {
        const filter = audio.createBiquadFilter();
        filter.type = "peaking";
        filter.frequency.value = frequency;
        filter.Q.value = q;
        filter.gain.value = gain;
        return filter;
      };
      const chain = (...nodes: AudioNode[]) => {
        for (let i = 0; i < nodes.length - 1; i++) nodes[i].connect(nodes[i + 1]);
        nodes[nodes.length - 1].connect(makeup);
      };
      const musicLowMid = bell(MUSIC_LOW_MID.frequency, MUSIC_LOW_MID.q, DUCK_DB.musicLowMid.idle);
      const musicMid = bell(MUSIC_MID.frequency, MUSIC_MID.q, DUCK_DB.musicMid.idle);
      const musicGain = audio.createGain();
      const ambienceGain = audio.createGain();
      const tickGain = audio.createGain();
      const effectsLow = audio.createBiquadFilter();
      effectsLow.type = "lowshelf";
      effectsLow.frequency.value = EFFECTS_LOW_SHELF_HZ;
      effectsLow.gain.value = 0;
      chain(buses.music, musicLowMid, musicMid, musicGain);
      chain(buses.ambience, bell(AMBIENCE_MID_CUT.frequency, AMBIENCE_MID_CUT.q, AMBIENCE_MID_CUT.gain), ambienceGain);
      chain(buses.ticks, tickGain);
      chain(buses.effects, effectsLow);
      chain(buses.voices);
      duckParams = {
        musicLowMid: musicLowMid.gain,
        musicMid: musicMid.gain,
        musicGain: musicGain.gain,
        ambienceGain: ambienceGain.gain,
        tickGain: tickGain.gain,
        effectsLow: effectsLow.gain,
      };
      updateVolume();
    }
    return engine;
  }

  function updateVolume() {
    if (!engine || !buses) return;
    buses.music.gain.setTargetAtTime(
      stateSoundDerived.volumeMusic() * (ducked ? DUCK : 1),
      engine.currentTime,
      0.025,
    );
    buses.ambience.gain.setTargetAtTime(
      stateSoundDerived.volumeMusic() * 0.32,
      engine.currentTime,
      0.025,
    );
    for (const bus of TRANSIENT)
      buses[bus].gain.setTargetAtTime(
        stateSoundDerived.volumeSoundEffect(),
        engine.currentTime,
        0.025,
      );
  }

  // Ducking (mixPolicy): every sound that starts holds its class's depths until it ends (at most
  // DUCK_HOLD_S); each stage sits at the deepest hold that is still on. The whole future envelope
  // is rescheduled whenever a hold starts, so no timers are needed.
  type Hold = { end: number; cls: MixClass };
  const holds: Hold[] = [];
  const DB_STAGE: DuckTarget[] = ["musicLowMid", "musicMid", "effectsLow"];
  function hold(cls: MixClass, seconds: number) {
    if (!engine || !duckParams || cls === "none") return;
    const now = engine.currentTime;
    for (let i = holds.length - 1; i >= 0; i--) if (holds[i].end <= now) holds.splice(i, 1);
    const before = [...holds];
    holds.push({ end: now + Math.min(seconds, DUCK_HOLD_S[cls]), cls });
    const points = [now, ...new Set(holds.map((h) => h.end))].sort((a, b) => a - b);
    for (const target of Object.keys(DUCK_DB) as DuckTarget[]) {
      const spec = DUCK_DB[target];
      const release = spec.release ?? DUCK_RELEASE_S;
      const idle = spec.idle ?? 0;
      const depth = (list: Hold[], at: number) =>
        Math.min(idle, ...list.filter((h) => h.end > at).map((h) => spec[h.cls] ?? idle));
      if (points.every((p) => depth(holds, p) === depth(before, p))) continue;
      const value = (dB: number) => (DB_STAGE.includes(target) ? dB : 10 ** (dB / 20));
      const param = duckParams[target];
      // keep the stage where it is right now, then lay the new envelope from here
      const holdable = param as AudioParam & { cancelAndHoldAtTime?: (time: number) => AudioParam };
      if (holdable.cancelAndHoldAtTime) holdable.cancelAndHoldAtTime(now);
      else {
        param.cancelScheduledValues(now);
        param.setValueAtTime(param.value, now);
      }
      // the first step moves from wherever the stage is now (it may be mid-way down or up)
      let previous = DB_STAGE.includes(target) ? param.value : 20 * Math.log10(Math.max(param.value, 1e-4));
      for (const point of points) {
        const next = depth(holds, point);
        if (next === previous && point > now) continue;
        param.setTargetAtTime(value(next), point, next < previous ? DUCK_ATTACK_S : release);
        previous = next;
      }
    }
  }

  function load(cue: string) {
    const file = (DRAGON_AUDIO as Record<string, string>)[cue];
    if (!file) return null;
    const audioContext = getEngine();
    if (!audioContext) return null;
    if (!buffers.has(cue)) {
      buffers.set(
        cue,
        fetch(`${base}/assets/audio/dragon/${file}`)
          .then((response) => {
            if (!response.ok)
              throw new Error(`Audio ${cue}: ${response.status}`);
            return response.arrayBuffer();
          })
          .then((data) => audioContext.decodeAudioData(data)),
      );
    }
    return buffers.get(cue)!;
  }

  function fadeVoice(voice: Voice, seconds = 0.15, to = 0) {
    if (!engine) return;
    const now = engine.currentTime;
    voice.gain.gain.cancelScheduledValues(now);
    voice.gain.gain.setValueAtTime(voice.gain.gain.value, now);
    voice.gain.gain.linearRampToValueAtTime(to, now + seconds);
    if (to === 0) {
      voice.source.stop(now + seconds + 0.005);
      voices.delete(voice);
    }
  }

  const devLog: [number, string, number, number, boolean][] = [];
  function stopCue(cue: string, seconds = 0.15) {
    if (import.meta.env.DEV && [...voices].some((voice) => voice.cue === cue)) devLog.push([performance.now(), `stop ${cue}`, 0, 1, false]);
    pendingLoops.delete(cue);
    for (const voice of [...voices])
      if (voice.cue === cue) fadeVoice(voice, seconds);
  }

  function resetTransient() {
    generation += 1;
    for (const [cue, bus] of pendingLoops)
      if (transient(bus)) pendingLoops.delete(cue);
    for (const voice of [...voices])
      if (transient(voice.bus)) fadeVoice(voice);
  }

  /** Independent buffer sources allow staggered orbs to overlap without restarting. */
  async function playCue(
    cue: string,
    volume = 1,
    rate = 1,
    loop = false,
    bus: Bus = "effects",
    fadeIn = 0,
    spatial?:{from:number;to:number;seconds:number},
  ) {
    const data = load(cue);
    if (!data) return false;
    const cls = mixClass(cue);
    if (bus === "effects") bus = cls === "tick" ? "ticks" : cls === "voice" ? "voices" : "effects";
    if (
      loop &&
      (pendingLoops.has(cue) ||
        [...voices].some((voice) => voice.cue === cue && voice.loop))
    )
      return true;
    if (loop) pendingLoops.set(cue, bus);
    const startGeneration = generation;
    try {
      const buffer = await data;
      if (
        disposed ||
        !engine ||
        !buses ||
        (transient(bus) && startGeneration !== generation)
      )
        return false;
      if (loop && !pendingLoops.has(cue)) return false;
      // a burst keeps only its newest copies ringing
      const cap = CUE_CAP[cue];
      if (cap) {
        const same = [...voices].filter((voice) => voice.cue === cue).sort((a, b) => a.start - b.start);
        while (same.length >= cap) fadeVoice(same.shift()!, CAP_FADE_S);
      }
      const source = engine.createBufferSource();
      const gain = engine.createGain();
      source.buffer = buffer;
      source.loop = loop;
      // Decoded PCM loops by sample, avoiding HTMLAudioElement loop gaps.
      source.loopStart = 0;
      source.loopEnd = buffer.duration;
      source.playbackRate.value = rate;
      gain.gain.setValueAtTime(fadeIn ? 0 : volume, engine.currentTime);
      if (fadeIn)
        gain.gain.linearRampToValueAtTime(volume, engine.currentTime + fadeIn);
      source.connect(gain);
      const panner=spatial&&engine.createStereoPanner?engine.createStereoPanner():undefined;
      if(panner&&spatial){gain.connect(panner);panner.connect(buses[bus]);panner.pan.setValueAtTime(spatial.from,engine.currentTime);panner.pan.linearRampToValueAtTime(spatial.to,engine.currentTime+spatial.seconds);}else gain.connect(buses[bus]);
      const voice: Voice = { source, gain, cue, bus, loop, start: engine.currentTime, panner };
      voices.add(voice);
      if (transient(bus)) hold(cls, loop ? Infinity : buffer.duration / rate);
      source.onended = () => {
        voices.delete(voice);
        source.disconnect();
        gain.disconnect();
        panner?.disconnect();
      };
      source.start();
      if (import.meta.env.DEV) devLog.push([performance.now(), cue, volume, rate, loop]);
      return true;
    } catch (error) {
      buffers.delete(cue);
      console.warn(`Audio could not load ${cue}`, error);
      return false;
    } finally {
      pendingLoops.delete(cue);
    }
  }

  // Mix start points from the delivery (new-games/sea-dragon/audio/README.md): the files peak
  // near -3 to -1 dBFS and many fire together, so none plays at full scale.
  // quake (Claude add-quake-1110): the x100+ hit sits a little above the other beats
  const LEVEL = { music: 0.45, ambience: 0.6, sfx: 0.21, bigStart: 0.3, bigLoop: 0.18, bigCount: 0.1, voice: 0.28, quake: 0.3 };
  // Voices (delivery-v1 vo_*, wordless): a line from each pool, never the same one twice running.
  const POOLS: Record<string, string[]> = {
    king: [1, 2, 3, 4, 5].map((n) => `vo_king_cast_${n}`),
    princess: [1, 2, 3, 4, 5].map((n) => `vo_princess_cast_${n}`),
    fgIn: [1, 2, 3].map((n) => `vo_fg_in_${n}`),
    fgEnd: [1, 2].map((n) => `vo_fg_end_${n}`),
    fgEndBig: [1, 2].map((n) => `vo_fg_end_big_${n}`),
  };
  const lastLine: Record<string, string> = {};
  const voice = (pool: string) => {
    const lines = POOLS[pool].filter((line) => line !== lastLine[pool]);
    const line = lines[Math.floor(Math.random() * lines.length)];
    lastLine[pool] = line;
    void playCue(line, LEVEL.voice);
  };
  type Bed = "main" | "free" | "wait";
  const BEDS: Record<Bed, { music: DragonCue; ambience?: DragonCue }> = {
    main: { music: "bgm_main", ambience: "amb_sea" },
    free: { music: "bgm_free", ambience: "amb_hall" },
    // the feature plaques (in and out) wait over their own 12 s loop, without ambience
    wait: { music: "bgm_fg_wait" },
  };
  const MUSIC_BED: Partial<Record<MusicName, Bed>> = { bgm_main: "main", bgm_freespin: "free" };
  async function playBed(bed: Bed) {
    const { music: bedMusic, ambience: bedAmbience } = BEDS[bed];
    const request = ++musicRequest;
    if (currentMusic === bedMusic) return;
    // Decode first, then crossfade. The old bed continues while loading.
    try {
      await load(bedMusic);
    } catch {
      buffers.delete(bedMusic);
      return;
    }
    if (disposed || request !== musicRequest) return;
    for (const voice of [...voices])
      if (voice.bus === "music" || voice.bus === "ambience")
        fadeVoice(voice, 0.45);
    pendingLoops.delete(currentMusic);
    pendingLoops.delete(currentAmbience);
    currentMusic = bedMusic;
    currentAmbience = bedAmbience ?? "";
    void playCue(bedMusic, LEVEL.music, 1, true, "music", 0.45);
    if (bedAmbience) void playCue(bedAmbience, LEVEL.ambience, 1, true, "ambience", 0.45);
  }
  const playMusic = (name: MusicName) => {
    const bed = MUSIC_BED[name];
    if (bed) void playBed(bed);
  };

  type Mapping = { cue: string; rate?: number; volume?: number };
  const SILENT: Mapping = { cue: "", volume: 0 };
  const sfx = (cue: DragonCue, rate = 1, volume = 1): Mapping => ({ cue, rate, volume });
  const REEL_STOP_VOLUME = 1.5;
  // this spin's link number, 1-5 (link 5 and on stay on 5; every reveal starts again at 1)
  const link = () => Math.max(1, Math.min(5, context.stateGame.tumbleChain || 1));
  const freegame = () => context.stateGame.gameType === "freegame";
  const SPRITE_TO_CUE: Record<SoundEffectName, Mapping> = {
    sfx_snake_yawn: SILENT,
    sfx_statues_crack: SILENT,
    sfx_buybonus_hover: sfx("sfx_buy_hover"),
    sfx_buybonus_confirm: sfx("sfx_buy_confirm"),
    sfx_btn_general: sfx("sfx_button"),
    sfx_btn_spin: sfx("sfx_spin_press"),
    // a jade tile set down per reel (take 2, Stone 11-16 「停輪音效有點突兀」: the old water
    // "bloop" climbed x0.92 -> x1.30 like a beep scale). Now a small step only; the file is
    // peak-normalised with a low body, so it plays at x1.5: ~3.5 dB under
    // the old stop at its loudest, ~7 dB under it in the bright band (x1.85 made the limiter
    // squeeze a gate gong landing with the stops; mixlab)
    // (new-games/sea-dragon/audio/add-reelstop-1116)
    sfx_reel_stop_1: sfx("sfx_reel_stop", 0.96, REEL_STOP_VOLUME),
    sfx_reel_stop_2: sfx("sfx_reel_stop", 0.98, REEL_STOP_VOLUME),
    sfx_reel_stop_3: sfx("sfx_reel_stop", 1, REEL_STOP_VOLUME),
    sfx_reel_stop_4: sfx("sfx_reel_stop", 1.02, REEL_STOP_VOLUME),
    sfx_reel_stop_5: sfx("sfx_reel_stop", 1.05, REEL_STOP_VOLUME),
    // the gong, a step up for each gate already on the board
    sfx_scatter_stop_1: sfx("sfx_gate_land", 1),
    sfx_scatter_stop_2: sfx("sfx_gate_land", 1.06),
    sfx_scatter_stop_3: sfx("sfx_gate_land", 1.12),
    sfx_scatter_stop_4: sfx("sfx_gate_land", 1.19),
    sfx_scatter_stop_5: sfx("sfx_gate_land", 1.26),
    sfx_scatter_win: sfx("sfx_gate_win"),
    sfx_scatter_win_v2: sfx("sfx_gate_win"),
    sfx_scatter_reveal: SILENT,
    // the burst: resolved per link in mappedCue
    sfx_wild_explode: sfx("sfx_blast_1"),
    // the feature plaques: resolved in soundOnce (sting + waiting bed)
    jng_intro_fs: sfx("jng_fg_intro"),
    sfx_youwon_panel: sfx("jng_fg_outro"),
    sfx_superfreespin: sfx("sfx_fg_retrigger"),
    sfx_fs_respins: sfx("sfx_fg_retrigger"),
    sfx_anticipation: sfx("sfx_gate_tease"),
    sfx_anticipation_start: sfx("sfx_gate_tease"),
    // resolved per tier in mappedCue
    sfx_bigwin_coinloop: sfx("sfx_bigwin_loop_1"),
    sfx_multiplier_combine_a: sfx("sfx_pearl_fly"),
    sfx_multiplier_combine_b: sfx("sfx_pearl_fly"),
    sfx_multiplier_explosion_a: sfx("sfx_pearl_lit_s"),
    sfx_multiplier_explosion_b: sfx("sfx_pearl_lit_m"),
    sfx_multiplier_explosion_c: sfx("sfx_pearl_lit_l"),
    sfx_multiplier_landing: sfx("sfx_pearl_fly"),
    sfx_multiplier_reset: SILENT,
    sfx_multiplier_up: sfx("sfx_total_up"),
    // the sum turning into the paid amount: resolved per game in mappedCue
    sfx_multiplier_update: sfx("sfx_win_multiply"),
    sfx_multiplier_win: sfx("sfx_pearl_add"),
    // a column of the refill settling: a light drop (the refill itself is sfx_refill)
    sfx_royals_landing: sfx("sfx_reel_stop", 1, 0.6 * REEL_STOP_VOLUME),
    sfx_symbols_landing: sfx("sfx_reel_stop", 1, 0.6 * REEL_STOP_VOLUME),
    sfx_winlevel_end: sfx("sfx_bigwin_end"),
    // the win frame: resolved per link in mappedCue
    sfx_winlevel_nice: sfx("sfx_score_1"),
    sfx_winlevel_small: sfx("sfx_score_1"),
    sfx_winlevel_standard: sfx("sfx_score_1"),
    sfx_winlevel_substantial: sfx("sfx_score_1"),
    tumble_win_1: SILENT,
    tumble_win_2: SILENT,
    tumble_win_3: SILENT,
    tumble_win_4: SILENT,
  };

  function mappedCue(name: SoundEffectName): Mapping {
    if (name === "sfx_bigwin_coinloop") return { cue: `sfx_bigwin_loop_${activeTier}`, volume: LEVEL.bigLoop / LEVEL.sfx };
    if (name === "sfx_wild_explode") return { cue: `sfx_blast_${link()}` };
    if (name === "sfx_multiplier_update") return { cue: freegame() ? "sfx_win_multiply_fg" : "sfx_win_multiply" };
    if (name.startsWith("sfx_winlevel_") && name !== "sfx_winlevel_end")
      return { cue: freegame() ? `sfx_fgscore_${link()}` : `sfx_score_${link()}` };
    return SPRITE_TO_CUE[name];
  }
  const level = (mapping: Mapping) => LEVEL.sfx * (mapping.volume ?? 1);
  const play = (mapping: Mapping, loop = false, rate = mapping.rate ?? 1) => {
    if (mapping.cue) void playCue(mapping.cue, level(mapping), rate, loop);
  };

  let lastPearlShow = -Infinity;
  // the gates' pay (winInfo) and the trigger both ring the gate: once is enough
  let lastGateWin = -Infinity;
  const gateWin = () => {
    const now = performance.now();
    if (now - lastGateWin < 1500) return;
    lastGateWin = now;
    void playCue("sfx_gate_win", LEVEL.sfx);
  };

  function playMedusa(cue: MedusaCue, value = 0,speed=1,panFrom=0,panTo=0) {
    switch (cue) {
      case "gaze": {
        // the caster: the Dragon King in the base game, the Dragon Princess in free spins; a
        // top-tier (x250+) pearl on the board always gets the caster's big line
        const who = freegame() ? "princess" : "king";
        void playCue(`sfx_cast_${who}`, LEVEL.sfx, speed);
        if (value >= 250) void playCue(`vo_${who}_cast_top`, LEVEL.voice);
        else voice(who);
        break;
      }
      case "gazeBeam":
        void playCue("sfx_strike", LEVEL.sfx, speed);
        break;
      case "orbFly":
        void playCue("sfx_pearl_fly",LEVEL.sfx,1,false,"effects",0,{from:panFrom,to:panTo,seconds:.6});
        break;
      case "totalFly":
        void playCue("sfx_total_fly",LEVEL.sfx,1,false,"effects",0,{from:panFrom,to:panTo,seconds:1});
        break;
      case "orbHit":
        // the struck pearl lights up, bigger for bigger values
        void playCue(value >= 100 ? "sfx_pearl_lit_l" : value >= 15 ? "sfx_pearl_lit_m" : "sfx_pearl_lit_s", LEVEL.sfx, speed);
        break;
      case "pearlShow": {
        // a pearl lands with the board (a handful at once rings as a few, not a wall)
        const now = performance.now();
        if (now - lastPearlShow < 60) break;
        lastPearlShow = now;
        void playCue(value >= 250 ? "sfx_pearl_show_top" : "sfx_pearl_show", LEVEL.sfx, speed);
        break;
      }
      case "pearlAdd":
        // a settled pearl's value lands on the readout
        void playCue(value >= 250 ? "sfx_pearl_add_top" : "sfx_pearl_add", LEVEL.sfx, speed);
        break;
      case "totalUp":
        void playCue("sfx_total_up", LEVEL.sfx);
        break;
      case "quake":
        // a x100+ pearl hits: the board-shake boom (x250+ has the aftershock in it)
        void playCue(value >= 250 ? "sfx_quake_top" : "sfx_quake", LEVEL.quake);
        break;
      // template beats with no Dragon Tide sound (no voices in delivery-v1; no losing-pearl crack)
      case "peek":
      case "glassesOn":
      case "orbCrack":
      case "plateBeam":
      case "hmm":
      case "annoyed":
      case "gasp":
      case "laugh":
        break;
    }
  }

  const BIG_LOOPS = [1, 2, 3, 4, 5].map((tier) => `sfx_bigwin_loop_${tier}`);
  const bigLoopOn = () => [...voices].some((voice) => BIG_LOOPS.includes(voice.cue) && voice.loop) || BIG_LOOPS.some((cue) => pendingLoops.has(cue));
  const duck = (on: boolean) => {
    if (ducked === on) return;
    ducked = on;
    updateVolume();
  };

  // info, settings and buy menus open and close with a light click
  let lastModal: unknown = undefined;
  $effect(() => {
    const modal = stateModal.modal;
    if (lastModal !== undefined && !!modal !== !!lastModal) void playCue(modal ? "sfx_menu_open" : "sfx_menu_close", LEVEL.sfx);
    lastModal = modal ?? null;
  });

  $effect(() => {
    stateSoundDerived.volumeMusic();
    stateSoundDerived.volumeSoundEffect();
    updateVolume();
  });

  context.eventEmitter.subscribeOnMount({
    soundBetMode: () => {
      void playMusic("bgm_main");
    },
    soundPressGeneral: () => {
      void playCue("sfx_button", LEVEL.sfx);
    },
    soundPressBet: () => {
      resetTransient();
      void playCue("sfx_spin_press", LEVEL.sfx);
    },
    soundScatterCounterIncrease: () => {
      context.stateGame.scatterCounter += 1;
    },
    soundScatterCounterClear: () => {
      resetTransient();
      context.stateGame.scatterCounter = 0;
      activeTier = 1;
    },
    soundMusic: ({ name }) => {
      void playMusic(name);
    },
    soundLoop: ({ name }) => {
      const mapped = mappedCue(name);
      if (name === "sfx_bigwin_coinloop") {
        duck(true);
        if (bigLoopOn()) return;
      }
      play(mapped, true, 1);
    },
    soundOnce: ({ name }) => {
      if (name === "sfx_scatter_win" || name === "sfx_scatter_win_v2") return gateWin();
      play(mappedCue(name));
      // the feature plaques wait over their own bed; the Dragon King winds up under the first
      if (name === "jng_intro_fs") {
        void playBed("wait");
        void playCue("sfx_ready", LEVEL.sfx);
      }
      if (name === "sfx_youwon_panel") void playBed("wait");
    },
    soundCue: ({ cue, loop, rate }) => {
      const gain = cue === "sfx_bigwin_count" ? LEVEL.bigCount : cue === "sfx_bigwin_end" ? LEVEL.bigStart : LEVEL.sfx;
      void playCue(cue, gain, rate ?? 1, loop ?? false);
    },
    soundCueStop: ({ cue }) => stopCue(cue),
    soundMedusa: ({ cue, value,speed,panFrom,panTo }) => playMedusa(cue, value,speed,panFrom,panTo),
    soundFreeGameBell: () => gateWin(),
    soundVoice: ({ line }) => voice(line),
    soundBigWinBlast: ({ tier }) => {
      const next = tier ?? 1;
      duck(true);
      // climbing a tier swaps the celebration loop for the next one
      if (next !== activeTier && bigLoopOn()) {
        stopCue(`sfx_bigwin_loop_${activeTier}`, 0.25);
        activeTier = next;
        void playCue(`sfx_bigwin_loop_${activeTier}`, LEVEL.bigLoop, 1, true);
      }
      activeTier = next;
      void playCue(`sfx_bigwin_start_${activeTier}`, LEVEL.bigStart);
      void playCue(`vo_bigwin_${activeTier}`, LEVEL.voice);
    },
    soundTransitionBlast: () => {
      void playCue("sfx_portal", LEVEL.sfx);
    },
    soundEntryReveal: () => {
      void playCue("sfx_entry_reveal", LEVEL.sfx);
    },
    // the reference has no sound between the win frame and the burst
    soundTumbleHit: () => {},
    soundReelTensionStart: () => {
      void playCue("sfx_gate_tease", LEVEL.sfx, 1, true);
    },
    soundReelTensionStop: () => stopCue("sfx_gate_tease"),
    soundStop: ({ name }) => {
      // Hold the bed until the next music request, allowing a real crossfade.
      if (name === "bgm_main" || name === "bgm_freespin") return;
      // the sum-to-paid sound is a one-shot now: let it ring out
      if (name === "sfx_multiplier_update") return;
      if (name === "sfx_bigwin_coinloop") {
        for (const cue of BIG_LOOPS) stopCue(cue);
        stopCue("sfx_bigwin_count");
        duck(false);
        return;
      }
      const mapped = SPRITE_TO_CUE[name as SoundEffectName];
      if (name === "sfx_anticipation" || name === "sfx_anticipation_start") stopCue("sfx_gate_tease");
      else if (mapped?.cue) stopCue(mapped.cue);
    },
    soundFade: ({ name, duration, to }) => {
      const cue =
        (MUSIC_BED[name as MusicName] && BEDS[MUSIC_BED[name as MusicName]!].music) ??
        SPRITE_TO_CUE[name as SoundEffectName]?.cue;
      if (cue)
        for (const voice of [...voices])
          if (voice.cue === cue) fadeVoice(voice, duration / 1000, to);
    },
  });

  onMount(() => {
    const resume = () => {
      if (document.visibilityState === "visible")
        void getEngine()
          ?.resume()
          .catch(() => {});
    };
    const visibility = () => {
      if (document.hidden) void engine?.suspend();
      else resume();
    };
    window.addEventListener("pointerdown", resume, true);
    window.addEventListener("keydown", resume, true);
    document.addEventListener("visibilitychange", visibility);
    void playMusic("bgm_main");
    for (const cue of Object.keys(DRAGON_AUDIO).filter(
      (name) => !name.startsWith("bgm_") && !name.startsWith("amb_"),
    ))
      void load(cue)?.catch(() => {});
    return () => {
      disposed = true;
      musicRequest += 1;
      window.removeEventListener("pointerdown", resume, true);
      window.removeEventListener("keydown", resume, true);
      document.removeEventListener("visibilitychange", visibility);
      for (const voice of voices) {
        voice.source.stop();
        voice.source.disconnect();
        voice.gain.disconnect();
      }
      voices.clear();
      buffers.clear();
      void engine?.close();
    };
  });
</script>
