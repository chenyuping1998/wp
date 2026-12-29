<script lang="ts" module>
	import { sound, type MusicName, type SoundEffectName, type SoundName } from '../game/sound';

	// What the mascot can say. One clip per animation — see
	// design/generate_voice.mjs, which synthesizes them.
	export type MascotVoice = 'roar' | 'effort';

	export type EmitterEventSound =
		| { type: 'soundMusic'; name: MusicName }
		| { type: 'soundOnce'; name: SoundEffectName; forcePlay?: boolean }
		| { type: 'soundLoop'; name: SoundEffectName }
		| { type: 'soundStop'; name: SoundName }
		| { type: 'soundFade'; name: SoundName; from: number; to: number; duration: number }
		| { type: 'soundFreeGameBell' }
		| { type: 'soundBigWinBlast' }
		| { type: 'soundWinTier'; tier: string }
		| { type: 'soundLadderUp'; level: number }
		| { type: 'soundStamp' }
		| { type: 'soundMonkeyExpand' }
		// the heist's own moments, which used to borrow multiplier sounds
		| { type: 'soundSackLand' }
		| { type: 'soundCollectGrab' }
		| { type: 'soundCoinIn'; index: number }
		| { type: 'soundCollectStamp' }
		| { type: 'soundShutterDown' }
		| { type: 'soundMascotVoice'; name: MascotVoice }
		| { type: 'soundReelTensionStart' }
		| { type: 'soundReelTensionStop' }
		| { type: 'soundScatterCounterIncrease' }
		| { type: 'soundScatterCounterClear' };
</script>

