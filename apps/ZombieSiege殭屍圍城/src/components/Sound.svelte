<script lang="ts" module>
	import { sound, type MusicName, type SoundEffectName, type SoundName } from '../game/sound';
	import { musicClock } from '../game/musicClock';
	import { ctxTimeFor, heardAt } from '../game/audioClock';
	import { SFX_ATTACK_MS } from '../game/sfxAttack';
	import type { HeroId } from '../game/featureRules';

	/** the spoken lines (design/source/zombie_siege_audio/dialogue/manifest.json), and 'cheer', a shout without words */
	type SpokenLine = 'pick' | 'act' | 'sigh' | 'feature' | 'dawn' | 'win';
	export type CrewDialogue = SpokenLine | 'cheer';

	export type EmitterEventSound =
		| { type: 'soundMusic'; name: MusicName }
		| { type: 'soundOnce'; name: SoundEffectName; forcePlay?: boolean; delay?: number; act?: boolean }
		| { type: 'soundLoop'; name: SoundEffectName }
		| { type: 'soundStop'; name: SoundName }
		| { type: 'soundFade'; name: SoundName; from: number; to: number; duration: number }
		| { type: 'soundFreeGameBell' }
		// the roller shutter
		| { type: 'soundNeonZap'; rate?: number }
		// `rate` is playbackRate on the drone loop, i.e. its pitch and speed.
		// Broadcasting again while it is already running retunes it in place
		// rather than restarting it, so the tension can climb reel by reel.
		| { type: 'soundReelTensionStart'; rate?: number }
		| { type: 'soundReelTensionStop' }
		// Anticipation music duck: a lowpass closing over the music bed while a
		// reel teases, and snapping back open when it resolves.
		| { type: 'soundMusicDuck' }
		| { type: 'soundMusicRelease' }
		| { type: 'soundScatterCounterIncrease' }
		| { type: 'soundScatterCounterClear' }
		| { type: 'soundCrewDialogue'; hero: HeroId; line: CrewDialogue }
		// HOLD TILL DAWN's music: how many of its ten layers are open; the sunrise
		| { type: 'soundNightLayers'; layers: number }
		| { type: 'soundDawnMusic' }
		// a cue by file name, on the timeline beat that owns it (ZombieStage, WinLines, CrewFigure)
		// `act`: it belongs to what is on the board now and goes with it (soundActsStop)
		| { type: 'soundCue'; name: SfxName; volume?: number; delay?: number; rate?: number; act?: boolean }
		| { type: 'soundActsStop' }
		// the reels' ratchet in the music's eighths, thinner with every reel that stops; 0 stops it
		// `at`: when it changes (performance.now())
		| { type: 'soundReelBed'; level: number; at?: number }
		// the riser of a teased reel, ending at `at` (performance.now())
		| { type: 'soundTeaseRise'; at: number }
		// a screen with music of its own (Win, FreeSpinOutro): the track goes on unheard until the next soundMusic
		| { type: 'soundMusicHush' };

	// Zombie Siege's cues (design/build_zombie_siege_audio.py; the crew's and the zombies' voices: VOICE_SOURCES.json)
	export type SfxName =
		| 'act_bite'
		| 'act_blast'
		| 'act_cans'
		| 'act_cereal'
		| 'act_cock'
		| 'act_fizz'
		| 'act_grab'
		| 'act_heart'
		| 'act_lid'
		| 'act_pompom'
		| 'act_pump'
		| 'act_ring'
		| 'act_salute'
		| 'act_spin'
		| 'act_stretch'
		| 'act_strip'
		| 'act_zap'
		| 'aim_cheer'
		| 'aim_courier'
		| 'aim_sheriff'
		| 'arm_alarm'
		| 'arm_rescue'
		| 'board_number'
		| 'btn'
		| 'buy_confirm'
		| 'coin_loop'
		| 'count_tick'
		| 'crew_cheer_cheer'
		| 'crew_cheer_courier'
		| 'crew_cheer_sheriff'
		| 'crew_cloth'
		| 'crew_pick_cheer'
		| 'crew_pick_courier'
		| 'crew_pick_sheriff'
		| 'crew_sigh'
		| 'crew_sigh_cheer'
		| 'crew_sigh_courier'
		| 'crew_snap'
		| 'dawn'
		| 'dawn_double'
		| 'doors'
		| 'drop_body'
		| 'drop_boot'
		| 'drop_box'
		| 'drop_glass'
		| 'drop_land'
		| 'drop_metal'
		| 'feature_bell'
		| 'burn'
		| 'flare'
		| 'flare_1'
		| 'flare_2'
		| 'flare_3'
		| 'flare_4'
		| 'flare_5'
		| 'glass_slap'
		| 'glass_slide'
		| 'boing'
		| 'dive'
		| 'plant'
		| 'inflate'
		| 'deflate'
		| 'splat'
		| 'whirl'
		| 'stunt_up'
		| 'hat_pop'
		| 'hat_land'
		| 'haul'
		| 'heli'
		| 'land_note'
		| 'line_fly'
		| 'line_hit'
		| 'line_win'
		| 'menu_close'
		| 'menu_open'
		| 'mock'
		| 'night_on'
		| 'plate_pop'
		| 'preview'
		| 'preview_big'
		| 'reel_1'
		| 'reel_2'
		| 'reel_3'
		| 'reel_4'
		| 'reel_5'
		| 'reel_bed'
		| 'reel_go'
		| 'reel_heavy'
		| 'scare'
		| 'shot_cheer'
		| 'shot_cheer_2'
		| 'shot_courier'
		| 'shot_courier_2'
		| 'shot_sheriff'
		| 'shot_sheriff_2'
		| 'spin'
		| 'stab'
		| 'stamp'
		| 'tank'
		| 'tank_fire'
		| 'tease_loop'
		| 'tease_rise'
		| 'trigger'
		| 'trigger_big'
		| 'wild_flip'
		| 'wild_pin'
		| 'wild_tape'
		| 'wild_up'
		| 'win_big'
		| 'win_max'
		| 'win_mega'
		| 'win_super'
		| 'zombie_hit'
		| 'zombie_moan'
		| 'zombie_moan_clerk'
		| 'zombie_moan_jogger'
		| 'zombie_pop';
