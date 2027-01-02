<script lang="ts" module>
	import { sound, type MusicName, type SoundEffectName, type SoundName } from '../game/sound';
	import type { VoiceCue } from '../game/castVoice';
	import type { CastWho } from '../game/castActs';

	// `at` in these events is a performance.now() moment (a point of the music's grid, game/musicClock.ts): the sound is
	// started on it to the sample, however early the frame that sent the event was.
	export type EmitterEventSound =
		| { type: 'soundMusic'; name: MusicName }
		| { type: 'soundOnce'; name: SoundEffectName; forcePlay?: boolean; at?: number }
		| { type: 'soundLoop'; name: SoundEffectName }
		| { type: 'soundStop'; name: SoundName }
		| { type: 'soundFade'; name: SoundName; from: number; to: number; duration: number }
		| { type: 'soundFreeGameBell' }
		| { type: 'soundBigWinBlast' }
		| { type: 'soundFrameBigLand' }
		| { type: 'soundNeonZap' }
		| { type: 'soundReelTensionStart' }
		| { type: 'soundReelTensionStop' }
		// the tease: a lowpass closing over the music while a reel teases, snapping back open when it resolves
		| { type: 'soundMusicDuck' }
		| { type: 'soundMusicRelease' }
		// 2027-01-01 the figures speak (game/castVoice.ts decides whether and what). `who`: the one beside the board if not
		// given; `at`: a performance.now() moment, `delay`: ms from now or after it
		| { type: 'soundVoice'; cue: VoiceCue; who?: CastWho; at?: number; delay?: number }
		| { type: 'soundScatterCounterIncrease' }
		| { type: 'soundScatterCounterClear' }
		// 12-25 the reels, from game/stateGame.svelte.ts (planned by game/reelBeat.ts)
		/** one reel touches down; `at` is its beat. `slam`: the player stopped the row, all five drop together */
		| { type: 'soundReelStop'; reel: number; last: boolean; tease: boolean; at?: number; slam?: boolean }
		/** the bed under the running reels, 0..1; 0 stops it */
		| { type: 'soundReelBed'; level: number }
		/** the riser of a teased reel, ending at `at` */
		| { type: 'soundTeaseRise'; at: number }
		// a cue by file name, on the timeline beat that owns it (CarRun, DuelReel, SlashReel, SlashMeter, WinLines, Win,
		// PixelFigure, bookEventHandlerMap). `fit`: play it at the track's rate (cues of the rhythm set). `dip`: how far
		// the music steps back under it
		| { type: 'soundCue'; name: CnSfxName; volume?: number; delay?: number; rate?: number; at?: number; fit?: boolean; dip?: number };

	export type CnSfxName =
		| 'btn'
		| 'spin'
		| 'reel_bed'
		| 'clapper_1'
		| 'clapper_2'
		| 'clapper_3'
		| 'clapper_4'
		| 'clapper_5'
		| 'reel_stop_block'
		| 'reel_tension'
		| 'tease_riser'
		| 'scatter_1'
		| 'scatter_2'
		| 'scatter_3'
		| 'scatter_4'
		| 'scatter_5'
		| 'line_hit'
		| 'coin_hop'
		| 'line_win'
		| 'count_tick'
		| 'board_number'
		| 'coin_shimmer'
		| 'win_tier_big'
		| 'win_tier_super'
		| 'win_tier_mega'
		| 'win_tier_epic'
		| 'win_tier_max'
		| 'win_cap'
		| 'multiplier_stamp'
		| 'wild_charge'
		| 'wild_release'
		| 'wild_pop'
		| 'volley_expand'
		| 'volley_multiplier'
		| 'duel_expand'
		| 'duel_multiplier'
		| 'duel_flash'
		| 'duel_fall'
		| 'duel_winner'
		| 'sword_draw'
		| 'sword_cut'
		| 'door_slide'
		| 'slash_startle'
		| 'slash_cut'
		| 'slash_multiplier'
		| 'slash_unlock'
		| 'meter_fill'
		| 'plus_spins'
		| 'feature_bell'
		| 'score_preview'
		| 'score_preview_big'
		| 'transition'
		| 'gate_shut'
		| 'fs_intro'
		| 'fs_outro'
		// the side figures' drawn acts (PixelFigure step cues): armour, steel, cloth, staff, magic
		| 'cast_nod'
		| 'cast_pump'
		| 'cast_land'
		| 'cast_swing'
		| 'cast_jump'
		| 'cast_cheer'
		| 'cast_clang'
		| 'cast_ready'
		| 'cast_kneel'
		| 'cast_toss'
		| 'cast_catch'
		| 'cast_staff'
		| 'cast_magic';
</script>