<script lang="ts">
	import { onMount, onDestroy } from 'svelte';

	import { waitForTimeout } from 'utils-shared/wait';
	import { SECOND } from 'constants-shared/time';
	import { stateBet, stateModal, stateSoundDerived } from 'state-shared';
	import { base } from '$app/paths';

	import { getContext } from '../game/context';

	const context = getContext();

	// Original radio sound set; 2026-11-28 mix: design/build_broadcast_audio_1128.py
	// Spy-jazz combo plus the hardware of a robbery: safe dial, tumblers, sacks,
	// coins, bill counter, register, roller shutter, alarm bell. The first
	// submission shipped the Go Bananas jungle set unchanged and came back "Bad
	// sound design" / "Reused assets" (2026-10-04); none of these files exist in
	// any other game. Every sprite name is mapped below, so the template sprite
	// (sounds.json) is never the thing that sounds.
	type CnSfxName =
		| 'btn'
		| 'spin'
		| 'reel_stop'
		| 'scatter_1'
		| 'scatter_2'
		| 'scatter_3'
		| 'scatter_4'
		| 'scatter_5'
		| 'sack_land'
		| 'bandit_land'
		| 'collect_grab'
		| 'coin_in'
		| 'collect_stamp'
		| 'tumbler_up'
		| 'dial_tick'
		| 'reel_tension'
		| 'alarm_bell'
		| 'alarm_trip'
		| 'sack_throw'
		| 'shutter_down'
		| 'shutter_slam'
		| 'safe_open'
		| 'fs_intro'
		| 'win_small'
		| 'win_mid'
		| 'bill_counter'
		| 'cash_register'
		| 'bigwin_slam'
		| 'win_big'
		| 'win_super'
		| 'win_mega'
		| 'win_epic'
		| 'win_max'
		| 'win_cap'
		| 'voice_laugh'
		| 'voice_hup';

	const CN_SFX_FILES: Record<CnSfxName, string> = {
		btn: 'radio/overhaul1128/btn.wav',
		spin: 'radio/overhaul1128/spin.wav',
		reel_stop: 'radio/overhaul1128/reel_stop.wav',
		scatter_1: 'radio/overhaul1128/scatter_1.wav',
		scatter_2: 'radio/overhaul1128/scatter_2.wav',
		scatter_3: 'radio/overhaul1128/scatter_3.wav',
		scatter_4: 'radio/overhaul1128/scatter_4.wav',
		scatter_5: 'radio/overhaul1128/scatter_5.wav',
		sack_land: 'radio/overhaul1128/sack_land.wav',
		bandit_land: 'radio/overhaul1128/bandit_land.wav',
		collect_grab: 'radio/overhaul1128/collect_grab.wav',
		coin_in: 'radio/overhaul1128/coin_in.wav',
		collect_stamp: 'radio/overhaul1128/collect_stamp.wav',
		tumbler_up: 'radio/overhaul1128/tumbler_up.wav',
		dial_tick: 'radio/overhaul1128/dial_tick.wav',
		reel_tension: 'radio/overhaul1128/reel_tension.wav',
		alarm_bell: 'radio/overhaul1128/alarm_bell.wav',
		alarm_trip: 'radio/overhaul1128/alarm_trip.wav',
		sack_throw: 'radio/overhaul1128/sack_throw.wav',
		shutter_down: 'radio/overhaul1128/shutter_down.wav',
		shutter_slam: 'radio/overhaul1128/shutter_slam.wav',
		safe_open: 'radio/overhaul1128/safe_open.wav',
		fs_intro: 'radio/overhaul1128/fs_intro.wav',
		win_small: 'radio/overhaul1128/win_small.wav',
		win_mid: 'radio/overhaul1128/win_mid.wav',
		bill_counter: 'radio/overhaul1128/bill_counter.wav',
		cash_register: 'radio/overhaul1128/cash_register.wav',
		bigwin_slam: 'radio/overhaul1128/bigwin_slam.wav',
		win_big: 'radio/overhaul1128/win_big.wav',
		win_super: 'radio/overhaul1128/win_super.wav',
		win_mega: 'radio/overhaul1128/win_mega.wav',
		win_epic: 'radio/overhaul1128/win_epic.wav',
		win_max: 'radio/overhaul1128/win_max.wav',
		win_cap: 'radio/overhaul1128/win_cap.wav',
		voice_laugh: 'radio/voice_laugh.wav',
		voice_hup: 'radio/voice_hup.wav',
	};

	// He is a character in the scene, not the interface, so he sits UNDER
	// everything the game says with a sound of its own. Per clip, because they
	// were levelled against each other and not against the rest of the set: the
	// chirp plays on most paying spins and has to disappear into the mix, the
	// chest-beat roar is the loudest thing he ever does.
	// Louder than the first pass. These play UNDER a big-win blast, a coin
	// shimmer and the fast free-game bed, and at 0.6 the cheer was mixed low
	// enough to be arguable whether it was there at all — which is not a level,
	// it is an absence with a volume control on it.
	const MASCOT_VOICE_FILE: Record<MascotVoice, CnSfxName> = {
		roar: 'voice_laugh',
		effort: 'voice_hup',
	};
	const MASCOT_VOICE_GAIN: Record<MascotVoice, number> = {
		roar: 0.46,
		effort: 0.38,
	};

	// Sprite sound names re-routed to the Chinese set.
	//
	// `rate` sets playbackRate, which on a short percussive sample reads as pitch.
	// The five reel stops share one file and used to be indistinguishable — worse,
	// only _1 was ever played, so every reel landed on the identical click. They
	// now rise reel by reel, which is what gives a spin its sense of building
	// toward the last reel.
	const SPRITE_TO_CN: Record<
		SoundEffectName,
		{ name: CnSfxName; volume?: number; rate?: number } | null
	> = {
		sfx_btn_general: { name: 'btn', volume: 0.7 },
		sfx_btn_spin: { name: 'spin', volume: 0.9 },
		sfx_reel_stop_1: { name: 'reel_stop', rate: 0.92 },
		sfx_reel_stop_2: { name: 'reel_stop', rate: 1.0 },
		sfx_reel_stop_3: { name: 'reel_stop', rate: 1.09 },
		sfx_reel_stop_4: { name: 'reel_stop', rate: 1.19 },
		sfx_reel_stop_5: { name: 'reel_stop', rate: 1.3 },
		sfx_scatter_stop_1: { name: 'scatter_1' },
		sfx_scatter_stop_2: { name: 'scatter_2' },
		sfx_scatter_stop_3: { name: 'scatter_3' },
		sfx_scatter_stop_4: { name: 'scatter_4' },
		sfx_scatter_stop_5: { name: 'scatter_5' },
		// a Relay landing on the reels
		sfx_multiplier_landing: { name: 'bandit_land', volume: 0.8 },
		sfx_wild_explode: { name: 'bandit_land' },
		sfx_winlevel_small: { name: 'win_small' },
		sfx_winlevel_nice: { name: 'win_small' },
		sfx_winlevel_standard: { name: 'win_mid', volume: 0.8 },
		sfx_winlevel_substantial: { name: 'win_mid' },
		sfx_scatter_win: { name: 'win_mid' },
		// the scatter count that sets the alarm off
		sfx_scatter_win_v2: { name: 'alarm_trip' },
		// the transition opening: the sack thrown at the shutter
		sfx_superfreespin: { name: 'sack_throw', volume: 0.8 },
		sfx_youwon_panel: { name: 'cash_register' },
		sfx_winlevel_end: { name: 'win_cap' },
		jng_intro_fs: { name: 'fs_intro' },
		sfx_multiplier_update: { name: 'dial_tick' },
		sfx_anticipation_start: { name: 'dial_tick', volume: 0.5 },
		sfx_symbols_landing: { name: 'reel_stop', volume: 0.6 },
		sfx_royals_landing: { name: 'reel_stop', volume: 0.6 },
		// template names this game never raises — mapped anyway so nothing can
		// fall through to the sprite
		sfx_multiplier_combine_a: { name: 'dial_tick' },
		sfx_multiplier_combine_b: { name: 'dial_tick' },
		sfx_multiplier_explosion_a: { name: 'collect_stamp' },
		sfx_multiplier_explosion_b: { name: 'collect_stamp' },
		sfx_multiplier_explosion_c: { name: 'collect_stamp' },
		sfx_multiplier_reset: { name: 'dial_tick', volume: 0.5 },
		sfx_multiplier_up: { name: 'tumbler_up' },
		sfx_multiplier_win: { name: 'win_mid' },
		sfx_fs_respins: { name: 'tumbler_up' },
		sfx_scatter_reveal: { name: 'dial_tick' },
		tumble_win_1: { name: 'win_small' },
		tumble_win_2: { name: 'win_small' },
		tumble_win_3: { name: 'win_mid' },
		tumble_win_4: { name: 'win_mid' },
		// handled as loops / not at all, below
		sfx_anticipation: null,
		sfx_bigwin_coinloop: null,
	};

	const cnSfxAudio: Partial<Record<CnSfxName, HTMLAudioElement>> = {};
	const activeShots = new Map<HTMLAudioElement, number>();
	const mediaRoutes = new Map<HTMLAudioElement, { source: MediaElementAudioSourceNode; gain: GainNode }>();
	// Older WebKit can stall when a media element opens a remote audio session
	// through Web Audio. Keep direct playback there and leave mix headroom.
	const userAgent = typeof navigator === 'undefined' ? '' : navigator.userAgent;
	const routeMediaThroughLimiter = !/AppleWebKit/.test(userAgent) || /(?:Chrome|Chromium|Edg)\//.test(userAgent);
	const mixHeadroom = routeMediaThroughLimiter ? 1 : 0.74;

	// `on` = the player's own volume is up. A track fading in starts at level 0 but must not start muted: iOS may pause a
	// track that unmutes itself without a tap (12-29).
	function setMediaLevel(audio: HTMLAudioElement, level: number, on = level > 0) {
		const volume = Math.min(1, Math.max(0, level)) * mixHeadroom;
		const route = mediaRoutes.get(audio);
		if (route) route.gain.gain.value = volume;
		else {
			audio.volume = volume;
			// iOS ignores audio.volume; muted is the only switch it obeys (self-check [107])
			audio.muted = !on;
		}
	}

	function releaseMedia(audio: HTMLAudioElement) {
		audio.pause();
		const route = mediaRoutes.get(audio);
		route?.source.disconnect();
		route?.gain.disconnect();
		mediaRoutes.delete(audio);
	}

	function routeMedia(audio: HTMLAudioElement) {
		if (!routeMediaThroughLimiter || mediaRoutes.has(audio)) return;
		const ctx = getAudioCtx();
		if (!ctx?.createMediaElementSource) return;
		const gain = ctx.createGain();
		const source = ctx.createMediaElementSource(audio);
		audio.volume = 1;
		source.connect(gain).connect(getLimiter(ctx));
		mediaRoutes.set(audio, { source, gain });
	}

	function clearShot(audio: HTMLAudioElement) {
		audio.pause();
		activeShots.delete(audio);
		if (!Object.values(cnSfxAudio).includes(audio)) releaseMedia(audio);
	}

	function registerShot(audio: HTMLAudioElement, gain: number) {
		if (!activeShots.has(audio) && activeShots.size >= 12) {
			const oldest = activeShots.keys().next().value;
			if (oldest) clearShot(oldest);
		}
		routeMedia(audio);
		activeShots.set(audio, gain);
		setMediaLevel(audio, stateSoundDerived.volumeSoundEffect() * gain);
		audio.onended = () => clearShot(audio);
	}

	$effect(() => {
		const volume = stateSoundDerived.volumeSoundEffect();
		for (const [audio, gain] of activeShots) setMediaLevel(audio, volume * gain);
		if (effectBus) effectBus.gain.value = volume * mixHeadroom;
		for (const node of Object.values(loopNodes)) if (node && audioCtx) {
			node.gain.gain.cancelScheduledValues(audioCtx.currentTime);
			node.gain.gain.setTargetAtTime(volume * node.scale * mixHeadroom, audioCtx.currentTime, 0.02);
		}
	});

	function getCnSfx(name: CnSfxName) {
		let audio = cnSfxAudio[name];
		if (!audio) {
			audio = new Audio(`${base}/assets/audio/${CN_SFX_FILES[name]}?v=rec-20261206`);
			audio.preload = routeMediaThroughLimiter ? 'auto' : 'none';
			cnSfxAudio[name] = audio;
		}
		return audio;
	}

	function playCnSfx(name: CnSfxName, volumeScale = 1, rate = 1) {
		playShot(name, volumeScale, rate, false);
	}

	function playCnSfxLayered(name: CnSfxName, volumeScale = 1, rate = 1) {
		playShot(name, volumeScale, rate, true);
	}

	function playElementShot(name: CnSfxName, scale: number, rate: number, layered: boolean) {
		const cached = getCnSfx(name);
		const audio = layered ? cached.cloneNode(true) as HTMLAudioElement : cached;
		audio.loop = false;
		registerShot(audio, scale);
		audio.preservesPitch = false;
		audio.playbackRate = rate;
		audio.currentTime = 0;
		audio.play().catch(() => { if (audio.paused) clearShot(audio); });
	}

	type BufferShot = { name: CnSfxName; src: AudioBufferSourceNode; gain: GainNode };
	const bufferShots = new Set<BufferShot>();
	const stopGenerations = new Map<CnSfxName, number>();
	let effectBus: GainNode | null = null;

	function releaseBufferShot(shot: BufferShot, stop = false) {
		if (!bufferShots.delete(shot)) return;
		if (stop) shot.src.stop();
		shot.src.disconnect();
		shot.gain.disconnect();
	}

	async function playShot(name: CnSfxName, volumeScale: number, rate: number, layered: boolean) {
		const ctx = getAudioCtx();
		const generation = stopGenerations.get(name);
		const buffer = ctx && await loadBuffer(name, ctx);
		if (generation !== stopGenerations.get(name) || (ctx && ctx !== audioCtx)) return;
		if (!ctx || !buffer) {
			playElementShot(name, volumeScale, rate, layered);
			return;
		}
		if (!effectBus) {
			effectBus = ctx.createGain();
			effectBus.connect(routeMediaThroughLimiter ? getLimiter(ctx) : ctx.destination);
		}
		effectBus.gain.value = stateSoundDerived.volumeSoundEffect() * mixHeadroom;
		if (bufferShots.size >= 12) {
			const oldest = bufferShots.values().next().value;
			if (oldest) releaseBufferShot(oldest, true);
		}
		const src = ctx.createBufferSource();
		const gain = ctx.createGain();
		src.buffer = buffer;
		src.playbackRate.value = rate;
		gain.gain.value = volumeScale;
		src.connect(gain).connect(effectBus);
		const shot = { name, src, gain };
		bufferShots.add(shot);
		src.onended = () => releaseBufferShot(shot);
		src.start();
	}

	// ─── looping sfx: Web Audio, not <audio loop> ───
	//
	// An HTMLAudioElement with loop = true is NOT gapless. The browser tears down
	// and restarts playback at the wrap, and the silence either side of that is
	// plainly audible — on coin_shimmer, a 2.4s clip with a recognisable attack,
	// it lands as the clip visibly stopping and starting again roughly every two
	// seconds. On the hold-and-spin result plaque, which stays up until the player
	// presses, that repeats for as long as they look at it.
	//
	// Guarding against re-triggering (the previous attempt) removed one cause of
	// choppiness — winLevelSoundsPlay fires up to three times in a hold-and-spin round
	// and each call was resetting currentTime — but not this one, because this one
	// happens without anyone asking. An AudioBufferSourceNode with loop = true
	// loops inside the audio thread and has no seam at all.
	//
	// Gain is ramped rather than switched, so the loop also fades in and out
	// instead of appearing and vanishing.
	const LOOP_FADE_IN = 0.12;
	const LOOP_FADE_OUT = 0.25;

	let audioCtx: AudioContext | null = null;
	let limiter: DynamicsCompressorNode | null = null;
	const loadingLoops = new Map<CnSfxName, symbol>();

	function getLimiter(ctx: AudioContext) {
		if (!limiter) {
			limiter = ctx.createDynamicsCompressor();
			limiter.threshold.value = -1;
			limiter.knee.value = 1;
			limiter.ratio.value = 20;
			limiter.attack.value = 0.003;
			limiter.release.value = 0.12;
			limiter.connect(ctx.destination);
		}
		return limiter;
	}
	const buffers = new Map<CnSfxName, Promise<AudioBuffer | null>>();

	function loadBuffer(name: CnSfxName, ctx: AudioContext) {
		let loading = buffers.get(name);
		if (!loading) {
			loading = fetch(`${base}/assets/audio/${CN_SFX_FILES[name]}?v=rec-20261206`)
				.then((response) => response.ok ? response.arrayBuffer() : null)
				.then((data) => data ? ctx.decodeAudioData(data) : null)
				.catch(() => null);
			buffers.set(name, loading);
		}
		return loading;
	}
	const loopNodes: Partial<Record<CnSfxName, { src: AudioBufferSourceNode; gain: GainNode; scale:number }>> = {};

	const getAudioCtx = (resume = true) => {
		if (typeof window === 'undefined') return null;
		if (!audioCtx) {
			const Ctor = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
			if (!Ctor) return null;
			try { audioCtx = new Ctor(); } catch { return null; }
		}
		// The context starts suspended until a gesture; the game always has one by
		// the time anything loops (the loading screen is dismissed by a press).
		if (resume && audioCtx.state === 'suspended') audioCtx.resume().catch(() => {});
		return audioCtx;
	};

	async function playCnLoop(name: CnSfxName, volumeScale = 1) {
		const ctx = getAudioCtx();
		// No Web Audio (very old browser): fall back to the element, seam and all —
		// a slightly choppy loop beats silence.
		if (!ctx) {
			const audio = getCnSfx(name);
			audio.loop = true;
			setMediaLevel(audio, stateSoundDerived.volumeSoundEffect() * volumeScale);
			if (!audio.paused && !audio.ended) return;
			audio.currentTime = 0;
			audio.play().catch(() => {});
			return;
		}

		if (loopNodes[name] || loadingLoops.has(name)) return;
		const load = Symbol(name);
		loadingLoops.set(name, load);

		const buffer = await loadBuffer(name, ctx);
		// A stop or unmount can invalidate this request during decode.
		if (loadingLoops.get(name) !== load) return;
		loadingLoops.delete(name);
		if (!buffer) return;

		const target = Math.min(1, stateSoundDerived.volumeSoundEffect() * volumeScale) * mixHeadroom;
		const gain = ctx.createGain();
		gain.gain.setValueAtTime(0.0001, ctx.currentTime);
		gain.gain.exponentialRampToValueAtTime(Math.max(0.0001, target), ctx.currentTime + LOOP_FADE_IN);
		const src = ctx.createBufferSource();
		src.buffer = buffer;
		src.loop = true;
		src.connect(gain).connect(routeMediaThroughLimiter ? getLimiter(ctx) : ctx.destination);
		src.start();
		loopNodes[name] = { src, gain, scale:volumeScale };
	}

	function stopCnLoop(name: CnSfxName) {
		loadingLoops.delete(name);
		const node = loopNodes[name];
		if (!node) return;
		delete loopNodes[name];
		const ctx = audioCtx;
		if (!ctx) {
			node.src.stop();
			return;
		}
		const end = ctx.currentTime + LOOP_FADE_OUT;
		node.gain.gain.cancelScheduledValues(ctx.currentTime);
		node.gain.gain.setValueAtTime(Math.max(0.0001, node.gain.gain.value), ctx.currentTime);
		node.gain.gain.exponentialRampToValueAtTime(0.0001, end);
		node.src.stop(end);
	}

	function stopCnSfx(name: CnSfxName) {
		stopGenerations.set(name, (stopGenerations.get(name) ?? 0) + 1);
		for (const shot of bufferShots) if (shot.name === name) releaseBufferShot(shot, true);
		const audio = cnSfxAudio[name];
		if (audio) {
			clearShot(audio);
			audio.currentTime = 0;
		}
	}

	// ─── BGM (both loops are standalone HTML5 Audio) ───
	let bgmAudio: HTMLAudioElement | null = null;
 let previousBgm: HTMLAudioElement | null = null;
 let musicFade=$state(1), musicFadeRaf=0;
	let currentBgm: 'base' | 'freespin' | null = null;
	let wantedBgm: 'base' | 'freespin' | null = null;
	let audioActivated = routeMediaThroughLimiter;
 let duckGain=$state(1),duckRaf=0;
 function duckMusic(depth:number,duration:number){
  cancelAnimationFrame(duckRaf);const start=performance.now(),from=Math.min(duckGain,depth);duckGain=from;
  const tick=(now:number)=>{const p=Math.max(0,Math.min(1,(now-start)/duration));duckGain=p<.20?from:from+(1-from)*((p-.20)/.80)**2;if(p<1)duckRaf=requestAnimationFrame(tick);};duckRaf=requestAnimationFrame(tick);
 }
 onDestroy(()=>cancelAnimationFrame(duckRaf));
	const BGM_FILES = {
		base: 'radio/overhaul1128/bgm_main.wav',
		freespin: 'radio/overhaul1128/bgm_freespin.wav',
	} as const;

	// 12-28 (self-check 12-17, A1: no music in the base game after a free game). A routed track is heard through its
	// gain node, but the fade used to be written to audio.volume: a track that came in by crossfade kept the gain of 0
	// it started with, for good, and every duck left the bed 5 dB lower than it had opened. Every level now goes through
	// setMediaLevel, once: the bed stays at the level the game opens with.
	const musicLevel = () => stateSoundDerived.volumeMusic();

	function playBgm(type: 'base' | 'freespin') {
		wantedBgm = type;
		if (!audioActivated) return;
		if (currentBgm === type && bgmAudio && !bgmAudio.paused) return;
  cancelAnimationFrame(musicFadeRaf);
  if (previousBgm) releaseMedia(previousBgm);
  previousBgm=bgmAudio;
		bgmAudio = new Audio(`${base}/assets/audio/${BGM_FILES[type]}?v=rec-20261206`);
		bgmAudio.loop = true;
  musicFade=previousBgm?0:1;
		routeMedia(bgmAudio);
		setMediaLevel(bgmAudio, musicLevel() * duckGain * musicFade, musicLevel() > 0);
  const next=bgmAudio;
  bgmAudio.play().then(()=>{
   if(next!==bgmAudio || !previousBgm)return;
   const start=performance.now();
   const tick=(now:number)=>{
    musicFade=Math.max(0,Math.min(1,(now-start)/650));
    if(musicFade<1)musicFadeRaf=requestAnimationFrame(tick);
    else {
     if (previousBgm) releaseMedia(previousBgm);
     previousBgm = null;
    }
   };musicFadeRaf=requestAnimationFrame(tick);
  }).catch(() => {});
		currentBgm = type;
	}

	function stopBgm() {
		wantedBgm = null;
  cancelAnimationFrame(musicFadeRaf);
  if (previousBgm) releaseMedia(previousBgm);
  previousBgm = null;
		if (bgmAudio) {
			releaseMedia(bgmAudio);
			bgmAudio = null;
		}
		currentBgm = null;
	}

	// Keep volume in sync with settings
	$effect(() => {
		const vol = musicLevel() * duckGain;
		const on = musicLevel() > 0;
		if (bgmAudio) setMediaLevel(bgmAudio, vol * musicFade, on);
		if (previousBgm) setMediaLevel(previousBgm, vol * (1 - musicFade), on);
	});

	context.eventEmitter.subscribeOnMount({
		// ui
		soundBetMode: async ({ betModeKey }) => {
			void betModeKey;
			playBgm('base');
		},
		// PRESSING BUY BONUS SETS OFF A SMALL CHARGE; every other button clicks.
		//
		// The shared ButtonBuyBonus raises the same generic soundPressGeneral as
		// every other control, so the press itself carries nothing to tell them
		// apart — and per-game behaviour does not belong in wp/packages, where a
		// key would also affect every other game and has twice gone missing under
		// another session's edits.
		//
		// It is identifiable from here anyway: that button's handler broadcasts
		// this event and THEN opens the buy menu, both synchronously. So the
		// decision is deferred by one microtask — which runs after the whole click
		// handler, still inside the same task and the same user gesture, so audio
		// is not blocked — and by then stateModal says which button it was. Any
		// other press, including Buy Bonus while a bought mode is active (that
		// cancels, and opens nothing), falls through to the normal click.
		soundPressGeneral: () => {
			const before = stateModal.modal?.name;
			queueMicrotask(() => {
				// Two literal calls, not one with a ternary: design/check_audio.mjs
				// reads cue names straight out of playCnSfx(...) and a name hidden
				// inside an expression stops being checked - it counted one cue
				// fewer the moment this was written the short way.
				if (stateModal.modal?.name === 'buyBonus' && before !== 'buyBonus') {
					// 0.7 puts the press at 64% of the reel blast's punch (loudest
					// 50ms window, both at the volume they actually play): the brief
					// was 60-70%. Measured rather than judged by ear, because the
					// first version sounded weak for a reason a volume knob does not
					// fix - almost all of it was 48-138Hz body, 13dB down above
					// 300Hz, which is the part a laptop speaker reproduces. The
					// bolt and door carry it now; see design/generate_audio_heist.py.
					playCnSfx('safe_open', 0.8);
				} else {
					playCnSfx('btn', 0.7);
				}
			});
		},
		soundPressBet: () => playCnSfx('spin', 0.9),
		// scatterCounter
		soundScatterCounterIncrease: () => (context.stateGame.scatterCounter = context.stateGame.scatterCounter + 1), // prettier-ignore
		soundScatterCounterClear: () => (context.stateGame.scatterCounter = 0),
		// game
		soundMusic: ({ name }) => {
			if (name === 'bgm_main') {
				playBgm('base');
			} else if (name === 'bgm_freespin') {
				playBgm('freespin');
			} else {
				// win-level music (bgm_winlevel_*) is deliberately not switched to:
				// the fanfares in soundWinTier sit over the running bed instead
			}
		},
		soundLoop: ({ name }) => {
			if (name === 'sfx_bigwin_coinloop') {
				// Deliberately a ONE-SHOT despite the event name, the same way
				// sfx_anticipation is deliberately a no-op here: this is where a logical
				// sound name is turned into what actually happens, and the caller should
				// not have to know which clips can bear repeating.
				//
				// coin_shimmer is a 2.4s chime with a clear attack. Looping it under a
				// win count-up — on a plaque that stays up until the player presses —
				// rang that chime over and over, which is what came back as "a bell
				// repeating while the score counts". Making the loop gapless (playCnLoop,
				// now Web Audio) fixed the seam but not the repetition, and repetition
				// was the complaint. One pass accents the start of the count-up and then
				// leaves it alone. A continuous bed needs a longer, flatter clip, not
				// this one on repeat.
				playCnSfx('bill_counter', 0.7);
			} else if (name === 'sfx_anticipation') {
				// covered by the reel_tension tremolo loop (soundReelTensionStart)
			}
		},
		soundOnce: ({ name, forcePlay }) => {
			void forcePlay;
			const mapped = SPRITE_TO_CN[name];
			if (mapped) playCnSfx(mapped.name, mapped.volume ?? 1, mapped.rate ?? 1);
		},
		soundFreeGameBell: () => playCnSfx('alarm_bell'),
		soundBigWinBlast: () => {duckMusic(.22,420);playCnSfx('bigwin_slam');},
		// FIVE TIERS THAT USED TO SOUND IDENTICAL. Big and max both got the bed,
		// one blast and the coin shimmer. Each tier now adds its own fanfare, built
		// to escalate on length, voice count, register and percussion density
		// (design/generate_audio_heist.py). Literal calls per case, not a lookup:
		// design/check_audio.mjs reads cue names out of playCnSfx(...) and a name
		// held in a variable is not checked.
		// Louder on each rung, so the climb is heard as well as seen: 0.5 at the
		// first step up to 0.85 at the top.
		// the shutter hitting the floor and the free-spin count stamped onto the
		// plan: one rubber-stamp slam, reused (the file kept its gen-4 name)
		soundStamp: () => playCnSfx('shutter_slam', 0.9),
		soundLadderUp: ({ level }) => {duckMusic(level>=3?.24:.38,360);playCnSfx('tumbler_up', Math.min(.95,.65+.10*level), 1+.035*Math.max(0,level-1));},
		soundSackLand: () => playCnSfx('sack_land', 0.55),
		soundCollectGrab: () => playCnSfx('collect_grab', 0.8),
		// each sack into the bag a little higher than the last, so a long
		// collect climbs instead of repeating
		soundCoinIn: ({ index }) => playCnSfxLayered('coin_in', 0.7, Math.min(1.6, 1 + 0.07 * index)),
		soundCollectStamp: () => {duckMusic(.48,260);playCnSfx('collect_stamp',.9);},
		soundShutterDown: () => playCnSfx('shutter_down', 0.85),
		soundWinTier: ({ tier }) => {
   // A tier upgrade takes the lead; a previous fanfare must not keep playing
   // its harmony underneath the new one.
   for(const name of ['win_big','win_super','win_mega','win_epic','win_max'] as CnSfxName[]) stopCnSfx(name);
			if (tier === 'big') playCnSfx('win_big', 0.8);
			else if (tier === 'superwin') playCnSfx('win_super', 0.8);
			else if (tier === 'mega') playCnSfx('win_mega', 0.82);
			else if (tier === 'epic') playCnSfx('win_epic', 0.85);
			else if (tier === 'max') playCnSfx('win_max', 0.88);
		},
		soundMonkeyExpand: () => playCnSfx('bandit_land'),
		// Deliberately NOT forced through the turbo gate that silences ordinary
		// one-shots: these are tied to animations that play at their own length
		// whatever the spin speed, so a dropped one is a character opening his
		// mouth in silence.
		soundMascotVoice: ({ name }) =>
			playCnSfx(MASCOT_VOICE_FILE[name], MASCOT_VOICE_GAIN[name]),
		soundReelTensionStart: () => playCnLoop('reel_tension', 0.8),
		// stopCnLoop, not stopCnSfx: playCnLoop moved this to Web Audio, and the
		// element-based stopper would leave the buffer source looping forever.
		soundReelTensionStop: () => {
			stopCnLoop('reel_tension');
			stopCnSfx('reel_tension');
		},
		soundStop: ({ name }) => {
			if (name === 'bgm_main' || name === 'bgm_freespin') {
				stopBgm();
			} else if (name === 'sfx_bigwin_coinloop') {
				// both, because the fallback path above may have used the element
				stopCnLoop('bill_counter');
				stopCnSfx('bill_counter');
			} else if (name === 'sfx_anticipation') {
				stopCnLoop('reel_tension');
				stopCnSfx('reel_tension');
				sound.stop({ name });
			} else {
				sound.stop({ name });
			}
		},
		soundFade: async ({ name, duration, from, to }) => await sound.fade({ name, duration, from, to }), // prettier-ignore
	});

	onMount(() => {
		const activate = () => {
			audioActivated = true;
			if (wantedBgm) playBgm(wantedBgm);
			window.removeEventListener('pointerdown', activate);
			window.removeEventListener('keydown', activate);
		};
		// Decode short cues before the first spin without opening an AVPlayer for every file.
		const ctx = getAudioCtx(false);
		if (ctx) {
			for (const name of Object.keys(CN_SFX_FILES) as CnSfxName[]) void loadBuffer(name, ctx);
		}
		if (!routeMediaThroughLimiter) {
			window.addEventListener('pointerdown', activate, { once: true });
			window.addEventListener('keydown', activate, { once: true });
		}
		playBgm('base');

		return () => {
			window.removeEventListener('pointerdown', activate);
			window.removeEventListener('keydown', activate);
   cancelAnimationFrame(musicFadeRaf);
  if (previousBgm) releaseMedia(previousBgm);
  previousBgm = null;
   for (const audio of activeShots.keys()) clearShot(audio);
   for (const audio of mediaRoutes.keys()) releaseMedia(audio);
   loadingLoops.clear();
			for (const shot of bufferShots) releaseBufferShot(shot, true);
			effectBus?.disconnect();
			effectBus = null;
			buffers.clear();
			if (bgmAudio) {
				bgmAudio.pause();
				bgmAudio.src = '';
				bgmAudio = null;
			}
			for (const name of Object.keys(cnSfxAudio) as CnSfxName[]) {
				const audio = cnSfxAudio[name];
				if (audio) {
					audio.pause();
					audio.src = '';
					delete cnSfxAudio[name];
				}
			}
			// Web Audio loops outlive the DOM unless they are stopped explicitly.
			for (const name of Object.keys(loopNodes) as CnSfxName[]) stopCnLoop(name);
			audioCtx?.close().catch(() => {});
			audioCtx = null;
			limiter = null;
		};
	});
</script>