</script>

<script lang="ts">
	import { onMount } from 'svelte';

	import { waitForTimeout } from 'utils-shared/wait';
	import { SECOND } from 'constants-shared/time';
	import { stateBet, stateSoundDerived } from 'state-shared';
	import { base } from '$app/paths';

	import { getContext } from '../game/context';

	const context = getContext();

	// Zombie Siege's sounds play through Web Audio, with HTML5 Audio as the fallback. The howler sprite (sounds.json) is a
	// silent stand-in: a name missing here plays nothing (design/check_sounds.mjs fails the build on such a name).
	const SFX_FILES: Record<SfxName, string> = {
		act_bite: 'zombie_siege/sfx/act_bite.wav',
		act_blast: 'zombie_siege/sfx/act_blast.wav',
		act_cans: 'zombie_siege/sfx/act_cans.wav',
		act_cereal: 'zombie_siege/sfx/act_cereal.wav',
		act_cock: 'zombie_siege/sfx/act_cock.wav',
		act_fizz: 'zombie_siege/sfx/act_fizz.wav',
		act_grab: 'zombie_siege/sfx/act_grab.wav',
		act_heart: 'zombie_siege/sfx/act_heart.wav',
		act_lid: 'zombie_siege/sfx/act_lid.wav',
		act_pompom: 'zombie_siege/sfx/act_pompom.wav',
		act_pump: 'zombie_siege/sfx/act_pump.wav',
		act_ring: 'zombie_siege/sfx/act_ring.wav',
		act_salute: 'zombie_siege/sfx/act_salute.wav',
		act_spin: 'zombie_siege/sfx/act_spin.wav',
		act_stretch: 'zombie_siege/sfx/act_stretch.wav',
		act_strip: 'zombie_siege/sfx/act_strip.wav',
		act_zap: 'zombie_siege/sfx/act_zap.wav',
		aim_cheer: 'zombie_siege/sfx/aim_cheer.wav',
		aim_courier: 'zombie_siege/sfx/aim_courier.wav',
		aim_sheriff: 'zombie_siege/sfx/aim_sheriff.wav',
		arm_alarm: 'zombie_siege/sfx/arm_alarm.m4a',
		arm_rescue: 'zombie_siege/sfx/arm_rescue.m4a',
		board_number: 'zombie_siege/sfx/board_number.m4a',
		btn: 'zombie_siege/sfx/btn.wav',
		buy_confirm: 'zombie_siege/sfx/buy_confirm.m4a',
		coin_loop: 'zombie_siege/sfx/coin_loop.wav',
		count_tick: 'zombie_siege/sfx/count_tick.wav',
		crew_cheer_cheer: 'zombie_siege/sfx/crew_cheer_cheer.wav',
		crew_cheer_courier: 'zombie_siege/sfx/crew_cheer_courier.wav',
		crew_cheer_sheriff: 'zombie_siege/sfx/crew_cheer_sheriff.wav',
		crew_cloth: 'zombie_siege/sfx/crew_cloth.wav',
		crew_pick_cheer: 'zombie_siege/sfx/crew_pick_cheer.wav',
		crew_pick_courier: 'zombie_siege/sfx/crew_pick_courier.wav',
		crew_pick_sheriff: 'zombie_siege/sfx/crew_pick_sheriff.wav',
		crew_sigh: 'zombie_siege/sfx/crew_sigh.wav',
		crew_sigh_cheer: 'zombie_siege/sfx/crew_sigh_cheer.wav',
		crew_sigh_courier: 'zombie_siege/sfx/crew_sigh_courier.wav',
		crew_snap: 'zombie_siege/sfx/crew_snap.wav',
		dawn: 'zombie_siege/sfx/dawn.m4a',
		dawn_double: 'zombie_siege/sfx/dawn_double.m4a',
		doors: 'zombie_siege/sfx/doors.m4a',
		drop_body: 'zombie_siege/sfx/drop_body.wav',
		drop_boot: 'zombie_siege/sfx/drop_boot.wav',
		drop_box: 'zombie_siege/sfx/drop_box.wav',
		drop_glass: 'zombie_siege/sfx/drop_glass.wav',
		drop_land: 'zombie_siege/sfx/drop_land.wav',
		drop_metal: 'zombie_siege/sfx/drop_metal.wav',
		feature_bell: 'zombie_siege/sfx/feature_bell.m4a',
		burn: 'zombie_siege/sfx/burn.wav',
		flare: 'zombie_siege/sfx/flare.m4a',
		flare_1: 'zombie_siege/sfx/flare_1.wav',
		flare_2: 'zombie_siege/sfx/flare_2.wav',
		flare_3: 'zombie_siege/sfx/flare_3.wav',
		flare_4: 'zombie_siege/sfx/flare_4.wav',
		flare_5: 'zombie_siege/sfx/flare_5.wav',
		glass_slap: 'zombie_siege/sfx/glass_slap.wav',
		glass_slide: 'zombie_siege/sfx/glass_slide.wav',
		boing: 'zombie_siege/sfx/boing.m4a',
		dive: 'zombie_siege/sfx/dive.m4a',
		plant: 'zombie_siege/sfx/plant.m4a',
		inflate: 'zombie_siege/sfx/inflate.m4a',
		deflate: 'zombie_siege/sfx/deflate.m4a',
		splat: 'zombie_siege/sfx/splat.m4a',
		whirl: 'zombie_siege/sfx/whirl.m4a',
		stunt_up: 'zombie_siege/sfx/stunt_up.m4a',
		hat_pop: 'zombie_siege/sfx/hat_pop.m4a',
		hat_land: 'zombie_siege/sfx/hat_land.m4a',
		haul: 'zombie_siege/sfx/haul.m4a',
		heli: 'zombie_siege/sfx/heli.m4a',
		land_note: 'zombie_siege/sfx/land_note.wav',
		line_fly: 'zombie_siege/sfx/line_fly.wav',
		line_hit: 'zombie_siege/sfx/line_hit.wav',
		line_win: 'zombie_siege/sfx/line_win.wav',
		menu_close: 'zombie_siege/sfx/menu_close.wav',
		menu_open: 'zombie_siege/sfx/menu_open.wav',
		mock: 'zombie_siege/sfx/mock.wav',
		night_on: 'zombie_siege/sfx/night_on.wav',
		plate_pop: 'zombie_siege/sfx/plate_pop.wav',
		preview: 'zombie_siege/sfx/preview.m4a',
		preview_big: 'zombie_siege/sfx/preview_big.m4a',
		reel_1: 'zombie_siege/sfx/reel_1.wav',
		reel_2: 'zombie_siege/sfx/reel_2.wav',
		reel_3: 'zombie_siege/sfx/reel_3.wav',
		reel_4: 'zombie_siege/sfx/reel_4.wav',
		reel_5: 'zombie_siege/sfx/reel_5.wav',
		reel_bed: 'zombie_siege/sfx/reel_bed.wav',
		reel_go: 'zombie_siege/sfx/reel_go.wav',
		reel_heavy: 'zombie_siege/sfx/reel_heavy.wav',
		scare: 'zombie_siege/sfx/scare.wav',
		shot_cheer: 'zombie_siege/sfx/shot_cheer.wav',
		shot_cheer_2: 'zombie_siege/sfx/shot_cheer_2.wav',
		shot_courier: 'zombie_siege/sfx/shot_courier.wav',
		shot_courier_2: 'zombie_siege/sfx/shot_courier_2.wav',
		shot_sheriff: 'zombie_siege/sfx/shot_sheriff.wav',
		shot_sheriff_2: 'zombie_siege/sfx/shot_sheriff_2.wav',
		spin: 'zombie_siege/sfx/spin.wav',
		stab: 'zombie_siege/sfx/stab.wav',
		stamp: 'zombie_siege/sfx/stamp.wav',
		tank: 'zombie_siege/sfx/tank.m4a',
		tank_fire: 'zombie_siege/sfx/tank_fire.wav',
		tease_loop: 'zombie_siege/sfx/tease_loop.wav',
		tease_rise: 'zombie_siege/sfx/tease_rise.m4a',
		trigger: 'zombie_siege/sfx/trigger.m4a',
		trigger_big: 'zombie_siege/sfx/trigger_big.m4a',
		wild_flip: 'zombie_siege/sfx/wild_flip.wav',
		wild_pin: 'zombie_siege/sfx/wild_pin.wav',
		wild_tape: 'zombie_siege/sfx/wild_tape.wav',
		wild_up: 'zombie_siege/sfx/wild_up.wav',
		win_big: 'zombie_siege/sfx/win_big.m4a',
		win_max: 'zombie_siege/sfx/win_max.m4a',
		win_mega: 'zombie_siege/sfx/win_mega.m4a',
		win_super: 'zombie_siege/sfx/win_super.m4a',
		zombie_hit: 'zombie_siege/sfx/zombie_hit.wav',
		zombie_moan: 'zombie_siege/sfx/zombie_moan.wav',
		zombie_moan_clerk: 'zombie_siege/sfx/zombie_moan_clerk.wav',
		zombie_moan_jogger: 'zombie_siege/sfx/zombie_moan_jogger.wav',
		zombie_pop: 'zombie_siege/sfx/zombie_pop.wav',
	};

	// Broadcast names → this set. `rate` is playbackRate.
	const SPRITE_TO_SFX: Partial<Record<SoundEffectName, { name: SfxName; volume?: number; rate?: number }>> = {
		sfx_btn_general: { name: 'btn', volume: 0.7 },
		sfx_btn_spin: { name: 'spin', volume: 0.85 },
		// reel stops: a click one notch higher each reel (playReelStop picks reel_N)
		sfx_reel_stop: { name: 'reel_1', volume: 0.6, rate: 1 },
		sfx_reel_stop_tease: { name: 'reel_heavy', volume: 0.65, rate: 1 },
		sfx_multiplier_landing: { name: 'stamp', volume: 0.7 },
		// three flares down: the call, then the night coming in
		sfx_scatter_win_v2: { name: 'trigger', volume: 0.75 },
		sfx_superfreespin: { name: 'trigger_big', volume: 0.85 },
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
		// coin_loop are loops only, but a one-shot must never steal a running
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
		await Promise.all(
			(Object.keys(SFX_FILES) as SfxName[]).map(async (name) => {
				try {
					const response = await fetch(`${base}/assets/audio/${SFX_FILES[name]}`);
					sfxBuffers[name] = await ctx.decodeAudioData(await response.arrayBuffer());
				} catch {
					// leave it undefined; playSfx falls through to the element
				}
			}),
		);
	};

	// Every effect goes through one bus: a soft limiter keeps a full board of shots, hits and tape from clipping.
	let sfxBus: AudioNode | null = null;
	const busOf = (ctx: AudioContext) => {
		if (sfxBus && sfxBus.context === ctx) return sfxBus;
		const limiter = ctx.createDynamicsCompressor();
		limiter.threshold.value = -9;
		limiter.knee.value = 6;
		limiter.ratio.value = 8;
		limiter.attack.value = 0.002;
		limiter.release.value = 0.12;
		// the music is added after it: this much is left for it
		const room = ctx.createGain();
		room.gain.value = 0.92;
		limiter.connect(room);
		room.connect(ctx.destination);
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
	const reelStopLog: { ctxTime: number; rate: number }[] = [];
	/** every sound with its moment on the music: __HM_CUES__() (beats since beat 1, null without music) */
	const cueLog: { name: SfxName; at: number; beat: number | null; bpm: number; volume: number }[] = [];

	/** sounds of what is on the board, still due or ringing: gone when the reels start */
	const acts = new Set<{ source: AudioBufferSourceNode; gain: GainNode }>();
	const stopActs = () => {
		for (const { source, gain } of acts) {
			const now = gain.context.currentTime;
			gain.gain.setValueAtTime(gain.gain.value, now);
			gain.gain.linearRampToValueAtTime(0, now + 0.05);
			source.stop(now + 0.06);
		}
		acts.clear();
	};

	/**
	 * `delaySeconds` from now is when it is HEARD: the sample goes off earlier by the output's lag (audioClock.ts) and by its
	 * own attack, for the ones that swell into their hit (sfxAttack.ts). One that is due now comes as soon as it can.
	 */
	function playSfx(name: SfxName, volumeScale = 1, rate = 1, delaySeconds = 0, act = false, from = 0) {
		const ctx = ensureAudioContext();
		const at = performance.now() + delaySeconds * 1000;
		if (REELSTOP_DEBUG) {
			cueLog.push({ name, at, beat: musicClock.beatsAt(at), bpm: 60000 / musicClock.beatMs(), volume: volumeScale });
		}
		if (REELSTOP_DEBUG && (name.startsWith('reel_')) && ctx) {
			reelStopLog.push({ ctxTime: ctx.currentTime + delaySeconds, rate });
		}
		const buffer = sfxBuffers[name];
		if (ctx && buffer) {
			const gain = ctx.createGain();
			gain.gain.value = sfxVolume(volumeScale);
			gain.connect(busOf(ctx));
			const source = ctx.createBufferSource();
			source.buffer = buffer;
			// playbackRate on a short percussive sample reads as pitch — this is
			// what gives the five reel stops their rising step.
			source.playbackRate.value = rate;
			source.connect(gain);
			// Nodes are single-use. Disconnect on end so a long session does not
			// accumulate a graph of finished sources.
			const entry = { source, gain };
			if (act) acts.add(entry);
			source.onended = () => {
				acts.delete(entry);
				source.disconnect();
				gain.disconnect();
			};
			const when = ctxTimeFor(ctx, at - (SFX_ATTACK_MS[name] ?? 0) / rate);
			source.start(when, from);
			punch(name, when, volumeScale);
			return;
		}
		if (delaySeconds > 0) {
			window.setTimeout(() => playSfxElement(name, volumeScale, rate), delaySeconds * 1000);
		} else {
			playSfxElement(name, volumeScale, rate);
		}
	}

	// Stops on their beats pass straight through: an eighth apart, in Turbo a
	// thirty-second (56 ms at 134 bpm). A quick-stop can deliver several stop callbacks
	// in one frame; those are laid 50 ms apart on the audio clock so five clicks cannot
	// collapse into one impact. The queue expires by itself between spins.
	const REEL_STOP_MIN_GAP = 0.05;
	let nextReelStopAt = 0;
	// `name` is reel_stop for an ordinary reel or reel_stop_block for a merged
	// block; both share the one queue so a block never lands on top of a reel.
	let reelStopCount = 0;
	let reelsStarted = true;
	function playReelStop(name: SfxName, volume: number, rate: number, delay: number) {
		const ctx = ensureAudioContext();
		// a new spin starts the row again
		reelStopCount = reelsStarted ? 0 : Math.min(4, reelStopCount + 1);
		reelsStarted = false;
		if (name === 'reel_1') name = `reel_${reelStopCount + 1}` as SfxName;
		if (!ctx) {
			playSfx(name, volume, rate, delay);
			return;
		}
		const now = performance.now();
		const at = Math.max(now + delay * 1000, nextReelStopAt);
		nextReelStopAt = at + REEL_STOP_MIN_GAP * 1000;
		playSfx(name, volume, rate, (at - now) / 1000);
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
	/** `beats`: the loop is that many beats of the 118 music long; it runs at the playing tempo and joins at its place in the bar */
	function playLoop(name: SfxName, volumeScale = 1, rate = 1, fadeIn = 0, beats = 0, at = 0) {
		if (beats) rate *= musicClock.rate();
		const ctx = ensureAudioContext();
		const buffer = sfxBuffers[name];
		if (ctx && buffer) {
			const running = sfxLoops[name];
			if (running) {
				running.scale = volumeScale;
				const when = at ? ctxTimeFor(ctx, at) : ctx.currentTime;
				running.gain.gain.cancelScheduledValues(0);
				running.gain.gain.setTargetAtTime(sfxVolume(volumeScale), when, 0.02);
				running.source.playbackRate.value = rate;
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
			const when = ctx.currentTime + 0.01;
			source.start(when, beats ? (musicClock.phase(beats, heardAt(ctx, when) - performance.now()) * rate) % buffer.duration : 0);
			sfxLoops[name] = { source, gain, scale: volumeScale };
			return;
		}
		playLoopElement(name, volumeScale, rate);
	}

	function stopSfx(name: SfxName) {
		const running = sfxLoops[name];
		if (running) {
			// A ~60 ms fade, not a hard cut: stopping a loop mid-waveform left a tick at
			// the end of every big-win banner (coin_loop, win sounds v2, 2026-11-13).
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

	function playSfxElement(name: SfxName, volumeScale = 1, rate = 1) {
		const audio = getSfxVoice(name);
		audio.loop = false;
		audio.volume = sfxVolume(volumeScale);
		// Always assign, never skip when rate is 1: a voice is reused across
		// callers, so a rate left over from the previous one would carry into every
		// later play through that voice.
		audio.playbackRate = rate;
		audio.currentTime = 0;
		audio.play().catch(() => {});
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

	const DUCK_HZ = 150;
	const OPEN_HZ = 20000;
	const DUCK_CLOSE_S = 0.7;
	const DUCK_OPEN_S = 0.3;
	let audioContext: AudioContext | null = null;
	let musicFilter: BiquadFilterNode | null = null;
	// Music volume lives HERE, after the filter, not on the <audio> element: iOS
	// Safari ignores HTMLMediaElement.volume, so a routed element could not be
	// muted on an iPhone (Engine [107], self-check 2026-11-12). Elements that
	// could not be routed (no Web Audio) still use element.volume.
	let musicGain: GainNode | null = null;
	/** the music dips under a heavy hit and is back within the beat: the hit is the loudest thing on its beat */
	let musicPunch: GainNode | null = null;
	const PUNCH: Partial<Record<SfxName, number>> = {
		reel_5: 0.3, reel_heavy: 0.35, reel_go: 0.25,
		shot_sheriff: 0.45, shot_sheriff_2: 0.5, shot_cheer: 0.45, shot_cheer_2: 0.5, shot_courier: 0.45, shot_courier_2: 0.5,
		zombie_pop: 0.25, glass_slap: 0.6, tank_fire: 0.5, drop_land: 0.4, board_number: 0.5, stab: 0.3, stamp: 0.3, preview: 0.3, preview_big: 0.4,
	};
	const punch = (name: SfxName, when: number, volume: number) => {
		const depth = (PUNCH[name] ?? 0) * Math.min(1, volume * 1.2);
		if (!depth || !musicPunch) return;
		musicPunch.gain.setTargetAtTime(1 - depth, when, 0.006);
		musicPunch.gain.setTargetAtTime(1, when + 0.06, musicClock.beat() * 0.22);
	};
	let filteredElement: HTMLAudioElement | null = null;
	/** a screen has its own music (soundMusicHush) */
	let hushed = false;
	// the crew's spoken lines: buffers like the effects, so muting works on iOS too
	type Spoken = { source: AudioBufferSourceNode; gain: GainNode };
	let dialogue: Spoken | null = null;
	let dialogueSeq = 0;
	let lastRoutineLineAt = -Infinity;
	let lastShoutAt = -Infinity;
	const spokenBuffers = new Map<string, Promise<AudioBuffer | null>>();
	const isRouted = (element: HTMLAudioElement | null) => !!element && element === filteredElement && !!musicGain;
	const applyMusicVolume = (transition = 0) => {
		const vol = hushed ? 0 : stateSoundDerived.volumeMusic() * (dialogue ? 0.45 : 1);
		if (musicGain && audioContext) {
			const now = audioContext.currentTime;
			musicGain.gain.cancelScheduledValues(now);
			if (transition > 0) musicGain.gain.setTargetAtTime(vol, now, transition);
			else musicGain.gain.setValueAtTime(vol, now);
		}
		if (bgmAudio) bgmAudio.volume = isRouted(bgmAudio) ? 1 : vol;
	};

	const spokenBuffer = (hero: HeroId, line: SpokenLine) => {
		const key = `voice_${line}_${hero}`;
		const known = spokenBuffers.get(key);
		if (known) return known;
		const ctx = ensureAudioContext();
		const made = ctx
			? fetch(`${base}/assets/audio/zombie_siege/dialogue/${key}.m4a`)
					.then((response) => response.arrayBuffer())
					.then((data) => ctx.decodeAudioData(data))
					.catch(() => null)
			: Promise.resolve(null);
		spokenBuffers.set(key, made);
		return made;
	};
	/** the picked survivor's other lines, fetched once their choice is made */
	const loadSpoken = (hero: HeroId) => (['act', 'sigh', 'feature', 'dawn', 'win'] as const).forEach((line) => void spokenBuffer(hero, line));

	const clearDialogue = () => {
		dialogueSeq += 1;
		if (!dialogue) return;
		const { source, gain } = dialogue;
		dialogue = null;
		source.onended = null;
		try {
			source.stop();
		} catch {
			// already over
		}
		source.disconnect();
		gain.disconnect();
		applyMusicVolume(0.14);
	};

	// the three were recorded at different distances
	const SHOUT_LEVEL: Record<HeroId, number> = { sheriff: 1, cheer: 0.42, courier: 0.5 };
	const shout = (hero: HeroId, what: 'pick' | 'cheer' | 'sigh') =>
		playSfx((what === 'sigh' && hero === 'sheriff' ? 'crew_sigh' : `crew_${what}_${hero}`) as SfxName, SHOUT_LEVEL[hero]);

	const playDialogue = async (hero: HeroId, line: CrewDialogue) => {
		const now = performance.now();
		// a cheer is a shout; a shot or a sigh says its line now and then and is a shout in between
		if (line === 'cheer') {
			if (!dialogue && now - lastShoutAt > 4000) shout(hero, 'cheer');
			lastShoutAt = now;
			return;
		}
		const important = line === 'pick' || line === 'feature' || line === 'dawn';
		const routine = line === 'act' || line === 'sigh';
		if (!important && dialogue) return;
		if (routine && now - lastRoutineLineAt < 6500) {
			shout(hero, line === 'act' ? 'pick' : 'sigh');
			return;
		}
		if (sfxVolume(1) <= 0) return;
		clearDialogue();
		if (routine) lastRoutineLineAt = now;
		if (line === 'pick') loadSpoken(hero);
		const mine = dialogueSeq;
		const buffer = await spokenBuffer(hero, line);
		const ctx = ensureAudioContext();
		// late (a slow fetch) or overtaken by another line: leave it out
		if (!buffer || !ctx || mine !== dialogueSeq || performance.now() - now > 700) return;
		const source = ctx.createBufferSource();
		const gain = ctx.createGain();
		source.buffer = buffer;
		gain.gain.value = sfxVolume(1);
		source.connect(gain);
		gain.connect(busOf(ctx));
		dialogue = { source, gain };
		source.onended = () => {
			if (dialogue?.source === source) clearDialogue();
		};
		applyMusicVolume(0.05);
		source.start();
	};

	const ensureMusicBus = () => {
		const ctx = ensureAudioContext();
		if (ctx && !musicFilter) {
			musicFilter = ctx.createBiquadFilter();
			musicFilter.type = 'lowpass';
			musicFilter.frequency.value = OPEN_HZ;
			musicGain = ctx.createGain();
			musicGain.gain.value = stateSoundDerived.volumeMusic();
			musicPunch = ctx.createGain();
			musicFilter.connect(musicPunch);
			musicPunch.connect(musicGain);
			musicGain.connect(ctx.destination);
		}
		return ctx;
	};

	const routeThroughFilter = (element: HTMLAudioElement) => {
		try {
			const ctx = ensureMusicBus();
			if (!ctx || !musicFilter) return;
			// One source node per element, and a new element arrives on every track
			// change. Reconnecting an element that already has a source throws.
			if (filteredElement === element) return;
			const source = ctx.createMediaElementSource(element);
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

	// ─── BGM: the files play as HTML5 Audio; HOLD TILL DAWN's night is ten looping layers in one buffer ───
	let bgmAudio: HTMLAudioElement | null = null;
	// the roof at dusk, the night, the night with help on the way, the morning after
	const BGM_FILES = {
		base: 'zombie_siege/bgm_base.m4a',
		freespin: 'zombie_siege/bgm_night.m4a',
		super: 'zombie_siege/bgm_assault.m4a',
		dawn: 'zombie_siege/bgm_dawn.m4a',
	} as const;
	type Bgm = keyof typeof BGM_FILES;
	let currentBgm: Bgm | null = null;
	let dawnTimer: ReturnType<typeof setTimeout> | undefined;

	type NightData = { buffer: AudioBuffer; stems: { name: string; start: number; seconds: number }[] };
	let nightLoad: Promise<void> | null = null;
	let nightData: NightData | null = null;
	let night: { sources: AudioBufferSourceNode[]; gains: GainNode[]; open: number } | null = null;
	let nightLayers = 1;
	/** fetched when the flares go off, a few seconds before the night starts; let go of with the music */
	const loadNight = () => {
		const ctx = ensureAudioContext();
		if (!ctx || nightLoad) return;
		const file = (ext: string) => fetch(`${base}/assets/audio/zombie_siege/night_stems.${ext}`);
		nightLoad = Promise.all([
			file('m4a').then((response) => response.arrayBuffer()).then((data) => ctx.decodeAudioData(data)),
			file('json').then((response) => response.json()),
		])
			.then(([buffer, info]) => {
				nightData = { buffer, stems: info.stems };
			})
			.catch(() => {
				// bgm_night.m4a, the full mix, plays instead
				nightLoad = null;
			});
	};
	const startNight = () => {
		const ctx = ensureMusicBus();
		if (!ctx || !musicFilter || !nightData) return false;
		const out = musicFilter;
		const startedAt = ctx.currentTime + 0.05;
		const { buffer, stems } = nightData;
		const gains = stems.map((_, i) => {
			const gain = ctx.createGain();
			gain.gain.value = i < nightLayers ? 1 : 0;
			gain.connect(out);
			return gain;
		});
		const sources = stems.map((stem, i) => {
			const source = ctx.createBufferSource();
			source.buffer = buffer;
			source.loop = true;
			source.loopStart = stem.start;
			source.loopEnd = stem.start + stem.seconds;
			source.connect(gains[i]);
			source.start(startedAt, stem.start);
			return source;
		});
		night = { sources, gains, open: nightLayers };
		const length = Math.max(...stems.map((stem) => stem.seconds));
		musicClock.set(
			{
				paused: false,
				get currentTime() {
					return Math.max(0, ctx.currentTime - startedAt) % length;
				},
			},
			'freespin',
		);
		return true;
	};
	const stopNight = (fade = 0.2) => {
		if (!night || !audioContext) return;
		const { sources, gains } = night;
		night = null;
		const now = audioContext.currentTime;
		for (const gain of gains) {
			const at = gain.gain.value;
			gain.gain.cancelScheduledValues(now);
			gain.gain.setValueAtTime(at, now);
			gain.gain.linearRampToValueAtTime(0, now + fade);
		}
		for (const source of sources) source.stop(now + fade + 0.02);
		setTimeout(() => [...sources, ...gains].forEach((node) => node.disconnect()), (fade + 0.1) * 1000);
		nightData = null;
		nightLoad = null;
	};
	/** one more layer of the night's music, on its next beat */
	const openNight = (layers: number) => {
		nightLayers = layers;
		if (!night || !audioContext || night.open === layers) return;
		const from = ctxTimeFor(audioContext, musicClock.next(0, 1));
		night.gains.forEach((gain, i) => {
			const was = i < night!.open ? 1 : 0;
			const want = i < layers ? 1 : 0;
			if (was === want) return;
			gain.gain.cancelScheduledValues(0);
			gain.gain.setValueAtTime(was, from);
			gain.gain.linearRampToValueAtTime(want, from + musicClock.beat() / 2);
		});
		night.open = layers;
	};

	function playBgm(type: Bgm) {
		if (currentBgm === type && (type === 'dawn' || night || (bgmAudio && !bgmAudio.paused))) return;
		startBgm(type);
	}

	function startBgm(type: Bgm) {
		// the sunrise's sting hands the beat over to the morning's music
		musicClock.tutti('dawn');
		clearTimeout(dawnTimer);
		stopNight();
		if (bgmAudio) {
			bgmAudio.pause();
			bgmAudio = null;
		}
		currentBgm = type;
		if (type === 'freespin' && startNight()) {
			applyMusicVolume();
			return;
		}
		bgmAudio = new Audio(`${base}/assets/audio/${BGM_FILES[type]}`);
		routeThroughFilter(bgmAudio);
		bgmAudio.loop = true;
		applyMusicVolume();
		bgmAudio.play().catch(() => {});
		// 12-12: the win presentation and the heroes' hits read the beat off what plays (game/musicClock.ts)
		musicClock.set(bgmAudio, type);
	}

	function stopBgm() {
		clearTimeout(dawnTimer);
		stopNight();
		if (bgmAudio) {
			bgmAudio.pause();
			bgmAudio = null;
		}
		currentBgm = null;
		musicClock.set(null, 'base');
	}

	/** the sun is up: the night's music goes, the sting has the roof for eight beats, then the morning's music */
	function dawnMusic() {
		stopBgm();
		currentBgm = 'dawn';
		dawnTimer = setTimeout(() => startBgm('dawn'), (0.8 + (8 * 60) / 126) * 1000);
	}

	// Keep volume in sync with settings
	$effect(() => {
		void stateSoundDerived.volumeMusic();
		applyMusicVolume();
	});

	// A loop's gain was set once, when it started. Muting (or turning effects
	// down) during a tease or a big win left tease_loop and coin_loop
	// playing at the old level until they stopped — Engine guideline 107 wants
	// every sound to follow the setting immediately. No ramp: a mute is a mute.
	$effect(() => {
		const vol = stateSoundDerived.volumeSoundEffect();
		dialogue?.gain.gain.setValueAtTime(Math.min(1, vol), dialogue.gain.context.currentTime);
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
				playSfx(betModeKey === 'ALARM' ? 'arm_alarm' : betModeKey === 'RESCUE' ? 'arm_rescue' : 'buy_confirm', 0.8);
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
			stopSfx('reel_bed');
		},
		// game
		soundMusicHush: () => {
			hushed = true;
			applyMusicVolume(0.05);
		},
		soundMusic: ({ name }) => {
			if (hushed) {
				hushed = false;
				applyMusicVolume(0.25);
			}
			if (name === 'bgm_main') {
				playBgm('base');
			} else if (name === 'bgm_freespin') {
				playBgm(context.stateGame.dawnBroke ? 'dawn' : context.stateGame.bonusType === 'FG' ? 'freespin' : 'super');
			} else {
				// Other music (win levels etc) — pause bgm, play via sprite
				if (bgmAudio) bgmAudio.pause();
				currentBgm = null;
				sound.players?.music.play({ name });
			}
		},
		soundLoop: ({ name }) => {
			if (name === 'sfx_bigwin_coinloop') {
				playLoop('coin_loop', 0.8, 1, 0, 4);
			} else if (name === 'sfx_anticipation') {
				// Anticipations: a teased reel starts spinning; soundStop sfx_anticipation (below) ends it when the
				// last teased reel stops (or a quick-stop lands it), and soundScatterCounterClear after the spin
				playLoop('tease_loop', 0.7, 1, 0.3, 4);
			} else {
				sound.players?.loop.play({ name });
			}
		},
		soundOnce: ({ name, forcePlay, delay, act }) => {
			const mapped = SPRITE_TO_SFX[name];
			if (mapped) {
				if (name === 'sfx_reel_stop' || name === 'sfx_reel_stop_tease') {
					playReelStop(mapped.name, mapped.volume ?? 1, mapped.rate ?? 1, delay ?? 0);
				} else {
					playSfx(mapped.name, mapped.volume ?? 1, mapped.rate ?? 1, delay ?? 0, act);
				}
			} else {
				sound.players?.once.play({ name, forcePlay });
			}
		},
		soundCue: ({ name, volume, delay, rate, act }) => playSfx(name, volume ?? 1, rate ?? 1, delay ?? 0, act),
		soundActsStop: () => {
			stopActs();
			reelsStarted = true;
		},
		soundReelBed: ({ level, at }) => {
			if (level > 0 || (at && sfxLoops.reel_bed)) playLoop('reel_bed', 0.9 * level, 1, 0.12, 4, at);
			else stopSfx('reel_bed');
		},
		soundTeaseRise: ({ at }) => {
			const buffer = sfxBuffers.tease_rise;
			if (!buffer) return;
			// a bar long with its last moment on the stop: a Turbo tease joins it half way
			const rate = musicClock.rate();
			const left = (at - performance.now()) / 1000;
			const length = (4 * 60) / 118 / rate;
			playSfx('tease_rise', 0.6, rate, Math.max(0, left - length), true, Math.max(0, length - left) * rate);
		},
		soundCrewDialogue: ({ hero, line }) => void playDialogue(hero, line),
		soundNightLayers: ({ layers }) => openNight(layers),
		soundDawnMusic: () => dawnMusic(),
		soundFreeGameBell: () => {
			loadNight();
			playSfx('feature_bell');
		},
		// the scene wipe (TransitionAnimation, also the loading reveal)
		soundNeonZap: ({ rate }) => playSfx('doors', 0.8, rate),
		soundReelTensionStart: ({ rate }) => playLoop('tease_loop', 0.8, rate ?? 1),
		soundReelTensionStop: () => stopSfx('tease_loop'),
		soundMusicDuck: () => rampFilter(DUCK_HZ, DUCK_CLOSE_S),
		soundMusicRelease: () => rampFilter(OPEN_HZ, DUCK_OPEN_S),
		soundStop: ({ name }) => {
			if (name === 'bgm_main' || name === 'bgm_freespin') {
				stopBgm();
			} else if (name === 'sfx_bigwin_coinloop') {
				stopSfx('coin_loop');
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

			(window as unknown as { __HM_CUES__: () => unknown }).__HM_CUES__ = () => cueLog.splice(0);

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
			void loadSfxBuffers();
		} else {
			(Object.keys(SFX_FILES) as SfxName[]).forEach(getSfx);
		}

		playBgm('base');

		// another tab or the home screen: the game goes quiet and picks the music up where it was
		let wasPlaying: HTMLAudioElement | null = null;
		const onVisibility = () => {
			if (document.hidden) {
				wasPlaying = bgmAudio && !bgmAudio.paused ? bgmAudio : null;
				wasPlaying?.pause();
				void audioContext?.suspend();
				return;
			}
			void audioContext?.resume();
			if (wasPlaying && wasPlaying === bgmAudio) void wasPlaying.play().catch(() => {});
			wasPlaying = null;
		};
		document.addEventListener('visibilitychange', onVisibility);

		return () => {
			document.removeEventListener('visibilitychange', onVisibility);
			clearDialogue();
			spokenBuffers.clear();
			clearTimeout(dawnTimer);
			stopNight(0.02);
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
