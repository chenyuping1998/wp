<script lang="ts" module>
	import { sound, type MusicName, type SoundEffectName, type SoundName } from '../game/sound';

	// What the mascot can say. One clip per animation — see
	// design/ingest_human_voices.py: licensed human performances, three takes each.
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
		| { type: 'soundCookSlice' }
		| { type: 'soundCookChop' }
		| { type: 'soundStamp' }
		| { type: 'soundMonkeyExpand' }
		// the heist's own moments, which used to borrow multiplier sounds
		| { type: 'soundSackLand' }
		| { type: 'soundCollectGrab' }
		| { type: 'soundCoinIn'; index: number }
		| { type: 'soundCollectStamp' }
		| { type: 'soundShutterDown' }
		// the transition's sliding shop door (design/generate_door_audio.py)
		| { type: 'soundDoorSlide' }
		| { type: 'soundDoorClack' }
		| { type: 'soundDoorOpen' }
		| { type: 'soundDoorWheel' }
		| { type: 'soundDoorSteam' }
		| { type: 'soundUiHover' }
		| { type: 'soundFsOutro' }
		| { type: 'soundMascotVoice'; name: MascotVoice }
		| { type: 'soundReelTensionStart' }
		| { type: 'soundReelTensionStop' }
		| { type: 'soundScatterCounterIncrease' }
		| { type: 'soundScatterCounterClear' };
</script>

