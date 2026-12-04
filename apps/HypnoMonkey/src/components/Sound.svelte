<script lang="ts" module>
  import { base } from "$app/paths";
  import type { MusicName, SoundEffectName, SoundName } from "../game/sound";
  import { MEDUSA_AUDIO } from "../game/audioManifest";
  import { HYPNO_AUDIO } from "../game/hypnoAudioManifest";

  export type MedusaCue =
    | "gaze"
    | "gazeBeam"
    | "peek"
    | "orbFly"
    | "orbHit"
    | "orbCrack"
    | "totalUp"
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
  import { stateSoundDerived } from "state-shared";
  import { getContext } from "../game/context";
  import {
    CAP_FADE_S,
    CUE_CAP,
    DUCK_ATTACK_S,
    DUCK_DB,
    DUCK_HOLD_S,
    DUCK_RELEASE_S,
    MUSIC_LOW_MID,
    MUSIC_MID,
    mixClass,
    type DuckTarget,
    type MixClass,
  } from "../game/mixPolicy";

  const context = getContext();
  // effects split by role (mixPolicy, from Dragon Tide): hero beats, small ticks, voices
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
  const devLog: [number, string, number, number, boolean][] = [];
  let disposed = false;
  let generation = 0;
  const buffers = new Map<string, Promise<AudioBuffer>>();
  const voices = new Set<Voice>();
  const pendingLoops = new Map<string, Bus>();
  let currentMusic = "";
  let currentAmbience = "";
  let musicRequest = 0;
  let activeTier = 1;
  let crackVariant = 0;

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
      // dev only: QA reads which cue played when, samples the ducking, and can record the mix
      if (import.meta.env.DEV) {
        const audioContext = engine;
        (globalThis as unknown as { __hypnoAudio?: unknown }).__hypnoAudio = {
          log: devLog,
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
      // Each bus reaches the limiter through its ducking stages (mixPolicy): the music through two
      // bells (low-mid, mid) and a gain, the ambience and the ticks through a gain; the hero effects
      // and voices go straight. Every stage sits at 0 dB while nothing rings.
      const audio = engine;
      const bell = (frequency: number, q: number) => {
        const filter = audio.createBiquadFilter();
        filter.type = "peaking";
        filter.frequency.value = frequency;
        filter.Q.value = q;
        filter.gain.value = 0;
        return filter;
      };
      const chain = (...nodes: AudioNode[]) => {
        for (let i = 0; i < nodes.length - 1; i++) nodes[i].connect(nodes[i + 1]);
        nodes[nodes.length - 1].connect(limiter);
      };
      const musicLowMid = bell(MUSIC_LOW_MID.frequency, MUSIC_LOW_MID.q);
      const musicMid = bell(MUSIC_MID.frequency, MUSIC_MID.q);
      const musicGain = audio.createGain();
      const ambienceGain = audio.createGain();
      const tickGain = audio.createGain();
      chain(buses.music, musicLowMid, musicMid, musicGain);
      chain(buses.ambience, ambienceGain);
      chain(buses.ticks, tickGain);
      chain(buses.effects);
      chain(buses.voices);
      duckParams = {
        musicLowMid: musicLowMid.gain,
        musicMid: musicMid.gain,
        musicGain: musicGain.gain,
        ambienceGain: ambienceGain.gain,
        tickGain: tickGain.gain,
      };
      updateVolume();
    }
    return engine;
  }

  function updateVolume() {
    if (!engine || !buses) return;
    buses.music.gain.setTargetAtTime(
      stateSoundDerived.volumeMusic(),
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
  const DB_STAGE: DuckTarget[] = ["musicLowMid", "musicMid"];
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
    const circusAliases: Record<string,string> = {
      bgm_base: 'bgm_circus_base', bgm_feature: 'bgm_circus_feature',
      amb_plaza: 'amb_circus_plaza', amb_night: 'amb_circus_stage',
      sfx_gaze_charge: 'sfx_hypno_charge', sfx_gaze_beam: 'sfx_hypno_spiral',
      sfx_crumble: 'sfx_paper_burst',
    };
    const circus = HYPNO_AUDIO[circusAliases[cue] ?? cue];
    const file = circus ?? MEDUSA_AUDIO[cue];
    if (!file) return null;
    const audioContext = getEngine();
    if (!audioContext) return null;
    if (!buffers.has(cue)) {
      buffers.set(
        cue,
        fetch(`${base}/assets/audio/${circus ? 'hypno' : 'medusa'}/${file}`)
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
      console.warn(`Medusa audio could not load ${cue}`, error);
      return false;
    } finally {
      pendingLoops.delete(cue);
    }
  }

  const MUSIC_CUES: Partial<Record<MusicName, string>> = {
    bgm_main: "bgm_base",
    bgm_freespin: "bgm_feature",
  };
  async function playMusic(name: MusicName) {
    const cue = MUSIC_CUES[name];
    if (!cue) return;
    const request = ++musicRequest;
    if (currentMusic === cue) return;
    // Decode first, then crossfade. The old bed continues while loading.
    try {
      await load(cue);
    } catch {
      buffers.delete(cue);
      return;
    }
    if (disposed || request !== musicRequest) return;
    for (const voice of [...voices])
      if (voice.bus === "music" || voice.bus === "ambience")
        fadeVoice(voice, 0.45);
    pendingLoops.delete(currentMusic);
    pendingLoops.delete(currentAmbience);
    currentMusic = cue;
    currentAmbience = cue === "bgm_feature" ? "amb_night" : "amb_plaza";
    void playCue(cue, 1, 1, true, "music", 0.45);
    void playCue(currentAmbience, 1, 1, true, "ambience", 0.45);
  }

  type Mapping = { cue: string; rate?: number; volume?: number };
  // Medusa-only sounds (snakes, stone, statues) with no circus replacement yet.
  const SILENT: Mapping = { cue: "", volume: 0 };
  const SPRITE_TO_CUE: Record<SoundEffectName, Mapping> = {
    sfx_snake_yawn: { cue: 'sfx_watch_tick', volume: .45 },
    sfx_buybonus_hover: { cue: "sfx_buybonus_hover", volume: 0.45 },
    sfx_buybonus_confirm: { cue: "sfx_buybonus_confirm", volume: 0.7 },
    sfx_statues_crack: { cue: 'sfx_balloon_squeak', volume: .45 },
    sfx_btn_general: { cue: "sfx_button", volume: 0.7 },
    sfx_btn_spin: { cue: "sfx_spin" },
    // Dragon Tide 11-16 (Stone 「停輪音效突兀」): the stop steps up gently, x0.96-x1.05 (was
    // x0.92-x1.30, a climbing bloop at hero-beat level)
    sfx_reel_stop_1: { cue: "sfx_reel_stop", rate: 0.96 },
    sfx_reel_stop_2: { cue: "sfx_reel_stop", rate: 0.98 },
    sfx_reel_stop_3: { cue: "sfx_reel_stop", rate: 1 },
    sfx_reel_stop_4: { cue: "sfx_reel_stop", rate: 1.025 },
    sfx_reel_stop_5: { cue: "sfx_reel_stop", rate: 1.05 },
    sfx_scatter_stop_1: { cue: "sfx_scatter_land", rate: 1 },
    sfx_scatter_stop_2: { cue: "sfx_scatter_land", rate: 1.06 },
    sfx_scatter_stop_3: { cue: "sfx_scatter_land", rate: 1.12 },
    sfx_scatter_stop_4: { cue: "sfx_scatter_land", rate: 1.19 },
    sfx_scatter_stop_5: { cue: "sfx_scatter_land", rate: 1.26 },
    sfx_scatter_win: { cue: "sfx_scatter_trigger" },
    sfx_scatter_win_v2: { cue: "sfx_scatter_trigger" },
    sfx_scatter_reveal: { cue: "sfx_gaze_charge" },
    sfx_wild_explode: { cue: "sfx_crumble", volume: 0.7 },
    jng_intro_fs: { cue: "stinger_fg_intro" },
    sfx_youwon_panel: { cue: "stinger_fg_outro" },
    sfx_superfreespin: { cue: "sfx_fg_plus5" },
    sfx_fs_respins: { cue: "sfx_fg_plus5" },
    sfx_anticipation: { cue: "sfx_scatter_tease", volume: 0.5 },
    sfx_anticipation_start: { cue: "sfx_scatter_tease", volume: 0.5 },
    sfx_bigwin_coinloop: { cue: "sfx_bigwin_1_loop", volume: 0.45 },
    sfx_multiplier_combine_a: { cue: "sfx_orb_fly" },
    sfx_multiplier_combine_b: { cue: "sfx_orb_fly" },
    sfx_multiplier_explosion_a: { cue: "sfx_orb_hit_s" },
    sfx_multiplier_explosion_b: { cue: "sfx_orb_hit_m" },
    sfx_multiplier_explosion_c: { cue: "sfx_orb_hit_l" },
    sfx_multiplier_landing: { cue: "sfx_orb_fly" },
    sfx_multiplier_reset: { cue: "sfx_orb_crack" },
    sfx_multiplier_up: { cue: "sfx_total_mult_up" },
    sfx_multiplier_update: { cue: "sfx_mult_count", volume: 0.6 },
    sfx_multiplier_win: { cue: "sfx_orb_hit_m" },
    sfx_royals_landing: { cue: "sfx_drop" },
    sfx_symbols_landing: { cue: "sfx_drop" },
    sfx_winlevel_end: { cue: "sfx_win_mark", volume: 0.5 },
    sfx_winlevel_nice: { cue: "sfx_win_mark" },
    sfx_winlevel_small: { cue: "sfx_win_mark" },
    sfx_winlevel_standard: { cue: "sfx_win_mark" },
    sfx_winlevel_substantial: { cue: "sfx_win_mark" },
    tumble_win_1: SILENT,
    tumble_win_2: SILENT,
    tumble_win_3: SILENT,
    tumble_win_4: SILENT,
  };

  function mappedCue(name: SoundEffectName): Mapping {
    return name === "sfx_bigwin_coinloop"
      ? { cue: `sfx_bigwin_${activeTier}_loop`, volume: 0.45 }
      : SPRITE_TO_CUE[name];
  }

  function playMedusa(cue: MedusaCue, value = 0,speed=1,panFrom=0,panTo=0) {
    switch (cue) {
      case "gaze":
        void playCue("sfx_gaze_charge",.8,speed);
        break;
      case "gazeBeam":
        void playCue("sfx_gaze_beam",.75,speed);
        break;
      case "peek":
        void playCue("sfx_glasses_slide",.9,speed);
        break;
      case "glassesOn":
        void playCue("sfx_glasses_on",.8,speed);
        break;
      case "orbFly":
        void playCue("sfx_orb_fly",.8,speed,false,"effects",0,{from:panFrom,to:panTo,seconds:.45/speed});
        break;
      case "orbHit":
        void playCue(
          `sfx_orb_hit_${value >= 100 ? "l" : value >= 15 ? "m" : "s"}`,1,speed,
        );
        break;
      case "orbCrack":
        void playCue(++crackVariant % 2 ? "sfx_orb_crack" : "sfx_orb_crack_2",.85,speed);
        break;
      case "totalUp":
        void playCue("sfx_total_mult_up");
        break;
      case "plateBeam":
        void playCue("sfx_total_to_win");
        break;
      // Medusa's voice and snakes are retired; these stay silent until the
      // hypnotist's and the assistant's own takes arrive (ART_REQUEST_DEMEDUSA.md).
      case "hmm":
      case "annoyed":
      case "gasp":
      case "laugh":
        break;
    }
  }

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
      void playCue("sfx_button", 0.7);
    },
    soundPressBet: () => {
      resetTransient();
      void playCue("sfx_spin");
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
      void playCue(mapped.cue, mapped.volume ?? 1, 1, true);
    },
    soundOnce: ({ name }) => {
      const mapped = mappedCue(name);
      void playCue(mapped.cue, mapped.volume ?? 1, mapped.rate ?? 1);
    },
    soundMedusa: ({ cue, value,speed,panFrom,panTo }) => playMedusa(cue, value,speed,panFrom,panTo),
    soundFreeGameBell: () => {
      void playCue("sfx_scatter_trigger");
    },
    soundBigWinBlast: ({ tier }) => {
      activeTier = tier ?? 1;
      void playCue(`sfx_bigwin_${activeTier}`);
    },
    soundTransitionBlast: () => {
      void playCue("stinger_fg_intro");
    },
    soundEntryReveal: () => {
      void playCue("sfx_gaze_charge", 0.7);
    },
    // The stone-crack ladder belonged to petrification; the paper-tear ladder is requested.
    soundTumbleHit: ({chain}) => { void playCue(`sfx_paper_${Math.max(1,Math.min(5,chain))}`, .7); },
    soundReelTensionStart: () => {
      void playCue("sfx_scatter_tease", 0.5, 1, true);
    },
    soundReelTensionStop: () => stopCue("sfx_scatter_tease"),
    soundStop: ({ name }) => {
      // Hold the bed until the next music request, allowing a real crossfade.
      if (name === "bgm_main" || name === "bgm_freespin") return;
      const mapped = SPRITE_TO_CUE[name as SoundEffectName];
      if (name === "sfx_bigwin_coinloop") {
        for (let i = 1; i <= 5; i += 1) stopCue(`sfx_bigwin_${i}_loop`);
      } else if (mapped) stopCue(mapped.cue);
    },
    soundFade: ({ name, duration, to }) => {
      const cue =
        MUSIC_CUES[name as MusicName] ??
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
    for (const cue of Object.keys(MEDUSA_AUDIO).filter(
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
