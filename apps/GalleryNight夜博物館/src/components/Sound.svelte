<script lang="ts" module>
	import { sound, type MusicName, type SoundEffectName, type SoundName } from '../game/sound';

	export type EmitterEventSound =
		| { type: 'soundMusic'; name: MusicName }
		// delay: seconds on the audio clock (musicClock.untilNext, so it lands on the beat)
		// gain: this one play's own level; stop: a reel landing's place in the board's run (game/reelRhythm.ts)
		| {
				type: 'soundOnce';
				name: SoundEffectName;
				forcePlay?: boolean;
				delay?: number;
				gain?: number;
				/** playback rate of this one play: a note of the sample's own, up or down */
				rate?: number;
				stop?: { accent: 'beat' | 'half' | 'pickup'; climb: number; last: boolean; size: number };
		  }
		| { type: 'soundLoop'; name: SoundEffectName; gain?: number }
		| { type: 'soundStop'; name: SoundName }
		| { type: 'soundFade'; name: SoundName; from: number; to: number; duration: number }
		| { type: 'soundFreeGameBell'; delay?: number }
		// delay: seconds on the audio clock; line: which line of the volley; pace: lines per beat (WinLines)
		| { type: 'soundPayline'; phase: 'hit' | 'multiplier' | 'collect'; delay?: number; line?: number; pace?: number }
		// land: the total gets its own last hit (not when a MAX WIN banner lands with it)
        | { type: 'soundCountUpEnd'; skipped:boolean; land?: boolean }
		| { type: 'soundBigWinBlast' }
		| { type: 'soundFrameBigLand' }
		// The transition sweep. Was 'soundGrenadeBlast' — GoBananas' name for it;
		// 'soundMonkeyExpand' sat beside it and was never broadcast by anything.
		| { type: 'soundNeonZap' }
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
		| { type: 'soundScatterCounterClear' };
</script>

