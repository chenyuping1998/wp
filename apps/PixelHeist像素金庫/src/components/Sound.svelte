<script lang="ts" module>
	import { sound, type MusicName, type SoundEffectName, type SoundName } from '../game/sound';
	import type { HeroId } from '../game/featureRules';
	import { musicClock } from '../game/musicClock';
	import type { VoiceMoment } from '../game/crewVoice';

	export type EmitterEventSound =
		| { type: 'crewVoice'; hero: HeroId; line: VoiceMoment }
		| { type: 'soundMusic'; name: MusicName }
		| { type: 'soundOnce'; name: SoundEffectName; forcePlay?: boolean }
		| { type: 'soundLoop'; name: SoundEffectName }
		| { type: 'soundStop'; name: SoundName }
		| { type: 'soundFade'; name: SoundName; from: number; to: number; duration: number }
		| { type: 'soundFreeGameBell' }
		// the lift doors
		| { type: 'soundNeonZap' }
		// `rate` is playbackRate on the drone loop, i.e. its pitch and speed.
		// Broadcasting again while it is already running retunes it in place
		// rather than restarting it, so the tension can climb reel by reel.
		| { type: 'soundReelTensionStart'; rate?: number; volume?: number }
		| { type: 'soundReelTensionStop' }
		// Anticipation music duck: a lowpass closing over the music bed while a
		// reel teases, and snapping back open when it resolves.
		| { type: 'soundMusicDuck' }
		| { type: 'soundMusicRelease' }
		| { type: 'soundScatterCounterIncrease' }
		| { type: 'soundScatterCounterClear' }
		// a cue by file name, on the timeline beat that owns it (HoldSpinStage, WinLines, CrewFigure)
		| { type: 'soundCue'; name: SfxName; volume?: number; delay?: number; rate?: number; duration?: number };

	// Pixel Heist's own set (design/build_pixel_heist_audio.py; licences in design/source/pixel_heist_audio/LICENSES.json)
	export type SfxName =
		| 'btn'
		| 'spin'
		| 'hit_hacker' | 'hit_locksmith' | 'hit_demolition'
		| 'act_gold' | 'act_ice' | 'act_watch' | 'act_case' | 'act_gem' | 'act_wild' | 'act_down'
		| 'arc_data' | 'arc_brass' | 'arc_fuse' | 'bank_in'
		| 'dial_heavy'
		| 'ways_hit'
		| 'line_win'
		| 'preview'
		| 'preview_big'
		| 'trigger_alarm'
		| 'trigger_lock'
		| 'feature_bell'
		| 'lift'
		| 'doors'
		| 'board_number'
		| 'stamp'
		| 'vault_lock'
		| 'cell_land'
		| 'cell_stop'
		| 'blast'
		| 'double'
		| 'key_pull'
		| 'key_gain'
		| 'lamp_on'
		| 'lamp_off'
		| 'heartbeat'
		| 'siren'
		| 'collect'
		| 'crumble'
		| 'door_run'
		| 'door_shut'
		| 'grand'
		| 'win_big'
		| 'win_super'
		| 'win_mega'
		| 'win_max'
		| 'haul'
		| 'cash_loop'
		| 'tease_loop'
		| 'menu_open'
		| 'menu_close'
		| 'buy_confirm'
		| 'arm_heat'
		| 'arm_inside'
		| 'crew_cloth'
		| 'crew_snap'
		| 'crew_startle'
		| 'crew_sigh'
		| 'dial_1'
		| 'dial_2'
		| 'dial_3'
		| 'dial_4'
		| 'dial_5'
		| 'latch_1'
		| 'latch_2'
		| 'latch_3'
		| 'latch_4'
		| 'latch_5'
		| 'latch_6'
		| 'crew_grab_hacker'
		| 'crew_grab_locksmith'
		| 'crew_grab_demolition'
		| 'crew_press_hacker'
		| 'crew_press_locksmith'
		| 'crew_press_demolition'
		| 'crew_unlock_hacker'
		| 'crew_unlock_locksmith'
		| 'crew_unlock_demolition'
		| 'crew_pick_hacker'
		| 'crew_pick_locksmith'
		| 'crew_pick_demolition'
		| 'crew_cheer_hacker'
		| 'crew_cheer_locksmith'
		| 'crew_cheer_demolition';
</script>

