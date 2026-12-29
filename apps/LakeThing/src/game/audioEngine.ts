import { CUES } from './soundCues';
import { fanfaresFor, HEAVY, TAKES_OVER, type BgmName, type CueName, type LoopName, type SfxName } from './sounds';

/**
 * The game's sound player, on the Web Audio graph alone:
 *
 *   music  -> low-pass -> duck -> music volume  \
 *                                                 limiter -> trim -> out
 *   everything else ------------> effect volume  /
 *
 * Loops run between the loop points of the table (loopStart / loopEnd), never over the whole file: each loop file carries
 * a little of itself before and after, so <audio loop> would play that part twice and lose the beat.
 *
 * The music is a WISH (`want`), not a call that has to arrive at the right moment: `keepMusic` starts whatever is wanted
 * and not running. It is asked after every decode, on every resume of the context and at the start of every spin, so a
 * track that could not start once (a hidden tab, a slow phone, a refused resume) is not lost for the rest of the session.
 *
 * Only the running track and the next one are held decoded (a minute of music is some 25 MB); the files themselves stay
 * in memory, so a track coming back never depends on the network.
 */
type Cue = { file: string; copies: number; seconds: number; loop?: readonly [number, number]; hit?: number; loud?: number };
type Voice = { source: AudioBufferSourceNode; gain: GainNode };
type Loop = Voice & { since: number; rate: number; level: number };
type Track = { name: BgmName; layers: (Voice & { cue: CueName })[]; startsAt: number };

const cueOf = (name: CueName) => CUES[name] as Cue;
/** time constant that has a parameter there (to within 1 %) after `seconds` */
const slide = (seconds: number) => Math.max(0.004, seconds / 4.6);
const OPEN_HZ = 20000;
/** the music under the end of a count: how far below its level, and seconds it takes to come up to that */
const UNDER = { gain: 10 ** (-12 / 20), comes: 0.8 } as const;

