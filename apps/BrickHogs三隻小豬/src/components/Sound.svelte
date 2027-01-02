<script lang="ts" module>
	import { sound, type MusicName, type SoundEffectName, type SoundName } from '../game/sound';
	import { BASE_BPM, musicClock } from '../game/musicClock';
	import type { HeroId } from '../game/featureRules';

	/** moments the pig calls out at: a grunt or a squeal, no words */
	export type CrewDialogue = 'pick' | 'act' | 'sigh' | 'feature' | 'win' | 'cheer';

	export type EmitterEventSound =
		| { type: 'soundMusic'; name: MusicName }
		| { type: 'soundOnce'; name: SoundEffectName; forcePlay?: boolean; delay?: number; act?: boolean }
		| { type: 'soundLoop'; name: SoundEffectName }
		| { type: 'soundStop'; name: SoundName }
		| { type: 'soundFade'; name: SoundName; from: number; to: number; duration: number }
		| { type: 'soundFreeGameBell' }
		// the page turns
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
		// a cue by file name, on the timeline beat that owns it (HouseStage, WinLines, CrewFigure)
		// `act`: it belongs to what is on the board now and goes with it (soundActsStop)
		| { type: 'soundCue'; name: SfxName; volume?: number; delay?: number; rate?: number; act?: boolean }
		| { type: 'soundActsStop' }
		// the reels' ratchet in the music's eighths, thinner with every reel that stops; 0 stops it
		| { type: 'soundReelBed'; level: number }
		// the riser of a teased reel, ending at `at` (performance.now())
		| { type: 'soundTeaseRise'; at: number }
		// a screen with music of its own (Win, FreeSpinOutro): the track goes on unheard until the next soundMusic
		| { type: 'soundMusicHush' };

	// Brick Hogs's cues (the sound order sheet)
	export type SfxName =
		| 'act_basket'
		| 'act_bellows'
		| 'act_cock'
		| 'act_lantern'
		| 'act_leaf'
		| 'act_mushroom'
		| 'act_nut'
		| 'act_pot'
		| 'arm_building'
		| 'arm_tracks'
		| 'board_number'
		| 'brick_hold'
		| 'btn'
		| 'build_brick'
		| 'build_straw'
		| 'build_wood'
		| 'buy_confirm'
		| 'coin_loop'
		| 'count_tick'
		| 'crew_cloth'
		| 'crew_snap'
		| 'doors'
		| 'drop_iron'
		| 'drop_soft'
		| 'drop_wood'
		| 'fall_straw'
		| 'fall_wood'
		| 'feature_bell'
		| 'haul'
		| 'house_creak'
		| 'land_note'
		| 'line_fly'
		| 'line_hit'
		| 'line_win'
		| 'name_hit'
		| 'name_stamp'
		| 'plate_pop'
		| 'preview'
		| 'preview_big'
		| 'reel_1'
		| 'reel_2'
		| 'reel_3'
		| 'reel_4'
		| 'reel_5'
		| 'reel_bed'
		| 'reel_heavy'
		| 'rung_up'
		| 'scatter_1'
		| 'scatter_2'
		| 'scatter_3'
		| 'scatter_4'
		| 'scatter_5'
		| 'sky_blast'
		| 'spin'
		| 'stab'
		| 'tease_loop'
		| 'tease_rise'
		| 'trigger'
		| 'trigger_big'
		| 'win_big'
		| 'win_max'
		| 'win_mega'
		| 'win_super'
		| 'wolf_blow'
		| 'wolf_huff'
		| 'wolf_inhale'
		| 'wolf_laugh'
		| 'yank';
</script>