<script lang="ts">
	import { onMount } from 'svelte';

	import { waitForTimeout } from 'utils-shared/wait';
	import { SECOND } from 'constants-shared/time';
	import { stateBet, stateSoundDerived } from 'state-shared';
	import { base } from '$app/paths';

	import { getContext } from '../game/context';
	import { musicClock, type MusicTrack } from '../game/musicClock';
	import { createVoiceDirector, voiceOff, voiceOn, VOICE_LINES, type Spoken } from '../game/castVoice';

	const context = getContext();

	// ─── Loot Knight's own set (design/build_loot_knight_audio.py, design/loot_knight_rhythm.py) ───
	//
	// Console melodies and drums made in code over CC0 recordings (VCSL, Kenney). Everything plays through Web Audio;
	// the howler sprite (sounds.json) is a silent stand-in, so a name missing here plays nothing rather than another
	// game's sample (design/check_sounds.mjs fails on such a name).
	//
	// 12-25 (使用者：「音效節奏更對上節拍有力吸引人」): the music is an AudioBuffer looped between two sample points, so
	// its beat never slips at the seam and musicClock knows where every beat is; the cues of the rhythm set play at the
	// track's rate (in time and in key), and everything meets in one bus with a compressor.

	const CN_SFX_FILES: Record<CnSfxName, string> = {
		btn: 'loot_knight/sfx/btn.wav',
		spin: 'loot_knight/sfx/spin.wav',
		// the reels: running, stopping one by one (a step up the scale each, the slab last), a teased reel's gate
		reel_bed: 'loot_knight/sfx/reel_bed.wav',
		clapper_1: 'loot_knight/sfx/clapper_1.wav',
		clapper_2: 'loot_knight/sfx/clapper_2.wav',
		clapper_3: 'loot_knight/sfx/clapper_3.wav',
		clapper_4: 'loot_knight/sfx/clapper_4.wav',
		clapper_5: 'loot_knight/sfx/clapper_5.wav',
		reel_stop_block: 'loot_knight/sfx/reel_stop_block.wav',
		reel_tension: 'loot_knight/sfx/reel_tension.wav',
		tease_riser: 'loot_knight/sfx/tease_riser.wav',
		scatter_1: 'loot_knight/sfx/scatter_1.wav',
		scatter_2: 'loot_knight/sfx/scatter_2.wav',
		scatter_3: 'loot_knight/sfx/scatter_3.wav',
		scatter_4: 'loot_knight/sfx/scatter_4.wav',
		scatter_5: 'loot_knight/sfx/scatter_5.wav',
		// wins
		line_hit: 'loot_knight/sfx/line_hit.wav',
		coin_hop: 'loot_knight/sfx/coin_hop.wav',
		line_win: 'loot_knight/sfx/line_win.wav',
		count_tick: 'loot_knight/sfx/count_tick.wav',
		board_number: 'loot_knight/sfx/board_number.wav',
		coin_shimmer: 'loot_knight/sfx/coin_shimmer.wav',
		win_tier_big: 'loot_knight/sfx/win_tier_big.m4a',
		win_tier_super: 'loot_knight/sfx/win_tier_super.m4a',
		win_tier_mega: 'loot_knight/sfx/win_tier_mega.m4a',
		// this game has no EPIC level and never broadcasts sfx_winlevel_epic / _end: nearest files
		win_tier_epic: 'loot_knight/sfx/win_tier_mega.m4a',
		win_tier_max: 'loot_knight/sfx/win_tier_max.m4a',
		win_cap: 'loot_knight/sfx/win_tier_max.m4a',
		// features, on the presentations' own clocks (CarRun, DuelReel, SlashReel, SlashMeter)
		multiplier_stamp: 'loot_knight/sfx/multiplier_stamp.wav',
		wild_charge: 'loot_knight/sfx/wild_charge.wav',
		wild_release: 'loot_knight/sfx/wild_release.wav',
		wild_pop: 'loot_knight/sfx/wild_pop.wav',
		volley_expand: 'loot_knight/sfx/volley_expand.wav',
		volley_multiplier: 'loot_knight/sfx/volley_multiplier.wav',
		duel_expand: 'loot_knight/sfx/duel_expand.wav',
		duel_multiplier: 'loot_knight/sfx/duel_multiplier.wav',
		duel_flash: 'loot_knight/sfx/duel_flash.wav',
		duel_fall: 'loot_knight/sfx/duel_fall.wav',
		duel_winner: 'loot_knight/sfx/duel_winner.m4a',
		sword_draw: 'loot_knight/sfx/sword_draw.wav',
		sword_cut: 'loot_knight/sfx/sword_cut.wav',
		door_slide: 'loot_knight/sfx/door_slide.wav',
		slash_startle: 'loot_knight/sfx/slash_startle.wav',
		slash_cut: 'loot_knight/sfx/slash_cut.wav',
		slash_multiplier: 'loot_knight/sfx/slash_multiplier.wav',
		slash_unlock: 'loot_knight/sfx/slash_unlock.wav',
		meter_fill: 'loot_knight/sfx/meter_fill.wav',
		plus_spins: 'loot_knight/sfx/plus_spins.wav',
		feature_bell: 'loot_knight/sfx/feature_bell.wav',
		score_preview: 'loot_knight/sfx/score_preview.wav',
		score_preview_big: 'loot_knight/sfx/score_preview_big.wav',
		// soundNeonZap is never broadcast (the scene wipe plays gate_shut): nearest file
		transition: 'loot_knight/sfx/slash_cut.wav',
		gate_shut: 'loot_knight/sfx/gate_shut.wav',
		fs_intro: 'loot_knight/sfx/fs_intro.m4a',
		fs_outro: 'loot_knight/sfx/fs_outro.m4a',
		// the side figures' drawn acts (PixelFigure): armour, steel, cloth, staff, magic
		cast_nod: 'loot_knight/sfx/cast_nod.wav',
		cast_pump: 'loot_knight/sfx/cast_pump.wav',
		cast_land: 'loot_knight/sfx/cast_land.wav',
		cast_swing: 'loot_knight/sfx/cast_swing.wav',
		cast_jump: 'loot_knight/sfx/cast_jump.wav',
		cast_cheer: 'loot_knight/sfx/cast_cheer.wav',
		cast_clang: 'loot_knight/sfx/cast_clang.wav',
		cast_ready: 'loot_knight/sfx/cast_ready.wav',
		cast_kneel: 'loot_knight/sfx/cast_kneel.wav',
		cast_toss: 'loot_knight/sfx/cast_toss.wav',
		cast_catch: 'loot_knight/sfx/cast_catch.wav',
		cast_staff: 'loot_knight/sfx/cast_staff.wav',
		cast_magic: 'loot_knight/sfx/cast_magic.wav',
	};

	// Broadcast names → this set. `fit`: a cue of the rhythm set, played at the track's rate. `dip`: how far the music
	// steps back under it (0..1).
	type Routed = { name: CnSfxName; volume?: number; rate?: number; fit?: boolean; dip?: number };
	const SPRITE_TO_CN: Partial<Record<SoundEffectName, Routed>> = {
		sfx_btn_general: { name: 'btn', volume: 0.7 },
		sfx_btn_spin: { name: 'spin', volume: 0.8 },
		sfx_scatter_stop_1: { name: 'scatter_1', volume: 0.9 },
		sfx_scatter_stop_2: { name: 'scatter_2', volume: 0.95 },
		sfx_scatter_stop_3: { name: 'scatter_3', dip: 0.3 },
		sfx_scatter_stop_4: { name: 'scatter_4', dip: 0.35 },
		sfx_scatter_stop_5: { name: 'scatter_5', dip: 0.4 },
		// FS intro / outro count slam
		sfx_multiplier_landing: { name: 'multiplier_stamp', volume: 0.8, dip: 0.3 },
		sfx_anticipation: { name: 'wild_charge', volume: 0.75 },
		// the FG trigger's scatters flash
		sfx_scatter_win_v2: { name: 'wild_release', volume: 0.85 },
		// 10x-25x: the number has landed
		sfx_winlevel_nice: { name: 'board_number', volume: 0.9, fit: true, dip: 0.4 },
		// +3 free spins, and the FG trigger right before the transition
		sfx_superfreespin: { name: 'plus_spins', volume: 0.8 },
		sfx_winlevel_small: { name: 'line_win', volume: 0.72, fit: true, dip: 0.25 },
		sfx_winlevel_big: { name: 'win_tier_big', volume: 0.86, fit: true, dip: 0.5 },
		sfx_winlevel_superwin: { name: 'win_tier_super', volume: 0.9, fit: true, dip: 0.55 },
		sfx_winlevel_mega: { name: 'win_tier_mega', volume: 0.94, fit: true, dip: 0.6 },
		sfx_winlevel_epic: { name: 'win_tier_epic', volume: 0.94, fit: true, dip: 0.6 },
		sfx_winlevel_max: { name: 'win_tier_max', volume: 0.98, fit: true, dip: 0.65 },
		jng_intro_fs: { name: 'fs_intro' },
		sfx_youwon_panel: { name: 'fs_outro' },
		sfx_winlevel_end: { name: 'win_cap' },
		// Not broadcast today; routed to the nearest sound so a future emitter lands on this set instead of the
		// silent sprite.
		sfx_reel_stop: { name: 'clapper_1', volume: 0.8 },
		sfx_reel_stop_tease: { name: 'reel_stop_block', volume: 0.8 },
		sfx_anticipation_start: { name: 'wild_charge', volume: 0.5 },
		sfx_wild_explode: { name: 'wild_release' },
		sfx_scatter_win: { name: 'wild_release', volume: 0.7 },
		sfx_multiplier_update: { name: 'board_number', volume: 0.7, fit: true },
		sfx_winlevel_standard: { name: 'line_win', volume: 0.76, fit: true },
		sfx_multiplier_win: { name: 'line_win', volume: 0.8, fit: true },
		sfx_winlevel_substantial: { name: 'line_win', volume: 0.84, fit: true },
		sfx_symbols_landing: { name: 'clapper_1', volume: 0.3 },
		sfx_royals_landing: { name: 'clapper_1', volume: 0.3 },
	};

	// ── the desk ──────────────────────────────────────────────────────────────
	//
	//   music buffer → filter (closes during a tease) ┬───────────────┬→ lift → dip → talk → music volume ┐
	//                                                 └→ width echoes ┘                                   ├→ compressor → soft clip → out
	//   every effect, and the voices → its own gain ─────────────────────────────────→ effects volume ──┘
	//
	// The two volume nodes carry the player's settings and nothing else, so a mute silences what is already sounding
	// at once (Engine guideline 107; iOS ignores an <audio> element's volume, so it has to be a node).
	// `dip` is the side chain: a heavy hit pushes the music down for a moment instead of fighting it. `lift` is the
	// music leaning in while the reels run. The loops are mono (half the decoded size on a phone); `width` gives the
	// band above 900 Hz a short echo on either side, the bass and the drums' body stay in the middle.
	const DUCK_HZ = 260;
	const OPEN_HZ = 20000;
	const DUCK_CLOSE_S = 0.7;
	const DUCK_OPEN_S = 0.12;
	/** the music's level under the effects, at rest and while the reels run */
	const MUSIC_REST = 0.6;
	const MUSIC_RUN = 0.74;
	type Desk = { sfx: GainNode; music: GainNode; dip: GainNode; /** the music under a spoken line */ talk: GainNode; lift: GainNode; filter: BiquadFilterNode };
	let audioContext: AudioContext | null = null;
	let desk: Desk | null = null;

	const openDesk = (ctx: AudioContext): Desk => {
		const node = (value: number) => {
			const gain = ctx.createGain();
			gain.gain.value = value;
			return gain;
		};
		const squeeze = ctx.createDynamicsCompressor();
		squeeze.threshold.value = -15;
		squeeze.knee.value = 9;
		squeeze.ratio.value = 3.2;
		squeeze.attack.value = 0.004;
		squeeze.release.value = 0.14;
		// what the compressor's attack lets through is rounded off rather than cut flat by the output
		const drive = node(1 / 1.6);
		const clip = ctx.createWaveShaper();
		const curve = new Float32Array(1025);
		for (let i = 0; i < curve.length; i++) {
			const x = ((i / (curve.length - 1)) * 2 - 1) * 1.6;
			const a = Math.abs(x);
			curve[i] = Math.sign(x) * (a < 0.7 ? a : 0.7 + 0.28 * Math.tanh((a - 0.7) / 0.28));
		}
		clip.curve = curve;
		squeeze.connect(drive).connect(clip).connect(ctx.destination);

		const sfx = node(stateSoundDerived.volumeSoundEffect());
		sfx.connect(squeeze);
		const music = node(stateSoundDerived.volumeMusic());
		music.connect(squeeze);
		const dip = node(1);
		const talk = node(1);
		talk.connect(music);
		dip.connect(talk);
		const lift = node(MUSIC_REST);
		lift.connect(dip);
		const filter = ctx.createBiquadFilter();
		filter.type = 'lowpass';
		filter.frequency.value = OPEN_HZ;
		filter.connect(lift);
		const high = ctx.createBiquadFilter();
		high.type = 'highpass';
		high.frequency.value = 900;
		filter.connect(high);
		const sides = ctx.createChannelMerger(2);
		[0.011, 0.017].forEach((seconds, channel) => {
			const echo = ctx.createDelay(0.05);
			echo.delayTime.value = seconds;
			const level = node(0.34);
			high.connect(echo).connect(level);
			level.connect(sides, 0, channel);
		});
		sides.connect(lift);
		return { sfx, music, dip, talk, lift, filter };
	};

	/**
	 * The shared context, created on demand. Constructing one before a user gesture is allowed — it just starts
	 * suspended, which is enough to decode. Resuming needs the gesture, and the game always has one (the loading
	 * screen's tap) before any sound plays.
	 */
	const ensureAudioContext = () => {
		try {
			const Ctor =
				window.AudioContext ??
				(window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
			if (!Ctor) return null;
			audioContext = audioContext ?? new Ctor();
			desk = desk ?? openDesk(audioContext);
			if (audioContext.state !== 'running') void audioContext.resume();
			return audioContext;
		} catch {
			return null;
		}
	};

	/** glide a parameter from where it is now */
	const glide = (param: AudioParam, value: number, seconds: number, curve: 'line' | 'exp' = 'line') => {
		const now = audioContext!.currentTime;
		const from = param.value;
		param.cancelScheduledValues(now);
		param.setValueAtTime(from, now);
		if (curve === 'exp') param.exponentialRampToValueAtTime(Math.max(0.0001, value), now + seconds);
		else param.linearRampToValueAtTime(value, now + seconds);
	};

	/** the music steps back by `depth` (0..1) at `when` and comes back over `back` seconds */
	const dipMusic = (depth: number, when: number, hold = 0.09, back = 0.26) => {
		if (!desk || !audioContext || depth <= 0) return;
		const { gain } = desk.dip;
		const at = Math.max(audioContext.currentTime, when);
		gain.cancelScheduledValues(at);
		gain.setTargetAtTime(1 - depth, at, 0.008);
		gain.setTargetAtTime(1, at + hold, back / 3);
	};

	// ── one-shots ─────────────────────────────────────────────────────────────
	//
	// Each sample is decoded once at mount; every play is a throwaway source over the shared buffer, so copies overlap
	// freely and start on the sample asked for. An <audio> element could not do that: one element cannot play over
	// itself, which used to lose reel stops. The element path below is only for a browser without Web Audio, or a
	// file that failed to decode.
	const sfxBuffers: Partial<Record<CnSfxName, AudioBuffer>> = {};
	/** seconds of encoder padding in front of an m4a cue: skipped, or a fanfare would come in 20-50 ms after its beat */
	const sfxLeadIn: Partial<Record<CnSfxName, number>> = {};
	const loadSfxBuffers = async () => {
		const ctx = ensureAudioContext();
		if (!ctx) return;
		await Promise.all(
			(Object.keys(CN_SFX_FILES) as CnSfxName[]).map(async (name) => {
				try {
					const response = await fetch(`${base}/assets/audio/${CN_SFX_FILES[name]}`);
					const buffer = await ctx.decodeAudioData(await response.arrayBuffer());
					if (CN_SFX_FILES[name].endsWith('.m4a')) sfxLeadIn[name] = firstAttack(buffer);
					sfxBuffers[name] = buffer;
				} catch {
					// leave it undefined; playCnSfx falls through to the element
				}
			}),
		);
	};

	type PlayOptions = {
		rate?: number;
		/** seconds from now */
		delay?: number;
		/** or a performance.now() moment (a beat, musicClock): mapped onto the audio clock to the sample */
		at?: number;
		/** a cue of the rhythm set: played at the track's rate, in time and in key */
		fit?: boolean;
		dip?: number;
		/** seconds into the sample to start from */
		from?: number;
	};

	/** cues with a tune in D minor: always in the key of the playing track (the free games are 2 semitones up, the slash spin 3) */
	const PITCHED = new Set<CnSfxName>([
		'scatter_1', 'scatter_2', 'scatter_3', 'scatter_4', 'scatter_5', 'plus_spins', 'feature_bell', 'wild_pop', 'meter_fill',
		'volley_multiplier', 'multiplier_stamp', 'duel_winner', 'slash_unlock', 'slash_multiplier', 'score_preview',
		'score_preview_big', 'fs_intro', 'fs_outro', 'cast_pump',
	]);

	function playCnSfx(name: CnSfxName, volumeScale = 1, options: PlayOptions = {}) {
		const rate = (options.rate ?? 1) * (options.fit || PITCHED.has(name) ? musicClock.rate() : 1);
		const ctx = ensureAudioContext();
		const buffer = sfxBuffers[name];
		if (!ctx || !desk || !buffer) {
			const seconds = options.at === undefined ? (options.delay ?? 0) : musicClock.delayTo(options.at);
			if (seconds > 0.01) window.setTimeout(() => playCnSfxElement(name, volumeScale, rate), seconds * 1000);
			else playCnSfxElement(name, volumeScale, rate);
			return;
		}
		const when = Math.max(
			ctx.currentTime,
			options.at === undefined ? ctx.currentTime + (options.delay ?? 0) : musicClock.contextTimeAt(ctx, options.at),
		);
		const gain = ctx.createGain();
		gain.gain.value = Math.min(1.2, volumeScale);
		gain.connect(desk.sfx);
		const source = ctx.createBufferSource();
		source.buffer = buffer;
		source.playbackRate.value = rate;
		source.connect(gain);
		// nodes are single-use: let go of them, or a long session collects a graph of finished sources
		source.onended = () => {
			source.disconnect();
			gain.disconnect();
		};
		source.start(when, (sfxLeadIn[name] ?? 0) + Math.max(0, options.from ?? 0));
		if (options.dip) dipMusic(options.dip, when);
	}

	// ── the voices (2027-01-01) ───────────────────────────────────────────────
	//
	// The files are fetched once the effects are in and kept as they are (about a megabyte for all of them); a line is
	// decoded when it is asked for, the last few stay decoded. The music steps back for as long as somebody speaks.
	const VOICE_KEEP = 8;
	/** how far the music steps back under a line */
	const TALK_LEVEL = 0.55;
	/** a line that could not begin within this of its moment is not spoken */
	const VOICE_LATE_MS = 260;
	/** … but for the first words of all: its file may still be on its way when the board appears */
	const ENTER_LATE_MS = 2500;
	const voices = createVoiceDirector();
	const voiceBytes = new Map<string, Promise<ArrayBuffer | null>>();
	const voiceBuffers = new Map<string, AudioBuffer>();
	let voiceNode: { id: string; source: AudioBufferSourceNode; gain: GainNode } | null = null;
	const voiceFile = (id: string) => {
		let job = voiceBytes.get(id);
		if (!job) {
			job = fetch(`${base}/assets/audio/loot_knight/voice/${id}.m4a`)
				.then((response) => (response.ok ? response.arrayBuffer() : null))
				.catch(() => null);
			voiceBytes.set(id, job);
		}
		return job;
	};
	const voiceBuffer = async (id: string) => {
		const ready = voiceBuffers.get(id);
		if (ready) return ready;
		const bytes = await voiceFile(id);
		if (!bytes || !audioContext) return null;
		try {
			// (decoding takes the bytes away: it gets a copy)
			const buffer = await audioContext.decodeAudioData(bytes.slice(0));
			for (const key of voiceBuffers.keys()) {
				if (voiceBuffers.size < VOICE_KEEP) break;
				voiceBuffers.delete(key);
			}
			voiceBuffers.set(id, buffer);
			return buffer;
		} catch {
			return null;
		}
	};
	/** the line that is playing makes way at `when` (audio clock) */
	const hushVoice = (when?: number) => {
		const playing = voiceNode;
		voiceNode = null;
		if (!playing || !audioContext) return;
		const at = Math.max(audioContext.currentTime, when ?? 0);
		try {
			playing.gain.gain.setTargetAtTime(0, at, 0.025);
			playing.source.stop(at + 0.12);
		} catch {
			// already over
		}
	};
	/** ?hmdebug=1: what was asked, who spoke, how late */
	const voiceLog: { cue: VoiceCue; who: CastWho; id: string | null; at: number; late?: number; cut?: string }[] = [];
	const speak = async (spoken: Spoken) => {
		const { id, line } = spoken;
		const buffer = await voiceBuffer(id);
		const late = performance.now() - spoken.at;
		if (!buffer || !audioContext || !desk || late > (line.cue === 'enter' ? ENTER_LATE_MS : VOICE_LATE_MS)) return voices.drop();
		const ctx = audioContext;
		const when = ctx.currentTime + Math.max(0, -late) / 1000;
		if (REELSTOP_DEBUG) {
			const entry = voiceLog.findLast((item) => item.id === id);
			if (entry) Object.assign(entry, { late: Math.round(late), cut: voiceNode?.id });
		}
		hushVoice(when);
		const gain = ctx.createGain();
		gain.gain.value = line.gain;
		gain.connect(desk.sfx);
		const source = ctx.createBufferSource();
		source.buffer = buffer;
		source.connect(gain);
		source.onended = () => {
			source.disconnect();
			gain.disconnect();
			if (voiceNode?.source === source) {
				voiceNode = null;
				voiceOff();
			}
		};
		source.start(when);
		voiceNode = { id, source, gain };
		const talk = desk.talk.gain;
		talk.cancelScheduledValues(ctx.currentTime);
		talk.setTargetAtTime(TALK_LEVEL, when, 0.05);
		talk.setTargetAtTime(1, when + Math.max(0.1, line.s - 0.08), 0.16);
		voiceOn(line.who, Math.max(performance.now(), spoken.at), line.mouth);
	};

	// ── loops (the running reels, the tease, the falling coins) ───────────────
	const sfxLoops: Partial<Record<CnSfxName, { source: AudioBufferSourceNode; gain: GainNode }>> = {};

	/**
	 * Starts a one-bar loop where the music is in its own bar, at the track's rate, so its sixteenths are the music's;
	 * on a loop that is already running, only its level moves.
	 */
	function playCnLoop(name: CnSfxName, volumeScale = 1, fadeIn = 0.05) {
		const ctx = ensureAudioContext();
		const buffer = sfxBuffers[name];
		if (!ctx || !desk || !buffer) return playCnLoopElement(name, volumeScale);
		const playing = sfxLoops[name];
		if (playing) return glide(playing.gain.gain, volumeScale, Math.max(0.03, fadeIn));
		const gain = ctx.createGain();
		gain.gain.setValueAtTime(0, ctx.currentTime);
		gain.gain.linearRampToValueAtTime(volumeScale, ctx.currentTime + Math.max(0.01, fadeIn));
		gain.connect(desk.sfx);
		const source = ctx.createBufferSource();
		source.buffer = buffer;
		source.loop = true;
		source.playbackRate.value = musicClock.rate();
		source.connect(gain);
		source.start(0, (musicClock.phaseMs(4) / (musicClock.beatMs() * 4)) * buffer.duration);
		sfxLoops[name] = { source, gain };
	}

	function stopCnSfx(name: CnSfxName, fade = 0.06) {
		const playing = sfxLoops[name];
		if (playing && audioContext) {
			// a short fade, not a cut: stopping mid-waveform ticks
			delete sfxLoops[name];
			try {
				glide(playing.gain.gain, 0, fade);
				playing.source.stop(audioContext.currentTime + fade + 0.01);
			} catch {
				// already stopped
			}
			setTimeout(() => {
				playing.source.disconnect();
				playing.gain.disconnect();
			}, (fade + 0.05) * 1000);
		}
		// the fallback element, if this name ever played through it
		const audio = cnSfxAudio[name];
		if (audio) {
			audio.pause();
			audio.currentTime = 0;
		}
	}

	// ── element fallback ──────────────────────────────────────────────────────
	const cnSfxAudio: Partial<Record<CnSfxName, HTMLAudioElement>> = {};
	const elementScale: Partial<Record<CnSfxName, number>> = {};
	const getCnSfx = (name: CnSfxName) => {
		let audio = cnSfxAudio[name];
		if (!audio) {
			audio = new Audio(`${base}/assets/audio/${CN_SFX_FILES[name]}`);
			audio.preload = 'auto';
			cnSfxAudio[name] = audio;
		}
		return audio;
	};
	const startElement = (name: CnSfxName, volumeScale: number, rate: number, loop: boolean) => {
		const audio = getCnSfx(name);
		const running = loop && audio.loop && !audio.paused;
		audio.loop = loop;
		elementScale[name] = volumeScale;
		audio.volume = Math.min(1, stateSoundDerived.volumeSoundEffect() * volumeScale);
		audio.playbackRate = rate;
		if (running) return;
		audio.currentTime = 0;
		audio.play().catch(() => {});
	};
	const playCnSfxElement = (name: CnSfxName, volumeScale = 1, rate = 1) => startElement(name, volumeScale, rate, false);
	const playCnLoopElement = (name: CnSfxName, volumeScale = 1) => startElement(name, volumeScale, musicClock.rate(), true);

	// ── the reels ─────────────────────────────────────────────────────────────
	//
	// The five stops are a climb up the scale (D F G A, then the slab on D with its chord), each on the music's eighth
	// notes (game/reelBeat.ts plans the strips to arrive there; `at` is the beat itself, a few ms after the call).
	// A quick stop drops all five at once: one crunch, not five clicks spread over a third of a second.
	const REELSTOP_DEBUG = typeof window !== 'undefined' && /[?&]hmdebug=1(&|$)/.test(window.location.search);
	const reelStopLog: { reel: number; at: number; late: number; beat: number }[] = [];
	const playReelStop = ({ reel, last, tease, at, slam }: { reel: number; last: boolean; tease: boolean; at?: number; slam?: boolean }) => {
		if (REELSTOP_DEBUG) {
			const now = performance.now();
			const step = musicClock.beatMs();
			reelStopLog.push({ reel, at: at ?? now, late: at === undefined ? 0 : now - at, beat: musicClock.running() ? musicClock.phaseMs(1) / step : -1 });
		}
		const step = `clapper_${Math.min(4, reel + 1)}` as CnSfxName;
		if (slam) {
			if (last) playCnSfx('clapper_5', 1, { dip: 0.45 });
			else playCnSfx(step, 0.42, { delay: reel * 0.018 });
			return;
		}
		if (last) {
			playCnSfx('clapper_5', 1, { at, fit: true, dip: 0.45 });
			if (tease) playCnSfx('reel_stop_block', 0.7, { at, fit: true });
			return;
		}
		if (tease) return playCnSfx('reel_stop_block', 0.95, { at, fit: true, dip: 0.35 });
		playCnSfx(step, 0.78 + 0.04 * reel, { at, fit: true, dip: 0.14 });
	};

	// ─── music ────────────────────────────────────────────────────────────────
	//
	// `beats` is the loop's length; its seconds follow from the track's tempo. The files carry a quarter of a second of
	// their own beginning past the loop point, and the decoder may leave a few ms of silence in front (AAC), so the
	// loop runs between two points INSIDE the file: from the first beat's attack, found in the samples, one length on.
	const BGM_FILES = {
		base: { file: 'loot_knight/bgm_base.m4a', beats: 144 },
		freespin: { file: 'loot_knight/bgm_feature.m4a', beats: 160 },
		slash: { file: 'loot_knight/bgm_slash.m4a', beats: 160 },
	} as const;
	let currentBgm: MusicTrack | null = null;
	let bgmNode: { source: AudioBufferSourceNode; gain: GainNode } | null = null;
	/** only when Web Audio or the decoder is missing: plays on, without a clock */
	let bgmAudio: HTMLAudioElement | null = null;
	let bgmTicket = 0;
	const bgmBuffers = new Map<MusicTrack, Promise<AudioBuffer | null>>();

	const loadBgm = (type: MusicTrack) => {
		const known = bgmBuffers.get(type);
		if (known) return known;
		const job = (async () => {
			const ctx = ensureAudioContext();
			if (!ctx) return null;
			try {
				const response = await fetch(`${base}/assets/audio/${BGM_FILES[type].file}`);
				return await ctx.decodeAudioData(await response.arrayBuffer());
			} catch {
				return null;
			}
		})();
		// a decoded loop is ~12 MB: at most two are kept (phones), never dropping the one that is playing
		for (const key of [...bgmBuffers.keys()]) {
			if (bgmBuffers.size < 2) break;
			if (key !== currentBgm) bgmBuffers.delete(key);
		}
		bgmBuffers.set(type, job);
		return job;
	};

	/** seconds to the first loud sample: where the file's first beat really is once a decoder has had its way with it */
	function firstAttack(buffer: AudioBuffer) {
		const data = buffer.getChannelData(0);
		const look = Math.min(data.length, Math.round(buffer.sampleRate * 0.25));
		let peak = 0;
		for (let i = 0; i < look; i++) peak = Math.max(peak, Math.abs(data[i]));
		for (let i = 0; i < look; i++) if (Math.abs(data[i]) > peak * 0.12) return Math.max(0, i / buffer.sampleRate - 0.0005);
		return 0;
	}

	const retireBgmNode = (fade: number) => {
		const node = bgmNode;
		bgmNode = null;
		if (!node || !audioContext) return;
		try {
			glide(node.gain.gain, 0, fade);
			node.source.stop(audioContext.currentTime + fade + 0.02);
		} catch {
			// already stopped
		}
		setTimeout(() => {
			node.source.disconnect();
			node.gain.disconnect();
		}, (fade + 0.1) * 1000);
	};

	async function playBgm(type: MusicTrack) {
		if (currentBgm === type && (bgmNode || (bgmAudio && !bgmAudio.paused))) return;
		const ticket = ++bgmTicket;
		currentBgm = type;
		musicClock.setTrack(type);
		const buffer = await loadBgm(type);
		// another track was asked for, or the music was stopped, while this one was being decoded
		if (ticket !== bgmTicket) return;
		bgmAudio?.pause();
		bgmAudio = null;
		const ctx = audioContext;
		if (!ctx || !desk || !buffer) {
			retireBgmNode(0.05);
			musicClock.stop();
			bgmAudio = new Audio(`${base}/assets/audio/${BGM_FILES[type].file}`);
			bgmAudio.loop = true;
			bgmAudio.volume = stateSoundDerived.volumeMusic();
			bgmAudio.play().catch(() => {});
			return;
		}
		retireBgmNode(0.12);
		const source = ctx.createBufferSource();
		source.buffer = buffer;
		source.loop = true;
		const start = firstAttack(buffer);
		source.loopStart = start;
		source.loopEnd = Math.min(buffer.duration, start + (BGM_FILES[type].beats * musicClock.beatMs()) / 1000);
		const gain = ctx.createGain();
		source.connect(gain).connect(desk.filter);
		const at = ctx.currentTime + 0.05;
		source.start(at, start);
		bgmNode = { source, gain };
		musicClock.start(ctx, at, type);
	}

	function stopBgm() {
		bgmTicket += 1;
		retireBgmNode(0.18);
		musicClock.stop();
		if (bgmAudio) {
			bgmAudio.pause();
			bgmAudio.currentTime = 0;
		}
		currentBgm = null;
	}

	// The settings reach the two volume nodes at once and without a ramp: a mute is a mute.
	const setNow = (param: AudioParam, value: number) => {
		param.cancelScheduledValues(audioContext!.currentTime);
		param.setValueAtTime(value, audioContext!.currentTime);
	};
	$effect(() => {
		const volume = stateSoundDerived.volumeMusic();
		if (desk && audioContext) setNow(desk.music.gain, volume);
		if (bgmAudio) bgmAudio.volume = volume;
	});
	$effect(() => {
		const volume = stateSoundDerived.volumeSoundEffect();
		if (desk && audioContext) setNow(desk.sfx.gain, volume);
		for (const [name, scale] of Object.entries(elementScale)) {
			const audio = cnSfxAudio[name as CnSfxName];
			if (audio) audio.volume = Math.min(1, volume * (scale ?? 1));
		}
	});

	const rampFilter = (hz: number, seconds: number) => {
		if (!audioContext || !desk) return;
		// Exponential, not linear: a cutoff is heard on a log scale, and a linear ramp down would spend most of its
		// time where nothing audible is happening yet.
		glide(desk.filter.frequency, hz, seconds, 'exp');
	};

	context.eventEmitter.subscribeOnMount({
		// ui
		// Every mode - base and both feature buys - sits in the base track until the round actually enters free spins.
		// A bought feature gets a flourish so the purchase is acknowledged before the reels start.
		soundBetMode: async ({ betModeKey }) => {
			if (betModeKey !== 'BASE') {
				playCnSfx('plus_spins', 0.7);
				await waitForTimeout(SECOND);
			}
			void playBgm('base');
		},
		soundPressGeneral: () => playCnSfx('btn', 0.7),
		// the press itself is only the button; the lever and the reels letting go are the reels' own cue (reelsStart)
		soundPressBet: () => playCnSfx('btn', 0.5),
		// the reels (game/stateGame.svelte.ts, game/reelBeat.ts)
		soundReelStop: playReelStop,
		soundReelBed: ({ level }) => {
			if (desk && audioContext) glide(desk.lift.gain, level > 0 ? MUSIC_RUN : MUSIC_REST, level > 0 ? 0.18 : 0.9);
			if (level > 0) playCnLoop('reel_bed', 0.3 * level, sfxLoops.reel_bed ? 0.05 : 0.32);
			else stopCnSfx('reel_bed', 0.05);
		},
		soundTeaseRise: ({ at }) => {
			const buffer = sfxBuffers.tease_riser;
			if (!buffer) return;
			// the riser is one bar at the written tempo and has to END at `at`: join it part of the way in (a turbo tease
			// is half a bar), or start it late if there is more than a bar to go
			const seconds = musicClock.delayTo(at);
			const length = buffer.duration / musicClock.rate();
			playCnSfx('tease_riser', 0.72, { fit: true, delay: Math.max(0, seconds - length), from: Math.max(0, length - seconds) * musicClock.rate() });
		},
		// scatterCounter
		soundScatterCounterIncrease: () => (context.stateGame.scatterCounter = context.stateGame.scatterCounter + 1), // prettier-ignore
		soundScatterCounterClear: () => {
			context.stateGame.scatterCounter = 0;
			// broadcast once every reel of the board has stopped (reveal): the tease bed can never
			// outlive the spin, even if Anticipations' own soundStop were missed
			stopCnSfx('reel_tension');
		},
		// game
		soundMusic: ({ name }) => {
			if (name === 'bgm_main') {
				void playBgm('base');
			} else if (name === 'bgm_freespin') {
				void playBgm('freespin');
			} else {
				// other music (win levels etc.): not broadcast in this game
				stopBgm();
				sound.players?.music.play({ name });
			}
		},
		soundLoop: ({ name }) => {
			if (name === 'sfx_bigwin_coinloop') {
				playCnLoop('coin_shimmer', 0.62, 0.3);
			} else if (name === 'sfx_anticipation') {
				// Anticipations: a teased reel starts spinning; soundStop sfx_anticipation (below) ends it when the
				// last teased reel stops (or a quick-stop lands it), and soundScatterCounterClear after the spin
				playCnLoop('reel_tension', 0.8, 0.25);
			} else {
				sound.players?.loop.play({ name });
			}
		},
		soundOnce: ({ name, forcePlay, at }) => {
			const mapped = SPRITE_TO_CN[name];
			if (mapped) playCnSfx(mapped.name, mapped.volume ?? 1, { rate: mapped.rate, fit: mapped.fit, dip: mapped.dip, at });
			else sound.players?.once.play({ name, forcePlay });
		},
		soundCue: ({ name, volume, delay, rate, at, fit, dip }) => playCnSfx(name, volume ?? 1, { rate, delay, at, fit, dip }),
		// SLASH SPIN has its own loop; the free-game loop comes back after the board
		slashSpinStart: () => void playBgm('slash'),
		soundFreeGameBell: () => {
			playCnSfx('feature_bell');
			// the free games' loop is decoded behind the transition, not when it is due
			void loadBgm('freespin');
		},
		// never broadcast today; kept on the nearest sound of this set
		soundBigWinBlast: () => playCnSfx('win_tier_big'),
		soundFrameBigLand: () => playCnSfx('reel_stop_block'),
		// the scene wipe (TransitionAnimation, also the loading reveal)
		soundNeonZap: () => playCnSfx('transition'),
		soundReelTensionStart: () => playCnLoop('reel_tension', 0.8),
		soundReelTensionStop: () => stopCnSfx('reel_tension'),
		soundMusicDuck: () => rampFilter(DUCK_HZ, DUCK_CLOSE_S),
		soundMusicRelease: () => rampFilter(OPEN_HZ, DUCK_OPEN_S),
		soundVoice: ({ cue, who, at, delay = 0 }) => {
			// muted: nobody opens his mouth either
			if (stateSoundDerived.volumeSoundEffect() <= 0) return;
			const speaker = who ?? (context.stateGame.gameType === 'freegame' ? 'rival' : 'driver');
			const spoken = voices.ask(
				cue,
				speaker,
				Math.max(performance.now(), at ?? 0) + delay,
				stateBet.isTurbo,
			);
			if (REELSTOP_DEBUG) voiceLog.push({ cue, who: speaker, id: spoken?.id ?? null, at: Math.round(performance.now()) });
			if (spoken) void speak(spoken);
		},
		soundStop: ({ name }) => {
			if (name === 'bgm_main' || name === 'bgm_freespin') {
				stopBgm();
			} else if (name === 'sfx_bigwin_coinloop') {
				stopCnSfx('coin_shimmer');
			} else if (name === 'sfx_anticipation') {
				stopCnSfx('reel_tension');
				sound.stop({ name });
			} else {
				sound.stop({ name });
			}
		},
		soundFade: async ({ name, duration, from, to }) => await sound.fade({ name, duration, from, to }), // prettier-ignore
	});

	onMount(() => {
		// ?hmdebug=1: the reel stops against the beat grid, on the clocks the game itself uses.
		//     window.__HM_REELSTOP__()      // { count, gapsMs, beats, lateMs }
		//     window.__HM_REELSTOP__(true)  // read and clear, ready for the next spin
		if (REELSTOP_DEBUG) {
			(window as unknown as { __HM_REELSTOP__: (clear?: boolean) => unknown }).__HM_REELSTOP__ = (clear?: boolean) => {
				const out = {
					count: reelStopLog.length,
					gapsMs: reelStopLog.map((entry, index) => (index ? Math.round(entry.at - reelStopLog[index - 1].at) : 0)),
					/** where in its beat each callback came (0 or 0.5 = on the grid; just under it = the planned few ms early) */
					beats: reelStopLog.map((entry) => Number(entry.beat.toFixed(2))),
					lateMs: reelStopLog.map((entry) => Math.round(entry.late)),
				};
				if (clear) reelStopLog.length = 0;
				return out;
			};
			(window as unknown as { __HM_VOICE__: () => unknown }).__HM_VOICE__ = () => voiceLog;
			(window as unknown as { __HM_AUDIO__: () => unknown }).__HM_AUDIO__ = () => ({
				context: audioContext?.state ?? 'none',
				track: currentBgm,
				clock: musicClock.running(),
				hz: desk ? Math.round(desk.filter.frequency.value) : null,
				loops: Object.keys(sfxLoops),
			});
		}

		if (ensureAudioContext()) {
			// (the first words are wanted as the loading page lets go, the rest when the effects are in)
			for (const [id, line] of Object.entries(VOICE_LINES)) if (line.cue === 'enter') void voiceFile(id);
			void loadSfxBuffers().then(async () => {
				for (const id of Object.keys(VOICE_LINES)) await voiceFile(id);
			});
		} else (Object.keys(CN_SFX_FILES) as CnSfxName[]).forEach(getCnSfx);

		void playBgm('base');

		return () => {
			for (const name of Object.keys(sfxLoops) as CnSfxName[]) stopCnSfx(name);
			stopBgm();
			for (const name of Object.keys(cnSfxAudio) as CnSfxName[]) {
				const audio = cnSfxAudio[name];
				if (audio) {
					audio.pause();
					audio.src = '';
					delete cnSfxAudio[name];
				}
			}
			voiceOff();
			void audioContext?.close();
			audioContext = null;
			desk = null;
		};
	});
</script>