<script lang="ts">
 import sampleLoopWindows from '../game/audioLoopWindows.json';
 import {SampledVoicePool,SFX_HEADROOM,COUNTER_RELEASE_SECONDS,musicDuckFactor,rampGain} from '../game/SampledVoicePool';
 const loopWindows=sampleLoopWindows as Record<string,{start:number;end:number}>;
	import { onMount } from 'svelte';

	import { waitForTimeout } from 'utils-shared/wait';
	import { SECOND } from 'constants-shared/time';
	import { stateBet, stateSoundDerived } from 'state-shared';
	import { base } from '$app/paths';

	import { getContext } from '../game/context';
	import { musicClock, BPM } from '../game/musicClock';
	import { masterBus } from '../game/masterBus';
	import themeInfo from '../game/theme.json';

	const context = getContext();
 let disposed=false;
 const delayedSfx=new Set<ReturnType<typeof setTimeout>>();
 const elementScales=new Map<HTMLAudioElement,number>();

 // Licensed recorded sound set, with a bounded mixer and audio-clock releases.
 // The compatibility sprite is silent; all audible cues use the local samples.
	type CnSfxName =
		| 'btn'
		| 'spin'
		| 'reel_stop'
		| 'reel_stop_block'
		| 'vial_fill'
		| 'scatter_1'
		| 'scatter_2'
		| 'scatter_3'
		| 'scatter_4'
		| 'scatter_5'
		| 'wild_charge'
		| 'wild_release'
		| 'ladder_step'
		| 'plus_spins'
		| 'line_win'
		| 'theme_pay_hit_a'
		| 'theme_pay_hit_b'
		| 'theme_pay_multiplier'
		| 'theme_pay_collect'
		| 'theme_pay_stop'
		| 'feature_bell'
		| 'transition'
		| 'fs_intro'
		| 'fs_outro'
		| 'win_tier_big'
		| 'win_tier_super'
		| 'win_tier_mega'
		| 'win_tier_epic'
		| 'win_tier_max'
		| 'win_cap'
		| 'coin_shimmer'
		| 'reel_tension'
		| 'cast_release'
		| 'cast_impact'
		| 'convert_charge'
		| 'convert_gold'
		| 'convert_seal'
		// 2026-11-28: each game's own Lumina SFX cues (design/add_lumina_sfx.py); a game without one points at an existing file it never plays
		| 'theme_cast'
		| 'theme_exit'
		| 'theme_banner'
		| 'theme_big'
		| 'theme_link'
		// 12-11（使用者：WILD 轉換先給布幕闔上的音效）：真的布料聲（Kenney CC0 cloth＋吊環，design/build_drape_audio.py）
		| 'theme_drape_close'
		| 'theme_drape_open'
		// 12-25: the last reel's own stop, the drum under a merged block, and a block's beats while it spins on
		| 'theme_stop_last'
		| 'theme_stop_slam'
		| 'theme_merge_beat'
		// 12-25: the rest of the cues that carry the beat (design/build_beat_audio.py; sound.ts says what each is for)
		| 'theme_windup'
		| 'theme_ladder_hit'
		| 'theme_plus3'
		| 'theme_tier_hit'
		| 'theme_count_end';

	const CN_SFX_FILES: Record<CnSfxName, string> = {
		btn: 'wild_alchemy/sfx/btn.wav',
		spin: 'wild_alchemy/sfx/spin.wav',
		reel_stop: 'wild_alchemy/sfx/reel_stop.wav',
		reel_stop_block: 'wild_alchemy/sfx/reel_stop_block.wav',
		vial_fill: 'wild_alchemy/sfx/vial_fill.wav',
		scatter_1: 'wild_alchemy/sfx/scatter_1.wav',
		scatter_2: 'wild_alchemy/sfx/scatter_2.wav',
		scatter_3: 'wild_alchemy/sfx/scatter_3.wav',
		scatter_4: 'wild_alchemy/sfx/scatter_4.wav',
		scatter_5: 'wild_alchemy/sfx/scatter_5.wav',
		wild_charge: 'wild_alchemy/sfx/wild_charge.wav',
		wild_release: 'wild_alchemy/sfx/wild_release.wav',
		ladder_step: 'wild_alchemy/sfx/ladder_step.wav',
		plus_spins: 'wild_alchemy/sfx/plus_spins.wav',
		line_win: 'wild_alchemy/sfx/line_win.wav',
		theme_pay_hit_a: 'wild_alchemy/sfx/theme_pay_hit_a.wav',
		theme_pay_hit_b: 'wild_alchemy/sfx/theme_pay_hit_b.wav',
		theme_pay_multiplier: 'wild_alchemy/sfx/theme_pay_multiplier.wav',
		theme_pay_collect: 'wild_alchemy/sfx/theme_pay_collect.wav',
		theme_pay_stop: 'wild_alchemy/sfx/theme_pay_stop.wav',
		feature_bell: 'wild_alchemy/sfx/feature_bell.wav',
		transition: 'wild_alchemy/sfx/transition.m4a',
		fs_intro: 'wild_alchemy/sfx/fs_intro.m4a',
		fs_outro: 'wild_alchemy/sfx/fs_outro.m4a',
		win_tier_big: 'wild_alchemy/sfx/win_tier_big.m4a',
		win_tier_super: 'wild_alchemy/sfx/win_tier_super.m4a',
		win_tier_mega: 'wild_alchemy/sfx/win_tier_mega.m4a',
		win_tier_epic: 'wild_alchemy/sfx/win_tier_epic.m4a',
		win_tier_max: 'wild_alchemy/sfx/win_tier_max.m4a',
		win_cap: 'wild_alchemy/sfx/win_cap.m4a',
		// loops (rendered circularly, seam-checked)
		coin_shimmer: 'wild_alchemy/sfx/coin_shimmer.wav',
		// Spare: Anticipations.svelte is not mounted (this game never teases),
		// but its soundReelTensionStart handler stays wired to a real file.
		reel_tension: 'wild_alchemy/sfx/reel_tension.m4a',
		// the conversion's own cues (Kenney CC0 + theme recordings, build_engine_v3.py)
		cast_release: 'wild_alchemy/sfx/cast_release.wav',
		cast_impact: 'wild_alchemy/sfx/cast_impact.wav',
		convert_charge: 'wild_alchemy/sfx/convert_charge.wav',
		convert_gold: 'wild_alchemy/sfx/convert_gold.wav',
		convert_seal: 'wild_alchemy/sfx/convert_seal.wav',
		theme_cast: 'wild_alchemy/sfx/cast_release.wav',
		theme_exit: 'wild_alchemy/sfx/theme_exit.wav',
		theme_banner: 'wild_alchemy/sfx/theme_banner.wav',
		theme_big: 'wild_alchemy/sfx/cast_release.wav',
		theme_link: 'wild_alchemy/sfx/theme_link.wav',
		theme_drape_close: 'wild_alchemy/sfx/theme_drape_close.wav',
		theme_drape_open: 'wild_alchemy/sfx/theme_drape_open.wav',
		theme_stop_last: 'wild_alchemy/sfx/theme_stop_last.wav',
		theme_stop_slam: 'wild_alchemy/sfx/theme_stop_slam.wav',
		theme_merge_beat: 'wild_alchemy/sfx/theme_merge_beat.wav',
		theme_windup: 'wild_alchemy/sfx/theme_windup.wav',
		theme_ladder_hit: 'wild_alchemy/sfx/theme_ladder_hit.wav',
		theme_plus3: 'wild_alchemy/sfx/theme_plus3.wav',
		theme_tier_hit: 'wild_alchemy/sfx/theme_tier_hit.wav',
		theme_count_end: 'wild_alchemy/sfx/theme_count_end.wav',
	};

	// Broadcast names → this set.
	//
	// `rate` sets playbackRate. Reel stops: one flat click for every ordinary
	// reel, and a DIFFERENT, heavier sound for a merged block landing as one wide
	// reel (SPEC §2.2 "大格停輪另一聲"). This game has no tease, so
	// `sfx_reel_stop_tease` is only ever the block.
	//
	// Several names share a sound because their emitters share a name today
	// (e.g. `sfx_multiplier_landing` is the point orbs, a merge frame lighting
	// and the free-spin intro count slam). Splitting them needs new names at the
	// broadcast sites, not new files here.
	const SPRITE_TO_CN: Partial<
		Record<SoundEffectName, { name: CnSfxName; volume?: number; rate?: number }>
	> = {
		// 2026-11-28 Lumina cues: the figure's cast leaving the prop, the way back from the free games, the big-win plate landing, the hearth roaring
		sfx_theme_cast: { name: 'theme_cast', volume: 0.7 },
		// 11-29: each card linked from the centre hub (WildTransfer → CastStream)
		// 12-25: well under the golds: it falls between them, and at the old level the beat could not be told from the off-beat
		sfx_theme_link: { name: 'theme_link', volume: 0.34 },
		sfx_theme_exit: { name: 'theme_exit', volume: 0.8 },
		sfx_merge_beat: { name: 'theme_merge_beat', volume: 0.95 },
		sfx_theme_banner: { name: 'theme_banner', volume: 0.85 },
		sfx_theme_big: { name: 'theme_big', volume: 0.6 },
		sfx_btn_general: { name: 'btn', volume: 0.9 },
		sfx_btn_spin: { name: 'spin', volume: 1.25 },
		// 12-25: measured on the game's own mix, the light stops were 2 dB UNDER the tune and the last one level with it
		sfx_reel_stop: { name: 'reel_stop', volume: 1.15, rate: 1 },
		sfx_reel_stop_tease: { name: 'reel_stop_block', volume: 0.95, rate: 1 },
		sfx_windup: { name: 'theme_windup', volume: 0.85 },
		sfx_ladder_hit: { name: 'theme_ladder_hit', volume: 0.95 },
		sfx_plus_three: { name: 'theme_plus3', volume: 0.9 },
		sfx_tier_hit: { name: 'theme_tier_hit', volume: 1.2 },
		sfx_count_pickup: { name: 'theme_pay_hit_b', volume: 0.34 },
		sfx_count_end: { name: 'theme_count_end', volume: 0.95 },
		sfx_points_land: { name: 'theme_pay_collect', volume: 0.85 },
		sfx_scatter_stop_1: { name: 'scatter_1' },
		sfx_scatter_stop_2: { name: 'scatter_2' },
		sfx_scatter_stop_3: { name: 'scatter_3' },
		sfx_scatter_stop_4: { name: 'scatter_4' },
		sfx_scatter_stop_5: { name: 'scatter_5' },
		// point orbs into the flask / a merge frame lighting / FS intro count slam
		sfx_multiplier_landing: { name: 'vial_fill', volume: 0.9 },
		// WILD forecast at 0.4 s (bookEventHandlerMap reveal): the brew boils.
		// This one-shot was unmapped and silent under the Hard Time set.
		sfx_anticipation: { name: 'wild_charge', volume: 0.95 },
		// trans_out (character leaps into the swarm) and the FG trigger frames
		sfx_scatter_win_v2: { name: 'wild_release', volume: 0.85 },
		// ladder step: flask bursts, giant X2
		sfx_winlevel_nice: { name: 'ladder_step', volume: 0.85 },
		// +3 free spins, and the FG trigger right before the transition
		sfx_superfreespin: { name: 'plus_spins', volume: 0.8 },
		// once per winInfo: lines paid
		sfx_winlevel_small: { name: 'line_win', volume: 0.8 },
		sfx_winlevel_big: { name: 'win_tier_big', volume: 0.86 },
		sfx_winlevel_superwin: { name: 'win_tier_super', volume: 0.88 },
		sfx_winlevel_mega: { name: 'win_tier_mega', volume: 0.9 },
		sfx_winlevel_epic: { name: 'win_tier_epic', volume: 0.92 },
		sfx_winlevel_max: { name: 'win_tier_max', volume: 0.94 },
		jng_intro_fs: { name: 'fs_intro' },
		sfx_youwon_panel: { name: 'fs_outro' },
		sfx_winlevel_end: { name: 'win_cap' },
		// Not broadcast today; routed to the nearest sound so a future emitter
		// lands on this set instead of the silent sprite.
		sfx_anticipation_start: { name: 'wild_charge', volume: 0.5 },
		sfx_wild_explode: { name: 'wild_release' },
		sfx_scatter_win: { name: 'wild_release', volume: 0.7 },
		sfx_multiplier_update: { name: 'ladder_step', volume: 0.7 },
		sfx_winlevel_standard: { name: 'line_win', volume: 0.76 },
		sfx_multiplier_win: { name: 'line_win', volume: 0.8 },
		sfx_winlevel_substantial: { name: 'line_win', volume: 0.84 },
		sfx_symbols_landing: { name: 'reel_stop', volume: 0.6 },
		sfx_royals_landing: { name: 'reel_stop', volume: 0.6 },
		sfx_cast_release: { name: 'cast_release', volume: 1 },
		// 12-25: these are made louder in the file now, with the hit at its very start (design/build_beat_audio.py)
		sfx_cast_impact: { name: 'cast_impact', volume: 1.25 },
		sfx_convert_charge: { name: 'convert_charge', volume: 0.5 },
		sfx_convert_gold: { name: 'convert_gold', volume: 1 },
		sfx_convert_seal: { name: 'convert_seal', volume: 0.7 },
		// a new WILD settling: the drum that sits under a merged block, light, under the gold chime
		sfx_wild_land: { name: 'theme_stop_slam', volume: 0.5, rate: 1.0595 },
		// the curtains (no new files: the package is at its 10 MB ceiling). cast_release here is a
		// lifting whoosh over the cloth swish with a small tick, which reads as velvet on a rod:
		// drawn shut softer and a step higher per ring; swept open quick and bright; parted slow and low
		// 12-11：布幕改用真的布料聲（原本借 cast_release）；每一圈闔上逐級升高、變輕
		sfx_drape_shut_1: { name: 'theme_drape_close', volume: 0.95, rate: 1.0 },
		sfx_drape_shut_2: { name: 'theme_drape_close', volume: 0.8, rate: 1.05946 },
		sfx_drape_shut_3: { name: 'theme_drape_close', volume: 0.7, rate: 1.12246 },
		sfx_drape_shut_4: { name: 'theme_drape_close', volume: 0.6, rate: 1.18921 },
		sfx_drape_open: { name: 'theme_drape_open', volume: 0.9, rate: 1.06 },
		sfx_drape_part: { name: 'theme_drape_open', volume: 0.6, rate: 0.84 },
		// the vial's glass, higher and soft: a value dropping into the meter, on the off-beat
		sfx_meter_land: { name: 'vial_fill', volume: 0.55, rate: 1.26 },
	};

	const cnSfxAudio: Partial<Record<CnSfxName, HTMLAudioElement>> = {};

	function getCnSfx(name: CnSfxName) {
		let audio = cnSfxAudio[name];
		if (!audio) {
			audio = new Audio(`${base}/assets/audio/${CN_SFX_FILES[name]}`);
			audio.preload = 'auto';
			cnSfxAudio[name] = audio;
		}
		return audio;
	}

	// ── voices ────────────────────────────────────────────────────────────────
	//
	// getCnSfx caches ONE element per file, and a one-shot cannot overlap itself
	// on one element: `currentTime = 0` on an element that is still playing
	// restarts it, so the second call replaces the first instead of sounding
	// beside it.
	//
	// All reel stops are the SAME file (reel_stop.wav, ~0.2 s) — now at ONE
	// rate, which makes them literally identical — so any two stops falling
	// inside 105ms of each other collide:
	// the second resets the first and the player hears one click instead of two.
	// Turbo's stagger is 150ms — only 45ms of margin — so it takes very little
	// jitter to lose clicks there, and a quick-stop collapses the gap entirely.
	// That is the whole of "sometimes five, sometimes not".
	//
	// Measured before and after, by hooking HTMLAudioElement.prototype.play and
	// recording whether the element was already playing at each call:
	//
	//   before   5 plays, 4 of them onto an element still playing
	//   after    5 plays, 0 of them onto an element still playing
	//
	// (Both runs came out of the browser-pane harness, which freezes rAF while
	// the pane is hidden and then resolves the pending reel animations in one
	// frame — so the volley there is tighter than real play. It is a fair test of
	// the collision, not a measurement of the real inter-reel gap.)
	//
	// vial_fill (the point orbs) has it worse — one per orb, several in the same
	// millisecond.
	//
	// So a one-shot takes a free VOICE instead of the shared element. Six is past
	// the point where more simultaneous copies of one short sample are separable
	// anyway; beyond that the oldest is reused, which is what a hardware sampler
	// does.
	const CN_SFX_VOICES = 6;
	const cnSfxPool: Partial<Record<CnSfxName, HTMLAudioElement[]>> = {};

	function getCnSfxVoice(name: CnSfxName) {
		let pool = cnSfxPool[name];
		if (!pool) {
			// Seeded with the cached element so the first play still uses the one
			// that has been preloading since getCnSfx created it.
			pool = [getCnSfx(name)];
			cnSfxPool[name] = pool;
		}
		// `loop` excludes the element playCnLoop is holding — reel_tension and
		// coin_shimmer are loops only, but a one-shot must never steal a running
		// loop's element if a name is ever used both ways.
		const free = pool.find((voice) => !voice.loop && (voice.paused || voice.ended));
		if (free) return free;
		if (pool.length < CN_SFX_VOICES) {
			const voice = new Audio(`${base}/assets/audio/${CN_SFX_FILES[name]}`);
			voice.preload = 'auto';
			pool.push(voice);
			return voice;
		}
		// All busy: take the oldest and rotate it to the back.
		const oldest = pool.shift() as HTMLAudioElement;
		pool.push(oldest);
		return oldest;
	}

	// ── SFX through Web Audio ─────────────────────────────────────────────────
	//
	// The element path below is now only a fallback. HTMLAudioElement is the
	// wrong tool for short one-shots that overlap:
	//
	//   · one element cannot play twice at once — `currentTime = 0` on a playing
	//     element RESTARTS it, so the second call replaces the first
	//   · a pool of elements fixes that on paper, but the extra voices are
	//     created on first collision and have to fetch and decode before they can
	//     sound, so the volley that needed them is exactly the one they miss
	//   · every element carries its own network/decode/readyState machinery for
	//     a 105ms click
	//
	// That mattered here because ALL FIVE reel stops are the same file
	// (reel_stop.wav, 105ms) at one rate, and turbo's stop stagger is
	// 150ms — 45ms of margin. Any jitter, or a quick-stop, and stops collide.
	// The reported symptom was "sometimes five clicks, sometimes two or three".
	//
	// An AudioBufferSourceNode has none of that. The sample is decoded ONCE at
	// mount; each play builds a throwaway source node over the shared buffer, so
	// overlapping copies are free and start immediately. The AudioContext already
	// exists in this file for the music duck (routeThroughFilter), so this adds
	// a decode pass, not a second audio stack.
	const sfxBuffers: Partial<Record<CnSfxName, AudioBuffer>> = {};
 const voicePool=new SampledVoicePool<CnSfxName>(()=>stateSoundDerived.volumeSoundEffect(),()=>refreshMusicMix());
 const retiredLoops=new Set<{source:AudioBufferSourceNode;gain:GainNode;scale:number}>();
	const sfxLoops: Partial<Record<CnSfxName, { source: AudioBufferSourceNode; gain: GainNode; scale: number }>> = {};
	// the element fallback's own scale, for the same reason
	const loopElementScale: Partial<Record<CnSfxName, number>> = {};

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
			(Object.keys(CN_SFX_FILES) as CnSfxName[]).map(async (name) => {
				try {
					const response = await fetch(`${base}/assets/audio/${CN_SFX_FILES[name]}`);
					sfxBuffers[name] = await ctx.decodeAudioData(await response.arrayBuffer());
				} catch {
					// leave it undefined; playCnSfx falls through to the element
				}
			}),
		);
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

	function playCnSfx(name: CnSfxName, volumeScale = 1, rate = 1, delaySeconds = 0) {
        if(disposed)return;
		const ctx = ensureAudioContext();
		if (REELSTOP_DEBUG && (name === 'reel_stop' || name === 'reel_stop_block' || name === 'theme_pay_stop' || name === 'theme_stop_last') && ctx) {
			reelStopLog.push({ ctxTime: ctx.currentTime + delaySeconds, rate });
            console.info('Theme reel stop',name,'rate',rate,'at',ctx.currentTime+delaySeconds);
		}
		const buffer = sfxBuffers[name];
		if (ctx && buffer) {
            voicePool.play(ctx,buffer,name,volumeScale,rate,delaySeconds);
            return;
		}
		if (delaySeconds > 0) {
			const timer=setTimeout(()=>{delayedSfx.delete(timer);if(!disposed)playCnSfxElement(name,volumeScale,rate);},delaySeconds*1000);delayedSfx.add(timer);
		} else {
			playCnSfxElement(name, volumeScale, rate);
		}
	}

	// Natural 150ms reel staggers pass straight through. Quick-stop and browser
	// frame catch-up can deliver several stop callbacks in one frame; schedule
	// those on the audio clock 72ms apart so five identical clicks cannot collapse
	// perceptually into one impact. The queue expires by itself between spins.
	const REEL_STOP_MIN_GAP = 0.072;
	let nextReelStopTime = 0;
	// `name` is reel_stop for an ordinary reel or reel_stop_block for a merged
	// block; both share the one queue so a block never lands on top of a reel.
	//
	// 12-25: `delay` is what is left to the stop's exact place in the music (reelRhythm.hit): the picture lands
	// a few ms early, the audio clock puts the sound on the beat. Returns the delay really used, for a layer.
	function playReelStop(name: CnSfxName, volume: number, rate: number, delay = 0): number {
		const ctx = ensureAudioContext();
		if (!ctx) {
			playCnSfx(name, volume, rate, delay);
			return delay;
		}
		const when = Math.max(ctx.currentTime + delay, nextReelStopTime);
		nextReelStopTime = when + REEL_STOP_MIN_GAP;
		playCnSfx(name, volume, rate, when - ctx.currentTime);
		return when - ctx.currentTime;
	}

	// `rate` mirrors playCnSfx: playbackRate, which on a sustained drone reads as
	// pitch and speed together. The loop had no rate parameter at all, so
	// soundReelTensionStart could not rise while the five reel-stop clicks
	// already did (SPRITE_TO_CN above) — the tension bed was the one thing in the
	// spin that stayed flat all the way to the payoff.
	//
	// Retunes rather than restarts when the loop is already playing: a tease
	// climbs across reels, and starting a new source on every step would chop the
	// drone into pieces instead of bending it upward.
	//
	// `phase` (0..1): where in the loop to come in, for one that runs in time with the music.
	function playCnLoop(name: CnSfxName, volumeScale = 1, rate = 1, phase = 0) {
		const ctx = ensureAudioContext();
		const buffer = sfxBuffers[name];
		if (ctx && buffer) {
			const running = sfxLoops[name];
			if (running) {
				running.scale = volumeScale;
				rampGain(running.gain.gain,ctx.currentTime,sfxVolume(volumeScale)*SFX_HEADROOM,.025);
				running.source.playbackRate.value = rate;
				return;
			}
			const gain = ctx.createGain();
			gain.gain.setValueAtTime(0,ctx.currentTime);
            gain.gain.linearRampToValueAtTime(sfxVolume(volumeScale)*SFX_HEADROOM,ctx.currentTime+.035);
			gain.connect(masterBus(ctx));
			const source = ctx.createBufferSource();
			source.buffer = buffer;
			source.loop = true;
			if(loopWindows[name]){source.loopStart=loopWindows[name].start;source.loopEnd=loopWindows[name].end;}
			source.playbackRate.value = rate;
			source.connect(gain);
			source.start(0, phase * (loopWindows[name]?.end ?? buffer.duration));
			sfxLoops[name] = { source, gain, scale: volumeScale };
            refreshMusicMix();
			return;
		}
		playCnLoopElement(name, volumeScale, rate);
	}

 function stopCnSfx(name:CnSfxName,releaseSeconds=name==='coin_shimmer'?COUNTER_RELEASE_SECONDS:.04,releaseTiers=true) {
  voicePool.stop(name,releaseSeconds);
  if(name==='coin_shimmer'&&releaseTiers)voicePool.stopTiers();
  const running=sfxLoops[name];
  if(running){
   delete sfxLoops[name];retiredLoops.add(running);
   const now=running.source.context.currentTime;rampGain(running.gain.gain,now,0,releaseSeconds);
   running.source.onended=()=>{running.source.disconnect();running.gain.disconnect();retiredLoops.delete(running);};
   running.source.stop(now+releaseSeconds+.003);
  }
  for(const audio of cnSfxPool[name]??[]){audio.pause();audio.currentTime=0;elementScales.delete(audio);}
  const audio=cnSfxAudio[name];if(audio){audio.pause();audio.currentTime=0;elementScales.delete(audio);}
  refreshMusicMix();
 }

	// ── element fallback ──────────────────────────────────────────────────────
	// Used only when there is no AudioContext, or when a sample failed to decode.

	function playCnSfxElement(name: CnSfxName, volumeScale = 1, rate = 1) {
        if(disposed)return;
		const audio = getCnSfxVoice(name);
		audio.loop = false;
		audio.volume = sfxVolume(volumeScale)*SFX_HEADROOM;
        elementScales.set(audio,volumeScale);
		// Always assign, never skip when rate is 1: a voice is reused across
		// callers, so a rate left over from the previous one would carry into every
		// later play through that voice.
		audio.playbackRate = rate;
		audio.currentTime = 0;
		audio.play().catch(() => {});
	}

	function playCnLoopElement(name: CnSfxName, volumeScale = 1, rate = 1) {
		const audio = getCnSfx(name);
		const alreadyRunning = audio.loop && !audio.paused;
		audio.loop = true;
		loopElementScale[name] = volumeScale;
		audio.volume = sfxVolume(volumeScale)*SFX_HEADROOM;
        elementScales.set(audio,volumeScale);
		audio.playbackRate = rate;
		if (alreadyRunning) return;
		audio.currentTime = 0;
		audio.play().catch(() => {});
	}

	// ─── the anticipation duck ────────────────────────────────────────────────
	//
	// A lowpass filter closing over the MUSIC while a reel teases, and opening
	// again when it resolves. From the Hacksaw spec the user supplied: their
	// anticipation is three things at once — the reel slows to half speed, its
	// strip is swapped for a scatter-dense one, and the music bus gets a lowpass
	// that takes 0.7s to close to 150Hz and only 0.3s to snap back to 20kHz.
	//
	// The asymmetry is the whole trick and it is worth stating: closing slowly is
	// tension arriving without being announced, opening fast is the release. A
	// symmetrical fade reads as a volume dip and nothing more.
	//
	// This needs Web Audio, because an HTMLAudioElement has no filter. The graph
	// is built lazily around whichever element playBgm has just created —
	// createMediaElementSource can only be called once per element, so it is
	// created there and remembered here. Everything is guarded: if the browser
	// has no AudioContext, or it refuses to resume, the game simply plays with no
	// duck rather than with no music.
	const DUCK_HZ = 150;
	const OPEN_HZ = 20000;
	const DUCK_CLOSE_S = 0.7;
	const DUCK_OPEN_S = 0.3;
	let audioContext: AudioContext | null = null;
	let musicFilter: BiquadFilterNode | null = null;
	let filteredElement: HTMLAudioElement | null = null;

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
				musicFilter.connect(masterBus(audioContext));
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

	// Original sampled music. Buffer loops exclude the AAC release and codec
 // padding; AudioBufferSource schedules every join on the audio clock.
 type BgmType='base'|'freespin';
 let bgmAudio:HTMLAudioElement|null=null;
 let bgmNode:AudioBufferSourceNode|null=null;
 let bgmGain:GainNode|null=null;
 let currentBgm:BgmType|null=null;
 let requestedBgm:BgmType|null=null;
 let bgmRequest=0;
 let musicFadeScale=1;let musicFadeUntil=-Infinity;
 const retiredMusic=new Set<{source:AudioBufferSourceNode;gain:GainNode}>();
 const bgmBuffers:Partial<Record<BgmType,AudioBuffer>>={};
 const bgmLoading:Partial<Record<BgmType,Promise<AudioBuffer>>>={};
 const BGM_FILES={base:'wild_alchemy/bgm_base.m4a',freespin:'wild_alchemy/bgm_feature.m4a'} as const;
 // 11-28 (user: sounds in each theme's style): the scene's own quiet bed under the music — Spray Monkey's
 // street with a far metro, Gallery Night's crickets at a half-open window, Fjord Saga's hearth and the gale
 // (design/add_lumina_sfx.py, Lumina SFX). It starts and stops with the music and follows the music volume.
 const AMB_FILE='wild_alchemy/amb_scene.m4a';const AMB_LEVEL=.6;
 let ambNode:AudioBufferSourceNode|null=null;let ambGain:GainNode|null=null;let ambLoad:Promise<AudioBuffer>|null=null;
 async function startAmbience(ctx:AudioContext){
  if(ambNode||disposed)return;
  try{
   ambLoad??=fetch(`${base}/assets/audio/${AMB_FILE}`).then((r)=>{if(!r.ok)throw Error('Ambience HTTP '+r.status);return r.arrayBuffer();}).then((b)=>ctx.decodeAudioData(b));
   const buffer=await ambLoad;if(ambNode||disposed||!currentBgm)return;
   const gain=ctx.createGain();gain.gain.value=0;gain.connect(masterBus(ctx));
   const source=ctx.createBufferSource();source.buffer=buffer;source.loop=true;
   const w=(loopWindows as Record<string,{start:number;end:number}>)['amb_scene'];if(w){source.loopStart=w.start;source.loopEnd=w.end;}
   source.connect(gain);source.start();ambNode=source;ambGain=gain;
   rampGain(gain.gain,ctx.currentTime,stateSoundDerived.volumeMusic()*AMB_LEVEL,1.2);
  }catch{ambLoad=null;}
 }
 function stopAmbience(seconds=.4){
  if(!ambNode||!ambGain)return;const node=ambNode,gain=ambGain;ambNode=null;ambGain=null;
  const now=gain.context.currentTime;rampGain(gain.gain,now,0,seconds);
  node.onended=()=>{node.disconnect();gain.disconnect();};try{node.stop(now+seconds+.01);}catch{}
 }
 function loadBgm(type:BgmType,ctx:AudioContext):Promise<AudioBuffer>{
  if(bgmBuffers[type])return Promise.resolve(bgmBuffers[type]!);
  return bgmLoading[type]??=(async()=>{
   try{const response=await fetch(`${base}/assets/audio/${BGM_FILES[type]}`);if(!response.ok)throw Error('Music HTTP '+response.status);
    const buffer=await ctx.decodeAudioData(await response.arrayBuffer());bgmBuffers[type]=buffer;return buffer;
   }finally{delete bgmLoading[type];}
  })();
 }
 function retireMusic(seconds=.12){
  musicClock.clear();
  if(bgmNode&&bgmGain){
   const node={source:bgmNode,gain:bgmGain};retiredMusic.add(node);
   const now=node.source.context.currentTime;rampGain(node.gain.gain,now,0,seconds);
   node.source.onended=()=>{node.source.disconnect();node.gain.disconnect();retiredMusic.delete(node);};
   try{node.source.stop(now+seconds+.003);}catch{}bgmNode=null;bgmGain=null;
  }
  if(bgmAudio){bgmAudio.pause();bgmAudio.src='';bgmAudio=null;}
 }
 function stopBgm(hard=false){
  stopAmbience(hard?0:.4);bgmRequest++;requestedBgm=null;currentBgm=null;musicFadeScale=1;musicFadeUntil=-Infinity;retireMusic(hard?0:.08);
  if(hard){for(const node of retiredMusic){node.source.onended=null;try{node.source.stop();}catch{}node.source.disconnect();node.gain.disconnect();}retiredMusic.clear();}
 }
 function refreshMusicMix(seconds?:number){
  const volume=stateSoundDerived.volumeMusic();
  const target=volume*musicFadeScale*(stateSoundDerived.volumeSoundEffect()===0?1:musicDuckFactor(voicePool.names(),!!sfxLoops.coin_shimmer));
  if(bgmGain&&bgmGain.context.currentTime<musicFadeUntil&&volume>0)return;
  if(bgmGain){const gain=bgmGain.gain;const duration=volume===0?0:seconds??(target < gain.value ? .035 : .28);rampGain(gain,bgmGain.context.currentTime,target,duration);}
  if(bgmAudio)bgmAudio.volume=target;
  if(ambGain)rampGain(ambGain.gain,ambGain.context.currentTime,volume*AMB_LEVEL,volume===0?0:.3);
 }
 async function playBgm(type:BgmType){
  if(disposed||(currentBgm===type&&(bgmNode||bgmAudio)&&musicFadeScale!==0)||requestedBgm===type)return;
  const request=++bgmRequest;requestedBgm=type;const ctx=ensureAudioContext();
  if(ctx){
   try{
    const buffer=await loadBgm(type,ctx);if(disposed||request!==bgmRequest)return;
    retireMusic(.12);requestedBgm=null;currentBgm=type;musicFadeScale=1;musicFadeUntil=-Infinity;
    if(!musicFilter){musicFilter=ctx.createBiquadFilter();musicFilter.type='lowpass';musicFilter.frequency.value=OPEN_HZ;musicFilter.connect(masterBus(ctx));}
    const gain=ctx.createGain();gain.gain.value=0;gain.connect(musicFilter);
    const source=ctx.createBufferSource();source.buffer=buffer;source.loop=true;
    const window=loopWindows[type==='base'?'bgm_base':'bgm_feature'];source.loopStart=window.start;source.loopEnd=window.end;
    source.connect(gain);source.start();bgmNode=source;bgmGain=gain;refreshMusicMix(.12);void startAmbience(ctx);
    // the bar grid for on-beat payouts (game/musicClock.ts): every loop starts on a downbeat at 0
    musicClock.set(ctx,ctx.currentTime,window.end,(BPM[themeInfo.id]??BPM.spray)[type==='base'?'base':'feature']);
    if(REELSTOP_DEBUG)console.info('Theme music ready',type,'sampleRate',buffer.sampleRate,'loopEnd',source.loopEnd,'context',ctx.state);return;
   }catch(error){console.warn('Sampled music buffer unavailable; using media fallback',error);}
  }
  if(disposed||request!==bgmRequest)return;retireMusic(.08);requestedBgm=null;currentBgm=type;
  bgmAudio=new Audio(`${base}/assets/audio/${BGM_FILES[type]}`);routeThroughFilter(bgmAudio);bgmAudio.loop=true;refreshMusicMix();void bgmAudio.play().catch(()=>{});
 }
 $effect(()=>{
  const volume=stateSoundDerived.volumeMusic();refreshMusicMix(volume===0?0:.025);
  if(volume===0)for(const node of retiredMusic)rampGain(node.gain.gain,node.gain.context.currentTime,0,0);
 });
 async function fadeRecorded(name:SoundName,duration:number,from:number,to:number){
  const seconds=Math.max(0,duration/1000);let fadingMusic:GainNode|null=null;
  if(name==='bgm_main'||name==='bgm_freespin'){
   if(bgmGain&&bgmNode){const gain=bgmGain,source=bgmNode;fadingMusic=gain;const now=gain.context.currentTime;musicFadeScale=to;musicFadeUntil=now+seconds;
    gain.gain.cancelScheduledValues(now);gain.gain.setValueAtTime(stateSoundDerived.volumeMusic()*from,now);
    gain.gain.linearRampToValueAtTime(stateSoundDerived.volumeMusic()*to,now+seconds);
    if(to===0){source.onended=()=>{source.disconnect();gain.disconnect();if(bgmNode===source){bgmNode=null;bgmGain=null;currentBgm=null;}};source.stop(now+seconds+.003);}
   }
  }else{
   const mapped=SPRITE_TO_CN[name as keyof typeof SPRITE_TO_CN];
   const cue:CnSfxName|undefined=name==='sfx_bigwin_coinloop'?'coin_shimmer':mapped?.name;
   if(!cue){await sound.fade({name,duration,from,to});return;}
   voicePool.fade(cue,from,to,seconds);
   const loop=sfxLoops[cue];if(loop){
    if(to===0)stopCnSfx(cue,seconds);
    else{const now=loop.gain.context.currentTime;loop.gain.gain.cancelScheduledValues(now);loop.gain.gain.setValueAtTime(sfxVolume(loop.scale*from)*SFX_HEADROOM,now);loop.gain.gain.linearRampToValueAtTime(sfxVolume(loop.scale*to)*SFX_HEADROOM,now+seconds);loop.scale*=to;}
   }
  }
  if(duration>0)await waitForTimeout(duration);
  if(fadingMusic&&bgmGain===fadingMusic&&!disposed){musicFadeUntil=-Infinity;refreshMusicMix(.025);}
 }

	// A loop's gain was set once, when it started. Muting (or turning effects
	// down) during a tease or a big win left reel_tension and coin_shimmer
	// playing at the old level until they stopped — Engine guideline 107 wants
	// every sound to follow the setting immediately. No ramp: a mute is a mute.
	$effect(() => {
		const vol = stateSoundDerived.volumeSoundEffect();
        voicePool.volumeChanged();refreshMusicMix();
        for(const node of retiredLoops)if(vol===0)rampGain(node.gain.gain,node.gain.context.currentTime,0,0);
        for(const [element,scale] of elementScales)element.volume=Math.min(1,vol*scale)*SFX_HEADROOM;
		for (const node of Object.values(sfxLoops)) {
			if (!node) continue;
			const ctx = node.gain.context;
			node.gain.gain.cancelScheduledValues(ctx.currentTime);
			node.gain.gain.setValueAtTime(Math.min(1, vol * node.scale)*SFX_HEADROOM, ctx.currentTime);
		}
		for (const [name, scale] of Object.entries(loopElementScale)) {
			const audio = cnSfxAudio[name as CnSfxName];
			if (audio?.loop) audio.volume = Math.min(1, vol * (scale ?? 1))*SFX_HEADROOM;
		}
	});

	/** is the moment `delay` seconds from now between two beats of the music? */
	const offBeat = (delay: number) => {
		const beats = musicClock.beats();
		if (beats === null) return false;
		const into = (beats + delay / (musicClock.beat() ?? 1)) % 1;
		return into > 0.25 && into < 0.75;
	};
	/**
	 * 12-25: the drum under each step of the big win: heavier (louder, lower) the higher it goes. There is a bell in it,
	 * so it goes down the tune's own notes: D, C, B, A, G.
	 */
	const TIER_HIT: Partial<Record<SoundEffectName, { volume: number; rate: number }>> = {
		sfx_winlevel_big: { volume: 1.2, rate: 1 },
		sfx_winlevel_superwin: { volume: 1.3, rate: 0.891 },
		sfx_winlevel_mega: { volume: 1.4, rate: 0.841 },
		sfx_winlevel_epic: { volume: 1.5, rate: 0.749 },
		sfx_winlevel_max: { volume: 1.6, rate: 0.667 },
	};
	context.eventEmitter.subscribeOnMount({
		// 12-25: every line is struck on its beat (WinLines gives the exact delay), always the same note. The first one
		// opens the volley, the rest follow a little lighter, and when a long volley takes two lines a beat the ones
		// between the beats are lighter still, so it swings instead of hammering.
		soundPayline: ({ phase, delay = 0, line = 0 }) => {
			if (phase === 'hit') {
				playCnSfx(line % 2 ? 'theme_pay_hit_b' : 'theme_pay_hit_a', line === 0 ? 0.8 : offBeat(delay) ? 0.5 : 0.66, 1, delay);
			} else if (phase === 'multiplier') {
				playCnSfx('theme_pay_multiplier', 0.7, 1, delay);
			} else {
				playCnSfx('theme_pay_collect', 0.85, 1, delay);
			}
		},
		// ui
		// Every mode - base and both feature buys - sits in the base
		// track until the round actually enters free spins, at which point
		// freeSpinTrigger switches the music. A bought feature gets a flourish so
		// the purchase is acknowledged before the reels start.
		soundBetMode: async ({ betModeKey }) => {
			if (betModeKey !== 'BASE') {
				playCnSfx('plus_spins', 0.7);
				await waitForTimeout(SECOND);
			}
			playBgm('base');
		},
		soundPressGeneral: () => playCnSfx('btn', 0.7),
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
				// Other music (win levels etc) — pause bgm, play via sprite
				stopBgm();
				sound.players.music.play({ name });
			}
		},
		soundLoop: ({ name, gain }) => {
			if (name === 'sfx_bigwin_coinloop') {
				// 12-25: the count runs in the music's own bar: the loop is one bar of the base tune, so it plays at the
				// tempo of the track that is on and comes in where that track is. Broadcast again it only gets louder.
				const beat = musicClock.beat();
				const beats = musicClock.beats();
				playCnLoop('coin_shimmer', 0.8 * (gain ?? 1), beat ? loopWindows.coin_shimmer.end / (3 * beat) : 1, beats === null ? 0 : (beats % 3) / 3);
			} else if (name === 'sfx_anticipation') {
				// covered by the reel_tension tremolo loop (soundReelTensionStart)
			} else {
				sound.players.loop.play({ name });
			}
		},
		soundOnce: ({ name, forcePlay, delay, gain, rate: note, stop }) => {
			const mapped = SPRITE_TO_CN[name];
			if (mapped) {
				const wait = Math.max(0, delay ?? 0);
				if (name === 'sfx_reel_stop') {
					// 12-25: the board's stops are a figure on the music, not six equal clicks (they used to
					// alternate two samples whatever the beat). In thirds of a beat they fall da-da-DUM da-da-DUM:
					// the light brass click swells through the pickups, a stop that falls on a beat has the fuller
					// one, and the last reel its own heavy stop.
					if (stop?.last) playReelStop('theme_stop_last', 1.35, 1, wait);
					else if (stop?.accent === 'beat') playReelStop('theme_pay_stop', 1.2, 1, wait);
					else playReelStop(mapped.name, (mapped.volume ?? 1) * (0.72 + 0.28 * (stop?.climb ?? 1)), mapped.rate ?? 1, wait);
				} else if (name === 'sfx_reel_stop_tease') {
					// a merged block: its frame's stop through the same queue, and a drum under it, deeper and
					// louder the bigger the block (2x2 … 6x6)
					const at = playReelStop(mapped.name, mapped.volume ?? 1, mapped.rate ?? 1, wait);
					const big = Math.max(0, Math.min(1, ((stop?.size ?? 2) - 2) / 4));
					playCnSfx('theme_stop_slam', 0.62 + 0.4 * big, 1.06 - 0.16 * big, at);
				} else {
					const rate = name === 'sfx_winlevel_small' && stateBet.isTurbo && stateBet.turboLevel === 1 ? 1.65 : mapped.rate ?? 1;
					playCnSfx(mapped.name, (mapped.volume ?? 1) * (gain ?? 1), rate * (note ?? 1), wait);
					const tier = TIER_HIT[name];
					if (tier) playCnSfx('theme_tier_hit', tier.volume, tier.rate, wait);
				}
			} else {
				sound.players.once.play({ name, forcePlay });
			}
		},
		soundCountUpEnd:({skipped,land=true})=>{
			stopCnSfx('coin_shimmer',COUNTER_RELEASE_SECONDS,skipped);
			// the notes still to come for steps the player has just skipped
			if(skipped)voicePool.stop('theme_pay_hit_b',.03);
			if(land)playCnSfx('theme_count_end',SPRITE_TO_CN.sfx_count_end?.volume??1);
		},
        soundFreeGameBell: ({ delay }) => playCnSfx('feature_bell', 1, 1, delay),
		// never broadcast today; kept on the nearest sound of this set
		soundBigWinBlast: () => playCnSfx('win_tier_big'),
		soundFrameBigLand: () => playCnSfx('reel_stop_block'),
		// the scene wipe (TransitionAnimation, also the loading reveal)
		soundNeonZap: () => playCnSfx('transition'),
		soundReelTensionStart: ({ rate }) => playCnLoop('reel_tension', 0.8, rate ?? 1),
		soundReelTensionStop: () => stopCnSfx('reel_tension'),
		soundMusicDuck: () => rampFilter(DUCK_HZ, DUCK_CLOSE_S),
		soundMusicRelease: () => rampFilter(OPEN_HZ, DUCK_OPEN_S),
		soundStop: ({ name }) => {
			if (name === 'bgm_main' || name === 'bgm_freespin') {
				stopBgm();
			} else if (name === 'sfx_bigwin_coinloop') {
				stopCnSfx('coin_shimmer');
			} else if (name === 'sfx_anticipation') {
				stopCnSfx('reel_tension');stopCnSfx('wild_charge');
				sound.stop({ name });
			} else {
                const mapped=SPRITE_TO_CN[name as keyof typeof SPRITE_TO_CN];if(mapped)stopCnSfx(mapped.name);
				sound.stop({ name });
			}
		},
		soundFade: async ({ name, duration, from, to }) => await fadeRecorded(name,duration,from,to), // prettier-ignore
	});

	onMount(() => {
		// The duck is the one part of the presentation with no visual trace at
		// all: a probe can screenshot a slowed reel and a scatter-dense strip, but
		// a lowpass on the music is only observable from inside. Behind the same
		// ?hmdebug=1 flag as the other hooks (game/stateGame.svelte.ts), so a
		// submission build does not carry it.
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

			(window as unknown as { __HM_AUDIO__: () => unknown }).__HM_AUDIO__ = () => ({
				context: audioContext?.state ?? 'none',
				filtered: !!musicFilter,
                voices:voicePool.names(), counting:!!sfxLoops.coin_shimmer, musicGain:bgmGain?.gain.value, music: currentBgm, loopEnd: bgmNode?.loopEnd, buffered: !!bgmNode, decodedSfx:Object.keys(sfxBuffers).length,
				hz: musicFilter ? Math.round(musicFilter.frequency.value) : null,
			});
		}

		// Decode the one-shot sfx up front. This is what makes overlapping plays
		// possible at all — see the Web Audio note above playCnSfx — and it also
		// means the first play is in sync rather than stalling on a fetch.
		//
		// Only if there is no AudioContext do we fall back to preloading elements,
		// so the samples are fetched once, not twice.
		if (ensureAudioContext()) {
			void loadSfxBuffers();
            const ctx=ensureAudioContext();if(ctx)void loadBgm('freespin',ctx).catch(()=>{});
		} else {
			(Object.keys(CN_SFX_FILES) as CnSfxName[]).forEach(getCnSfx);
		}

		playBgm('base');
		const unlock=()=>{void ensureAudioContext()?.resume();if(bgmAudio?.paused)void bgmAudio.play().catch(()=>{});};
		window.addEventListener('pointerdown',unlock);window.addEventListener('keydown',unlock);

		return () => {
			window.removeEventListener('pointerdown',unlock);window.removeEventListener('keydown',unlock);disposed=true;stopBgm(true);
            for(const timer of delayedSfx)clearTimeout(timer);delayedSfx.clear();voicePool.clear();
			for (const name of Object.keys(sfxLoops) as CnSfxName[]) stopCnSfx(name,0);
            for(const node of retiredLoops){node.source.onended=null;try{node.source.stop();}catch{}node.source.disconnect();node.gain.disconnect();}retiredLoops.clear();elementScales.clear();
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
			// The extra voices too: they are held by cnSfxPool, not cnSfxAudio, so
			// the loop above frees the first of each pool and leaks the rest.
			for (const name of Object.keys(cnSfxPool) as CnSfxName[]) {
				for (const voice of cnSfxPool[name] ?? []) {
					voice.pause();
					voice.src = '';
				}
				delete cnSfxPool[name];
			}
		};
	});
</script>