<script lang="ts">
	import { onMount } from 'svelte';

	import { SECOND } from 'constants-shared/time';
	import { stateBet, stateModal, stateSoundDerived } from 'state-shared';
	import { base } from '$app/paths';

	import { getContext } from '../game/context';

	const context = getContext();
	const voiceTake:Record<string,number> = {};

	// ─── the sound set: v3, 2026-11-18 (design/generate_pickle_audio_v3.py) ───
	// An underground sci-fi diner run by pickle cooks: surf band (spring-tank
	// guitar, combo organ, bass, drums), theremin and saucer warble, and the
	// hardware of the place — service bells, glass jars, steel trays, the
	// register, griddle, steam valves and fermentation tanks. Rebuilt whole after
	// the 2026-11-18 rejection ("Bad sound design"); every tonal cue is drawn from
	// G A B C D E, the notes both scores share. File levels carry the mix, so the
	// volumes below are mostly 1 — see design/audio_measure_2026-11-18.md.
	type CnSfxName =
		| 'spin_b'
		| 'spin_c'
		| 'sack_land_b'
		| 'sack_land_c'
		| 'collect_grab_b'
		| 'collect_grab_c'
		| 'coin_in_b'
		| 'coin_in_c'
		| 'collect_stamp_b'
		| 'collect_stamp_c'
		| 'dial_tick_b'
		| 'dial_tick_c'
		| 'btn_b'
		| 'btn_c'
		| 'hover_b'
		| 'hover_c'

		| 'door_steam'
		| 'door_lock'
		| 'fs_outro'
		| 'hover'
		| 'btn'
		| 'buy_pick'
		| 'buy_confirm'
		| 'spin'
		| 'reel_stop'
		| 'reel_stop_b'
		| 'reel_stop_c'
		| 'reel_stop_d'
		| 'reel_stop_e'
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
		| 'cook_chop'
		| 'shutter_down'
		| 'door_slide'
		| 'door_clack'
		| 'door_open'
		| 'shutter_slam'
		| 'safe_open'
		| 'fs_intro'
		| 'win_tick'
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
		| 'voice_hup'
		| 'voice_laugh_fg'
		| 'voice_hup_fg'
		| 'voice_laugh_b'
		| 'voice_laugh_c'
		| 'voice_hup_b'
		| 'voice_hup_c'
		| 'voice_laugh_fg_b'
		| 'voice_laugh_fg_c'
		| 'voice_hup_fg_b'
		| 'voice_hup_fg_c';

	const CN_SFX_FILES: Record<CnSfxName, string> = {
		btn: 'pickle/btn.wav',
		buy_pick: 'pickle/buy_pick.wav',
		buy_confirm: 'pickle/buy_confirm.m4a',
		door_steam: 'pickle/door_steam.m4a',
		door_lock: 'pickle/door_lock.m4a',
		fs_outro: 'pickle/fs_outro.m4a',
		hover: 'pickle/hover.wav',
		spin: 'pickle/spin.m4a',
		reel_stop: 'pickle/reel_stop.m4a',
		reel_stop_b: 'pickle/reel_stop_b.m4a',
		reel_stop_c: 'pickle/reel_stop_c.m4a',
		reel_stop_d: 'pickle/reel_stop_d.m4a',
		reel_stop_e: 'pickle/reel_stop_e.m4a',
		scatter_1: 'pickle/scatter_1.m4a',
		scatter_2: 'pickle/scatter_2.m4a',
		scatter_3: 'pickle/scatter_3.m4a',
		scatter_4: 'pickle/scatter_4.m4a',
		scatter_5: 'pickle/scatter_5.m4a',
		sack_land: 'pickle/sack_land.m4a',
		bandit_land: 'pickle/bandit_land.m4a',
		collect_grab: 'pickle/collect_grab.m4a',
		coin_in: 'pickle/coin_in.m4a',
		collect_stamp: 'pickle/collect_stamp.m4a',
		tumbler_up: 'pickle/tumbler_up.m4a',
		dial_tick: 'pickle/dial_tick.wav',
		reel_tension: 'pickle/reel_tension.m4a',
		alarm_bell: 'pickle/alarm_bell.m4a',
		alarm_trip: 'pickle/alarm_trip.m4a',
		sack_throw: 'pickle/sack_throw.m4a',
		cook_chop: 'pickle/cook_chop.m4a',
		shutter_down: 'pickle/shutter_down.m4a',
		door_slide: 'pickle/door_slide.m4a',
		door_clack: 'pickle/door_clack.m4a',
		door_open: 'pickle/door_open.m4a',
		shutter_slam: 'pickle/shutter_slam.m4a',
		safe_open: 'pickle/safe_open.m4a',
		fs_intro: 'pickle/fs_intro.m4a',
		win_tick: 'pickle/win_tick.m4a',
		win_small: 'pickle/win_small.m4a',
		win_mid: 'pickle/win_mid.m4a',
		bill_counter: 'pickle/bill_counter.m4a',
		cash_register: 'pickle/cash_register.m4a',
		bigwin_slam: 'pickle/bigwin_slam.m4a',
		win_big: 'pickle/win_big.m4a',
		win_super: 'pickle/win_super.m4a',
		win_mega: 'pickle/win_mega.m4a',
		win_epic: 'pickle/win_epic.m4a',
		win_max: 'pickle/win_max.m4a',
		win_cap: 'pickle/win_cap.m4a',
		spin_b: 'pickle/spin_b.m4a',
		spin_c: 'pickle/spin_c.m4a',
		sack_land_b: 'pickle/sack_land_b.m4a',
		sack_land_c: 'pickle/sack_land_c.m4a',
		collect_grab_b: 'pickle/collect_grab_b.m4a',
		collect_grab_c: 'pickle/collect_grab_c.m4a',
		coin_in_b: 'pickle/coin_in_b.m4a',
		coin_in_c: 'pickle/coin_in_c.m4a',
		collect_stamp_b: 'pickle/collect_stamp_b.m4a',
		collect_stamp_c: 'pickle/collect_stamp_c.m4a',
		dial_tick_b: 'pickle/dial_tick_b.wav',
		dial_tick_c: 'pickle/dial_tick_c.wav',
		btn_b: 'pickle/btn_b.wav',
		btn_c: 'pickle/btn_c.wav',
		hover_b: 'pickle/hover_b.wav',
		hover_c: 'pickle/hover_c.wav',
		voice_laugh: 'pickle/voice_laugh.m4a',
		voice_hup: 'pickle/voice_hup.m4a',
		voice_laugh_fg: 'pickle/voice_laugh_fg.m4a',
		voice_hup_fg: 'pickle/voice_hup_fg.wav',
		voice_laugh_b: 'pickle/voice_laugh_b.m4a',
		voice_laugh_c: 'pickle/voice_laugh_c.m4a',
		voice_hup_b: 'pickle/voice_hup_b.m4a',
		voice_hup_c: 'pickle/voice_hup_c.m4a',
		voice_laugh_fg_b: 'pickle/voice_laugh_fg_b.m4a',
		voice_laugh_fg_c: 'pickle/voice_laugh_fg_c.m4a',
		voice_hup_fg_b: 'pickle/voice_hup_fg_b.wav',
		voice_hup_fg_c: 'pickle/voice_hup_fg_c.m4a',
	};

	// Decoded first, in this order: what the very first spin needs.
	const SFX_FIRST: CnSfxName[] = [
		'spin', 'spin_b', 'spin_c', 'btn', 'btn_b', 'btn_c', 'hover', 'hover_b', 'hover_c',
		'reel_stop', 'reel_stop_b', 'reel_stop_c', 'reel_stop_d', 'reel_stop_e',
		'win_tick', 'win_small', 'sack_land', 'sack_land_b', 'sack_land_c', 'bandit_land',
		'scatter_1', 'scatter_2', 'scatter_3', 'reel_tension', 'win_mid',
	];

	// He is a character in the scene, not the interface, so he sits UNDER
	// everything the game says with a sound of its own. Per clip, because they
	// were levelled against each other and not against the rest of the set: the
	// chirp plays on most paying spins and has to disappear into the mix, the
	// chest-beat roar is the loudest thing he ever does.
	// Two characters, two voices: the Boss in the base game, the Spicy Chef in
	// free spins (CC0 human takes, re-mastered in generate_pickle_audio_v3.py).
	const MASCOT_VOICE_FILE: Record<'basegame' | 'freegame', Record<MascotVoice, CnSfxName>> = {
		basegame: { roar: 'voice_laugh', effort: 'voice_hup' },
		freegame: { roar: 'voice_laugh_fg', effort: 'voice_hup_fg' },
	};
	const MASCOT_VOICE_GAIN: Record<MascotVoice, number> = {
		roar: 1,
		effort: 0.8,
	};

	// Sprite sound names re-routed to the pickle set.
	//
	// Every reel has its own stop now (reel_stop .. reel_stop_e): a tray set down
	// on the counter whose thud and ring climb E-G-A-B-D and gain weight toward
	// reel 5. They used to share three files and a playbackRate — which an
	// <audio> element time-stretches with pitch preserved, so the "rise" was
	// never heard. On Web Audio a rate IS a pitch, which is why the climb is
	// baked into the files and the rates below are 1.
	const SPRITE_TO_CN: Record<
		SoundEffectName,
		{ name: CnSfxName; volume?: number; rate?: number } | null
	> = {
		sfx_btn_general: { name: 'btn' },
		sfx_btn_spin: { name: 'spin' },
		sfx_reel_stop_1: { name: 'reel_stop' },
		sfx_reel_stop_2: { name: 'reel_stop_b' },
		sfx_reel_stop_3: { name: 'reel_stop_c' },
		sfx_reel_stop_4: { name: 'reel_stop_d' },
		sfx_reel_stop_5: { name: 'reel_stop_e' },
		sfx_scatter_stop_1: { name: 'scatter_1' },
		sfx_scatter_stop_2: { name: 'scatter_2' },
		sfx_scatter_stop_3: { name: 'scatter_3' },
		sfx_scatter_stop_4: { name: 'scatter_4' },
		sfx_scatter_stop_5: { name: 'scatter_5' },
		// a Cook landing on the reels (and springing into the collect)
		sfx_multiplier_landing: { name: 'bandit_land' },
		sfx_wild_explode: { name: 'bandit_land' },
		sfx_winlevel_small: { name: 'win_small' },
		sfx_winlevel_nice: { name: 'win_mid' },
		sfx_winlevel_standard: { name: 'win_small' },
		sfx_winlevel_substantial: { name: 'win_mid' },
		sfx_scatter_win: { name: 'win_mid' },
		// the scatter count that sets the alarm off
		sfx_scatter_win_v2: { name: 'alarm_trip' },
		sfx_superfreespin: { name: 'sack_throw' },
		sfx_youwon_panel: { name: 'cash_register' },
		sfx_winlevel_end: { name: 'win_cap' },
		jng_intro_fs: { name: 'fs_intro' },
		sfx_multiplier_update: { name: 'dial_tick' },
		sfx_anticipation_start: { name: 'dial_tick', volume: 0.6 },
		sfx_symbols_landing: { name: 'reel_stop_c', volume: 0.6 },
		sfx_royals_landing: { name: 'reel_stop_c', volume: 0.5 },
		// template names this game never raises — mapped anyway so nothing can
		// fall through to the sprite
		sfx_multiplier_combine_a: { name: 'dial_tick' },
		sfx_multiplier_combine_b: { name: 'dial_tick' },
		sfx_multiplier_explosion_a: { name: 'collect_stamp' },
		sfx_multiplier_explosion_b: { name: 'collect_stamp' },
		sfx_multiplier_explosion_c: { name: 'collect_stamp' },
		sfx_multiplier_reset: { name: 'dial_tick', volume: 0.6 },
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
	const REEL_STOPS = new Set<SoundEffectName>(['sfx_reel_stop_1', 'sfx_reel_stop_2', 'sfx_reel_stop_3', 'sfx_reel_stop_4', 'sfx_reel_stop_5']);

	// Semitone steps above each tuned cue's root, all inside G A B C D E.
	// win_tick is tuned to E6: the wake climbs E G A B D across the reels.
	const WAKE_STEPS = [0, 3, 5, 7, 10];
	// coin_in is tuned to A5: a long collect climbs A B C D E A B C D E.
	const COIN_STEPS = [0, 2, 3, 5, 7, 12, 14, 15, 17, 19];
	// tumbler_up is tuned to A: the Cook meter's rungs ring A, D, E.
	const RUNG_STEPS = [0, 5, 7];
	const semis = (n: number) => Math.pow(2, n / 12);

	// ─── Web Audio: one context, one limiter, two buses ───
	//
	// One-shots used to be one <audio> element per file (~70 created at mount).
	// That is late to start, can only restart itself (a second hit cut the first
	// one off), its .volume is read-only on iOS — the effects slider and mute did
	// nothing on an iPhone — and seventy parallel media loads at boot ended in
	// net::ERR_ABORTED in headless Chrome. Every file is now decoded once into an
	// AudioBuffer and played through a GainNode on the effects bus, whose gain IS
	// the effects setting, live. The <audio> element survives only as a fallback
	// for a file that failed to decode, created when it is first needed.
	//
	//   one-shots ─┐
	//   loops ─────┴─ sfxBus (effects volume) ─┐
	//   stems ─ musicBus (music volume) ─ duck ─┴─ limiter ─ speakers
	//
	// The limiter is a safety net, not a sound: only the rare pile-up (the
	// free-game total, its tier fanfare, the count bed and the register over the
	// score) ever reaches its threshold.
	let audioCtx: AudioContext | null = null;
	let outLimiter: DynamicsCompressorNode | null = null;
	let sfxBus: GainNode | null = null;

	const getAudioCtx = () => {
		if (typeof window === 'undefined') return null;
		if (!audioCtx) {
			const Ctor = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
			if (!Ctor) return null;
			audioCtx = new Ctor();
		}
		// The context starts suspended until a gesture; unlockAudio below resumes
		// it on the first one, and every play asks again.
		if (audioCtx.state === 'suspended') audioCtx.resume().catch(() => {});
		return audioCtx;
	};

	const ensureOut = (ctx: AudioContext) => {
		if (!outLimiter) {
			outLimiter = ctx.createDynamicsCompressor();
			outLimiter.threshold.value = -1;
			outLimiter.knee.value = 1;
			outLimiter.ratio.value = 20;
			outLimiter.attack.value = 0.003;
			outLimiter.release.value = 0.12;
			outLimiter.connect(ctx.destination);
		}
		return outLimiter;
	};

	const ensureSfxBus = (ctx: AudioContext) => {
		if (!sfxBus) {
			sfxBus = ctx.createGain();
			sfxBus.gain.value = stateSoundDerived.volumeSoundEffect();
			sfxBus.connect(ensureOut(ctx));
		}
		return sfxBus;
	};

	// iOS resumes a context only inside a gesture, and wants a buffer started in
	// the same one. Listen on the window in the capture phase so this runs before
	// any game handler, and stop listening once the context is running.
	const UNLOCK_EVENTS = ['pointerdown', 'touchend', 'keydown', 'click'] as const;
	const unlockAudio = () => {
		const ctx = getAudioCtx();
		if (!ctx) return;
		if (ctx.state === 'running') {
			stopUnlock();
			return;
		}
		ctx.resume().then(() => { if (ctx.state === 'running') stopUnlock(); }).catch(() => {});
		const blank = ctx.createBufferSource();
		blank.buffer = ctx.createBuffer(1, 1, ctx.sampleRate);
		blank.connect(ctx.destination);
		blank.start(0);
	};
	const stopUnlock = () => {
		for (const name of UNLOCK_EVENTS) window.removeEventListener(name, unlockAudio, true);
	};

	// ─── one-shots ───
	const sfxBuffers: Partial<Record<CnSfxName, AudioBuffer>> = {};
	const sfxLoads: Partial<Record<CnSfxName, Promise<AudioBuffer | null>>> = {};
	const sfxFailed = new Set<CnSfxName>();

	// Older Safari only has the callback form of decodeAudioData; newer browsers
	// call the callbacks AND settle the promise, and settling twice is harmless.
	const decode = (ctx: AudioContext, data: ArrayBuffer) =>
		new Promise<AudioBuffer>((resolve, reject) => {
			const p = ctx.decodeAudioData(data, resolve, reject) as Promise<AudioBuffer> | undefined;
			if (p && typeof p.then === 'function') p.then(resolve, reject);
		});

	function loadSfx(name: CnSfxName): Promise<AudioBuffer | null> {
		const have = sfxBuffers[name];
		if (have) return Promise.resolve(have);
		if (sfxFailed.has(name)) return Promise.resolve(null);
		const pending = sfxLoads[name];
		if (pending) return pending;
		const ctx = getAudioCtx();
		if (!ctx) return Promise.resolve(null);
		const load = fetch(`${base}/assets/audio/${CN_SFX_FILES[name]}`)
			.then((res) => {
				if (!res.ok) throw new Error(`${res.status}`);
				return res.arrayBuffer();
			})
			.then((data) => decode(ctx, data))
			.then((buffer) => {
				sfxBuffers[name] = buffer;
				return buffer;
			})
			.catch(() => {
				sfxFailed.add(name);
				return null;
			})
			.finally(() => {
				delete sfxLoads[name];
			});
		sfxLoads[name] = load;
		return load;
	}

	// Four at a time, the first spin's sounds first: seventy parallel fetches at
	// boot are what used to end in net::ERR_ABORTED.
	async function preloadSfx() {
		const order = [...SFX_FIRST, ...(Object.keys(CN_SFX_FILES) as CnSfxName[]).filter((n) => !SFX_FIRST.includes(n))];
		let next = 0;
		const worker = async () => {
			while (next < order.length) await loadSfx(order[next++]);
		};
		await Promise.all([worker(), worker(), worker(), worker()]);
	}

	type SfxVoice = { name: CnSfxName; src: AudioBufferSourceNode; gain: GainNode; at: number };
	const voices = new Set<SfxVoice>();

	// A sound asked for more than this long ago is dropped rather than played
	// late: a reel stop that arrives after the reel has stopped is worse than none.
	const LATE_MS = 250;

	function startVoice(ctx: AudioContext, name: CnSfxName, buffer: AudioBuffer, volumeScale: number, rate: number, delay: number) {
		const at = ctx.currentTime + Math.max(0, delay);
		const src = ctx.createBufferSource();
		src.buffer = buffer;
		src.playbackRate.value = rate;
		const gain = ctx.createGain();
		gain.gain.value = volumeScale;
		src.connect(gain).connect(ensureSfxBus(ctx));
		const voice: SfxVoice = { name, src, gain, at };
		voices.add(voice);
		src.onended = () => {
			voices.delete(voice);
			gain.disconnect();
		};
		src.start(at);
	}

	function fadeVoice(ctx: AudioContext, voice: SfxVoice, seconds: number) {
		const now = ctx.currentTime;
		voices.delete(voice);
		voice.gain.gain.cancelScheduledValues(now);
		voice.gain.gain.setValueAtTime(voice.gain.gain.value, now);
		voice.gain.gain.linearRampToValueAtTime(0, now + seconds);
		try {
			voice.src.stop(Math.max(now, voice.at) + seconds + 0.01);
		} catch {
			// already stopped
		}
	}

	// retrigger: a new hit of a file fades out that same file's hit if it is
	// already sounding — what the old <audio> element did by restarting, minus
	// the click. Scheduled (delayed) hits are left alone, so a wake of ticks
	// queued in one go is not cut by itself.
	function playFile(file: CnSfxName, volumeScale: number, rate: number, delay: number, retrigger: boolean) {
		const ctx = getAudioCtx();
		if (!ctx || sfxFailed.has(file)) {
			playElement(file, volumeScale, rate);
			return;
		}
		const asked = performance.now();
		const go = () => {
			const buffer = sfxBuffers[file];
			if (!buffer) return;
			if (retrigger && delay <= 0) {
				for (const voice of [...voices]) if (voice.name === file && voice.at < ctx.currentTime - 0.005) fadeVoice(ctx, voice, 0.015);
			}
			startVoice(ctx, file, buffer, volumeScale, rate, delay);
		};
		const whenRunning = () => {
			if (ctx.state === 'running') {
				go();
				return;
			}
			// Never queue on a suspended context: when it resumed, every sound
			// asked for in the meantime would come out in one burst.
			ctx.resume()
				.then(() => {
					if (ctx.state === 'running' && performance.now() - asked < LATE_MS) go();
				})
				.catch(() => {});
		};
		if (sfxBuffers[file]) {
			whenRunning();
			return;
		}
		loadSfx(file).then((buffer) => {
			if (!buffer) playElement(file, volumeScale, rate);
			else if (performance.now() - asked < LATE_MS) whenRunning();
		});
	}

	const repeatedFamilies=new Set<string>(['spin','sack_land','collect_grab','coin_in','collect_stamp','dial_tick','btn','hover']);
	const takeCounter:Record<string,number>={};
	function nextTake(name:CnSfxName):CnSfxName {if(!repeatedFamilies.has(name))return name;const i=takeCounter[name]??0;takeCounter[name]=i+1;return (name+['','_b','_c'][i%3]) as CnSfxName;}

	// delay: seconds from now (Web Audio schedules it sample-accurately)
	function playCnSfx(name: CnSfxName, volumeScale = 1, rate = 1, delay = 0) {
		playFile(nextTake(name), volumeScale, rate, delay, true);
	}

	// Overlapping copies of one clip: the jars in a collect arrive faster than
	// coin_in finishes, and must not cut each other off.
	function playCnSfxLayered(name: CnSfxName, volumeScale = 1, rate = 1) {
		playFile(nextTake(name), volumeScale, rate, 0, false);
	}

	// ─── <audio> fallback (no Web Audio, or a file that would not decode) ───
	const cnSfxAudio: Partial<Record<CnSfxName, HTMLAudioElement>> = {};
	const elementScale: Partial<Record<CnSfxName, number>> = {};

	function getCnSfx(name: CnSfxName) {
		let audio = cnSfxAudio[name];
		if (!audio) {
			audio = new Audio(`${base}/assets/audio/${CN_SFX_FILES[name]}`);
			audio.preload = 'auto';
			cnSfxAudio[name] = audio;
		}
		return audio;
	}

	function playElement(name: CnSfxName, volumeScale: number, rate: number, loop = false) {
		const audio = getCnSfx(name);
		audio.loop = loop;
		elementScale[name] = volumeScale;
		audio.volume = Math.min(1, stateSoundDerived.volumeSoundEffect() * volumeScale);
		audio.playbackRate = rate;
		if (loop && !audio.paused && !audio.ended) return;
		audio.currentTime = 0;
		audio.play().catch(() => {});
	}

	// ─── looping sfx ───
	//
	// An AudioBufferSourceNode with loop = true loops inside the audio thread and
	// has no seam; an <audio loop> tears down and restarts at the wrap. Gain is
	// ramped, so a loop fades in and out instead of appearing and vanishing.
	const LOOP_FADE_IN = 0.12;
	const LOOP_FADE_OUT = 0.25;
	const loopNodes: Partial<Record<CnSfxName, { src: AudioBufferSourceNode; gain: GainNode; scale: number }>> = {};
	// loops asked to start whose buffer is still decoding; a stop removes the
	// name, and the start then does not happen
	const loopPending = new Set<CnSfxName>();

	async function playCnLoop(name: CnSfxName, volumeScale = 1) {
		const ctx = getAudioCtx();
		// No Web Audio (very old browser): fall back to the element, seam and all —
		// a slightly choppy loop beats silence.
		if (!ctx) {
			playElement(name, volumeScale, 1, true);
			return;
		}
		if (loopNodes[name] || loopPending.has(name)) return; // already running — never restart it
		loopPending.add(name);
		const buffer = await loadSfx(name);
		// Awaiting the decode means a stop could have arrived in the meantime.
		if (!loopPending.delete(name)) return;
		if (!buffer) {
			playElement(name, volumeScale, 1, true);
			return;
		}
		const gain = ctx.createGain();
		gain.gain.setValueAtTime(0.0001, ctx.currentTime);
		gain.gain.exponentialRampToValueAtTime(Math.max(0.0001, volumeScale), ctx.currentTime + LOOP_FADE_IN);
		const src = ctx.createBufferSource();
		src.buffer = buffer;
		src.loop = true;
		src.connect(gain).connect(ensureSfxBus(ctx));
		src.start();
		loopNodes[name] = { src, gain, scale: volumeScale };
	}

	function stopCnLoop(name: CnSfxName) {
		const node = loopNodes[name];
		if (!node) {
			// a stop that beats the decode must still win
			loopPending.delete(name);
			return;
		}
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

	const FANFARES = new Set<string>(['win_big', 'win_super', 'win_mega', 'win_epic', 'win_max']);
	function fadeFanfares() {
		const ctx = audioCtx;
		if (ctx) for (const voice of [...voices]) if (FANFARES.has(voice.name)) fadeVoice(ctx, voice, 0.8);
	}

	// Stops a cue and its alternate takes, wherever it is playing.
	function stopCnSfx(name: CnSfxName) {
		const family = new Set<string>([name, `${name}_b`, `${name}_c`]);
		const ctx = audioCtx;
		if (ctx) for (const voice of [...voices]) if (family.has(voice.name)) fadeVoice(ctx, voice, 0.06);
		for (const key of family) {
			const audio = cnSfxAudio[key as CnSfxName];
			if (audio) {
				audio.pause();
				audio.currentTime = 0;
			}
		}
	}

	// The effects setting, live, on everything that is sounding (Engine
	// guideline 107). Without a ramp: a mute should be a mute.
	$effect(() => {
		const vol = stateSoundDerived.volumeSoundEffect();
		const ctx = audioCtx;
		if (sfxBus && ctx) {
			sfxBus.gain.cancelScheduledValues(ctx.currentTime);
			sfxBus.gain.setValueAtTime(vol, ctx.currentTime);
		}
		for (const [name, scale] of Object.entries(elementScale)) {
			const audio = cnSfxAudio[name as CnSfxName];
			if (audio) audio.volume = Math.min(1, vol * (scale ?? 1));
		}
	});

	// ─── BGM: layered stems on Web Audio ───
	//
	// Each score is a set of stems of identical length that start on the same
	// AudioContext instant and loop sample-locked (design/generate_pickle_music_v3.py).
	// Every file carries MUSIC_PAD seconds of its own wrap on both sides, and the
	// loop runs [MUSIC_PAD, MUSIC_PAD + loop]; whatever priming the AAC decoder
	// leaves in, the audio either side of the seam is the same music, so there is
	// no gap and no click. `loop` MUST equal the generator's loop length exactly.
	//
	// The arrangement answers the game instead of looping one mix:
	//   base  bed always; lead (guitar, theremin) while the player is spinning,
	//         easing out after LEAD_IDLE_MS without a spin
	//   free  bed + l2 from the start; l3 joins at the first Cook rung and is at
	//         full strength from the second
	// and the whole score ducks under a big-win fanfare.
	const MUSIC_PAD = 0.5;
	const MUSIC = {
		base: { loop: 64.8, stems: { bed: 'pickle/bgm_main_bed.m4a', percussion: 'pickle/bgm_main_percussion.m4a', lead: 'pickle/bgm_main_lead.m4a' } },
		freespin: {
			loop: 66,
			stems: { bed: 'pickle/bgm_fs_bed.m4a', l2: 'pickle/bgm_fs_l2.m4a', l3: 'pickle/bgm_fs_l3.m4a' },
		},
	} as const;
	type MusicMode = keyof typeof MUSIC;
	const LEAD_IDLE_MS = 30 * SECOND;
	const STEM_FADE = 1.2;

	let currentBgm: MusicMode | null = null;
	let musicBus: GainNode | null = null; // follows the music volume setting
	let duckGain: GainNode | null = null; // dips under big wins
	let stemNodes: Record<string, { src: AudioBufferSourceNode; gain: GainNode }> = {};
	const stemBuffers: Partial<Record<MusicMode, Record<string, AudioBuffer>>> = {};
	let bgmToken = 0;
	let leadIdleTimer: ReturnType<typeof setTimeout> | null = null;

	const ensureMusicBus = (ctx: AudioContext) => {
		if (!musicBus) {
			musicBus = ctx.createGain();
			duckGain = ctx.createGain();
			musicBus.connect(duckGain).connect(ensureOut(ctx));
		}
		musicBus.gain.setValueAtTime(stateSoundDerived.volumeMusic(), ctx.currentTime);
		return musicBus;
	};

	// one load per score at a time: the free-spin one is asked for at the trigger (soundStop) and again at its first bar
	const stemLoads: Partial<Record<MusicMode, ReturnType<typeof readStems>>> = {};
	const loadStems = (ctx: AudioContext, mode: MusicMode) =>
		(stemLoads[mode] ??= readStems(ctx, mode).finally(() => delete stemLoads[mode]));

	async function readStems(ctx: AudioContext, mode: MusicMode) {
		if (stemBuffers[mode]) return stemBuffers[mode]!;
		const entries = Object.entries(MUSIC[mode].stems);
		const decoded = await Promise.all(
			entries.map(async ([key, file]) => {
				const res = await fetch(`${base}/assets/audio/${file}`);
				return [key, await decode(ctx, await res.arrayBuffer())] as const;
			}),
		);
		// One score in memory at a time: a minute of decoded stereo is ~23 MB per
		// stem, and phones are the platform that would feel holding both.
		for (const other of Object.keys(stemBuffers) as MusicMode[]) if (other !== mode) delete stemBuffers[other];
		stemBuffers[mode] = Object.fromEntries(decoded);
		return stemBuffers[mode]!;
	}

	// The level each stem should sit at right now.
	const stemTargets = (mode: MusicMode): Record<string, number> => {
		if (mode === 'base') return { bed: 1, percussion: leadActive ? 1 : .45, lead: leadActive ? 1 : 0 };
		const level = context.stateGame.banditMeter?.level ?? 0;
		return { bed: 1, l2: level >= 1 ? 1 : 0.65, l3: level >= 2 ? 1 : level >= 1 ? 0.55 : 0 };
	};

	const applyStemLevels = (fade = STEM_FADE) => {
		const ctx = audioCtx;
		if (!ctx || !currentBgm) return;
		const targets = stemTargets(currentBgm);
		for (const [key, node] of Object.entries(stemNodes)) {
			const to = Math.max(0.0001, targets[key] ?? 0);
			node.gain.gain.cancelScheduledValues(ctx.currentTime);
			node.gain.gain.setValueAtTime(Math.max(0.0001, node.gain.gain.value), ctx.currentTime);
			node.gain.gain.exponentialRampToValueAtTime(to, ctx.currentTime + fade);
		}
	};

	let leadActive = $state(false);
	const markPlaying = () => {
		if (!leadActive) {
			leadActive = true;
			applyStemLevels(2.0);
		}
		if (leadIdleTimer) clearTimeout(leadIdleTimer);
		leadIdleTimer = setTimeout(() => {
			leadActive = false;
			applyStemLevels(4.0);
		}, LEAD_IDLE_MS);
	};

	function stopStems(fade = 0.4) {
		const ctx = audioCtx;
		for (const node of Object.values(stemNodes)) {
			if (!ctx) {
				node.src.stop();
				continue;
			}
			const end = ctx.currentTime + fade;
			node.gain.gain.cancelScheduledValues(ctx.currentTime);
			node.gain.gain.setValueAtTime(Math.max(0.0001, node.gain.gain.value), ctx.currentTime);
			node.gain.gain.exponentialRampToValueAtTime(0.0001, end);
			node.src.stop(end + 0.05);
		}
		stemNodes = {};
	}

	async function playBgm(mode: MusicMode) {
		if (currentBgm === mode && Object.keys(stemNodes).length) return;
		const token = ++bgmToken;
		stopStems(0.6);
		currentBgm = mode;
		const ctx = getAudioCtx();
		if (!ctx) return;
		let buffers: Record<string, AudioBuffer>;
		try {
			buffers = await loadStems(ctx, mode);
		} catch {
			return;
		}
		// a newer call (or a stop) won while the stems were decoding
		if (token !== bgmToken || currentBgm !== mode) return;
		const bus = ensureMusicBus(ctx);
		const targets = stemTargets(mode);
		const at = ctx.currentTime + 0.05;
		const { loop } = MUSIC[mode];
		for (const [key, buffer] of Object.entries(buffers)) {
			const gain = ctx.createGain();
			gain.gain.setValueAtTime(0.0001, at);
			gain.gain.exponentialRampToValueAtTime(Math.max(0.0001, targets[key] ?? 0), at + 0.8);
			const src = ctx.createBufferSource();
			src.buffer = buffer;
			src.loop = true;
			src.loopStart = MUSIC_PAD;
			src.loopEnd = MUSIC_PAD + loop;
			src.connect(gain).connect(bus);
			src.start(at, MUSIC_PAD);
			stemNodes[key] = { src, gain };
		}
	}

	function stopBgm() {
		bgmToken++;
		stopStems(0.4);
		currentBgm = null;
	}

	// Duck the score under a fanfare, then bring it back.
	function duckMusic(seconds: number, depth = 0.3) {
		const ctx = audioCtx;
		if (!ctx || !duckGain) return;
		const g = duckGain.gain;
		g.cancelScheduledValues(ctx.currentTime);
		g.setValueAtTime(Math.max(0.0001, g.value), ctx.currentTime);
		g.exponentialRampToValueAtTime(depth, ctx.currentTime + 0.12);
		g.setValueAtTime(depth, ctx.currentTime + seconds);
		g.exponentialRampToValueAtTime(1, ctx.currentTime + seconds + 1.0);
	}

	// Keep music volume in sync with settings (a mute is a mute: no ramp).
	$effect(() => {
		const vol = stateSoundDerived.volumeMusic();
		if (musicBus && audioCtx) {
			musicBus.gain.cancelScheduledValues(audioCtx.currentTime);
			musicBus.gain.setValueAtTime(vol, audioCtx.currentTime);
		}
	});

	// The free-spin score builds with the Cook meter.
	$effect(() => {
		void context.stateGame.banditMeter?.level;
		if (currentBgm === 'freespin') applyStemLevels(1.6);
	});

	// ─── win bookkeeping ───
	// Each tier's fanfare is written to its count-up (winLevelMap presentDuration:
	// big 1.8 s, super/mega 3.6 s, epic 7 s, max 9 s) and the score ducks under it
	// for the fanfare's full length.
	const TIER_COUNT_S: Record<string, number> = { big: 1.8, superwin: 3.6, mega: 3.6, epic: 7, max: 9 };
	const TIER_DUCK_S: Record<string, number> = { big: 2.4, superwin: 4.2, mega: 4.4, epic: 7.8, max: 10 };
	let lastTier = 'big';
	let lastTierAt = -Infinity;
	let countBedTimer: ReturnType<typeof setTimeout> | null = null;
	// winInfo raises sfx_winlevel_small and then, synchronously, winLinesShow;
	// the idle replay of the last win raises winLinesShow alone. So the wake ticks
	// play only when the small win armed them a moment before.
	let wakeArmedAt = -Infinity;
	let lastReelStopAt = -Infinity;

	context.eventEmitter.subscribeOnMount({
		// ui
		soundBetMode: async ({ betModeKey }) => {
			void betModeKey;
			playBgm('base');
		},
		// PRESSING BUY BONUS OPENS THE HATCH; confirming a purchase rings the
		// order up; every other button clicks.
		//
		// The shared buttons raise the same generic soundPressGeneral as every
		// other control, so the press itself carries nothing to tell them apart —
		// and per-game behaviour does not belong in wp/packages, where a key would
		// also affect every other game.
		//
		// It is identifiable from here anyway: those handlers broadcast this event
		// and change stateModal in the same synchronous click handler. So the
		// decision is deferred by one microtask — which runs after the whole click
		// handler, still inside the same task and the same user gesture, so audio
		// is not blocked — and by then stateModal says which button it was. Any
		// other press, including Buy Bonus while a bought mode is active (that
		// cancels, and opens nothing), falls through to the normal click.
		soundPressGeneral: () => {
			const before = stateModal.modal?.name;
			queueMicrotask(() => {
				// Literal calls, not one with a ternary: design/check_audio.mjs reads
				// cue names straight out of playCnSfx(...) and a name hidden inside
				// an expression stops being checked.
				const after = stateModal.modal?.name;
				if (after === 'buyBonus' && before !== 'buyBonus') {
					playCnSfx('safe_open');
				} else if (before === 'buyBonusConfirm' && !after) {
					playCnSfx('buy_confirm');
				} else {
					playCnSfx('btn');
				}
			});
		},
		// a tier picked in the buy menu (it opens the confirm ticket)
		buyBonusConfirm: () => playCnSfx('buy_pick'),
		soundPressBet: () => {
			playCnSfx('spin');
			markPlaying();
		},
		// scatterCounter
		soundScatterCounterIncrease: () => {context.stateGame.scatterCounter++;if(context.stateGame.scatterCounter===3){context.eventEmitter.broadcast({type:'mascotFsTrigger'});context.eventEmitter.broadcast({type:'scatterDing'});}},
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
				// The count-up bed: a 12 s circular loop of till keys, jar clinks and
				// brine with no attack in it (design/generate_pickle_audio_v3.py), so
				// it never repeats audibly inside the longest count-up (MAX, 9 s). It
				// was a 2.4 s chime on repeat once, and that is what came back as "a
				// bell repeating while the score counts". It ends with the count —
				// soundStop below, or by itself when the tier's count is done.
				playCnLoop('bill_counter', 1);
				if (countBedTimer) clearTimeout(countBedTimer);
				const count = TIER_COUNT_S[lastTier] ?? 1.8;
				countBedTimer = setTimeout(() => stopCnLoop('bill_counter'), (count + 0.15) * SECOND);
			} else if (name === 'sfx_anticipation') {
				// covered by the reel_tension loop (soundReelTensionStart)
			}
		},
		soundOnce: ({ name, forcePlay }) => {
			if (REEL_STOPS.has(name)) {
				// autoplay never presses the button, but its reels still land
				if (name === 'sfx_reel_stop_1') markPlaying();
				// forcePlay === false is the base game in turbo, where all five reels
				// land on one frame: one tray down, not five stacked on top of each
				// other (the template's rule for an unforced sound already playing).
				const now = performance.now();
				if (forcePlay === false && now - lastReelStopAt < 60) return;
				lastReelStopAt = now;
			}
			if (name === 'sfx_winlevel_small') wakeArmedAt = performance.now();
			if (name === 'jng_intro_fs') duckMusic(2.6, 0.35);
			const mapped = SPRITE_TO_CN[name];
			if (mapped) playCnSfx(mapped.name, mapped.volume ?? 1, mapped.rate ?? 1);
		},
		// The ways reveal (WinWays) lights the win reel by reel, 90 ms apart (40 in
		// the free game and turbo): a soft jar tick climbs with it, E G A B D, a
		// little fuller when a premium symbol pays. Scheduled on the audio clock in
		// one go, so the ticks stay even whatever the frame rate does.
		winLinesShow: ({ wins, fast }) => {
			if (performance.now() - wakeArmedAt > 60) return; // the idle replay: silent
			wakeArmedAt = -Infinity;
			const reels = wins.flatMap((w) => w.positions.map((p) => p.reel));
			if (!reels.length) return;
			const last = Math.min(WAKE_STEPS.length - 1, Math.max(...reels));
			const stagger = (fast || stateBet.isTurbo ? 40 : 90) / 1000;
			const premium = wins.some((w) => w.symbol.startsWith('H') || w.symbol === 'W');
			for (let reel = 0; reel <= last; reel++) {
				playCnSfx('win_tick', premium ? 1 : 0.75, semis(WAKE_STEPS[reel]), reel * stagger);
			}
		},
		// The plaque closing ends its fanfare. Each fanfare is written to land
		// on the end of its count, but a player who skips the count would
		// otherwise hear up to seven more seconds of it under the next spin.
		winHide: () => fadeFanfares(),
		freeSpinOutroHide: () => fadeFanfares(),
		// Medium wins (nice / substantial) count up on the board without a plaque
		// and had no sound of their own: winLevelMap gives them no sfx. The register
		// rings them up.
		winUpdate: ({ winLevelData }) => {
			if (winLevelData?.type === 'medium') playCnSfx('win_mid');
		},
		soundFreeGameBell: () => {
			playCnSfx('alarm_bell');
			duckMusic(2.0, 0.45);
		},
		// The plaque landing: one shared impact under every tier. The tier's own
		// fanfare (soundWinTier, same frame) carries the escalation.
		soundBigWinBlast: () => playCnSfx('bigwin_slam'),
		// the cleaver raised (250 ms before the chop) and the chop itself
		soundCookSlice: () => playCnSfx('sack_throw'),
		soundCookChop: () => playCnSfx('cook_chop'),
		// the free-spin count stamped onto the order
		soundStamp: () => playCnSfx('shutter_slam'),
		// each Cook rung rings a step higher: A, D, E
		soundLadderUp: ({ level }) =>
			playCnSfx('tumbler_up', 1, semis(RUNG_STEPS[Math.max(0, Math.min(RUNG_STEPS.length - 1, level - 1))])),
		soundSackLand: () => playCnSfx('sack_land'),
		soundCollectGrab: () => playCnSfx('collect_grab'),
		// each jar into the till a scale step higher than the last, so a long
		// collect climbs instead of repeating
		soundCoinIn: ({ index }) => playCnSfxLayered('coin_in', 1, semis(COIN_STEPS[Math.min(COIN_STEPS.length - 1, Math.max(0, index))])),
		soundCollectStamp: () => playCnSfx('collect_stamp'),
		soundShutterDown: () => playCnSfx('shutter_down'),
		soundDoorSlide: () => playCnSfx('door_slide'),
		soundDoorClack: () => playCnSfx('door_clack'),
		soundDoorOpen: () => playCnSfx('door_open'),
		soundDoorWheel: () => playCnSfx('door_lock'),
		soundDoorSteam: () => playCnSfx('door_steam'),
		soundUiHover: () => playCnSfx('hover'),
		// The free-game total: the register (sfx_youwon_panel) rings as the panel
		// opens, and this cadence plays under the count — unless the total made a
		// tier, whose fanfare (raised a moment earlier, same frame) IS the music
		// for that count. Both at once was a pile-up of two endings.
		soundFsOutro: () => {
			if (performance.now() - lastTierAt < 250) return;
			playCnSfx('fs_outro');
		},
		// Literal calls per case, not a lookup: design/check_audio.mjs reads cue
		// names out of playCnSfx(...) and a name held in a variable is not checked.
		// The climb is in the files: each tier is longer, higher, denser and louder
		// than the one below (measured: design/audio_measure_2026-11-18.md).
		soundWinTier: ({ tier }) => {
			lastTier = tier;
			lastTierAt = performance.now();
			if (tier === 'big') playCnSfx('win_big');
			else if (tier === 'superwin') playCnSfx('win_super');
			else if (tier === 'mega') playCnSfx('win_mega');
			else if (tier === 'epic') playCnSfx('win_epic');
			else if (tier === 'max') playCnSfx('win_max');
			duckMusic(TIER_DUCK_S[tier] ?? 2.5);
		},
		soundMonkeyExpand: () => playCnSfx('bandit_land'),
		// Deliberately not gated by anything: these are tied to animations that
		// play at their own length whatever the spin speed, so a dropped one is a
		// character opening his mouth in silence.
		soundMascotVoice: ({ name }) => {
			const family=MASCOT_VOICE_FILE[context.stateGame.gameType === 'freegame' ? 'freegame' : 'basegame'][name];
			const i=voiceTake[family]??0;voiceTake[family]=i+1;
			const suffix=['','_b','_c'][i%3];
			playCnSfx(`${family}${suffix}` as CnSfxName,MASCOT_VOICE_GAIN[name]);
		},
		soundReelTensionStart: () => playCnLoop('reel_tension', 1),
		// stopCnLoop for the Web Audio loop, stopCnSfx for the element fallback
		soundReelTensionStop: () => {
			stopCnLoop('reel_tension');
			stopCnSfx('reel_tension');
		},
		soundStop: ({ name }) => {
			if (name === 'bgm_main' || name === 'bgm_freespin') {
				stopBgm();
				// the trigger: read the free-spin score while the bell rings, so its first bar is there with the scene
				if (name === 'bgm_main') {
					const ctx = getAudioCtx();
					if (ctx) loadStems(ctx, 'freespin').catch(() => {});
				}
			} else if (name === 'sfx_bigwin_coinloop') {
				if (countBedTimer) clearTimeout(countBedTimer);
				countBedTimer = null;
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
		for (const name of UNLOCK_EVENTS) window.addEventListener(name, unlockAudio, true);

		// Decode every one-shot up front (the context exists, suspended, from
		// here on), so the first play of each is on time.
		const ctx = getAudioCtx();
		if (ctx) ensureSfxBus(ctx);
		preloadSfx();

		playBgm('base');

		return () => {
			stopUnlock();
			stopBgm();
			if (leadIdleTimer) clearTimeout(leadIdleTimer);
			if (countBedTimer) clearTimeout(countBedTimer);
			for (const voice of voices) {
				try {
					voice.src.stop();
				} catch {
					// already stopped
				}
			}
			voices.clear();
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
			outLimiter = null;
			sfxBus = null;
			musicBus = null;
			duckGain = null;
		};
	});
</script>