export const createAudioEngine = ({ root, log }: { root: string; log?: (entry: { at: number; what: string; name: string; from: number }) => void }) => {
	const Ctor = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
	if (!Ctor) return null;
	const ctx = new Ctor({ sampleRate: 44100 }); // the files' own rate: nothing is resampled as it is decoded

	const limiter = ctx.createDynamicsCompressor();
	limiter.threshold.value = -3;
	limiter.knee.value = 0;
	limiter.ratio.value = 20;
	limiter.attack.value = 0.002;
	limiter.release.value = 0.08;
	// this limiter adds 1.7 dB of its own to everything, and cannot be told not to
	const trim = ctx.createGain();
	trim.gain.value = 0.82;
	limiter.connect(trim).connect(ctx.destination);
	const musicVolume = ctx.createGain();
	const effectVolume = ctx.createGain();
	const duckGain = ctx.createGain();
	const lowPass = ctx.createBiquadFilter();
	lowPass.type = 'lowpass';
	lowPass.frequency.value = OPEN_HZ;
	lowPass.connect(duckGain).connect(musicVolume).connect(limiter);
	effectVolume.connect(limiter);

	const slideTo = (param: AudioParam, value: number, seconds: number, at = ctx.currentTime) => param.setTargetAtTime(value, at, slide(seconds));

	// ── files ───────────────────────────────────────────────────────────────────────────────────────────────────────
	const files = new Map<CueName, Promise<ArrayBuffer | null>>();
	const buffers = new Map<CueName, AudioBuffer>();
	const decoding = new Map<CueName, Promise<AudioBuffer | null>>();
	const getFile = (name: CueName) => {
		let file = files.get(name);
		if (!file) {
			file = (async () => {
				for (let attempt = 0; attempt < 4; attempt++) {
					try {
						const response = await fetch(`${root}/${cueOf(name).file}`);
						if (response.ok) return await response.arrayBuffer();
					} catch {
						// the connection: try again below
					}
					await new Promise((resolve) => setTimeout(resolve, 600 * 2 ** attempt));
				}
				files.delete(name);
				return null;
			})();
			files.set(name, file);
		}
		return file;
	};
	const getBuffer = (name: CueName) => {
		const ready = buffers.get(name);
		if (ready) return Promise.resolve(ready);
		let task = decoding.get(name);
		if (!task) {
			task = (async () => {
				try {
					const file = await getFile(name);
					if (!file) return null;
					const music = name.startsWith('bgm_');
					const buffer = await ctx.decodeAudioData(music ? file.slice(0) : file);
					if (!music) files.delete(name); // decoding has used it up, and the decoded sound stays
					buffers.set(name, buffer);
					return buffer;
				} catch {
					files.delete(name);
					return null;
				} finally {
					decoding.delete(name);
				}
			})();
			decoding.set(name, task);
		}
		return task;
	};

	// ── one-shots ───────────────────────────────────────────────────────────────────────────────────────────────────
	const voices = new Map<CueName, Voice[]>();
	const fadeOut = ({ source, gain }: Voice, seconds: number) => {
		slideTo(gain.gain, 0, seconds);
		try {
			source.stop(ctx.currentTime + seconds + 0.02);
		} catch {
			// it has ended by itself
		}
	};
	const stopCue = (name: CueName, seconds = 0.04) => {
		for (const voice of voices.get(name) ?? []) fadeOut(voice, seconds);
		voices.delete(name);
	};
	/** nothing may pile up while the page is hidden or before the first tap, to go off all at once later */
	let wakingUntil = 0;
	const audible = () => !document.hidden && (ctx.state === 'running' || performance.now() < wakingUntil);

	/**
	 * Heavy blows (the ones with `loud` in the table) that fall together make room: the loudest as it is, two more at half,
	 * the rest not at all. They are asked for one by one, so a later one turns down what is already sounding.
	 */
	let blows: { strike: number; loud: number; level: GainNode }[] = [];
	const makeRoom = (strike: number, loud: number, level: GainNode) => {
		blows = blows.filter((blow) => Math.abs(blow.strike - strike) < 0.04);
		blows.push({ strike, loud, level });
		blows.sort((a, b) => b.loud - a.loud);
		blows.forEach((blow, place) => {
			const share = place === 0 ? 1 : place < 3 ? 0.5 : 0;
			if (blow.level === level) level.gain.value = share;
			else blow.level.gain.setTargetAtTime(share, ctx.currentTime, 0.004);
		});
	};

	/**
	 * `hitIn`: the stroke in the file has to fall this many seconds from now (the moment a thrown thing
	 * reaches its mark). A file with a longer run-up starts late in itself, one with a shorter run-up starts later. `skip`: seconds of
	 * the file that are left out at its beginning.
	 */
	const play = (name: SfxName, { rate = 1, delay = 0, hitIn, skip = 0 }: { rate?: number; delay?: number; hitIn?: number; skip?: number } = {}) => {
		if (!audible()) return;
		const cue = cueOf(name);
		const takeOver = TAKES_OVER[name];
		if (takeOver) for (const older of takeOver.from) stopCue(older, takeOver.fade);
		const buffer = buffers.get(name);
		if (!buffer) return void getBuffer(name);
		const runUp = hitIn === undefined ? 0 : hitIn - (cue.hit ?? 0);
		const at = ctx.currentTime + delay + Math.max(0, runUp);
		const from = Math.max(0, -runUp, skip);
		const gain = ctx.createGain();
		const source = ctx.createBufferSource();
		source.buffer = buffer;
		source.playbackRate.value = rate;
		// a gain of its own: `gain` has the fades
		const level = cue.loud === undefined ? null : ctx.createGain();
		source.connect(gain);
		if (level) gain.connect(level).connect(effectVolume);
		else gain.connect(effectVolume);
		const voice = { source, gain };
		const live = voices.get(name) ?? [];
		while (live.length >= cue.copies) fadeOut(live.shift()!, 0.02);
		live.push(voice);
		voices.set(name, live);
		source.onended = () => {
			source.disconnect();
			gain.disconnect();
			level?.disconnect();
			const rest = voices.get(name);
			const index = rest?.indexOf(voice) ?? -1;
			if (index >= 0) rest!.splice(index, 1);
		};
		if (from > 0) {
			gain.gain.setValueAtTime(0, at);
			gain.gain.linearRampToValueAtTime(1, at + 0.004);
		}
		if (level) makeRoom(at + (cue.hit ?? 0) - from, cue.loud!, level);
		source.start(at, from);
		log?.({ at, what: 'play', name, from });
	};

	// ── loops ───────────────────────────────────────────────────────────────────────────────────────────────────────
	const loops = new Map<LoopName, Loop>();
	const startLooping = (name: CueName, buffer: AudioBuffer, into: AudioNode, at: number, phase = 0): Voice => {
		const [start, end] = cueOf(name).loop!;
		const gain = ctx.createGain();
		const source = ctx.createBufferSource();
		source.buffer = buffer;
		source.loop = true;
		source.loopStart = start;
		source.loopEnd = end;
		source.connect(gain).connect(into);
		source.start(at, start + (phase % (end - start)));
		return { source, gain };
	};
	/** `after`: this loop takes that one's place, in the same phase */
	const loop = (name: LoopName, { fade = 0.05, rate = 1, level = 1, after }: { fade?: number; rate?: number; level?: number; after?: LoopName } = {}) => {
		const running = loops.get(name);
		if (running) {
			if (running.rate !== rate) slideTo(running.source.playbackRate, rate, 0.1);
			if (running.level !== level) slideTo(running.gain.gain, level, fade);
			Object.assign(running, { rate, level });
			return;
		}
		const buffer = buffers.get(name);
		if (!buffer) return void getBuffer(name);
		const older = after && loops.get(after);
		const voice = startLooping(name, buffer, effectVolume, ctx.currentTime, older ? ctx.currentTime - older.since : 0);
		voice.source.playbackRate.value = rate;
		voice.gain.gain.value = 0;
		slideTo(voice.gain.gain, level, fade);
		loops.set(name, { ...voice, since: older ? older.since : ctx.currentTime, rate, level });
		log?.({ at: ctx.currentTime, what: 'loop', name, from: older ? ctx.currentTime - older.since : 0 });
		if (after) endLoop(after, fade);
	};
	const endLoop = (name: LoopName, fade = 0.08) => {
		const running = loops.get(name);
		if (!running) return;
		loops.delete(name);
		fadeOut(running, fade);
		log?.({ at: ctx.currentTime, what: 'end', name, from: 0 });
	};

	// ── music ───────────────────────────────────────────────────────────────────────────────────────────────────────
	/** the files a track is made of: one, unless a feature gets a second layer */
	const layersOf = (name: BgmName): CueName[] => [name];
	let want: { name: BgmName; at: number } | null = null;
	let track: Track | null = null;
	let next: BgmName | null = null;

	const dropTrack = (seconds: number) => {
		if (!track) return;
		for (const layer of track.layers) fadeOut(layer, seconds);
		log?.({ at: ctx.currentTime, what: 'music off', name: track.name, from: 0 });
		track = null;
	};
	const freeMusic = () => {
		const keep = new Set<CueName>([...(track ? layersOf(track.name) : []), ...(want ? layersOf(want.name) : []), ...(next ? layersOf(next) : [])]);
		for (const name of [...buffers.keys()]) if (name.startsWith('bgm_') && !keep.has(name)) buffers.delete(name);
	};
	const keepMusic = () => {
		if (!want || track?.name === want.name) return;
		const { name } = want;
		const cues = layersOf(name);
		const ready = cues.map((cue) => buffers.get(cue));
		if (ready.some((buffer) => !buffer)) {
			void Promise.all(cues.map(getBuffer)).then((all) => {
				if (all.every(Boolean)) keepMusic();
				else setTimeout(keepMusic, 3000);
			});
			return;
		}
		dropTrack(0.5);
		// every layer on the same tick of the context's clock
		const at = Math.max(ctx.currentTime + 0.03, want.at);
		track = { name, startsAt: at, layers: cues.map((cue, index) => ({ ...startLooping(cue, ready[index]!, lowPass, at), cue })) };
		next = null;
		freeMusic();
		log?.({ at, what: 'music', name, from: 0 });
	};
	/** `delay`: it comes in that many seconds from now; asking again without a delay brings it in at once */
	const music = (name: BgmName, { delay = 0 }: { delay?: number } = {}) => {
		if (track?.name === name) {
			if (delay || track.startsAt <= ctx.currentTime + 0.05) return;
			dropTrack(0.01); // still waiting to come in
		}
		want = { name, at: delay ? ctx.currentTime + delay : 0 };
		keepMusic();
	};
	const musicOff = (seconds: number) => {
		want = null;
		dropTrack(seconds);
	};
	const prepareMusic = (name: BgmName) => {
		next = name;
		for (const cue of layersOf(name)) void getBuffer(cue);
	};

	/** the music steps back: `db` under its level, `hz` closes the filter. With `hold` it comes back by itself in `back` seconds */
	const duck = ({ db, hz = OPEN_HZ, inS = 0.06, hold, back = 0.5 }: { db: number; hz?: number; inS?: number; hold?: number; back?: number }) => {
		const now = ctx.currentTime;
		for (const [param, value, open] of [[duckGain.gain, 10 ** (db / 20), 1], [lowPass.frequency, hz, OPEN_HZ]] as const) {
			param.cancelScheduledValues(now);
			slideTo(param, value, hz < OPEN_HZ && param === lowPass.frequency ? 0.5 : inS);
			if (hold !== undefined) slideTo(param, open, back, now + inS + hold);
		}
	};
	const release = (seconds = 0.5) => {
		const now = ctx.currentTime;
		for (const [param, open] of [[duckGain.gain, 1], [lowPass.frequency, OPEN_HZ]] as const) {
			param.cancelScheduledValues(now);
			slideTo(param, open, seconds);
		}
	};
	/**
	 * A count has ended on its last sound, and in `tail` seconds that one begins to die away: the music comes in under it, softly, and stays there until `release`. `name`: the track
	 * that is to be heard from now on, when the one before it has been stopped. Music that nobody has turned down stays as it is.
	 */
	const under = ({ name, tail = 0 }: { name?: BgmName; tail?: number } = {}) => {
		const now = ctx.currentTime;
		if (track && duckGain.gain.value > UNDER.gain) return;
		const gone = !track;
		if (name) music(name, { delay: tail });
		duckGain.gain.cancelScheduledValues(now);
		if (gone) duckGain.gain.setValueAtTime(1e-4, now);
		slideTo(duckGain.gain, UNDER.gain, UNDER.comes, now + tail);
		lowPass.frequency.cancelScheduledValues(now);
		slideTo(lowPass.frequency, OPEN_HZ, 0.1);
	};
	/** everything but what is asked for next */
	const silence = (seconds = 0.08) => {
		for (const name of [...voices.keys()]) stopCue(name, seconds);
		for (const name of [...loops.keys()]) endLoop(name, seconds);
		duck({ db: -80, inS: seconds });
	};

	/**
	 * A title of the big-win banner: its fanfare, its bed (`after`: which takes over from that one's), and the music out of
	 * their way; without a bed everything else stops for it (the cap). Nothing is turned down before the fanfare can be
	 * heard: when its files are not decoded yet the music goes on, and it comes in as soon as they are, if the title is still up. The one
	 * without a bed runs along with the picture (game/pagesStop.ts): when it is late it comes in where it would be by then.
	 */
	let titleUp: SfxName | null = null;
	const title = (fanfare: SfxName, bed?: LoopName, after?: LoopName, skip = 0) => {
		titleUp = fanfare;
		const asked = performance.now();
		const cues: CueName[] = bed ? [fanfare, bed] : [fanfare];
		const start = () => {
			if (titleUp !== fanfare) return;
			if (bed) duck({ db: -80, inS: 0.3 });
			else silence();
			play(fanfare, { skip: bed ? skip : skip + (performance.now() - asked) / 1000 });
			if (bed) loop(bed, { fade: 0.12, after });
		};
		if (cues.every((cue) => buffers.has(cue))) start();
		else void Promise.all(cues.map(getBuffer)).then((all) => all.every(Boolean) && start());
	};

	// ── the page ────────────────────────────────────────────────────────────────────────────────────────────────────
	const wake = () => {
		if (document.hidden) return;
		if (ctx.state === 'running') return keepMusic();
		wakingUntil = performance.now() + 800;
		void ctx.resume().then(keepMusic, () => {});
	};
	const onVisibility = () => {
		if (document.hidden) void ctx.suspend().catch(() => {});
		else wake();
	};
	// iOS leaves the context "interrupted" after a call or the lock screen, and only a tap may start it again
	const gestures = ['pointerdown', 'pointerup', 'touchend', 'keydown'] as const;
	const onState = () => ctx.state === 'running' && keepMusic();
	document.addEventListener('visibilitychange', onVisibility);
	window.addEventListener('pageshow', wake);
	window.addEventListener('focus', wake);
	for (const type of gestures) window.addEventListener(type, wake, { capture: true, passive: true });
	ctx.addEventListener('statechange', onState);

	const loadEffects = () =>
		Promise.all((Object.keys(CUES) as CueName[]).filter((name) => !name.startsWith('bgm_') && !(HEAVY as CueName[]).includes(name)).map(getBuffer));

	return {
		ctx,
		out: trim,
		play,
		stop: stopCue,
		loop,
		endLoop,
		music,
		musicOff,
		prepareMusic,
		keepMusic: wake,
		duck,
		release,
		under,
		silence,
		loadEffects,
		/** one file after the other, not decoded: they are there when a round asks for them */
		fetchHeavy: async () => {
			for (const name of HEAVY) if (!buffers.has(name)) await getFile(name);
		},
		/** a round with a banner of this level has begun */
		loadFanfares: (level: number) => void Promise.all(fanfaresFor(level).map(getBuffer)),
		title,
		titleOver: () => void (titleUp = null),
		setVolumes: (forMusic: number, forEffects: number) => {
			const now = ctx.currentTime;
			for (const [param, value] of [[musicVolume.gain, forMusic], [effectVolume.gain, forEffects]] as const) {
				param.cancelScheduledValues(now);
				param.setValueAtTime(value, now);
			}
		},
		/** for the probe */
		state: () => ({
			context: ctx.state,
			music: track?.name ?? null,
			wanted: want?.name ?? null,
			layers: track?.layers.map((layer) => ({ cue: layer.cue, level: +layer.gain.gain.value.toFixed(3), loop: [layer.source.loopStart, layer.source.loopEnd] })) ?? [],
			startsAt: track?.startsAt ?? 0,
			now: ctx.currentTime,
			/** dB the limiter is holding back at this moment */
			held: +limiter.reduction.toFixed(1),
			duck: +(20 * Math.log10(Math.max(1e-4, duckGain.gain.value))).toFixed(1),
			hz: Math.round(lowPass.frequency.value),
			loops: [...loops.keys()],
			decodedMB: +([...buffers.values()].reduce((sum, buffer) => sum + buffer.length * buffer.numberOfChannels * 4, 0) / 1e6).toFixed(1),
			decoded: buffers.size,
		}),
		destroy: () => {
			document.removeEventListener('visibilitychange', onVisibility);
			window.removeEventListener('pageshow', wake);
			window.removeEventListener('focus', wake);
			for (const type of gestures) window.removeEventListener(type, wake, { capture: true });
			ctx.removeEventListener('statechange', onState);
			void ctx.close().catch(() => {});
		},
	};
};

export type AudioEngine = NonNullable<ReturnType<typeof createAudioEngine>>;