<script lang="ts">
	import { createCrewVoice, linesOf } from '../game/crewVoice';
	import { HERO_IDS } from '../game/featureRules';
	import { heroPick } from '../game/heroPick.svelte';
	import { onMount } from 'svelte';

	import { waitForTimeout } from 'utils-shared/wait';
	import { SECOND } from 'constants-shared/time';
	import { stateBet, stateSoundDerived } from 'state-shared';
	import { base } from '$app/paths';

	import { getContext } from '../game/context';

	const context = getContext();

	// Pixel Heist's sounds play through Web Audio, with HTML5 Audio as the fallback. The howler sprite (sounds.json) is a
	// silent stand-in: a name missing here plays nothing (design/check_sounds.mjs fails the build on such a name).
	const SFX_FILES: Record<SfxName, string> = {
		btn: 'pixel_heist/sfx/btn.wav',
		spin: 'pixel_heist/sfx/spin.wav',
		hit_hacker: 'pixel_heist/sfx/hit_hacker.wav',
		hit_locksmith: 'pixel_heist/sfx/hit_locksmith.wav',
		hit_demolition: 'pixel_heist/sfx/hit_demolition.wav',
		act_gold: 'pixel_heist/sfx/act_gold.wav',
		act_ice: 'pixel_heist/sfx/act_ice.wav',
		act_watch: 'pixel_heist/sfx/act_watch.wav',
		act_case: 'pixel_heist/sfx/act_case.wav',
		act_gem: 'pixel_heist/sfx/act_gem.wav',
		act_wild: 'pixel_heist/sfx/act_wild.wav',
		act_down: 'pixel_heist/sfx/act_down.wav',
		arc_data: 'pixel_heist/sfx/arc_data.wav',
		arc_brass: 'pixel_heist/sfx/arc_brass.wav',
		arc_fuse: 'pixel_heist/sfx/arc_fuse.wav',
		bank_in: 'pixel_heist/sfx/bank_in.wav',
		dial_heavy: 'pixel_heist/sfx/dial_heavy.wav',
		ways_hit: 'pixel_heist/sfx/ways_hit.wav',
		line_win: 'pixel_heist/sfx/line_win.wav',
		preview: 'pixel_heist/sfx/preview.wav',
		preview_big: 'pixel_heist/sfx/preview_big.m4a',
		trigger_alarm: 'pixel_heist/sfx/trigger_alarm.m4a',
		trigger_lock: 'pixel_heist/sfx/trigger_lock.m4a',
		feature_bell: 'pixel_heist/sfx/feature_bell.wav',
		lift: 'pixel_heist/sfx/lift.m4a',
		doors: 'pixel_heist/sfx/doors.wav',
		board_number: 'pixel_heist/sfx/board_number.m4a',
		stamp: 'pixel_heist/sfx/stamp.wav',
		vault_lock: 'pixel_heist/sfx/vault_lock.wav',
		cell_land: 'pixel_heist/sfx/cell_land.wav',
		cell_stop: 'pixel_heist/sfx/cell_stop.wav',
		blast: 'pixel_heist/sfx/blast.m4a',
		double: 'pixel_heist/sfx/double.wav',
		key_pull: 'pixel_heist/sfx/key_pull.wav',
		key_gain: 'pixel_heist/sfx/key_gain.wav',
		lamp_on: 'pixel_heist/sfx/lamp_on.wav',
		lamp_off: 'pixel_heist/sfx/lamp_off.wav',
		heartbeat: 'pixel_heist/sfx/heartbeat.m4a',
		siren: 'pixel_heist/sfx/siren.m4a',
		collect: 'pixel_heist/sfx/collect.wav',
		crumble: 'pixel_heist/sfx/crumble.wav',
		door_run: 'pixel_heist/sfx/door_run.m4a',
		door_shut: 'pixel_heist/sfx/door_shut.m4a',
		grand: 'pixel_heist/sfx/grand.m4a',
		win_big: 'pixel_heist/sfx/win_big.m4a',
		win_super: 'pixel_heist/sfx/win_super.m4a',
		win_mega: 'pixel_heist/sfx/win_mega.m4a',
		win_max: 'pixel_heist/sfx/win_max.m4a',
		haul: 'pixel_heist/sfx/haul.m4a',
		cash_loop: 'pixel_heist/sfx/cash_loop.wav',
		tease_loop: 'pixel_heist/sfx/tease_loop.wav',
		menu_open: 'pixel_heist/sfx/menu_open.wav',
		menu_close: 'pixel_heist/sfx/menu_close.wav',
		buy_confirm: 'pixel_heist/sfx/buy_confirm.wav',
		arm_heat: 'pixel_heist/sfx/arm_heat.wav',
		arm_inside: 'pixel_heist/sfx/arm_inside.wav',
		crew_cloth: 'pixel_heist/sfx/crew_cloth.wav',
		crew_snap: 'pixel_heist/sfx/crew_snap.wav',
		crew_startle: 'pixel_heist/sfx/crew_startle.wav',
		crew_sigh: 'pixel_heist/sfx/crew_sigh.wav',
		dial_1: 'pixel_heist/sfx/dial_1.wav',
		dial_2: 'pixel_heist/sfx/dial_2.wav',
		dial_3: 'pixel_heist/sfx/dial_3.wav',
		dial_4: 'pixel_heist/sfx/dial_4.wav',
		dial_5: 'pixel_heist/sfx/dial_5.wav',
		latch_1: 'pixel_heist/sfx/latch_1.wav',
		latch_2: 'pixel_heist/sfx/latch_2.wav',
		latch_3: 'pixel_heist/sfx/latch_3.wav',
		latch_4: 'pixel_heist/sfx/latch_4.wav',
		latch_5: 'pixel_heist/sfx/latch_5.wav',
		latch_6: 'pixel_heist/sfx/latch_6.wav',
		crew_grab_hacker: 'pixel_heist/sfx/crew_grab_hacker.wav',
		crew_grab_locksmith: 'pixel_heist/sfx/crew_grab_locksmith.wav',
		crew_grab_demolition: 'pixel_heist/sfx/crew_grab_demolition.wav',
		crew_press_hacker: 'pixel_heist/sfx/crew_press_hacker.wav',
		crew_press_locksmith: 'pixel_heist/sfx/crew_press_locksmith.wav',
		crew_press_demolition: 'pixel_heist/sfx/crew_press_demolition.wav',
		crew_unlock_hacker: 'pixel_heist/sfx/crew_unlock_hacker.wav',
		crew_unlock_locksmith: 'pixel_heist/sfx/crew_unlock_locksmith.wav',
		crew_unlock_demolition: 'pixel_heist/sfx/crew_unlock_demolition.wav',
		crew_pick_hacker: 'pixel_heist/sfx/crew_pick_hacker.wav',
		crew_pick_locksmith: 'pixel_heist/sfx/crew_pick_locksmith.wav',
		crew_pick_demolition: 'pixel_heist/sfx/crew_pick_demolition.wav',
		crew_cheer_hacker: 'pixel_heist/sfx/crew_cheer_hacker.wav',
		crew_cheer_locksmith: 'pixel_heist/sfx/crew_cheer_locksmith.wav',
		crew_cheer_demolition: 'pixel_heist/sfx/crew_cheer_demolition.wav',
	};

	// Broadcast names → this set. `rate` is playbackRate.
	const SPRITE_TO_SFX: Partial<Record<SoundEffectName, { name: SfxName; volume?: number; rate?: number }>> = {
		sfx_btn_general: { name: 'btn', volume: 0.7 },
		sfx_btn_spin: { name: 'spin', volume: 0.85 },
		// Legacy sound names used outside the reel-brake event.
		sfx_reel_stop: { name: 'dial_1', volume: 0.6, rate: 1 },
		sfx_reel_stop_tease: { name: 'dial_heavy', volume: 0.65, rate: 1 },
		sfx_multiplier_landing: { name: 'stamp', volume: 0.7 },
		// Hold & Spin found: the alarm, then the bolts going home
		sfx_scatter_win_v2: { name: 'trigger_alarm', volume: 0.75 },
		sfx_superfreespin: { name: 'trigger_lock', volume: 0.85 },
		sfx_winlevel_small: { name: 'line_win', volume: 0.7 },
		sfx_winlevel_nice: { name: 'board_number', volume: 0.85 },
		sfx_winlevel_big: { name: 'win_big', volume: 0.86 },
		sfx_winlevel_superwin: { name: 'win_super', volume: 0.88 },
		sfx_winlevel_mega: { name: 'win_mega', volume: 0.9 },
		sfx_winlevel_max: { name: 'win_max', volume: 0.94 },
		sfx_youwon_panel: { name: 'haul', volume: 0.9 },
		sfx_anticipation: { name: 'tease_loop', volume: 0.7 },
	};

	const sfxAudio: Partial<Record<SfxName, HTMLAudioElement>> = {};

	function getSfx(name: SfxName) {
		let audio = sfxAudio[name];
		if (!audio) {
			audio = new Audio(`${base}/assets/audio/${SFX_FILES[name]}`);
			audio.preload = 'auto';
			sfxAudio[name] = audio;
		}
		return audio;
	}

	const SFX_VOICES = 6;
	const sfxPool: Partial<Record<SfxName, HTMLAudioElement[]>> = {};

	function getSfxVoice(name: SfxName) {
		let pool = sfxPool[name];
		if (!pool) {
			// Seeded with the cached element so the first play still uses the one
			// that has been preloading since getSfx created it.
			pool = [getSfx(name)];
			sfxPool[name] = pool;
		}
		// `loop` excludes the element playLoop is holding — tease_loop and
		// cash_loop are loops only, but a one-shot must never steal a running
		// loop's element if a name is ever used both ways.
		const free = pool.find((voice) => !voice.loop && (voice.paused || voice.ended));
		if (free) return free;
		if (pool.length < SFX_VOICES) {
			const voice = new Audio(`${base}/assets/audio/${SFX_FILES[name]}`);
			voice.preload = 'auto';
			pool.push(voice);
			return voice;
		}
		// All busy: take the oldest and rotate it to the back.
		const oldest = pool.shift() as HTMLAudioElement;
		pool.push(oldest);
		return oldest;
	}

	const sfxBuffers: Partial<Record<SfxName, AudioBuffer>> = {};
	const sfxLoops: Partial<Record<SfxName, { source: AudioBufferSourceNode; gain: GainNode; scale: number }>> = {};
	// the element fallback's own scale, for the same reason
	const loopElementScale: Partial<Record<SfxName, number>> = {};

	/**
	 * The shared context, created on demand. Constructing one before a user
	 * gesture is allowed — it just starts suspended, which is enough to decode.
	 * Resuming needs the gesture, and the game always has one (the intro card's
	 * tap) before any sfx plays.
	 */
	const ensureAudioContext = () => {
		try {
			const Ctor =
				window.AudioContext ??
				(window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
			if (!Ctor) return null;
			audioContext = audioContext ?? new Ctor();
			if (audioContext.state === 'suspended') void audioContext.resume();
			return audioContext;
		} catch {
			return null;
		}
	};

	/**
	 * Decode every sample once. A file that fails to fetch or decode simply has
	 * no buffer, and the element fallback covers it — one bad sample must not
	 * take the whole sound set down.
	 */
	const loadSfxBuffers = async () => {
		const ctx = ensureAudioContext();
		if (!ctx) return;
		const early: SfxName[] = [
			'crew_pick_hacker','crew_pick_locksmith','crew_pick_demolition',
			'spin', 'dial_1', 'dial_2', 'dial_3', 'dial_4', 'dial_5', 'dial_heavy',
			'latch_1', 'latch_2', 'latch_3', 'latch_4', 'latch_5', 'latch_6', 'cell_stop', 'tease_loop', 'btn', 'crew_cloth'];
		const decode = async (name: SfxName) => {
			try {
				const response = await fetch(`${base}/assets/audio/${SFX_FILES[name]}`);
				sfxBuffers[name] = await ctx.decodeAudioData(await response.arrayBuffer());
			} catch {
				// The element fallback handles a missing buffer.
			}
		};
		const later = (Object.keys(SFX_FILES) as SfxName[]).filter((name) => !early.includes(name));
		await Promise.all(early.map(decode));
		await Promise.all(later.map(decode));
	};

	// Every effect goes through one bus: a soft limiter keeps a full board of locks, dings and a blast from clipping.
	let masterGain: GainNode | null = null;
	const masterOf = (ctx: AudioContext) => {
		if (masterGain?.context === ctx) return masterGain;
		const gain = ctx.createGain();
		// Leave room when a music downbeat coincides with a full-board hit.
		gain.gain.value = 0.68;
		gain.connect(ctx.destination);
		return (masterGain = gain);
	};
	let sfxBus: AudioNode | null = null;
	const busOf = (ctx: AudioContext) => {
		if (sfxBus && sfxBus.context === ctx) return sfxBus;
		const limiter = ctx.createDynamicsCompressor();
		limiter.threshold.value = -9;
		limiter.knee.value = 6;
		limiter.ratio.value = 8;
		limiter.attack.value = 0.002;
		limiter.release.value = 0.12;
		limiter.connect(masterOf(ctx));
		return (sfxBus = limiter);
	};

	const sfxVolume = (volumeScale: number) =>
		Math.min(1, stateSoundDerived.volumeSoundEffect() * volumeScale);

	// ── reel-stop probe (?hmdebug=1) ──────────────────────────────────────────
	//
	// The reel-stop clicks are the SAME short sample (a block uses its own), so
	// "did all five play?" is hard to answer by ear and impossible to answer from
	// a screenshot. This records each one on the AUDIO clock, which keeps running
	// when requestAnimationFrame does not — the reason every timing number taken
	// through a throttled or backgrounded tab is worthless.
	//
	//     window.__HM_REELSTOP__()      // { count, gapsMs, rates }
	//     window.__HM_REELSTOP__(true)  // read and clear, ready for the next spin
	//
	// Costs nothing unless the flag is on.
	const REELSTOP_DEBUG =
		typeof window !== 'undefined' && /[?&]hmdebug=1(&|$)/.test(window.location.search);
	const cueLog: { name: SfxName; ms: number; gain: number; buffer: boolean; duration?: number }[] = [];
	const reelStopLog: { ctxTime: number; rate: number }[] = [];

	function playSfx(name: SfxName, volumeScale = 1, rate = 1, delaySeconds = 0, duration?: number) {
		const ctx = ensureAudioContext();
		if (REELSTOP_DEBUG && /^dial_[1-5]$/.test(name) && ctx) {
			reelStopLog.push({ ctxTime: ctx.currentTime + delaySeconds, rate });
		}
		const buffer = sfxBuffers[name];
		const volume = sfxVolume(volumeScale);
		giveCueSpace(name);
		if (REELSTOP_DEBUG) {
			if (cueLog.length >= 2048) cueLog.shift();
			cueLog.push({ name, ms: performance.now() + delaySeconds * 1000, gain: volume, buffer: !!buffer, duration });
		}
		if (ctx && buffer) {
			const gain = ctx.createGain();
			gain.gain.value = volume;
			gain.connect(busOf(ctx));
			const source = ctx.createBufferSource();
			source.buffer = buffer;
			// playbackRate on a short percussive sample reads as pitch — this is
			// what gives the five reel stops their rising step.
			source.playbackRate.value = rate;
			source.connect(gain);
			// Nodes are single-use. Disconnect on end so a long session does not
			// accumulate a graph of finished sources.
			source.onended = () => {
				source.disconnect();
				gain.disconnect();
			};
			const start = ctx.currentTime + delaySeconds;
			source.start(start);
			if (duration !== undefined && duration < buffer.duration / rate) {
				const end = start + duration;
				gain.gain.setValueAtTime(volume, Math.max(start, end - 0.04));
				gain.gain.linearRampToValueAtTime(0, end);
				source.stop(end);
			}
			return;
		}
		if (delaySeconds > 0) {
			window.setTimeout(() => playSfxElement(name, volumeScale, rate, duration), delaySeconds * 1000);
		} else {
			playSfxElement(name, volumeScale, rate, duration);
		}
	}

	// A true reel index survives a long anticipation gap. Only closely spaced
	// callbacks need a queue, so ordinary reel hits stay on the animation beat.
	const REEL_STOP_MIN_GAP = 0.072;
	const TURBO_STOP_MIN_GAP = 0.04;
	let nextReelStopTime = 0;
	const dialClicks = ['dial_1', 'dial_2', 'dial_3', 'dial_4', 'dial_5'] as const;
	function playReelStop(reel: number, teased: boolean) {
		const click = dialClicks[reel];
		if (!click) return;
		const turbo = stateBet.isTurbo;
		const last = reel === dialClicks.length - 1;
		const ctx = ensureAudioContext();
		const now = ctx?.currentTime ?? performance.now() / 1000;
		const when = Math.max(now, nextReelStopTime);
		nextReelStopTime = when + (turbo ? TURBO_STOP_MIN_GAP : REEL_STOP_MIN_GAP);
		const delay = when - now;
		playSfx(click, last ? 0.77 : teased ? 0.68 : 0.62, 1, delay, turbo ? 0.088 : 0.135);
		if (teased || last) {
			// The metallic body sits under the indexed click, at the same impact.
			playSfx('dial_heavy', teased ? 0.41 : 0.31, 1, delay, turbo ? 0.16 : 0.26);
		}
	}

	// `rate` mirrors playSfx: playbackRate, which on a sustained drone reads as
	// pitch and speed together. The loop had no rate parameter at all, so
	// soundReelTensionStart could not rise while the five reel-stop clicks
	// already did (SPRITE_TO_SFX above) — the tension bed was the one thing in the
	// spin that stayed flat all the way to the payoff.
	//
	// Retunes rather than restarts when the loop is already playing: a tease
	// climbs across reels, and starting a new source on every step would chop the
	// drone into pieces instead of bending it upward.
	// `fadeIn` (s): a loop starts mid-waveform, so a bed that comes in on its own
	// (the tease) ramps up instead of clicking in.
	function playLoop(name: SfxName, volumeScale = 1, rate = 1, fadeIn = 0) {
		const ctx = ensureAudioContext();
		const buffer = sfxBuffers[name];
		if (ctx && buffer) {
			const running = sfxLoops[name];
			if (running) {
				running.scale = volumeScale;
				running.gain.gain.cancelScheduledValues(ctx.currentTime);
				running.gain.gain.setTargetAtTime(sfxVolume(volumeScale), ctx.currentTime, 0.04);
				running.source.playbackRate.setTargetAtTime(rate, ctx.currentTime, 0.06);
				return;
			}
			const gain = ctx.createGain();
			gain.gain.value = sfxVolume(volumeScale);
			if (fadeIn > 0) {
				gain.gain.setValueAtTime(0, ctx.currentTime);
				gain.gain.linearRampToValueAtTime(sfxVolume(volumeScale), ctx.currentTime + fadeIn);
			}
			gain.connect(busOf(ctx));
			const source = ctx.createBufferSource();
			source.buffer = buffer;
			source.loop = true;
			source.playbackRate.value = rate;
			source.connect(gain);
			source.start();
			sfxLoops[name] = { source, gain, scale: volumeScale };
			return;
		}
		playLoopElement(name, volumeScale, rate);
	}

	function stopSfx(name: SfxName) {
		const running = sfxLoops[name];
		if (running) {
			// A ~60 ms fade, not a hard cut: stopping a loop mid-waveform left a tick at
			// the end of every big-win banner (cash_loop, win sounds v2, 2026-11-13).
			delete sfxLoops[name];
			const ctx = running.gain.context;
			const now = ctx.currentTime;
			const FADE = 0.06;
			try {
				running.gain.gain.cancelScheduledValues(now);
				running.gain.gain.setValueAtTime(running.gain.gain.value, now);
				running.gain.gain.linearRampToValueAtTime(0, now + FADE);
				running.source.stop(now + FADE + 0.01);
			} catch {
				// already stopped
			}
			setTimeout(() => {
				running.source.disconnect();
				running.gain.disconnect();
			}, (FADE + 0.05) * 1000);
		}
		// the fallback element, if this name ever played through it
		const audio = sfxAudio[name];
		if (audio) {
			audio.pause();
			audio.currentTime = 0;
		}
	}

	// ── element fallback ──────────────────────────────────────────────────────
	// Used only when there is no AudioContext, or when a sample failed to decode.

	const stopElementAt = new WeakMap<HTMLAudioElement, number>();
	function playSfxElement(name: SfxName, volumeScale = 1, rate = 1, duration?: number) {
		const audio = getSfxVoice(name);
		window.clearTimeout(stopElementAt.get(audio));
		stopElementAt.delete(audio);
		audio.loop = false;
		audio.volume = sfxVolume(volumeScale);
		// Always assign, never skip when rate is 1: a voice is reused across
		// callers, so a rate left over from the previous one would carry into every
		// later play through that voice.
		audio.playbackRate = rate;
		audio.currentTime = 0;
		audio.play().catch(() => {});
		if (duration !== undefined) {
			stopElementAt.set(audio, window.setTimeout(() => {
				if (!audio.loop) audio.pause();
				stopElementAt.delete(audio);
			}, duration * 1000));
		}
	}

	function playLoopElement(name: SfxName, volumeScale = 1, rate = 1) {
		const audio = getSfx(name);
		const alreadyRunning = audio.loop && !audio.paused;
		audio.loop = true;
		loopElementScale[name] = volumeScale;
		audio.volume = sfxVolume(volumeScale);
		audio.playbackRate = rate;
		if (alreadyRunning) return;
		audio.currentTime = 0;
		audio.play().catch(() => {});
	}

	const DUCK_HZ = 520;
	const OPEN_HZ = 20000;
	const DUCK_CLOSE_S = 0.24;
	const DUCK_OPEN_S = 0.3;
	let audioContext: AudioContext | null = null;
	let musicFilter: BiquadFilterNode | null = null;
	// Music volume lives HERE, after the filter, not on the <audio> element: iOS
	// Safari ignores HTMLMediaElement.volume, so a routed element could not be
	// muted on an iPhone (Engine [107], self-check 2026-11-12). Elements that
	// could not be routed (no Web Audio) still use element.volume.
	let musicGain: GainNode | null = null;
	let musicAccentGain: GainNode | null = null;
	let filteredElement: HTMLAudioElement | null = null;
	const isRouted = (element: HTMLAudioElement | null) => !!element && element === filteredElement && !!musicGain;
	const applyMusicVolume = () => {
		const vol = stateSoundDerived.volumeMusic();
		if (musicGain && audioContext) {
			musicGain.gain.cancelScheduledValues(audioContext.currentTime);
			musicGain.gain.setValueAtTime(vol, audioContext.currentTime);
		}
		if (bgmAudio) bgmAudio.volume = isRouted(bgmAudio) ? 1 : vol;
	};

	const routeThroughFilter = (element: HTMLAudioElement) => {
		try {
			const Ctor = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
			if (!Ctor) return;
			audioContext = audioContext ?? new Ctor();
			if (audioContext.state === 'suspended') void audioContext.resume();
			if (!musicFilter) {
				musicFilter = audioContext.createBiquadFilter();
				musicFilter.type = 'lowpass';
				musicFilter.frequency.value = OPEN_HZ;
				musicGain = audioContext.createGain();
				musicGain.gain.value = stateSoundDerived.volumeMusic();
				musicFilter.connect(musicGain);
				musicAccentGain = audioContext.createGain();
				musicGain.connect(musicAccentGain);
				musicAccentGain.connect(masterOf(audioContext));
			}
			// One source node per element, and a new element arrives on every track
			// change. Reconnecting an element that already has a source throws.
			if (filteredElement === element) return;
			const source = audioContext.createMediaElementSource(element);
			source.connect(musicFilter);
			filteredElement = element;
		} catch {
			// no Web Audio, or the element is already routed: play unfiltered
		}
	};

	const rampFilter = (hz: number, seconds: number) => {
		if (!audioContext || !musicFilter) return;
		if (audioContext.state === 'suspended') void audioContext.resume();
		const now = audioContext.currentTime;
		musicFilter.frequency.cancelScheduledValues(now);
		musicFilter.frequency.setValueAtTime(musicFilter.frequency.value, now);
		// Exponential, not linear: pitch and filter cutoff are heard
		// logarithmically, and a linear ramp to 150Hz spends most of its time in
		// the range where nothing audible is happening yet.
		musicFilter.frequency.exponentialRampToValueAtTime(Math.max(40, hz), now + seconds);
	};

	// ─── the crew's lines (game/crewVoice.ts decides, design/build_crew_voices.py records) ───
	const askCrew = createCrewVoice();
	const voiceBuffers: Record<string, AudioBuffer | 'loading' | undefined> = {};
	let talkingUntil = 0;
	let talking: { source: AudioBufferSourceNode; gain: GainNode } | null = null;
	/** the greetings of all three first, then everything the picked one may say: the other two stay on the server */
	const loadVoices = async (ids: string[]) => {
		const ctx = ensureAudioContext();
		if (!ctx) return;
		await Promise.all(ids.map(async (id) => {
			if (voiceBuffers[id]) return;
			voiceBuffers[id] = 'loading';
			try {
				const response = await fetch(`${base}/assets/audio/pixel_heist/voice/${id}.m4a`);
				voiceBuffers[id] = await ctx.decodeAudioData(await response.arrayBuffer());
			} catch {
				// a line that did not arrive is silence; it is asked for again with the next change of crew
				voiceBuffers[id] = undefined;
			}
		}));
	};
	let voicesWanted = $state(false);
	$effect(() => {
		if (voicesWanted) void loadVoices(linesOf(heroPick.hero));
	});
	const say = (hero: HeroId, line: VoiceMoment) => {
		const ctx = ensureAudioContext();
		const volume = sfxVolume(1);
		if (!ctx || !volume) return;
		const now = performance.now();
		const spoken = askCrew(hero, line, now, stateBet.isTurbo);
		const buffer = spoken && voiceBuffers[spoken.id];
		if (!buffer || buffer === 'loading') return;
		if (talking) {
			// a more important line takes the floor
			talking.gain.gain.setTargetAtTime(0, ctx.currentTime, 0.015);
			talking.source.stop(ctx.currentTime + 0.08);
		}
		const start = ctx.currentTime + spoken.lead;
		// Preserve the actors' pace even during Turbo and leave a breath after each read.
		talkingUntil = now + (spoken.lead + spoken.length) * 1000 + 160;
		const gain = ctx.createGain();
		gain.gain.value = volume;
		gain.connect(busOf(ctx));
		const source = ctx.createBufferSource();
		source.buffer = buffer;
		source.connect(gain);
		const mine = (talking = { source, gain });
		source.onended = () => {
			source.disconnect();
			gain.disconnect();
			if (talking === mine) talking = null;
		};
		source.start(start);
		if (REELSTOP_DEBUG) cueLog.push({ name: `voice_${spoken.id}` as SfxName, ms: now + spoken.lead * 1000, gain: volume, buffer: true });
		const music = musicAccentGain?.gain;
		if (!music) return;
		music.cancelScheduledValues(ctx.currentTime);
		music.setTargetAtTime(0.42, start, 0.016);
		music.setTargetAtTime(1, start + spoken.length, 0.13);
	};

	const giveCueSpace = (name: SfxName) => {
		const gain = musicAccentGain?.gain;
		if (!audioContext || !gain || !sfxVolume(1)) return;
		const now = audioContext.currentTime;
		// the music is already down for whoever is speaking
		if (performance.now() < talkingUntil) return;
		const major = name === 'grand' || name === 'win_max' || name === 'win_mega' || name === 'win_super' || name === 'win_big';
		if (!major && name !== 'blast' && name !== 'key_gain' && name !== 'line_win' && !name.startsWith('arc_') && name !== 'bank_in') return;
		gain.cancelScheduledValues(now);
		gain.setTargetAtTime(major ? 0.5 : 0.74, now, 0.018);
		gain.setTargetAtTime(1, now + (major ? 0.65 : 0.18), 0.1);
	};

	// ─── BGM (both loops are standalone HTML5 Audio) ───
	let bgmAudio: HTMLAudioElement | null = null;
	// F minor 104 in the bank, F minor 116 with a ticking clock for HOLD & SPIN, A flat minor 120 for the richer two
	const BGM_FILES = {
		base: 'pixel_heist/bgm_base.m4a',
		freespin: 'pixel_heist/bgm_hold.m4a',
		super: 'pixel_heist/bgm_vault.m4a',
	} as const;
	let currentBgm: keyof typeof BGM_FILES | null = null;

	function playBgm(type: keyof typeof BGM_FILES) {
		if (currentBgm === type && bgmAudio && !bgmAudio.paused) return;
		if (bgmAudio) {
			bgmAudio.pause();
			bgmAudio = null;
		}
		bgmAudio = new Audio(`${base}/assets/audio/${BGM_FILES[type]}`);
		routeThroughFilter(bgmAudio);
		bgmAudio.loop = true;
		applyMusicVolume();
		bgmAudio.play().catch(() => {});
		currentBgm = type;
		// 12-12: the win presentation and the heroes' hits read the beat off this element (game/musicClock.ts)
		musicClock.set(bgmAudio, type);
	}

	function stopBgm() {
		if (bgmAudio) {
			bgmAudio.pause();
			bgmAudio.currentTime = 0;
		}
		currentBgm = null;
		musicClock.set(null, 'base');
	}

	// Keep volume in sync with settings
	$effect(() => {
		void stateSoundDerived.volumeMusic();
		applyMusicVolume();
	});

	// A loop's gain was set once, when it started. Muting (or turning effects
	// down) during a tease or a big win left tease_loop and cash_loop
	// playing at the old level until they stopped — Engine guideline 107 wants
	// every sound to follow the setting immediately. No ramp: a mute is a mute.
	$effect(() => {
		const vol = stateSoundDerived.volumeSoundEffect();
		for (const node of Object.values(sfxLoops)) {
			if (!node) continue;
			const ctx = node.gain.context;
			node.gain.gain.cancelScheduledValues(ctx.currentTime);
			node.gain.gain.setValueAtTime(Math.min(1, vol * node.scale), ctx.currentTime);
		}
		for (const [name, scale] of Object.entries(loopElementScale)) {
			const audio = sfxAudio[name as SfxName];
			if (audio?.loop) audio.volume = Math.min(1, vol * (scale ?? 1));
		}
	});

	context.eventEmitter.subscribeOnMount({
		// ui
		// Every mode - base and both feature buys - sits in the base
		// track until the round actually enters free spins, at which point
		// freeSpinTrigger switches the music. A bought feature gets a flourish so
		// the purchase is acknowledged before the reels start.
		soundBetMode: async ({ betModeKey }) => {
			if (betModeKey !== 'BASE') {
				playSfx(betModeKey === 'HEAT' ? 'arm_heat' : betModeKey === 'INSIDE' ? 'arm_inside' : 'buy_confirm', 0.8);
				await waitForTimeout(SECOND);
			}
			playBgm('base');
		},
		soundPressGeneral: () => playSfx('btn', 0.7),
		soundPressBet: () => playSfx('spin', 0.9),
		// scatterCounter
		soundScatterCounterIncrease: () => (context.stateGame.scatterCounter = context.stateGame.scatterCounter + 1), // prettier-ignore
		soundScatterCounterClear: () => {
			context.stateGame.scatterCounter = 0;
			// broadcast once every reel of the board has stopped (reveal): the tease bed can never
			// outlive the spin, even if Anticipations' own soundStop were missed
			stopSfx('tease_loop');
		},
		// game
		soundMusic: ({ name }) => {
			if (name === 'bgm_main') {
				playBgm('base');
			} else if (name === 'bgm_freespin') {
				playBgm(context.stateGame.bonusType === 'SFG' ? 'super' : 'freespin');
			} else {
				// Other music (win levels etc) — pause bgm, play via sprite
				if (bgmAudio) bgmAudio.pause();
				currentBgm = null;
				sound.players?.music.play({ name });
			}
		},
		soundLoop: ({ name }) => {
			if (name === 'sfx_bigwin_coinloop') {
				playLoop('cash_loop', 0.8);
			} else if (name === 'sfx_anticipation') {
				// Anticipations: a teased reel starts spinning; soundStop sfx_anticipation (below) ends it when the
				// last teased reel stops (or a quick-stop lands it), and soundScatterCounterClear after the spin
				playLoop('tease_loop', 0.7, 1, 0.6);
			} else {
				sound.players?.loop.play({ name });
			}
		},
		soundOnce: ({ name, forcePlay }) => {
			const mapped = SPRITE_TO_SFX[name];
			if (mapped) {
				playSfx(mapped.name, mapped.volume ?? 1, mapped.rate ?? 1);
			} else {
				sound.players?.once.play({ name, forcePlay });
			}
		},
		crewVoice: ({ hero, line }) => say(hero, line),
		soundCue: ({ name, volume, delay, rate, duration }) => playSfx(name, volume ?? 1, rate ?? 1, delay ?? 0, duration),
		soundFreeGameBell: () => playSfx('feature_bell'),
		// the scene wipe (TransitionAnimation, also the loading reveal)
		soundNeonZap: () => playSfx('doors', 0.8),
		reelBrake: ({ reel, teased }) => playReelStop(reel, teased),
		winDeposit: ({ turbo }) => {
			playSfx('bank_in', 0.75, musicClock.stepRate(0), 0, turbo ? 0.16 : 0.26);
		},
		soundReelTensionStart: ({ rate, volume }) => playLoop('tease_loop', volume ?? 0.65, rate ?? 1, 0.20),
		soundReelTensionStop: () => stopSfx('tease_loop'),
		soundMusicDuck: () => rampFilter(DUCK_HZ, DUCK_CLOSE_S),
		soundMusicRelease: () => rampFilter(OPEN_HZ, DUCK_OPEN_S),
		soundStop: ({ name }) => {
			if (name === 'bgm_main' || name === 'bgm_freespin') {
				stopBgm();
			} else if (name === 'sfx_bigwin_coinloop') {
				stopSfx('cash_loop');
			} else if (name === 'sfx_anticipation') {
				stopSfx('tease_loop');
				sound.stop({ name });
			} else {
				sound.stop({ name });
			}
		},
		soundFade: async ({ name, duration, from, to }) => await sound.fade({ name, duration, from, to }), // prettier-ignore
	});

	onMount(() => {
		if (/[?&]hmdebug=1(&|$)/.test(window.location.search)) {
			(
				window as unknown as { __HM_REELSTOP__: (clear?: boolean) => unknown }
			).__HM_REELSTOP__ = (clear?: boolean) => {
				const out = {
					count: reelStopLog.length,
					// gaps on the audio clock, in ms. Five reels should give four gaps.
					gapsMs: reelStopLog.map((entry, index) =>
						index ? Math.round((entry.ctxTime - reelStopLog[index - 1].ctxTime) * 1000) : 0,
					),
					rates: reelStopLog.map((entry) => Number(entry.rate.toFixed(2))),
				};
				if (clear) reelStopLog.length = 0;
				return out;
			};

			(window as unknown as { __HM_CUES__: () => unknown }).__HM_CUES__ = () => cueLog.slice();
			(window as unknown as { __HM_AUDIO__: () => unknown }).__HM_AUDIO__ = () => ({
				context: audioContext?.state ?? 'none',
				filtered: !!filteredElement,
				hz: musicFilter ? Math.round(musicFilter.frequency.value) : null,
			});
		}

		// Decode the one-shot sfx up front. This is what makes overlapping plays
		// possible at all — see the Web Audio note above playSfx — and it also
		// means the first play is in sync rather than stalling on a fetch.
		//
		// Only if there is no AudioContext do we fall back to preloading elements,
		// so the samples are fetched once, not twice.
		if (ensureAudioContext()) {
			void loadVoices(HERO_IDS.flatMap((hero) => linesOf(hero, 'pick')));
			void loadSfxBuffers().then(() => (voicesWanted = true));
		} else {
			(Object.keys(SFX_FILES) as SfxName[]).forEach(getSfx);
		}

		playBgm('base');

		return () => {
			for (const name of Object.keys(sfxLoops) as SfxName[]) stopSfx(name);
			if (bgmAudio) {
				bgmAudio.pause();
				bgmAudio.src = '';
				bgmAudio = null;
			}
			for (const name of Object.keys(sfxAudio) as SfxName[]) {
				const audio = sfxAudio[name];
				if (audio) {
					audio.pause();
					audio.src = '';
					delete sfxAudio[name];
				}
			}
			// The extra voices too: they are held by sfxPool, not sfxAudio, so
			// the loop above frees the first of each pool and leaks the rest.
			for (const name of Object.keys(sfxPool) as SfxName[]) {
				for (const voice of sfxPool[name] ?? []) {
					voice.pause();
					voice.src = '';
				}
				delete sfxPool[name];
			}
		};
	});
</script>
