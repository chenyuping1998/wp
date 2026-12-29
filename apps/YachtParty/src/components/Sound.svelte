<script lang="ts">
	/**
	 * Ahoy Sweetheart's sound (the game's SPEC §5 and EVENTS.md). Every file is a recording edit made by
	 * the game's audio build (outside this repo): playing cards and chips, champagne flutes and porcelain,
	 * the harbour's water, gulls and a ship's bell, a canvas cloth's snap and a rainstick for the cork
	 * and its fizz, drums and cymbals for the fireworks, breaking dishes for the champagne tower, and a
	 * small band (flute, cello, muted trumpet, trombone, piano, glockenspiel, brushes) for three loops:
	 * a bossa nova on the quay (F, 132 bpm), a samba-tinged sail-out for the FREE GAME (D, 120) and a
	 * cha-cha in the lounge for the BONUS (A minor, 112). File levels carry the mix, so every one-shot
	 * plays at 1.
	 *
	 * The book handlers name each moment with a cue (soundOnce). What a cue does not carry is read from
	 * the game's own state here, never changed by it:
	 *   - the big win's tiers: big_win_N names the final level; each tier's start plays at its
	 *     threshold (winLevelMap.winTiers run) over that tier's count loop, and win_end where the count
	 *     lands (a tap / Space skip lands it at once, with the last tier's sting if the skip jumped tiers);
	 *   - the CONGRATULATIONS panel: its entrance, then a loop while it waits, its exit when
	 *     fx.panel.outAt is set (START / BACK cut the wait);
	 *   - the scatters: the letter (S1) and the invitation (S2) each count their own landings
	 *     (letter_land_N / invite_land_N); for as long as the tease shows (symbolWin.svelte.ts teaseLive: a
	 *     base spin's or a respin board's teased reels) a tease bed plays and the music goes under a
	 *     lowpass (150 Hz);
	 *   - music: bgm_base on the quay, bgm_fg / bgm_bonus in the feature stateGame.feature holds, each
	 *     with its ambience bed; out under a transition, ducked under the big win and the panels.
	 *
	 * Web Audio: every file decoded once into an AudioBuffer, played through a gain on the effects bus
	 * (its gain IS the effects setting, live - mute works on iOS); music on its own bus (gain -> duck ->
	 * tease lowpass); one limiter before the speakers as a safety net for pile-ups. A file that fails to
	 * decode falls back to an <audio>.
	 *
	 * Dev: window.__TT_CUES__ records { name, t } for every cue, and an unknown cue name warns in the
	 * console (design/check_audio.mjs fails the build on one it can see).
	 */
	import { onMount, untrack } from 'svelte';

	import { stateSoundDerived } from 'state-shared';
	import { base } from '$app/paths';

	import { getContext } from '../game/context';
	import { fx, heartbeatClock } from '../game/stateFx.svelte';
	import { presentationTiers } from '../game/winLevelMap';
	import { TIMING } from '../game/refTiming';
	import { teaseLive } from '../game/symbolWin.svelte';

	const context = getContext();
	const stateGame = context.stateGame;

	// ─── the files (static/assets/audio/) ───
	const FILES = {
		ui_hover: 'yacht/ui_hover.wav',
		ui_press: 'yacht/ui_press.wav',
		ui_press_spin: 'yacht/ui_press_spin.wav',
		reel_stop_1: 'yacht/reel_stop_1.m4a',
		reel_stop_2: 'yacht/reel_stop_2.m4a',
		reel_stop_3: 'yacht/reel_stop_3.m4a',
		reel_stop_4: 'yacht/reel_stop_4.m4a',
		reel_stop_5: 'yacht/reel_stop_5.m4a',
		letter_land_1: 'yacht/letter_land_1.m4a',
		letter_land_2: 'yacht/letter_land_2.m4a',
		letter_land_3: 'yacht/letter_land_3.m4a',
		invite_land_1: 'yacht/invite_land_1.m4a',
		invite_land_2: 'yacht/invite_land_2.m4a',
		invite_land_3: 'yacht/invite_land_3.m4a',
		tease_loop: 'yacht/tease_loop.m4a',
		host_land: 'yacht/host_land.m4a',
		guest_land: 'yacht/guest_land.m4a',
		scatter_move: 'yacht/scatter_move.m4a',
		card_hook: 'yacht/card_hook.m4a',
		card_fly: 'yacht/card_fly.m4a',
		card_hit: 'yacht/card_hit.m4a',
		line_win: 'yacht/line_win.m4a',
		bonus_trigger: 'yacht/bonus_trigger.m4a',
		panel_bonus_in: 'yacht/panel_bonus_in.m4a',
		panel_settle_in: 'yacht/panel_settle_in.m4a',
		panel_loop: 'yacht/panel_loop.m4a',
		panel_out: 'yacht/panel_out.m4a',
		transition_in: 'yacht/transition_in.m4a',
		transition_out: 'yacht/transition_out.m4a',
		balloons_in: 'yacht/balloons_in.m4a',
		balloon_pop: 'yacht/balloon_pop.m4a',
		balloon_end: 'yacht/balloon_end.m4a',
		retrigger: 'yacht/retrigger.m4a',
		level_up_2: 'yacht/level_up_2.m4a',
		level_up_3: 'yacht/level_up_3.m4a',
		level_up_10: 'yacht/level_up_10.m4a',
		cork_pop: 'yacht/cork_pop.m4a',
		reel_in: 'yacht/reel_in.m4a',
		spotlight: 'yacht/spotlight.m4a',
		fireworks: 'yacht/fireworks.m4a',
		cell_turn: 'yacht/cell_turn.m4a',
		spotlight_hold: 'yacht/spotlight_hold.m4a',
		guest_collect_1: 'yacht/guest_collect_1.m4a',
		guest_collect_2: 'yacht/guest_collect_2.m4a',
		guest_collect_3: 'yacht/guest_collect_3.m4a',
		guest_collect_4: 'yacht/guest_collect_4.m4a',
		collect_multiply: 'yacht/collect_multiply.m4a',
		collect_land: 'yacht/collect_land.m4a',
		respins_reset: 'yacht/respins_reset.m4a',
		bonus_spin: 'yacht/bonus_spin.m4a',
		seat_drop: 'yacht/seat_drop.m4a',
		tower_build: 'yacht/tower_build.m4a',
		tower_pour: 'yacht/tower_pour.m4a',
		tower_fall: 'yacht/tower_fall.m4a',
		booth_collect: 'yacht/booth_collect.m4a',
		bonus_end_flash: 'yacht/bonus_end_flash.m4a',
		max_win: 'yacht/max_win.m4a',
		win_start_2: 'yacht/win_start_2.m4a',
		win_start_3: 'yacht/win_start_3.m4a',
		win_start_4: 'yacht/win_start_4.m4a',
		win_start_5: 'yacht/win_start_5.m4a',
		win_loop_2: 'yacht/win_loop_2.m4a',
		win_loop_3: 'yacht/win_loop_3.m4a',
		win_loop_4: 'yacht/win_loop_4.m4a',
		win_loop_5: 'yacht/win_loop_5.m4a',
		win_end: 'yacht/win_end.m4a',
		// the anticipation beats (2026-12-08): the BONUS's last-spin heartbeat (a loop), the respin track and the
		// slow stop's misses, the plaque floating away, the ladder's dots (a semitone up a dot within its group),
		// the late seat, the level's charge and stamp, and the booth's three cards
		heartbeat_loop: 'yacht/heartbeat_loop.m4a',
		respins_last: 'yacht/respins_last.m4a',
		respin_close: 'yacht/respin_close.m4a',
		tease_miss: 'yacht/tease_miss.m4a',
		plaque_miss: 'yacht/plaque_miss.m4a',
		dot_light_1: 'yacht/dot_light_1.m4a',
		dot_light_2: 'yacht/dot_light_2.m4a',
		dot_light_3: 'yacht/dot_light_3.m4a',
		dot_light_4: 'yacht/dot_light_4.m4a',
		seat_suspense: 'yacht/seat_suspense.m4a',
		level_charge: 'yacht/level_charge.m4a',
		level_stamp: 'yacht/level_stamp.m4a',
		booth_card_1: 'yacht/booth_card_1.m4a',
		booth_card_2: 'yacht/booth_card_2.m4a',
		booth_card_3: 'yacht/booth_card_3.m4a',
	} as const;
	type FileName = keyof typeof FILES;

	// ─── every cue the presentation raises -> the file it plays (design/check_audio.mjs reads this map) ───
	const CUES: Record<string, FileName> = {
		ui_hover: 'ui_hover',
		ui_press: 'ui_press',
		ui_press_spin: 'ui_press_spin',
		reel_stop_1: 'reel_stop_1',
		reel_stop_2: 'reel_stop_2',
		reel_stop_3: 'reel_stop_3',
		reel_stop_4: 'reel_stop_4',
		reel_stop_5: 'reel_stop_5',
		letter_land_1: 'letter_land_1',
		letter_land_2: 'letter_land_2',
		letter_land_3: 'letter_land_3',
		invite_land_1: 'invite_land_1',
		invite_land_2: 'invite_land_2',
		invite_land_3: 'invite_land_3',
		host_land: 'host_land',
		guest_land: 'guest_land',
		scatter_move: 'scatter_move',
		card_hook: 'card_hook',
		card_fly: 'card_fly',
		card_hit: 'card_hit',
		line_win: 'line_win',
		bonus_trigger: 'bonus_trigger',
		panel_bonus_in: 'panel_bonus_in',
		panel_settle_in: 'panel_settle_in',
		transition_in: 'transition_in',
		transition_out: 'transition_out',
		balloons_in: 'balloons_in',
		balloon_pop: 'balloon_pop',
		balloon_end: 'balloon_end',
		retrigger: 'retrigger',
		level_up_2: 'level_up_2',
		level_up_3: 'level_up_3',
		level_up_10: 'level_up_10',
		cork_pop: 'cork_pop',
		reel_in: 'reel_in',
		spotlight: 'spotlight',
		fireworks: 'fireworks',
		cell_turn: 'cell_turn',
		spotlight_hold: 'spotlight_hold',
		guest_collect_1: 'guest_collect_1',
		guest_collect_2: 'guest_collect_2',
		guest_collect_3: 'guest_collect_3',
		guest_collect_4: 'guest_collect_4',
		collect_multiply: 'collect_multiply',
		collect_land: 'collect_land',
		respins_reset: 'respins_reset',
		bonus_spin: 'bonus_spin',
		seat_drop: 'seat_drop',
		tower_build: 'tower_build',
		tower_pour: 'tower_pour',
		tower_fall: 'tower_fall',
		booth_collect: 'booth_collect',
		bonus_end_flash: 'bonus_end_flash',
		max_win: 'max_win',
		// the anticipation beats (2026-12-08: their own files, no longer borrowed)
		respins_last: 'respins_last',
		respin_close: 'respin_close',
		tease_miss: 'tease_miss',
		plaque_miss: 'plaque_miss',
		dot_light_1: 'dot_light_1',
		dot_light_2: 'dot_light_2',
		dot_light_3: 'dot_light_3',
		dot_light_4: 'dot_light_4',
		seat_suspense: 'seat_suspense',
		level_charge: 'level_charge',
		level_stamp: 'level_stamp',
		booth_card_1: 'booth_card_1',
		booth_card_2: 'booth_card_2',
		booth_card_3: 'booth_card_3',
		big_win_2: 'win_start_2',
		big_win_3: 'win_start_3',
		big_win_4: 'win_start_4',
		big_win_5: 'win_start_5',
	};

	// the music: each file carries MUSIC_PAD seconds of its own wrap on both sides and loops
	// [MUSIC_PAD, MUSIC_PAD + loop], so whatever priming the AAC decoder leaves in, the audio either
	// side of the seam is the same music. `loop` MUST equal the build's loop length exactly.
	const MUSIC_PAD = 0.5;
	// ambFile: the scene's sound bed under the score (the quay's water, gulls and rigging; the open sea's wake
	// and wind; the lounge's glasses and porcelain), on the music bus at the file's own level (mastered 20 LU
	// under its score), same MUSIC_PAD wrap, loop AMB_LOOP
	const MUSIC = {
		base: { file: 'yacht/bgm_base.m4a', loop: (32 * 4 * 60) / 132, ambFile: 'yacht/amb_harbour.m4a' },
		fg: { file: 'yacht/bgm_fg.m4a', loop: (24 * 4 * 60) / 120, ambFile: 'yacht/amb_sea.m4a' },
		bonus: { file: 'yacht/bgm_bonus.m4a', loop: (24 * 4 * 60) / 112, ambFile: 'yacht/amb_lounge.m4a' },
	} as const;
	const AMB_LOOP = 42;
	type MusicMode = keyof typeof MUSIC;
	/** the score under the effects (the files are mastered at the effects' level) */
	const MUSIC_GAIN = 0.6;

	// the panel's entrance lengths (the loop takes over after them)
	const PANEL_IN_S: Record<'entry' | 'settlement', number> = { entry: 3.4, settlement: 3.2 };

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
		'host_land', 'guest_land', 'letter_land_1', 'letter_land_2', 'letter_land_3', 'invite_land_1', 'invite_land_2',
		'invite_land_3', 'tease_loop', 'line_win', 'card_hook', 'card_fly', 'card_hit', 'scatter_move',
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
			return performance.now();
		}
		if (loopNodes[name] || loopPending.has(name)) return; // already running: never restart it
		loopPending.add(name);
		const buffer = await load(FILES[name]);
		if (!loopPending.delete(name)) return; // a stop arrived while it decoded
		if (!buffer) {
			playElement(name, gain, 1, true);
			return performance.now();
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
		// when it is heard: a beat keyed to the loop (the RESPINS plate) adds the output's own delay
		return performance.now() + (ctx.outputLatency || ctx.baseLatency || 0) * 1000;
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

	// The score follows the scene, and in a feature the feature it holds (FREE GAME at sea, BONUS in the
	// lounge). A transition takes the old one out as it starts; the new one comes in when the scene swaps
	// under its cover (and again when it ends, in case the scene did not change).
	const sceneMode = (): MusicMode =>
		stateGame.scene !== 'freegame' ? 'base' : stateGame.feature === 'BONUS' ? 'bonus' : 'fg';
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

	// ─── the BONUS's last spin: a heartbeat from its start until its seats have stopped (anticipation B) ───
	// keyed on state, so a settlement, a cap or a resume can never leave it running: RESPINS down to 0 at the
	// round's start (the spin that ends the BONUS unless someone sits down) and the seats still spinning
	const heartbeat = $derived(stateGame.scene === 'freegame' && stateGame.feature === 'BONUS' && stateGame.bonus.respins === 0 && !!fx.bonusSpin);
	let heartbeatOn = false;
	$effect(() => {
		const on = heartbeat;
		untrack(() => {
			if (on === heartbeatOn) return;
			heartbeatOn = on;
			record(on ? 'loop:heartbeat_loop' : 'stop:heartbeat_loop');
			// the coral RESPINS plate beats with it (BonusBoard.svelte reads heartbeatClock)
			if (on)
				void playLoop('heartbeat_loop').then((at) => {
					if (at !== undefined && heartbeatOn) heartbeatClock.at = at;
				});
			else stopLoop('heartbeat_loop', 0.3);
		});
	});

	// ─── the two-scatter tease: from the second of a kind until the teased reels have stopped ───
	$effect(() => {
		if (stateGame.teaseReels.length === 0) stopLoop('tease_loop', 0.3);
	});

	// The score goes under water while the reels tease: a lowpass on the MUSIC bus only closes to 150 Hz
	// over 0.7 s and opens in 0.3 s (closing slowly is the tension arriving, opening fast the release). The
	// tease bed (tease_loop) is an effect and stays full. Keyed on the tease as it shows - from the second
	// scatter's landing (with the bed) until the last teased reel's impact - not on teaseReels alone, which is
	// set as the spin starts and would give the tease away.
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
	// the reel engine's spin and a respin board's own cells alike (symbolWin.svelte.ts teaseLive; 2026-12-07: a
	// respin's tease kept the music open and played no bed, both were keyed on the reel engine only)
	const teasing = $derived(teaseLive(true));
	let lowpassClosed = false;
	$effect(() => {
		const live = teasing;
		untrack(() => {
			if (live === lowpassClosed) return;
			lowpassClosed = live;
			record(live ? 'lowpass:close' : 'lowpass:open');
			if (live) rampLowpass(LOWPASS_CLOSED_HZ, LOWPASS_CLOSE_S);
			else rampLowpass(LOWPASS_OPEN_HZ, LOWPASS_OPEN_S);
			// the tease bed runs while the tease shows (a respin board's tease raises no second-scatter cue to start it)
			// and stops as the last teased reel lands
			record(live ? 'loop:tease_loop' : 'stop:tease_loop');
			if (live) void playLoop('tease_loop');
			else stopLoop('tease_loop', 0.3);
		});
	});
	if (import.meta.env.DEV) {
		const w = window as unknown as {
			__TT_LOWPASS__?: () => number | null;
			__TT_LOOPS__?: () => string[];
			__TT_AUDIO__?: () => { state: string | null; decoded: number; failed: string[]; voices: number; bgm: string | null; amb: boolean };
		};
		w.__TT_LOWPASS__ = () => musicFilter?.frequency.value ?? null;
		w.__TT_LOOPS__ = () => [...Object.keys(loopNodes), ...[...loopPending].map((n) => `pending:${n}`)];
		w.__TT_AUDIO__ = () => ({
			state: audioCtx?.state ?? null,
			decoded: buffers.size,
			failed: [...failed],
			voices: voices.size,
			bgm: bgmNode ? currentBgm : null,
			amb: !!bgmNode?.amb,
		});
	}

	// ─── the cues ───
	let lastReelStopAt = -Infinity;
	const lastScatterAt: Record<string, number> = {};
	let lastHoverAt = -Infinity;
	let lastDotAt = -Infinity;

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
		if (name.startsWith('letter_land_') || name.startsWith('invite_land_')) {
			// two or three of a kind landing together (turbo): the highest one only
			const family = name.slice(0, name.lastIndexOf('_') + 1);
			if (now - (lastScatterAt[family] ?? -Infinity) < 60) fadeFamily(family, 0.02);
			lastScatterAt[family] = now;
			play(file);
			if (!name.endsWith('_1') && stateGame.teaseReels.length) playLoop('tease_loop');
			return;
		}
		if (name.startsWith('dot_light_')) {
			// several hosts on one reel light their dots on one frame: the highest one only
			if (now - lastDotAt < 60) fadeFamily('dot_light_', 0.02);
			lastDotAt = now;
			play(file);
			return;
		}
		if (name.startsWith('big_win_')) {
			playBigWin(Number(name.slice('big_win_'.length)));
			return;
		}
		switch (name) {
			case 'panel_bonus_in':
				startPanel('entry');
				return;
			case 'panel_settle_in':
				startPanel('settlement');
				return;
			case 'bonus_trigger':
				play('bonus_trigger');
				duckMusic(3.2, 0.45);
				return;
			case 'max_win':
				play('max_win');
				duckMusic(3.4, 0.3);
				return;
			case 'card_hit':
				// the card lands the third of a kind: the tease is over
				stopLoop('tease_loop', 0.15);
				play('card_hit');
				return;
			case 'fireworks':
				play('fireworks');
				duckMusic(4.6, 0.5);
				return;
			case 'cork_pop':
				// the cork ends the level's charge (turbo's charge is shorter than its sound)
				fadeFamily('level_charge', 0.04);
				play('cork_pop');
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
		soundDuck: ({ seconds, depth }) => {
			record(`duck:${seconds.toFixed(2)}`);
			duckMusic(seconds, depth);
		},
		soundMusic: ({ name }) => {
			record(`music:${name}`);
			if (name === 'bgm_base') playBgm('base');
			else if (name === 'bgm_fg') playBgm('fg');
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
