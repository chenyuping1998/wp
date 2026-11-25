<script lang="ts" module>
	import { sound, type MusicName, type SoundEffectName, type SoundName } from '../game/sound';

	// What the mascot can say. Nothing raises soundMascotVoice in this game
	// today; it is mapped to the arena and the mawashi below so it never falls
	// through to silence or to another game's file if someone wires it.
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
		| { type: 'soundRikishiSlice' }
		| { type: 'soundRikishiChop' }
		| { type: 'soundStamp' }
		| { type: 'soundMonkeyExpand' }
		| { type: 'soundSackLand' }
		| { type: 'soundCollectGrab' }
		| { type: 'soundCoinIn'; index: number }
		| { type: 'soundCollectStamp' }
		| { type: 'soundShutterDown' }
		// the transition's sliding stable doors
		| { type: 'soundDoorSlide' }
		| { type: 'soundDoorClack' }
		| { type: 'soundDoorOpen' }
		| { type: 'soundMascotVoice'; name: MascotVoice }
		| { type: 'soundReelTensionStart' }
		| { type: 'soundReelTensionStop' }
		| { type: 'soundScatterCounterIncrease' }
		| { type: 'soundScatterCounterClear' };
</script>

<script lang="ts">
	import { onMount } from 'svelte';

	import { SECOND } from 'constants-shared/time';
	import { stateModal, stateSoundDerived } from 'state-shared';
	import { base } from '$app/paths';

	import { getContext } from '../game/context';

	const context = getContext();

	// ─── the sound set: Sumo Monkey's own, 2026-11-19 (design/generate_sumo_audio.py) ───
	// A sumo tournament: the drum tower (odaiko, chu-daiko, shime-daiko,
	// hyoshigi clappers, the atarigane hand gong), the ring (clay, salt, palms,
	// the gyoji's fan, bronze prize medallions, the hanko seal), the shrine
	// (suzu and rin bells for the torii Scatter, the temple bell at the very
	// top), a festival band (shamisen, koto, shakuhachi, sho) and a synthesised
	// arena crowd. It replaces the Sushi Monkey files the game shipped with
	// (preflight B10). Every tonal cue is drawn from D E G A B, the five notes
	// both scores use. File levels carry the mix, so the volumes below are
	// mostly 1 - measured in design/audio_sumo_report.json.
	type CnSfxName =
		| 'btn'
		| 'btn_b'
		| 'btn_c'
		| 'spin'
		| 'spin_b'
		| 'spin_c'
		| 'buy_open'
		| 'buy_pick'
		| 'buy_confirm'
		| 'reel_stop'
		| 'reel_stop_b'
		| 'reel_stop_c'
		| 'reel_stop_d'
		| 'reel_stop_e'
		| 'reel_tension'
		| 'rikishi_land'
		| 'medal_land'
		| 'medal_land_b'
		| 'medal_land_c'
		| 'scatter_1'
		| 'scatter_2'
		| 'scatter_3'
		| 'scatter_4'
		| 'scatter_5'
		| 'win_small'
		| 'win_mid'
		| 'win_big'
		| 'win_super'
		| 'win_mega'
		| 'win_epic'
		| 'win_max'
		| 'win_cap'
		| 'count_bed'
		| 'kensho_panel'
		| 'win_pop'
		| 'grab'
		| 'grab_b'
		| 'grab_c'
		| 'medal_in'
		| 'medal_in_b'
		| 'medal_in_c'
		| 'hanko'
		| 'hanko_b'
		| 'hanko_c'
		| 'ladder_up'
		| 'meter_rung'
		| 'rikishi_windup'
		| 'dosukoi_hit'
		| 'fs_stamp'
		| 'tick'
		| 'tick_b'
		| 'tick_c'
		| 'drum_call'
		| 'drum_call_hit'
		| 'door_slide'
		| 'door_clack'
		| 'door_open'
		| 'throw_whoosh'
		| 'fs_intro'
		| 'shiko_stomp'
		| 'shiko_stomp_b'
		| 'salt_throw'
		| 'salt_throw_b'
		| 'crowd_cheer'
		| 'crowd_cheer_b';

	const CN_SFX_FILES: Record<CnSfxName, string> = {
		btn: 'sumo/btn.wav',
		btn_b: 'sumo/btn_b.wav',
		btn_c: 'sumo/btn_c.wav',
		spin: 'sumo/spin.wav',
		spin_b: 'sumo/spin_b.wav',
		spin_c: 'sumo/spin_c.wav',
		buy_open: 'sumo/buy_open.wav',
		buy_pick: 'sumo/buy_pick.wav',
		buy_confirm: 'sumo/buy_confirm.wav',
		reel_stop: 'sumo/reel_stop.wav',
		reel_stop_b: 'sumo/reel_stop_b.wav',
		reel_stop_c: 'sumo/reel_stop_c.wav',
		reel_stop_d: 'sumo/reel_stop_d.wav',
		reel_stop_e: 'sumo/reel_stop_e.wav',
		reel_tension: 'sumo/reel_tension.wav',
		rikishi_land: 'sumo/rikishi_land.wav',
		medal_land: 'sumo/medal_land.wav',
		medal_land_b: 'sumo/medal_land_b.wav',
		medal_land_c: 'sumo/medal_land_c.wav',
		scatter_1: 'sumo/scatter_1.wav',
		scatter_2: 'sumo/scatter_2.wav',
		scatter_3: 'sumo/scatter_3.wav',
		scatter_4: 'sumo/scatter_4.wav',
		scatter_5: 'sumo/scatter_5.wav',
		win_small: 'sumo/win_small.wav',
		win_mid: 'sumo/win_mid.m4a',
		win_big: 'sumo/win_big.m4a',
		win_super: 'sumo/win_super.m4a',
		win_mega: 'sumo/win_mega.m4a',
		win_epic: 'sumo/win_epic.m4a',
		win_max: 'sumo/win_max.m4a',
		win_cap: 'sumo/win_cap.m4a',
		count_bed: 'sumo/count_bed.wav',
		kensho_panel: 'sumo/kensho_panel.wav',
		win_pop: 'sumo/win_pop.wav',
		grab: 'sumo/grab.wav',
		grab_b: 'sumo/grab_b.wav',
		grab_c: 'sumo/grab_c.wav',
		medal_in: 'sumo/medal_in.wav',
		medal_in_b: 'sumo/medal_in_b.wav',
		medal_in_c: 'sumo/medal_in_c.wav',
		hanko: 'sumo/hanko.wav',
		hanko_b: 'sumo/hanko_b.wav',
		hanko_c: 'sumo/hanko_c.wav',
		ladder_up: 'sumo/ladder_up.wav',
		meter_rung: 'sumo/meter_rung.wav',
		rikishi_windup: 'sumo/rikishi_windup.wav',
		dosukoi_hit: 'sumo/dosukoi_hit.wav',
		fs_stamp: 'sumo/fs_stamp.wav',
		tick: 'sumo/tick.wav',
		tick_b: 'sumo/tick_b.wav',
		tick_c: 'sumo/tick_c.wav',
		drum_call: 'sumo/drum_call.m4a',
		drum_call_hit: 'sumo/drum_call_hit.wav',
		door_slide: 'sumo/door_slide.wav',
		door_clack: 'sumo/door_clack.wav',
		door_open: 'sumo/door_open.wav',
		throw_whoosh: 'sumo/throw_whoosh.wav',
		fs_intro: 'sumo/fs_intro.m4a',
		shiko_stomp: 'sumo/shiko_stomp.wav',
		shiko_stomp_b: 'sumo/shiko_stomp_b.wav',
		salt_throw: 'sumo/salt_throw.wav',
		salt_throw_b: 'sumo/salt_throw_b.wav',
		crowd_cheer: 'sumo/crowd_cheer.wav',
		crowd_cheer_b: 'sumo/crowd_cheer_b.wav',
	};

	// Decoded first, in this order: what the very first spin needs.
	const SFX_FIRST: CnSfxName[] = [
		'spin', 'spin_b', 'spin_c', 'btn', 'btn_b', 'btn_c',
		'reel_stop', 'reel_stop_b', 'reel_stop_c', 'reel_stop_d', 'reel_stop_e',
		'win_small', 'win_pop', 'medal_land', 'medal_land_b', 'medal_land_c', 'rikishi_land',
		'scatter_1', 'scatter_2', 'scatter_3', 'reel_tension', 'win_mid',
	];

	// Cues with alternate takes, played in rotation so a repeated action is
	// not the identical sample every time: name, name_b, name_c.
	const TAKES: Partial<Record<CnSfxName, number>> = {
		spin: 3, btn: 3, medal_land: 3, grab: 3, medal_in: 3, hanko: 3, tick: 3,
		shiko_stomp: 2, salt_throw: 2, crowd_cheer: 2,
	};
	const takeCounter: Partial<Record<CnSfxName, number>> = {};
	function nextTake(name: CnSfxName): CnSfxName {
		const n = TAKES[name];
		if (!n) return name;
		const i = takeCounter[name] ?? 0;
		takeCounter[name] = i + 1;
		return `${name}${['', '_b', '_c'][i % n]}` as CnSfxName;
	}

	// soundMascotVoice is never raised today. If it is wired, the crowd roars
	// for him and the mawashi snaps for an effort; no synthesised voice.
	const MASCOT_VOICE_CUE: Record<MascotVoice, CnSfxName> = { roar: 'crowd_cheer', effort: 'grab' };
	const MASCOT_VOICE_GAIN: Record<MascotVoice, number> = { roar: 0.8, effort: 0.8 };

	// Sprite sound names routed to the sumo set. Every reel has its own stop
	// (reel_stop .. reel_stop_e): a drum stroke tuned E-G-A-B-D, heavier toward
	// reel 5. The climb is in the files, so the rates here are 1 (on Web Audio
	// a rate IS a pitch; on the old <audio> elements it was a time-stretch and
	// was never heard).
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
		// a Rikishi landing on the reels (and stepping into the collect)
		sfx_multiplier_landing: { name: 'rikishi_land' },
		sfx_wild_explode: { name: 'rikishi_land' },
		sfx_winlevel_small: { name: 'win_small' },
		sfx_winlevel_nice: { name: 'win_mid' },
		sfx_winlevel_standard: { name: 'win_small' },
		sfx_winlevel_substantial: { name: 'win_mid' },
		sfx_scatter_win: { name: 'win_mid' },
		// the third torii confirmed, after the drum tower's 3 s call
		sfx_scatter_win_v2: { name: 'drum_call_hit' },
		// the transition opening: a medallion sent spinning at the board
		sfx_superfreespin: { name: 'throw_whoosh' },
		sfx_youwon_panel: { name: 'kensho_panel' },
		sfx_winlevel_end: { name: 'win_cap' },
		jng_intro_fs: { name: 'fs_intro' },
		sfx_multiplier_update: { name: 'tick' },
		sfx_anticipation_start: { name: 'tick', volume: 0.6 },
		sfx_symbols_landing: { name: 'reel_stop_c', volume: 0.6 },
		sfx_royals_landing: { name: 'reel_stop_c', volume: 0.5 },
		// the cast's own cues (wired by the components that animate them)
		sfx_shiko_stomp: { name: 'shiko_stomp' },
		sfx_salt_throw: { name: 'salt_throw' },
		sfx_crowd_cheer: { name: 'crowd_cheer' },
		sfx_win_pop: { name: 'win_pop' },
		// template names this game never raises - mapped anyway so nothing can
		// fall through to the sprite
		sfx_multiplier_combine_a: { name: 'tick' },
		sfx_multiplier_combine_b: { name: 'tick' },
		sfx_multiplier_explosion_a: { name: 'hanko' },
		sfx_multiplier_explosion_b: { name: 'hanko' },
		sfx_multiplier_explosion_c: { name: 'hanko' },
		sfx_multiplier_reset: { name: 'tick', volume: 0.6 },
		sfx_multiplier_up: { name: 'meter_rung' },
		sfx_multiplier_win: { name: 'win_mid' },
		sfx_fs_respins: { name: 'meter_rung' },
		sfx_scatter_reveal: { name: 'tick' },
		tumble_win_1: { name: 'win_small' },
		tumble_win_2: { name: 'win_small' },
		tumble_win_3: { name: 'win_mid' },
		tumble_win_4: { name: 'win_mid' },
		// handled as loops / not at all, below
		sfx_anticipation: null,
		sfx_bigwin_coinloop: null,
	};
	const REEL_STOPS = new Set<SoundEffectName>(['sfx_reel_stop_1', 'sfx_reel_stop_2', 'sfx_reel_stop_3', 'sfx_reel_stop_4', 'sfx_reel_stop_5']);

	// A cue raised again inside its window is one sound, not a stack: the
	// cast's cues can be raised once per figure or per card on the same frame,
	// and five crowds or five stomps summed on one frame is just distortion.
	// The same applies to landings in base-game turbo, where every reel lands
	// on one frame: one Rikishi, one medallion, not a stack of them.
	const COALESCE_MS: Partial<Record<CnSfxName, number>> = {
		shiko_stomp: 90,
		salt_throw: 150,
		crowd_cheer: 700,
		rikishi_land: 40,
		medal_land: 40,
	};
	const lastStartAt: Partial<Record<CnSfxName, number>> = {};
	function coalesced(name: CnSfxName) {
		const window = COALESCE_MS[name];
		if (!window) return false;
		const now = performance.now();
		if (now - (lastStartAt[name] ?? -Infinity) < window) return true;
		lastStartAt[name] = now;
		return false;
	}

	// Semitone steps above each tuned cue's root, all inside D E G A B.
	// win_pop is tuned to E6: cards that pop in a run (each within POP_RUN_MS
	// of the last) climb E G A B D E G A; pops on the same frame (inside
	// POP_SAME_MS - under WinWays' fastest 40 ms reel stagger, so each reel
	// still gets its own pop) are one pop; a pause starts the run again at E.
	// Pops sound only inside WIN_POP_WINDOW_MS of a fresh win
	// (sfx_winlevel_small, raised by winInfo just before winLinesShow): the
	// idle replay of the last win (utils.ts runWinLineReplay, 1.6 s gaps)
	// re-runs the card animations on a settled board, and must stay silent.
	const POP_STEPS = [0, 3, 5, 7, 10, 12, 15, 17];
	const POP_SAME_MS = 25;
	const POP_RUN_MS = 400;
	const WIN_POP_WINDOW_MS = 1500;
	let winArmedAt = -Infinity;
	// medal_in is tuned to E6: a long collect climbs E G A B D E G A B D.
	const COIN_STEPS = [0, 3, 5, 7, 10, 12, 15, 17, 19, 22];
	// ladder_up and meter_rung are tuned to E: rungs 1-3 ring E, A, B.
	const RUNG_STEPS = [0, 5, 7];
	const semis = (n: number) => Math.pow(2, n / 12);
	const rungRate = (level: number) => semis(RUNG_STEPS[Math.max(0, Math.min(RUNG_STEPS.length - 1, level - 1))]);

	// ─── Web Audio: one context, one limiter, two buses ───
	//
	// The Sushi-era player used one <audio> element per file: late to start, a
	// second hit cut the first one off, and its .volume is read-only on iOS -
	// the effects slider and mute did nothing on an iPhone. Every file is now
	// decoded once into an AudioBuffer and played through a GainNode on the
	// effects bus, whose gain IS the effects setting, live. The <audio> element
	// survives only as a fallback for a file that failed to decode.
	//
	//   one-shots ─┐
	//   loops ─────┴─ sfxBus (effects volume) ─┐
	//   stems ─ musicBus (music volume) ─ duck ─┴─ limiter ─ speakers
	//
	// The limiter is a safety net: only a pile-up (a tier fanfare, the count
	// bed, the score and a crowd cheer on one frame) reaches its threshold.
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

	// Four at a time, the first spin's sounds first: dozens of parallel fetches
	// at boot end in net::ERR_ABORTED.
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

	// A Rikishi, medallion or torii lands ~76 ms after its reel's stop (the
	// bounce-back: this game does not set landOnImpact), on top of the stop's
	// drum tail - and ~24 ms before the next reel stops. The landing is the
	// moment: a reel stop still sounding (under 150 ms old) drops 6 dB as it
	// arrives, and a reel stop that starts while a landing is under 150 ms old
	// starts 6 dB down. Without this, two adjacent reels landing Rikishi summed
	// past 0 dBTP (design/measure_sumo_audio.py, "together").
	// The cast's stomp is a supporting stroke in the same sense: on the beat of
	// a landing, the DOSUKOI strike or the free-spin confirm hit, it yields.
	const STOP_FILES = new Set<string>([
		'reel_stop', 'reel_stop_b', 'reel_stop_c', 'reel_stop_d', 'reel_stop_e', 'shiko_stomp', 'shiko_stomp_b',
	]);
	const LANDING_FILES = new Set<string>([
		'rikishi_land', 'medal_land', 'medal_land_b', 'medal_land_c',
		'scatter_1', 'scatter_2', 'scatter_3', 'scatter_4', 'scatter_5', 'dosukoi_hit', 'drum_call_hit',
	]);
	const STOP_DUCK_S = 0.15;
	function duckStopsUnderLanding(ctx: AudioContext) {
		const now = ctx.currentTime;
		for (const voice of voices) {
			if (!STOP_FILES.has(voice.name) || now - voice.at > STOP_DUCK_S || voice.at > now) continue;
			const g = voice.gain.gain;
			const from = g.value;
			g.cancelScheduledValues(now);
			g.setValueAtTime(from, now);
			g.linearRampToValueAtTime(from * 0.5, now + 0.01);
		}
	}

	// A sound asked for more than this long ago is dropped rather than played
	// late: a reel stop that arrives after the reel has stopped is worse than none.
	const LATE_MS = 250;

	function startVoice(ctx: AudioContext, name: CnSfxName, buffer: AudioBuffer, volumeScale: number, rate: number, delay: number) {
		const at = ctx.currentTime + Math.max(0, delay);
		if (LANDING_FILES.has(name) && delay <= 0) duckStopsUnderLanding(ctx);
		if (STOP_FILES.has(name)) {
			for (const voice of voices) {
				if (LANDING_FILES.has(voice.name) && at >= voice.at && at - voice.at < STOP_DUCK_S) {
					volumeScale *= 0.5;
					break;
				}
			}
		}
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
	// already sounding (minus the click an <audio> restart made). Scheduled
	// (delayed) hits are left alone.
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

	// delay: seconds from now (Web Audio schedules it sample-accurately)
	function playCnSfx(name: CnSfxName, volumeScale = 1, rate = 1, delay = 0) {
		playFile(nextTake(name), volumeScale, rate, delay, true);
	}

	// Overlapping copies of one clip: medallions in a collect and cards in a
	// win arrive faster than one finishes, and must not cut each other off.
	function playCnSfxLayered(name: CnSfxName, volumeScale = 1, rate = 1) {
		playFile(nextTake(name), volumeScale, rate, 0, false);
	}

	let popStep = 0;
	let lastPopAt = -Infinity;
	function playWinPop() {
		const now = performance.now();
		if (now - winArmedAt > WIN_POP_WINDOW_MS) return; // the idle replay
		if (now - lastPopAt < POP_SAME_MS) return;
		popStep = now - lastPopAt < POP_RUN_MS ? Math.min(POP_STEPS.length - 1, popStep + 1) : 0;
		lastPopAt = now;
		playCnSfxLayered('win_pop', 1, semis(POP_STEPS[popStep]));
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
		if (!ctx) {
			playElement(name, volumeScale, 1, true);
			return;
		}
		if (loopNodes[name] || loopPending.has(name)) return; // already running - never restart it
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
	// AudioContext instant and loop sample-locked (design/generate_sumo_music.py).
	// Every file carries MUSIC_PAD seconds of its own wrap on both sides, and the
	// loop runs [MUSIC_PAD, MUSIC_PAD + loop]; whatever priming the AAC decoder
	// leaves in, the audio either side of the seam is the same music. `loop`
	// MUST equal the generator's LOOPS exactly (design/measure_sumo_audio.py
	// fails the build of the set if it does not).
	//
	// The arrangement answers the game instead of looping one mix:
	//   base  bed (big drums, bass koto, sho) always; percussion (shime, hand
	//         gong, clappers) at 0.45 idle and full while spinning; lead
	//         (shamisen, shakuhachi, koto) while spinning, easing out after
	//         LEAD_IDLE_MS without a spin
	//   free  bed + l2 (shamisen ostinato) from the start; l3 (shakuhachi hook,
	//         koto, cymbals, gong) joins at the first meter rung and is at full
	//         strength from the second
	// and the whole score ducks under a fanfare.
	const MUSIC_PAD = 0.5;
	const MUSIC = {
		base: { loop: 64, stems: { bed: 'sumo/bgm_main_bed.m4a', percussion: 'sumo/bgm_main_percussion.m4a', lead: 'sumo/bgm_main_lead.m4a' } },
		freespin: { loop: 64, stems: { bed: 'sumo/bgm_fs_bed.m4a', l2: 'sumo/bgm_fs_l2.m4a', l3: 'sumo/bgm_fs_l3.m4a' } },
	} as const;
	type MusicMode = keyof typeof MUSIC;
	const LEAD_IDLE_MS = 30 * SECOND;
	const STEM_FADE = 1.2;

	let currentBgm: MusicMode | null = null;
	let musicBus: GainNode | null = null; // follows the music volume setting
	let duckGain: GainNode | null = null; // dips under fanfares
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

	async function loadStems(ctx: AudioContext, mode: MusicMode) {
		if (stemBuffers[mode]) return stemBuffers[mode]!;
		const entries = Object.entries(MUSIC[mode].stems);
		const decoded = await Promise.all(
			entries.map(async ([key, file]) => {
				const res = await fetch(`${base}/assets/audio/${file}`);
				return [key, await decode(ctx, await res.arrayBuffer())] as const;
			}),
		);
		// One score in memory at a time: a minute of decoded stereo is ~25 MB per
		// stem, and phones are the platform that would feel holding both.
		for (const other of Object.keys(stemBuffers) as MusicMode[]) if (other !== mode) delete stemBuffers[other];
		stemBuffers[mode] = Object.fromEntries(decoded);
		return stemBuffers[mode]!;
	}

	// The level each stem should sit at right now.
	const stemTargets = (mode: MusicMode): Record<string, number> => {
		if (mode === 'base') return { bed: 1, percussion: leadActive ? 1 : 0.45, lead: leadActive ? 1 : 0 };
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

	// The free-spin score builds with the Rikishi meter.
	$effect(() => {
		void context.stateGame.banditMeter?.level;
		if (currentBgm === 'freespin') applyStemLevels(1.6);
	});

	// ─── win bookkeeping ───
	// Each tier's fanfare is written to its count-up (winLevelMap presentDuration:
	// big 1.8 s, super/mega 3.6 s, epic 7 s, max 9 s) and the score ducks under it.
	const TIER_COUNT_S: Record<string, number> = { big: 1.8, superwin: 3.6, mega: 3.6, epic: 7, max: 9 };
	const TIER_DUCK_S: Record<string, number> = { big: 2.4, superwin: 4.2, mega: 4.4, epic: 7.8, max: 10 };
	let lastTier = 'big';
	let countBedTimer: ReturnType<typeof setTimeout> | null = null;
	let lastReelStopAt = -Infinity;

	context.eventEmitter.subscribeOnMount({
		// ui
		soundBetMode: async ({ betModeKey }) => {
			void betModeKey;
			playBgm('base');
		},
		// PRESSING BUY BONUS SLIDES THE STABLE DOOR OPEN; confirming a purchase
		// calls the bout (clappers + drum); every other button taps wood.
		//
		// The shared buttons raise the same generic soundPressGeneral as every
		// other control, so the press itself carries nothing to tell them apart.
		// It is identifiable from here anyway: those handlers broadcast this event
		// and change stateModal in the same synchronous click handler. So the
		// decision is deferred by one microtask - which runs after the whole click
		// handler, still inside the same task and the same user gesture, so audio
		// is not blocked - and by then stateModal says which button it was.
		soundPressGeneral: () => {
			const before = stateModal.modal?.name;
			queueMicrotask(() => {
				// Literal calls, not one with a ternary: design/check_audio.mjs reads
				// cue names straight out of playCnSfx(...) and a name hidden inside
				// an expression stops being checked.
				const after = stateModal.modal?.name;
				if (after === 'buyBonus' && before !== 'buyBonus') {
					playCnSfx('buy_open');
				} else if (before === 'buyBonusConfirm' && !after) {
					playCnSfx('buy_confirm');
				} else {
					playCnSfx('btn');
				}
			});
		},
		// a bout card picked in the buy menu (it opens the confirm ticket)
		buyBonusConfirm: () => playCnSfx('buy_pick'),
		soundPressBet: () => {
			playCnSfx('spin');
			markPlaying();
		},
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
				// the fanfares in soundWinTier sit over the running score instead
			}
		},
		soundLoop: ({ name }) => {
			if (name === 'sfx_bigwin_coinloop') {
				// The count-up bed: a 12.6 s circular loop of shime-daiko 16ths,
				// medallion clinks and the hall murmuring, with no attack in it, so
				// it never repeats audibly inside the longest count-up (MAX, 9 s). It
				// ends with the count - soundStop below, or by itself when the
				// tier's count is done.
				playCnLoop('count_bed', 1);
				if (countBedTimer) clearTimeout(countBedTimer);
				const count = TIER_COUNT_S[lastTier] ?? 1.8;
				countBedTimer = setTimeout(() => stopCnLoop('count_bed'), (count + 0.15) * SECOND);
			} else if (name === 'sfx_anticipation') {
				// covered by the reel_tension loop (soundReelTensionStart)
			}
		},
		soundOnce: ({ name, forcePlay }) => {
			if (REEL_STOPS.has(name)) {
				// autoplay never presses the button, but its reels still land
				if (name === 'sfx_reel_stop_1') markPlaying();
				// forcePlay === false is the base game in turbo, where all five reels
				// land on one frame: one drum stroke, not five stacked.
				const now = performance.now();
				if (forcePlay === false && now - lastReelStopAt < 60) return;
				lastReelStopAt = now;
			}
			if (name === 'sfx_winlevel_small') winArmedAt = performance.now();
			if (name === 'sfx_win_pop') {
				playWinPop();
				return;
			}
			if (name === 'jng_intro_fs') duckMusic(2.6, 0.35);
			const mapped = SPRITE_TO_CN[name];
			if (!mapped || coalesced(mapped.name)) return;
			playCnSfx(mapped.name, mapped.volume ?? 1, mapped.rate ?? 1);
		},
		// The plaque closing ends its fanfare: a player who skips the count would
		// otherwise hear up to ten more seconds of it under the next spin.
		winHide: () => fadeFanfares(),
		freeSpinOutroHide: () => fadeFanfares(),
		// Medium wins (nice / substantial) count up on the board without a plaque
		// and had no sound of their own: winLevelMap gives every level sfx:
		// undefined. The koto run and the drums mark them.
		winUpdate: ({ winLevelData }) => {
			if (winLevelData?.type === 'medium') playCnSfx('win_mid');
		},
		// Three torii: the drum tower calls the tournament through the 3 s hold.
		soundFreeGameBell: () => {
			playCnSfx('drum_call');
			duckMusic(3.2, 0.4);
		},
		// Deliberately silent. It is raised on the same frame as soundWinTier, and
		// every tier's fanfare opens with its own banner slam (harder each tier).
		// A separate slam file on that frame summed with the fanfare's downbeat
		// past 0 dBTP (design/measure_sumo_audio.py, 2026-11-19).
		soundBigWinBlast: () => {},
		// the DOSUKOI cut-in: the wind-up (250 ms before) and the palm strike
		soundRikishiSlice: () => playCnSfx('rikishi_windup'),
		soundRikishiChop: () => playCnSfx('dosukoi_hit'),
		// the free-spin count stamped onto the banzuke
		soundStamp: () => playCnSfx('fs_stamp'),
		// Raised twice per rung (bookEventHandlerMap): once as the new row
		// lands (boardExpansion still active) - the dohyo itself rising - and
		// once just before the DOSUKOI cut-in, where a lighter rung marks the
		// meter. Both ring E, A, B for rungs 1-3.
		soundLadderUp: ({ level }) => {
			if (context.stateGame.boardExpansion?.active) playCnSfx('ladder_up', 1, rungRate(level));
			else playCnSfx('meter_rung', 1, rungRate(level));
		},
		soundSackLand: () => {
			if (!coalesced('medal_land')) playCnSfx('medal_land');
		},
		soundCollectGrab: () => playCnSfx('grab'),
		// each medallion counted in a scale step higher than the last, so a long
		// collect climbs instead of repeating
		soundCoinIn: ({ index }) => playCnSfxLayered('medal_in', 1, semis(COIN_STEPS[Math.min(COIN_STEPS.length - 1, Math.max(0, index))])),
		soundCollectStamp: () => playCnSfx('hanko'),
		// never raised today; mapped so it cannot fall through
		soundShutterDown: () => playCnSfx('door_slide'),
		soundDoorSlide: () => playCnSfx('door_slide'),
		soundDoorClack: () => playCnSfx('door_clack'),
		soundDoorOpen: () => playCnSfx('door_open'),
		// Literal calls per case, not a lookup: design/check_audio.mjs reads cue
		// names out of playCnSfx(...) and a name held in a variable is not checked.
		// The climb is in the files: each tier is longer, denser and louder than
		// the one below (design/audio_sumo_report.json, ladders + win_stacks).
		soundWinTier: ({ tier }) => {
			lastTier = tier;
			if (tier === 'big') playCnSfx('win_big');
			else if (tier === 'superwin') playCnSfx('win_super');
			else if (tier === 'mega') playCnSfx('win_mega');
			else if (tier === 'epic') playCnSfx('win_epic');
			else if (tier === 'max') playCnSfx('win_max');
			duckMusic(TIER_DUCK_S[tier] ?? 2.5);
		},
		// never raised today; mapped so it cannot fall through
		soundMonkeyExpand: () => playCnSfx('ladder_up'),
		// never raised today (see MASCOT_VOICE_CUE)
		soundMascotVoice: ({ name }) => playCnSfx(MASCOT_VOICE_CUE[name], MASCOT_VOICE_GAIN[name]),
		soundReelTensionStart: () => playCnLoop('reel_tension', 1),
		// stopCnLoop for the Web Audio loop, stopCnSfx for the element fallback
		soundReelTensionStop: () => {
			stopCnLoop('reel_tension');
			stopCnSfx('reel_tension');
		},
		soundStop: ({ name }) => {
			if (name === 'bgm_main' || name === 'bgm_freespin') {
				stopBgm();
			} else if (name === 'sfx_bigwin_coinloop') {
				if (countBedTimer) clearTimeout(countBedTimer);
				countBedTimer = null;
				stopCnLoop('count_bed');
				stopCnSfx('count_bed');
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
