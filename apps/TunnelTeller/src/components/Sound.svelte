<script lang="ts">
	/**
	 * Tunnel Teller's sound (design/INTERIM.md "Sound"). Every file is a recording
	 * edit made by the game's audio build (outside this repo): mine timber, picks
	 * on rock, canvas sacks, gold coins, a fire's crackle for the fuses, layered
	 * drums / timpani / cymbals / rock debris for the blasts, vault door, latch,
	 * counter bell and stamp in the BONUS, and two loops for an upright-piano band
	 * (mine: calm two-beat in G; vault: livelier stride in D). File levels carry
	 * the mix, so every one-shot plays at 1.
	 *
	 * The book handlers name each moment with a cue (soundOnce). What a cue does
	 * not carry is read from the game's own state here, never changed by it:
	 *   - the big win's tiers: big_win_N names the final level; each tier's start
	 *     plays at its threshold (winLevelMap.winTiers run) over that tier's count
	 *     loop, and win_end where the count lands (a tap / Space skip lands it at once,
	 *     with the last tier's sting if the skip jumped tiers);
	 *   - the CONGRATULATIONS panel: its entrance, then a loop while it waits, its
	 *     exit when fx.panel.outAt is set (START / BACK cut the wait);
	 *   - sack_land in the BONUS is the bigger sack (sack_land_bonus);
	 *   - upper_stop: something good in the upper row (sack < dynamite < teller)
	 *     adds its charge - the BONUS expectation beat;
	 *   - the two-dynamite tease: a fuse bed from the second dynamite while
	 *     stateGame.teaseReels is set, and the music under a lowpass (150 Hz) for
	 *     as long as the tease shows;
	 *   - coins: one landing / arriving per coin, at the moment its fly ends
	 *     (fx.flies), climbing up the G pentatonic;
	 *   - music: bgm_base / bgm_bonus follow stateGame.scene, out under a
	 *     transition, ducked under the big win and the panels.
	 *
	 * Web Audio: every file decoded once into an AudioBuffer, played through a
	 * gain on the effects bus (its gain IS the effects setting, live - mute works
	 * on iOS); music on its own bus (gain -> duck -> tease lowpass); one limiter before the speakers as a safety
	 * net for pile-ups. A file that fails to decode falls back to an <audio>.
	 *
	 * Dev: window.__TT_CUES__ still records { name, t } for every cue, and an
	 * unknown cue name warns in the console (design/check_audio.mjs fails the
	 * build on one it can see).
	 */
	import { onMount, untrack } from 'svelte';

	import { stateSoundDerived } from 'state-shared';
	import { base } from '$app/paths';

	import { getContext } from '../game/context';
	import { fx } from '../game/stateFx.svelte';
	import { presentationTiers } from '../game/winLevelMap';
	import { TIMING } from '../game/refTiming';

	const context = getContext();
	const stateGame = context.stateGame;

	// ─── the files (static/assets/audio/) ───
	const FILES = {
		ui_hover: 'tunnel/ui_hover.wav',
		ui_press: 'tunnel/ui_press.wav',
		ui_press_spin: 'tunnel/ui_press_spin.wav',
		reel_stop_1: 'tunnel/reel_stop_1.m4a',
		reel_stop_2: 'tunnel/reel_stop_2.m4a',
		reel_stop_3: 'tunnel/reel_stop_3.m4a',
		reel_stop_4: 'tunnel/reel_stop_4.m4a',
		reel_stop_5: 'tunnel/reel_stop_5.m4a',
		dynamite_land_1: 'tunnel/dynamite_land_1.m4a',
		dynamite_land_2: 'tunnel/dynamite_land_2.m4a',
		dynamite_land_3: 'tunnel/dynamite_land_3.m4a',
		tease_loop: 'tunnel/tease_loop.m4a',
		sack_land: 'tunnel/sack_land.m4a',
		sack_land_bonus: 'tunnel/sack_land_bonus.m4a',
		ore_land: 'tunnel/ore_land.m4a',
		ore_flip: 'tunnel/ore_flip.m4a',
		sack_forecast: 'tunnel/sack_forecast.m4a',
		fuse_light: 'tunnel/fuse_light.m4a',
		spark_fly: 'tunnel/spark_fly.m4a',
		spark_hit: 'tunnel/spark_hit.m4a',
		line_win: 'tunnel/line_win.m4a',
		ore_prize: 'tunnel/ore_prize.m4a',
		bonus_trigger: 'tunnel/bonus_trigger.m4a',
		panel_bonus_in: 'tunnel/panel_bonus_in.m4a',
		panel_settle_in: 'tunnel/panel_settle_in.m4a',
		panel_loop: 'tunnel/panel_loop.m4a',
		panel_out: 'tunnel/panel_out.m4a',
		transition_in: 'tunnel/transition_in.m4a',
		transition_out: 'tunnel/transition_out.m4a',
		upper_out: 'tunnel/upper_out.m4a',
		upper_stop: 'tunnel/upper_stop.m4a',
		upper_good_sack: 'tunnel/upper_good_sack.m4a',
		upper_good_key: 'tunnel/upper_good_key.m4a',
		upper_good_teller: 'tunnel/upper_good_teller.m4a',
		key_fly: 'tunnel/key_fly.m4a',
		rock_blast: 'tunnel/rock_blast.m4a',
		coin_drop: 'tunnel/coin_drop.m4a',
		coin_land_a: 'tunnel/coin_land_a.m4a',
		coin_land_b: 'tunnel/coin_land_b.m4a',
		coin_land_c: 'tunnel/coin_land_c.m4a',
		coin_upgrade: 'tunnel/coin_upgrade.m4a',
		sack_collect: 'tunnel/sack_collect.m4a',
		coin_in_a: 'tunnel/coin_in_a.m4a',
		coin_in_b: 'tunnel/coin_in_b.m4a',
		coin_in_c: 'tunnel/coin_in_c.m4a',
		sack_cinch: 'tunnel/sack_cinch.m4a',
		teller_land: 'tunnel/teller_land.m4a',
		teller_collect: 'tunnel/teller_collect.m4a',
		vault_open: 'tunnel/vault_open.m4a',
		vault_collect: 'tunnel/vault_collect.m4a',
		bonus_end_flash: 'tunnel/bonus_end_flash.m4a',
		max_win: 'tunnel/max_win.m4a',
		win_start_2: 'tunnel/win_start_2.m4a',
		win_start_3: 'tunnel/win_start_3.m4a',
		win_start_4: 'tunnel/win_start_4.m4a',
		win_start_5: 'tunnel/win_start_5.m4a',
		win_loop_2: 'tunnel/win_loop_2.m4a',
		win_loop_3: 'tunnel/win_loop_3.m4a',
		win_loop_4: 'tunnel/win_loop_4.m4a',
		win_loop_5: 'tunnel/win_loop_5.m4a',
		win_end: 'tunnel/win_end.m4a',
		// the anticipation round (12-08, anticipation-1208/BRIEF.md cue table)
		respin_heartbeat: 'tunnel/respin_heartbeat.m4a',
		respin_rescue_1: 'tunnel/respin_rescue_1.m4a',
		respin_rescue_2: 'tunnel/respin_rescue_2.m4a',
		respin_rescue_3: 'tunnel/respin_rescue_3.m4a',
		tease_fizzle: 'tunnel/tease_fizzle.m4a',
		ore_big_reveal: 'tunnel/ore_big_reveal.m4a',
		pile_drop: 'tunnel/pile_drop.m4a',
	} as const;
	type FileName = keyof typeof FILES;

	// ─── every cue the presentation raises -> the file it plays (design/check_audio.mjs reads this map) ───
	const CUES: Record<string, FileName> = {
		ui_press: 'ui_press',
		ui_press_spin: 'ui_press_spin',
		ui_hover: 'ui_hover',
		reel_stop_1: 'reel_stop_1',
		reel_stop_2: 'reel_stop_2',
		reel_stop_3: 'reel_stop_3',
		reel_stop_4: 'reel_stop_4',
		reel_stop_5: 'reel_stop_5',
		dynamite_land_1: 'dynamite_land_1',
		dynamite_land_2: 'dynamite_land_2',
		dynamite_land_3: 'dynamite_land_3',
		sack_land: 'sack_land',
		ore_land: 'ore_land',
		ore_flip: 'ore_flip',
		sack_forecast: 'sack_forecast',
		fuse_light: 'fuse_light',
		spark_fly: 'spark_fly',
		spark_hit: 'spark_hit',
		line_win: 'line_win',
		ore_prize: 'ore_prize',
		bonus_trigger: 'bonus_trigger',
		panel_bonus_in: 'panel_bonus_in',
		panel_settle_in: 'panel_settle_in',
		transition_in: 'transition_in',
		transition_out: 'transition_out',
		upper_out: 'upper_out',
		upper_stop: 'upper_stop',
		key_fly: 'key_fly',
		rock_blast: 'rock_blast',
		coin_drop: 'coin_drop',
		coin_give: 'coin_land_a',
		coin_upgrade: 'coin_upgrade',
		sack_collect: 'sack_collect',
		teller_land: 'teller_land',
		teller_collect: 'teller_collect',
		vault_open: 'vault_open',
		vault_collect: 'vault_collect',
		bonus_end_flash: 'bonus_end_flash',
		max_win: 'max_win',
		big_win_2: 'win_start_2',
		big_win_3: 'win_start_3',
		big_win_4: 'win_start_4',
		big_win_5: 'win_start_5',
		// the anticipation round (12-08): B1 the last respin / the rescue's three lamps, B2 the tease's fuse going out,
		// B3 an ore turning ×10+, A1 a big pile's drop
		respin_heartbeat: 'respin_heartbeat',
		respin_rescue_1: 'respin_rescue_1',
		respin_rescue_2: 'respin_rescue_2',
		respin_rescue_3: 'respin_rescue_3',
		tease_fizzle: 'tease_fizzle',
		ore_big_reveal: 'ore_big_reveal',
		pile_drop: 'pile_drop',
	};

	// the music: each file carries MUSIC_PAD seconds of its own wrap on both sides and loops
	// [MUSIC_PAD, MUSIC_PAD + loop], so whatever priming the AAC decoder leaves in, the audio either
	// side of the seam is the same music. `loop` MUST equal the build's loop length exactly.
	const MUSIC_PAD = 0.5;
	// ambFile: the scene's sound bed under the score (12-04: a mine gallery's drips, far picks and creaking timber;
	// a bank hall's clock and far counter bell), on the music bus at the file's own level (mastered ~20 LU under the
	// score), same MUSIC_PAD wrap, loop AMB_LOOP
	const MUSIC = {
		base: { file: 'tunnel/bgm_base.m4a', loop: 60, ambFile: 'tunnel/amb_mine.m4a' },
		bonus: { file: 'tunnel/bgm_bonus.m4a', loop: (24 * 4 * 60) / 126, ambFile: 'tunnel/amb_vault.m4a' },
	} as const;
	const AMB_LOOP = 42;
	type MusicMode = keyof typeof MUSIC;
	/** the score under the effects (the files are mastered at the effects' level) */
	const MUSIC_GAIN = 0.6;

	// the panel's entrance lengths (the loop takes over after them)
	const PANEL_IN_S: Record<'entry' | 'settlement', number> = { entry: 3.86, settlement: 3.53 };
	// G pentatonic steps above a coin's own pitch: a long collect climbs instead of repeating
	const COIN_STEPS = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24];
	const semis = (n: number) => Math.pow(2, n / 12);

	// ─── dev: the cue recorder ───
	type Cue = { name: string; t: number };
	const record = (name: string) => {
		if (!import.meta.env.DEV) return;
		const w = window as unknown as { __TT_CUES__?: Cue[] };
		if (!w.__TT_CUES__) w.__TT_CUES__ = [];
		if (w.__TT_CUES__.length > 4000) w.__TT_CUES__.splice(0, 2000);
		w.__TT_CUES__.push({ name, t: performance.now() });
	};

	// ─── Web Audio: one context, one limiter, two buses ───
	let audioCtx: AudioContext | null = null;
	let outLimiter: DynamicsCompressorNode | null = null;
	let sfxBus: GainNode | null = null;
	let musicBus: GainNode | null = null; // the music setting
	let duckGain: GainNode | null = null; // dips under big wins and panels
	let musicFilter: BiquadFilterNode | null = null; // closes over the score while the reels tease

	const getAudioCtx = () => {
		if (typeof window === 'undefined') return null;
		if (!audioCtx) {
			const Ctor = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
			if (!Ctor) return null;
			audioCtx = new Ctor();
		}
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

	const ensureMusicBus = (ctx: AudioContext) => {
		if (!musicBus) {
			musicBus = ctx.createGain();
			duckGain = ctx.createGain();
			musicBus.gain.value = stateSoundDerived.volumeMusic() * MUSIC_GAIN;
			musicFilter = ctx.createBiquadFilter();
			musicFilter.type = 'lowpass';
			musicFilter.frequency.value = LOWPASS_OPEN_HZ;
			musicBus.connect(duckGain).connect(musicFilter).connect(ensureOut(ctx));
			if (teasing) rampLowpass(LOWPASS_CLOSED_HZ, LOWPASS_CLOSE_S);
		}
		return musicBus;
	};

	// iOS resumes a context only inside a gesture and wants a buffer started in the same one: listen
	// on the window in the capture phase (before any game handler), stop once the context runs.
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

	// ─── decoding ───
	const buffers = new Map<string, AudioBuffer>();
	const loads = new Map<string, Promise<AudioBuffer | null>>();
	const failed = new Set<string>();

	// Older Safari only has the callback form of decodeAudioData; newer browsers call the callbacks AND
	// settle the promise, and settling twice is harmless.
	const decode = (ctx: AudioContext, data: ArrayBuffer) =>
		new Promise<AudioBuffer>((resolve, reject) => {
			const p = ctx.decodeAudioData(data, resolve, reject) as Promise<AudioBuffer> | undefined;
			if (p && typeof p.then === 'function') p.then(resolve, reject);
		});

	function load(path: string): Promise<AudioBuffer | null> {
		const have = buffers.get(path);
		if (have) return Promise.resolve(have);
		if (failed.has(path)) return Promise.resolve(null);
		const pending = loads.get(path);
		if (pending) return pending;
		const ctx = getAudioCtx();
		if (!ctx) return Promise.resolve(null);
		const p = fetch(`${base}/assets/audio/${path}`)
			.then((res) => {
				if (!res.ok) throw new Error(`${res.status}`);
				return res.arrayBuffer();
			})
			.then((data) => decode(ctx, data))
			.then((buffer) => {
				buffers.set(path, buffer);
				return buffer;
			})
			.catch((err) => {
				failed.add(path);
				if (import.meta.env.DEV) console.warn(`Sound: ${path} did not load (${err})`);
				return null;
			})
			.finally(() => loads.delete(path));
		loads.set(path, p);
		return p;
	}

	// What the first spin needs first, then everything else; four fetches at a time.
	const FIRST: FileName[] = [
		'ui_press_spin', 'ui_press', 'ui_hover', 'reel_stop_1', 'reel_stop_2', 'reel_stop_3', 'reel_stop_4', 'reel_stop_5',
		'ore_land', 'sack_land', 'dynamite_land_1', 'dynamite_land_2', 'dynamite_land_3', 'tease_loop', 'line_win',
		'ore_flip', 'ore_prize', 'sack_forecast', 'tease_fizzle', 'ore_big_reveal',
	];
	async function preload() {
		const order = [...FIRST, ...(Object.keys(FILES) as FileName[]).filter((n) => !FIRST.includes(n))];
		let next = 0;
		const worker = async () => {
			while (next < order.length) await load(FILES[order[next++]]);
		};
		await Promise.all([worker(), worker(), worker(), worker()]);
	}

	// ─── one-shots ───
	type Voice = { name: FileName; src: AudioBufferSourceNode; gain: GainNode; at: number };
	const voices = new Set<Voice>();
	// A sound asked for more than this long ago is dropped rather than played late.
	const LATE_MS = 250;

	function startVoice(ctx: AudioContext, name: FileName, buffer: AudioBuffer, gain: number, rate: number, delay: number) {
		const at = ctx.currentTime + Math.max(0, delay);
		const src = ctx.createBufferSource();
		src.buffer = buffer;
		src.playbackRate.value = rate;
		const g = ctx.createGain();
		g.gain.value = gain;
		src.connect(g).connect(ensureSfxBus(ctx));
		const voice: Voice = { name, src, gain: g, at };
		voices.add(voice);
		src.onended = () => {
			voices.delete(voice);
			g.disconnect();
		};
		src.start(at);
	}

	function fadeVoice(ctx: AudioContext, voice: Voice, seconds: number) {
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

	/** fade every sounding voice whose file name starts with `prefix` */
	function fadeFamily(prefix: string, seconds: number) {
		const ctx = audioCtx;
		if (!ctx) return;
		for (const v of [...voices]) if (v.name.startsWith(prefix)) fadeVoice(ctx, v, seconds);
	}

	/**
	 * Play a file. delay: seconds from now (sample-accurate on the audio clock). retrigger: a new hit
	 * fades the same file's hit already sounding (scheduled hits are left alone).
	 */
	function play(name: FileName, { gain = 1, rate = 1, delay = 0, retrigger = true } = {}) {
		const ctx = getAudioCtx();
		const path = FILES[name];
		if (!ctx || failed.has(path)) {
			playElement(name, gain, rate);
			return;
		}
		const asked = performance.now();
		const go = () => {
			const buffer = buffers.get(path);
			if (!buffer) return;
			if (retrigger && delay <= 0) {
				for (const v of [...voices]) if (v.name === name && v.at < ctx.currentTime - 0.005) fadeVoice(ctx, v, 0.015);
			}
			// delayed hits keep their moment even when the decode took a little of it
			const late = (performance.now() - asked) / 1000;
			startVoice(ctx, name, buffer, gain, rate, delay - late);
		};
		const whenRunning = () => {
			if (ctx.state === 'running') {
				go();
				return;
			}
			// never queue on a suspended context: every sound asked for meanwhile would come out at once
			ctx.resume()
				.then(() => {
					if (ctx.state === 'running' && performance.now() - asked < LATE_MS + delay * 1000) go();
				})
				.catch(() => {});
		};
		if (buffers.has(path)) {
			whenRunning();
			return;
		}
		load(path).then((buffer) => {
			if (!buffer) playElement(name, gain, rate);
			else if (performance.now() - asked < LATE_MS + delay * 1000) whenRunning();
		});
	}

	// ─── <audio> fallback (no Web Audio, or a file that would not decode) ───
	const elements: Partial<Record<FileName, HTMLAudioElement>> = {};
	const elementGain: Partial<Record<FileName, number>> = {};
	function playElement(name: FileName, gain: number, rate: number, loop = false) {
		let audio = elements[name];
		if (!audio) {
			audio = new Audio(`${base}/assets/audio/${FILES[name]}`);
			audio.preload = 'auto';
			elements[name] = audio;
		}
		audio.loop = loop;
		elementGain[name] = gain;
		audio.volume = Math.min(1, stateSoundDerived.volumeSoundEffect() * gain);
		audio.playbackRate = rate;
		if (loop && !audio.paused && !audio.ended) return;
		audio.currentTime = 0;
		audio.play().catch(() => {});
	}
	function stopElement(name: FileName) {
		const audio = elements[name];
		if (audio) {
			audio.pause();
			audio.currentTime = 0;
		}
	}

	// ─── loops (seamless: AudioBufferSourceNode.loop runs inside the audio thread) ───
	const LOOP_FADE_IN = 0.12;
	const LOOP_FADE_OUT = 0.25;
	const loopNodes: Partial<Record<FileName, { src: AudioBufferSourceNode; gain: GainNode }>> = {};
	const loopPending = new Set<FileName>();

	async function playLoop(name: FileName, gain = 1) {
		const ctx = getAudioCtx();
		if (!ctx) {
			playElement(name, gain, 1, true);
			return;
		}
		if (loopNodes[name] || loopPending.has(name)) return; // already running: never restart it
		loopPending.add(name);
		const buffer = await load(FILES[name]);
		if (!loopPending.delete(name)) return; // a stop arrived while it decoded
		if (!buffer) {
			playElement(name, gain, 1, true);
			return;
		}
		const g = ctx.createGain();
		g.gain.setValueAtTime(0.0001, ctx.currentTime);
		g.gain.exponentialRampToValueAtTime(Math.max(0.0001, gain), ctx.currentTime + LOOP_FADE_IN);
		const src = ctx.createBufferSource();
		src.buffer = buffer;
		src.loop = true;
		src.connect(g).connect(ensureSfxBus(ctx));
		src.start();
		loopNodes[name] = { src, gain: g };
	}

	function stopLoop(name: FileName, fade = LOOP_FADE_OUT) {
		stopElement(name);
		const node = loopNodes[name];
		if (!node) {
			loopPending.delete(name); // a stop that beats the decode must still win
			return;
		}
		delete loopNodes[name];
		const ctx = audioCtx;
		if (!ctx) {
			node.src.stop();
			return;
		}
		const end = ctx.currentTime + fade;
		node.gain.gain.cancelScheduledValues(ctx.currentTime);
		node.gain.gain.setValueAtTime(Math.max(0.0001, node.gain.gain.value), ctx.currentTime);
		node.gain.gain.exponentialRampToValueAtTime(0.0001, end);
		node.src.stop(end);
	}

	// The effects setting, live, on everything sounding (a mute is a mute: no ramp).
	$effect(() => {
		const vol = stateSoundDerived.volumeSoundEffect();
		const ctx = audioCtx;
		if (sfxBus && ctx) {
			sfxBus.gain.cancelScheduledValues(ctx.currentTime);
			sfxBus.gain.setValueAtTime(vol, ctx.currentTime);
		}
		for (const [name, g] of Object.entries(elementGain)) {
			const audio = elements[name as FileName];
			if (audio) audio.volume = Math.min(1, vol * (g ?? 1));
		}
	});

	// ─── music ───
	let currentBgm: MusicMode | null = null;
	let bgmNode: { src: AudioBufferSourceNode; gain: GainNode; amb?: AudioBufferSourceNode } | null = null;
	let bgmToken = 0;

	async function playBgm(mode: MusicMode, fadeIn = 1.2) {
		if (currentBgm === mode && bgmNode) return;
		const token = ++bgmToken;
		stopBgm(0.8, false);
		currentBgm = mode;
		const ctx = getAudioCtx();
		if (!ctx) return;
		const [buffer, ambBuffer] = await Promise.all([load(MUSIC[mode].file), load(MUSIC[mode].ambFile)]);
		if (!buffer || token !== bgmToken || currentBgm !== mode) return; // a newer call or a stop won
		const bus = ensureMusicBus(ctx);
		const at = ctx.currentTime + 0.05;
		const g = ctx.createGain();
		g.gain.setValueAtTime(0.0001, at);
		g.gain.exponentialRampToValueAtTime(1, at + fadeIn);
		const src = ctx.createBufferSource();
		src.buffer = buffer;
		src.loop = true;
		src.loopStart = MUSIC_PAD;
		src.loopEnd = MUSIC_PAD + MUSIC[mode].loop;
		src.connect(g).connect(bus);
		src.start(at, MUSIC_PAD);
		let amb: AudioBufferSourceNode | undefined;
		if (ambBuffer) {
			amb = ctx.createBufferSource();
			amb.buffer = ambBuffer;
			amb.loop = true;
			amb.loopStart = MUSIC_PAD;
			amb.loopEnd = MUSIC_PAD + AMB_LOOP;
			amb.connect(g);
			amb.start(at, MUSIC_PAD);
		}
		bgmNode = { src, gain: g, amb };
	}

	function stopBgm(fade = 0.6, forget = true) {
		if (forget) bgmToken++;
		const node = bgmNode;
		bgmNode = null;
		if (forget) currentBgm = null;
		const ctx = audioCtx;
		if (!node) return;
		if (!ctx) {
			node.src.stop();
			node.amb?.stop();
			return;
		}
		const end = ctx.currentTime + fade;
		node.gain.gain.cancelScheduledValues(ctx.currentTime);
		node.gain.gain.setValueAtTime(Math.max(0.0001, node.gain.gain.value), ctx.currentTime);
		node.gain.gain.exponentialRampToValueAtTime(0.0001, end);
		node.src.stop(end + 0.05);
		node.amb?.stop(end + 0.05);
	}

	/** dip the score under a fanfare for `seconds`, then bring it back */
	function duckMusic(seconds: number, depth = 0.35) {
		const ctx = audioCtx;
		if (!ctx || !duckGain) return;
		const g = duckGain.gain;
		g.cancelScheduledValues(ctx.currentTime);
		g.setValueAtTime(Math.max(0.0001, g.value), ctx.currentTime);
		g.exponentialRampToValueAtTime(depth, ctx.currentTime + 0.15);
		g.setValueAtTime(depth, ctx.currentTime + seconds);
		g.exponentialRampToValueAtTime(1, ctx.currentTime + seconds + 1.0);
	}

	$effect(() => {
		const vol = stateSoundDerived.volumeMusic() * MUSIC_GAIN;
		if (musicBus && audioCtx) {
			musicBus.gain.cancelScheduledValues(audioCtx.currentTime);
			musicBus.gain.setValueAtTime(vol, audioCtx.currentTime);
		}
	});

	// The score follows the scene. A transition takes the old one out as it starts; the new one comes
	// in when the scene swaps under its cover (and again when it ends, in case the scene did not change).
	const sceneMode = (): MusicMode => (stateGame.scene === 'freegame' ? 'bonus' : 'base');
	let mounted = $state(false);
	$effect(() => {
		const mode = sceneMode();
		if (!mounted) return;
		playBgm(mode, 1.5);
	});
	let lastTransitionStart = 0;
	$effect(() => {
		const tr = fx.transition;
		if (!mounted) return;
		if (tr && tr.start !== lastTransitionStart) {
			lastTransitionStart = tr.start;
			stopBgm(1.0, false);
			currentBgm = null;
		} else if (!tr) {
			playBgm(sceneMode(), 1.5);
		}
	});

	// ─── the big win: tier by tier ───
	let bigWinTimers: ReturnType<typeof setTimeout>[] = [];
	let bigWinStart = 0;
	const WIN_LOOPS = ['win_loop_2', 'win_loop_3', 'win_loop_4', 'win_loop_5'] as const;

	function cancelBigWin() {
		for (const t of bigWinTimers) clearTimeout(t);
		bigWinTimers = [];
		for (const l of WIN_LOOPS) stopLoop(l, 0.4);
	}

	/** the tier's arrival sting alone (a skip lands on the last tier without its counting loop) */
	function bigWinSting(level: number) {
		// literal names per case: design/check_audio.mjs reads the names of play / playLoop calls
		if (level === 2) play('win_start_2');
		else if (level === 3) play('win_start_3');
		else if (level === 4) play('win_start_4');
		else play('win_start_5');
	}

	function bigWinTier(level: number) {
		bigWinSting(level);
		if (level === 2) playLoop('win_loop_2');
		else if (level === 3) playLoop('win_loop_3');
		else if (level === 4) playLoop('win_loop_4');
		else playLoop('win_loop_5');
	}

	function playBigWin(level: number) {
		cancelBigWin();
		bigWinStart = fx.bigWin?.start ?? performance.now();
		const tiers = presentationTiers(level);
		if (!tiers.length) return;
		let at = 0;
		tiers.forEach((t, i) => {
			const fire = () => {
				if (i > 0) {
					fadeFamily('win_start_', 0.3);
					stopLoop(`win_loop_${tiers[i - 1].level}` as FileName, 0.3);
				}
				bigWinTier(t.level);
			};
			if (at <= 0) fire();
			else bigWinTimers.push(setTimeout(fire, at * 1000));
			at += t.run;
		});
		const countEnd = at;
		bigWinTimers.push(
			setTimeout(() => {
				for (const l of WIN_LOOPS) stopLoop(l, 0.35);
				record('bigwin:win_end');
				play('win_end');
			}, countEnd * 1000),
		);
		const last = tiers[tiers.length - 1];
		duckMusic(countEnd + last.hold + TIMING.bigWin.end, 0.3);
	}

	// The player skipped the count (stateFx pressBigWinSkip): the count's timers go, the last tier's sting
	// plays if the skip jumped tiers (its plate arrives with it), the count ends (win_end) and the duck is
	// re-set for what is left of the screen (the last tier's hold and the end, winLevelMap bigWinTime).
	let skipHeard = 0;
	$effect(() => {
		const bw = fx.bigWin;
		if (!bw || bw.skippedAt === undefined || bw.skippedAt === skipHeard) return;
		skipHeard = bw.skippedAt;
		const { level, start, skippedAt } = bw;
		untrack(() => {
			for (const t of bigWinTimers) clearTimeout(t);
			bigWinTimers = [];
			const tiers = presentationTiers(level);
			const last = tiers[tiers.length - 1];
			let at = 0;
			let sounding = 0;
			tiers.forEach((t, i) => {
				if ((skippedAt - start) / 1000 >= at) sounding = i;
				at += t.run;
			});
			const jumped = sounding < tiers.length - 1;
			for (const l of WIN_LOOPS) stopLoop(l, jumped ? 0.15 : 0.35);
			if (jumped) {
				fadeFamily('win_start_', 0.15);
				bigWinSting(last.level);
			}
			record(`bigwin:skip:${jumped ? `to_${last.level}` : 'same'}`);
			const end = () => {
				record('bigwin:win_end');
				play('win_end');
			};
			if (jumped) bigWinTimers.push(setTimeout(end, 350));
			else end();
			duckMusic(last.hold + TIMING.bigWin.end, 0.3);
		});
	});

	// the screen closing (or anything clearing it) ends the count's sounds
	$effect(() => {
		const bw = fx.bigWin;
		if (!bw && bigWinTimers.length) {
			for (const t of bigWinTimers) clearTimeout(t);
			bigWinTimers = [];
			for (const l of WIN_LOOPS) stopLoop(l, 0.4);
		} else if (bw && bigWinStart && bw.start !== bigWinStart && bigWinTimers.length) {
			cancelBigWin();
		}
	});

	// ─── the CONGRATULATIONS panel: entrance, wait loop, exit ───
	let panelStart = 0;
	let panelTimer: ReturnType<typeof setTimeout> | null = null;
	let panelOutPlayed = 0;

	function startPanel(kind: 'entry' | 'settlement') {
		if (kind === 'entry') play('panel_bonus_in');
		else play('panel_settle_in');
		panelStart = fx.panel?.start ?? performance.now();
		duckMusic(PANEL_IN_S[kind] + 2.5, 0.4);
		if (panelTimer) clearTimeout(panelTimer);
		panelTimer = setTimeout(() => {
			panelTimer = null;
			if (fx.panel && fx.panel.start === panelStart && fx.panel.outAt === null) playLoop('panel_loop');
		}, PANEL_IN_S[kind] * 1000);
	}

	$effect(() => {
		const p = fx.panel;
		const leaving = !p || p.outAt !== null;
		if (!leaving || !panelStart) return;
		if (panelTimer) {
			clearTimeout(panelTimer);
			panelTimer = null;
		}
		stopLoop('panel_loop', 0.2);
		if (p && p.start === panelStart && panelOutPlayed !== panelStart) {
			panelOutPlayed = panelStart;
			fadeFamily('panel_bonus_in', 0.6);
			play('panel_out');
		}
	});

	// ─── the two-dynamite tease: from the second dynamite until the teased reels have stopped ───
	$effect(() => {
		if (stateGame.teaseReels.length === 0) stopLoop('tease_loop', 0.3);
	});

	// The score goes under water while the reels tease (Bounty Blade's anticipation duck, polish 12-04): a
	// lowpass on the MUSIC bus only closes to 150 Hz over 0.7 s and opens in 0.3 s (closing slowly is the
	// tension arriving, opening fast the release). The fuse bed (tease_loop) is an effect and stays full.
	// Keyed on the tease as it shows - from the second dynamite's impact (with the fuse bed) until the last
	// teased reel's impact - not on teaseReels alone, which is set as the spin starts and would give the tease
	// away. (symbolWin teaseLive waits for the reels' bounce to end: 0.25 s behind the sound.)
	const LOWPASS_CLOSED_HZ = 150;
	const LOWPASS_OPEN_HZ = 20000;
	const LOWPASS_CLOSE_S = 0.7;
	const LOWPASS_OPEN_S = 0.3;
	function rampLowpass(hz: number, seconds: number) {
		const ctx = audioCtx;
		if (!ctx || !musicFilter) return;
		const f = musicFilter.frequency;
		f.cancelScheduledValues(ctx.currentTime);
		f.setValueAtTime(Math.max(40, f.value), ctx.currentTime);
		// exponential: a cutoff is heard on a log scale
		f.exponentialRampToValueAtTime(hz, ctx.currentTime + seconds);
	}
	const teasing = $derived.by(() => {
		const tease = stateGame.teaseReels;
		if (!tease.length) return false;
		for (let r = 0; r < tease[0]; r++) if (stateGame.board[r]?.reelState.motion === 'spinning') return false;
		return tease.some((r) => stateGame.board[r]?.reelState.motion === 'spinning');
	});
	let lowpassClosed = false;
	$effect(() => {
		const live = teasing;
		untrack(() => {
			if (live === lowpassClosed) return;
			lowpassClosed = live;
			record(live ? 'lowpass:close' : 'lowpass:open');
			if (live) rampLowpass(LOWPASS_CLOSED_HZ, LOWPASS_CLOSE_S);
			else rampLowpass(LOWPASS_OPEN_HZ, LOWPASS_OPEN_S);
		});
	});
	if (import.meta.env.DEV) {
		const w = window as unknown as { __TT_LOWPASS__?: () => number | null; __TT_LOOPS__?: () => string[] };
		w.__TT_LOWPASS__ = () => musicFilter?.frequency.value ?? null;
		w.__TT_LOOPS__ = () => [...Object.keys(loopNodes), ...[...loopPending].map((n) => `pending:${n}`)];
	}

	// ─── coins: one sound per coin, when its fly lands ───
	let lastFlyId = 0;
	/** the flies a handler created just before this cue (they start now or later) */
	function newFlies(keys: string[]) {
		const now = performance.now();
		const out = fx.flies.filter((f) => f.id > lastFlyId && f.start >= now - 30 && keys.includes(f.key));
		for (const f of fx.flies) lastFlyId = Math.max(lastFlyId, f.id);
		return out.sort((a, b) => a.end - b.end);
	}
	const COIN_KEYS = ['ttLoBRONZE', 'ttLoSILVER', 'ttLoGOLD'];
	const LAND_TAKES = ['coin_land_a', 'coin_land_b', 'coin_land_c'] as const;
	const IN_TAKES = ['coin_in_a', 'coin_in_b', 'coin_in_c'] as const;
	let takeIndex = 0;

	function coinsLanding(kind: 'land' | 'in', keys = COIN_KEYS) {
		const flies = newFlies(keys);
		const now = performance.now();
		flies.forEach((f, i) => {
			const take = (kind === 'land' ? LAND_TAKES : IN_TAKES)[takeIndex++ % 3];
			const step = COIN_STEPS[Math.min(COIN_STEPS.length - 1, i)];
			play(take, { rate: semis(step), delay: Math.max(0, (f.end - now) / 1000), retrigger: false });
		});
		return flies;
	}

	// ─── the cues ───
	let lastReelStopAt = -Infinity;
	let lastDynamiteAt = -Infinity;
	let lastHoverAt = -Infinity;

	function onCue(name: string) {
		record(name);
		const file = CUES[name];
		if (!file) {
			if (import.meta.env.DEV) console.warn(`Sound: no file for cue "${name}"`);
			return;
		}
		const now = performance.now();
		if (name.startsWith('reel_stop_')) {
			// turbo lands all five reels on one frame: one stop, not five stacked
			if (now - lastReelStopAt < 60) return;
			lastReelStopAt = now;
			play(file);
			return;
		}
		if (name.startsWith('dynamite_land_')) {
			// two or three landing together (turbo): the highest one only
			if (now - lastDynamiteAt < 60) fadeFamily('dynamite_land_', 0.02);
			lastDynamiteAt = now;
			play(file);
			if (name !== 'dynamite_land_1' && stateGame.teaseReels.length) playLoop('tease_loop');
			return;
		}
		if (name.startsWith('big_win_')) {
			playBigWin(Number(name.slice('big_win_'.length)));
			return;
		}
		switch (name) {
			case 'sack_land':
				if (stateGame.gameType === 'freegame' || stateGame.scene === 'freegame') play('sack_land_bonus');
				else play('sack_land');
				return;
			case 'upper_stop': {
				play('upper_stop');
				const names = stateGame.bonus.upper.map((c) => c.name);
				if (names.includes('TELLER')) play('upper_good_teller');
				else if (names.includes('KEY')) play('upper_good_key');
				else if (names.includes('POT')) play('upper_good_sack');
				return;
			}
			case 'coin_drop':
				// blank coins stopping in their cells
				play('coin_drop');
				return;
			case 'coin_give':
				// each multiplier reaching its coin: a land take, rising coin by coin
				coinsLanding('land', ['ttFxSparkle']);
				return;
			case 'sack_collect': {
				play('sack_collect');
				const flies = coinsLanding('in');
				const lastEnd = flies.length ? flies[flies.length - 1].end : now;
				// the sack shows its value potCollect + potWait after the last coin is in (bonusCollect)
				const showAt = lastEnd + (TIMING.bonus.potCollect + TIMING.bonus.potWait) * 1000;
				play('sack_cinch', { delay: Math.max(0, (showAt - now) / 1000), retrigger: false });
				return;
			}
			case 'teller_collect':
				play('teller_collect');
				coinsLanding('in');
				return;
			case 'vault_collect':
				play('vault_collect');
				coinsLanding('in');
				return;
			case 'panel_bonus_in':
				startPanel('entry');
				return;
			case 'panel_settle_in':
				startPanel('settlement');
				return;
			case 'bonus_trigger':
				play('bonus_trigger');
				duckMusic(3.3, 0.45);
				return;
			case 'max_win':
				play('max_win');
				duckMusic(2.4, 0.3);
				return;
			case 'spark_hit':
				stopLoop('tease_loop', 0.15);
				play('spark_hit');
				return;
			default:
				play(file);
		}
	}

	context.eventEmitter.subscribeOnMount({
		soundOnce: ({ name }) => onCue(name),
		soundLoop: ({ name }) => {
			record(`loop:${name}`);
			if (name in FILES) playLoop(name as FileName);
		},
		soundStop: ({ name }) => {
			record(`stop:${name}`);
			if (name in FILES) stopLoop(name as FileName);
		},
		soundMusic: ({ name }) => {
			record(`music:${name}`);
			if (name === 'bgm_base') playBgm('base');
			else if (name === 'bgm_bonus') playBgm('bonus');
		},
		soundUiHover: () => {
			const now = performance.now();
			if (now - lastHoverAt < 40) return;
			lastHoverAt = now;
			onCue('ui_hover');
		},
		soundPressGeneral: () => onCue('ui_press'),
		soundPressBet: () => onCue('ui_press_spin'),
	});

	onMount(() => {
		for (const name of UNLOCK_EVENTS) window.addEventListener(name, unlockAudio, true);
		const ctx = getAudioCtx();
		if (ctx) {
			ensureSfxBus(ctx);
			ensureMusicBus(ctx);
		}
		preload();
		mounted = true; // the music effects start the scene's score from here

		return () => {
			mounted = false;
			stopUnlock();
			stopBgm(0.1);
			cancelBigWin();
			if (panelTimer) clearTimeout(panelTimer);
			for (const v of voices) {
				try {
					v.src.stop();
				} catch {
					// already stopped
				}
			}
			voices.clear();
			for (const name of Object.keys(elements) as FileName[]) {
				const audio = elements[name];
				if (audio) {
					audio.pause();
					audio.src = '';
					delete elements[name];
				}
			}
			for (const name of Object.keys(loopNodes) as FileName[]) stopLoop(name, 0.05);
			audioCtx?.close().catch(() => {});
			audioCtx = null;
			outLimiter = null;
			sfxBus = null;
			musicBus = null;
			duckGain = null;
		};
	});
</script>