<script lang="ts">
	import { onMount } from 'svelte';

	import { waitForTimeout } from 'utils-shared/wait';
	import { SECOND } from 'constants-shared/time';
	import { stateBet, stateSoundDerived } from 'state-shared';
	import { base } from '$app/paths';

	import { getContext } from '../game/context';

	const context = getContext();

	// Brick Hogs's sounds play through Web Audio, with HTML5 Audio as the fallback. The howler sprite (sounds.json) is a
	// silent stand-in: a name missing here plays nothing (design/check_sounds.mjs fails the build on such a name).
	const SFX_FILES: Record<SfxName, string> = {
		act_basket: 'brick_hogs/sfx/act_basket.wav',
		act_bellows: 'brick_hogs/sfx/act_bellows.wav',
		act_cock: 'brick_hogs/sfx/act_cock.wav',
		act_lantern: 'brick_hogs/sfx/act_lantern.wav',
		act_leaf: 'brick_hogs/sfx/act_leaf.wav',
		act_mushroom: 'brick_hogs/sfx/act_mushroom.wav',
		act_nut: 'brick_hogs/sfx/act_nut.wav',
		act_pot: 'brick_hogs/sfx/act_pot.wav',
		arm_building: 'brick_hogs/sfx/arm_building.wav',
		arm_tracks: 'brick_hogs/sfx/arm_tracks.wav',
		board_number: 'brick_hogs/sfx/board_number.m4a',
		brick_hold: 'brick_hogs/sfx/brick_hold.wav',
		btn: 'brick_hogs/sfx/btn.wav',
		build_brick: 'brick_hogs/sfx/build_brick.wav',
		build_straw: 'brick_hogs/sfx/build_straw.wav',
		build_wood: 'brick_hogs/sfx/build_wood.wav',
		buy_confirm: 'brick_hogs/sfx/buy_confirm.m4a',
		coin_loop: 'brick_hogs/sfx/coin_loop.wav',
		count_tick: 'brick_hogs/sfx/count_tick.wav',
		crew_cloth: 'brick_hogs/sfx/crew_cloth.wav',
		crew_snap: 'brick_hogs/sfx/crew_snap.wav',
		doors: 'brick_hogs/sfx/doors.wav',
		drop_iron: 'brick_hogs/sfx/drop_iron.wav',
		drop_soft: 'brick_hogs/sfx/drop_soft.wav',
		drop_wood: 'brick_hogs/sfx/drop_wood.wav',
		fall_straw: 'brick_hogs/sfx/fall_straw.wav',
		fall_wood: 'brick_hogs/sfx/fall_wood.wav',
		feature_bell: 'brick_hogs/sfx/feature_bell.m4a',
		haul: 'brick_hogs/sfx/haul.m4a',
		house_creak: 'brick_hogs/sfx/house_creak.wav',
		land_note: 'brick_hogs/sfx/land_note.wav',
		line_fly: 'brick_hogs/sfx/line_fly.wav',
		line_hit: 'brick_hogs/sfx/line_hit.wav',
		line_win: 'brick_hogs/sfx/line_win.wav',
		name_hit: 'brick_hogs/sfx/name_hit.m4a',
		name_stamp: 'brick_hogs/sfx/name_stamp.wav',
		plate_pop: 'brick_hogs/sfx/plate_pop.wav',
		preview: 'brick_hogs/sfx/preview.m4a',
		preview_big: 'brick_hogs/sfx/preview_big.m4a',
		reel_1: 'brick_hogs/sfx/reel_1.wav',
		reel_2: 'brick_hogs/sfx/reel_2.wav',
		reel_3: 'brick_hogs/sfx/reel_3.wav',
		reel_4: 'brick_hogs/sfx/reel_4.wav',
		reel_5: 'brick_hogs/sfx/reel_5.wav',
		reel_bed: 'brick_hogs/sfx/reel_bed.wav',
		reel_heavy: 'brick_hogs/sfx/reel_heavy.wav',
		rung_up: 'brick_hogs/sfx/rung_up.wav',
		scatter_1: 'brick_hogs/sfx/scatter_1.wav',
		scatter_2: 'brick_hogs/sfx/scatter_2.wav',
		scatter_3: 'brick_hogs/sfx/scatter_3.wav',
		scatter_4: 'brick_hogs/sfx/scatter_4.wav',
		scatter_5: 'brick_hogs/sfx/scatter_5.wav',
		sky_blast: 'brick_hogs/sfx/sky_blast.wav',
		spin: 'brick_hogs/sfx/spin.wav',
		stab: 'brick_hogs/sfx/stab.wav',
		tease_loop: 'brick_hogs/sfx/tease_loop.wav',
		tease_rise: 'brick_hogs/sfx/tease_rise.m4a',
		trigger: 'brick_hogs/sfx/trigger.m4a',
		trigger_big: 'brick_hogs/sfx/trigger_big.m4a',
		win_big: 'brick_hogs/sfx/win_big.m4a',
		win_max: 'brick_hogs/sfx/win_max.m4a',
		win_mega: 'brick_hogs/sfx/win_mega.m4a',
		win_super: 'brick_hogs/sfx/win_super.m4a',
		wolf_blow: 'brick_hogs/sfx/wolf_blow.wav',
		wolf_huff: 'brick_hogs/sfx/wolf_huff.wav',
		wolf_inhale: 'brick_hogs/sfx/wolf_inhale.wav',
		wolf_laugh: 'brick_hogs/sfx/wolf_laugh.wav',
		yank: 'brick_hogs/sfx/yank.wav',
	};

	// Broadcast names → this set. `rate` is playbackRate.
	const SPRITE_TO_SFX: Partial<Record<SoundEffectName, { name: SfxName; volume?: number; rate?: number }>> = {
		sfx_btn_general: { name: 'btn', volume: 0.7 },
		sfx_btn_spin: { name: 'spin', volume: 0.85 },
		// reel stops: a click one notch higher each reel (playReelStop picks reel_N)
		sfx_reel_stop: { name: 'reel_1', volume: 0.85, rate: 1 },
		sfx_reel_stop_tease: { name: 'reel_heavy', volume: 0.95, rate: 1 },
		sfx_multiplier_landing: { name: 'name_stamp', volume: 0.7 },
		// three story books down: the call, then the feature coming in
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
		limiter.connect(ctx.destination);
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
	const cueLog: { name: string; rate: number; at: number; beat: number | null; bpm: number; volume: number }[] = [];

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
		if (musicPump) {
			const now = musicPump.context.currentTime;
			musicPump.gain.cancelScheduledValues(now);
			musicPump.gain.setTargetAtTime(1, now, 0.05);
		}
	};

	/** made of roots and fifths on A: they sound in the key of the music that is playing */
	const KEYED: ReadonlySet<SfxName> = new Set<SfxName>(['land_note', 'line_hit', 'plate_pop', 'stab', 'board_number', 'rung_up']);

	function playSfx(name: SfxName, volumeScale = 1, rate = 1, delaySeconds = 0, act = false, from = 0) {
		if (KEYED.has(name)) rate *= musicClock.keyRate();
		const ctx = ensureAudioContext();
		if (REELSTOP_DEBUG) {
			const at = performance.now() + delaySeconds * 1000;
			cueLog.push({ name, rate, at, beat: musicClock.beatsAt(at), bpm: 60000 / musicClock.beatMs(), volume: volumeScale });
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
			source.start(ctx.currentTime + delaySeconds, from);
			if (stateSoundDerived.volumeSoundEffect() > 0) pump(name, delaySeconds, volumeScale);
			return;
		}
		if (delaySeconds > 0) {
			window.setTimeout(() => playSfxElement(name, volumeScale, rate), delaySeconds * 1000);
		} else {
			playSfxElement(name, volumeScale, rate);
		}
	}

	// ── the pigs ──
	// <pig>_<line>_<n>.m4a, fetched when a pig first speaks. One voice at a time, and never the same take twice running.
	// no takes recorded yet (audio order sheet): a count of 0 stays silent
	const NONE = { dozy: 0, quill: 0, mason: 0 };
	const VOICE_TAKES: Record<CrewDialogue, Record<HeroId, number>> = { pick: NONE, act: NONE, sigh: NONE, feature: NONE, win: NONE, cheer: NONE };
	const VOICE_VOLUME = 0.75;
	const voiceBuffers = new Map<string, Promise<AudioBuffer | null>>();
	const lastTake = new Map<string, number>();
	let voice: { source: AudioBufferSourceNode; gain: GainNode } | null = null;
	let voiceSeq = 0;
	const voiceBuffer = (ctx: AudioContext, id: string) => {
		let found = voiceBuffers.get(id);
		if (!found) {
			found = fetch(`${base}/assets/audio/brick_hogs/voice/${id}.m4a`)
				.then((response) => response.arrayBuffer())
				.then((data) => ctx.decodeAudioData(data))
				.catch(() => null);
			voiceBuffers.set(id, found);
		}
		return found;
	};
	async function playVoice(hero: HeroId, line: CrewDialogue) {
		const ctx = ensureAudioContext();
		const takes = VOICE_TAKES[line][hero];
		if (!ctx || !takes) return;
		const key = `${hero}_${line}`;
		const last = lastTake.get(key) ?? 0;
		const take = takes === 1 ? 1 : last ? ((last + Math.floor(Math.random() * (takes - 1))) % takes) + 1 : 1 + Math.floor(Math.random() * takes);
		lastTake.set(key, take);
		const seq = ++voiceSeq;
		const asked = performance.now();
		const buffer = await voiceBuffer(ctx, `${key}_${take}`);
		// a file that came too late belongs to a moment that has passed
		if (!buffer || seq !== voiceSeq || performance.now() - asked > 400) return;
		if (voice) {
			voice.gain.gain.setTargetAtTime(0, ctx.currentTime, 0.02);
			voice.source.stop(ctx.currentTime + 0.1);
		}
		const gain = ctx.createGain();
		gain.gain.value = sfxVolume(VOICE_VOLUME);
		gain.connect(busOf(ctx));
		const source = ctx.createBufferSource();
		source.buffer = buffer;
		source.connect(gain);
		const mine = { source, gain };
		voice = mine;
		if (REELSTOP_DEBUG) cueLog.push({ name: `voice/${key}_${take}`, rate: 1, at: performance.now(), beat: null, bpm: 0, volume: VOICE_VOLUME });
		source.onended = () => {
			source.disconnect();
			gain.disconnect();
			if (voice === mine) voice = null;
		};
		source.start();
	}

	// Stops on their beats pass straight through: an eighth apart, in Turbo a
	// thirty-second (52 ms at 144 bpm). A quick-stop can deliver several stop callbacks
	// in one frame; those are laid 50 ms apart on the audio clock so five clicks cannot
	// collapse into one impact. The queue expires by itself between spins.
	const REEL_STOP_MIN_GAP = 0.05;
	let nextReelStopTime = 0;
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
		const when = Math.max(ctx.currentTime + delay, nextReelStopTime);
		nextReelStopTime = when + REEL_STOP_MIN_GAP;
		playSfx(name, volume, rate, when - ctx.currentTime);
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
	/** `beats`: the loop is that many beats of the base music long; it runs at the playing tempo and joins at its place in the bar */
	function playLoop(name: SfxName, volumeScale = 1, rate = 1, fadeIn = 0, beats = 0) {
		if (beats) rate *= musicClock.rate();
		const ctx = ensureAudioContext();
		const buffer = sfxBuffers[name];
		if (ctx && buffer) {
			const running = sfxLoops[name];
			if (running) {
				running.scale = volumeScale;
				running.gain.gain.value = sfxVolume(volumeScale);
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
			source.start(0, beats ? (musicClock.phase(beats) * rate) % buffer.duration : 0);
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
	// After the volume: the music dips under a hit and swings back, so the hits carry the rhythm. [down to, seconds held]
	let musicPump: GainNode | null = null;
	const PUMP: Partial<Record<SfxName, readonly [number, number]>> = {
		reel_1: [0.62, 0.07], reel_2: [0.68, 0.06], reel_3: [0.62, 0.07], reel_4: [0.68, 0.06], reel_5: [0.42, 0.16], reel_heavy: [0.35, 0.22],
		build_brick: [0.6, 0.12], wolf_blow: [0.25, 0.6], fall_wood: [0.5, 0.15], trigger: [0.4, 0.3],
		stab: [0.6, 0.08], board_number: [0.4, 0.3], rung_up: [0.6, 0.3],
	};
	const pump = (name: SfxName, delaySeconds: number, volume: number) => {
		const dip = PUMP[name];
		if (!dip || !musicPump || volume < 0.2) return;
		const at = musicPump.context.currentTime + delaySeconds;
		musicPump.gain.setTargetAtTime(dip[0], at, 0.008);
		musicPump.gain.setTargetAtTime(1, at + dip[1], 0.09);
	};
	let filteredElement: HTMLAudioElement | null = null;
	/** a screen has its own music (soundMusicHush) */
	let hushed = false;
	const isRouted = (element: HTMLAudioElement | null) => !!element && element === filteredElement && !!musicGain;
	const applyMusicVolume = (transition = 0) => {
		const vol = hushed ? 0 : stateSoundDerived.volumeMusic();
		if (musicGain && audioContext) {
			const now = audioContext.currentTime;
			musicGain.gain.cancelScheduledValues(now);
			if (transition > 0) musicGain.gain.setTargetAtTime(vol, now, transition);
			else musicGain.gain.setValueAtTime(vol, now);
		}
		if (bgmAudio) bgmAudio.volume = isRouted(bgmAudio) ? 1 : vol;
	};

	const ensureMusicBus = () => {
		const ctx = ensureAudioContext();
		if (ctx && !musicFilter) {
			musicFilter = ctx.createBiquadFilter();
			musicFilter.type = 'lowpass';
			musicFilter.frequency.value = OPEN_HZ;
			musicGain = ctx.createGain();
			musicGain.gain.value = stateSoundDerived.volumeMusic();
			musicFilter.connect(musicGain);
			musicPump = ctx.createGain();
			musicGain.connect(musicPump);
			musicPump.connect(ctx.destination);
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

	// ─── BGM: the files play as HTML5 Audio ───
	let bgmAudio: HTMLAudioElement | null = null;
	// base game, STRAW NIGHT, BRICK NIGHT and WOLF MOON
	const BGM_FILES = {
		base: 'brick_hogs/bgm_base.m4a',
		freespin: 'brick_hogs/bgm_night.m4a',
		super: 'brick_hogs/bgm_moon.m4a',
	} as const;
	type Bgm = keyof typeof BGM_FILES;
	let currentBgm: Bgm | null = null;

	function playBgm(type: Bgm) {
		if (currentBgm === type && bgmAudio && !bgmAudio.paused) return;
		startBgm(type);
	}

	function startBgm(type: Bgm) {
		if (bgmAudio) {
			bgmAudio.pause();
			bgmAudio = null;
		}
		currentBgm = type;
		bgmAudio = new Audio(`${base}/assets/audio/${BGM_FILES[type]}`);
		routeThroughFilter(bgmAudio);
		bgmAudio.loop = true;
		applyMusicVolume();
		bgmAudio.play().catch(() => {});
		// 12-12: the win presentation and the heroes' hits read the beat off what plays (game/musicClock.ts)
		musicClock.set(bgmAudio, type);
	}

	function stopBgm() {
		if (bgmAudio) {
			bgmAudio.pause();
			bgmAudio = null;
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
	// down) during a tease or a big win left tease_loop and coin_loop
	// playing at the old level until they stopped — Engine guideline 107 wants
	// every sound to follow the setting immediately. No ramp: a mute is a mute.
	$effect(() => {
		const vol = stateSoundDerived.volumeSoundEffect();
		if (voice) voice.gain.gain.value = Math.min(1, vol * VOICE_VOLUME);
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
				playSfx(betModeKey === 'WOLF_TRACKS' ? 'arm_tracks' : betModeKey === 'BUILDING_DAY' ? 'arm_building' : 'buy_confirm', 0.8);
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
				playBgm(context.stateGame.bonusType === 'FG' ? 'freespin' : 'super');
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
		soundCrewDialogue: ({ hero, line }) => playVoice(hero, line),
		soundCue: ({ name, volume, delay, rate, act }) => playSfx(name, volume ?? 1, rate ?? 1, delay ?? 0, act),
		soundActsStop: () => {
			stopActs();
			reelsStarted = true;
		},
		soundReelBed: ({ level }) => {

			if (level > 0) playLoop('reel_bed', 0.5 * level, 1, 0.25, 2);
			else stopSfx('reel_bed');
		},
		soundTeaseRise: ({ at }) => {
			const buffer = sfxBuffers.tease_rise;
			if (!buffer) return;
			// a bar long with its last moment on the stop: a Turbo tease joins it half way
			const rate = musicClock.rate();
			const left = (at - performance.now()) / 1000;
			const length = (4 * 60) / BASE_BPM / rate;
			playSfx('tease_rise', 0.6, rate, Math.max(0, left - length), true, Math.max(0, length - left) * rate);
		},
		soundFreeGameBell: () => playSfx('feature_bell'),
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
