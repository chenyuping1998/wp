<script lang="ts" module>
	import { TAILS, type BgmName, type EndName, type LoopName, type SfxName } from '../game/sounds';

	export type EmitterEventSound =
		/** the music that belongs to where the round is now. Asking for the running track changes nothing, so it is asked every spin */
		| { type: 'soundMusic'; name: BgmName; delay?: number }
		| { type: 'soundMusicOff'; seconds: number }
		/** it will be asked for soon: have it decoded */
		| { type: 'soundMusicNext'; name: BgmName }
		/** `hitIn`: the stroke in the file falls that many seconds from now */
		| { type: 'soundOnce'; name: SfxName; rate?: number; delay?: number; hitIn?: number }
		| { type: 'soundLoop'; name: LoopName; fade?: number; rate?: number; level?: number; after?: LoopName }
		| { type: 'soundLoopEnd'; name: LoopName; fade?: number }
		/** the music steps back; `hold`: and returns by itself */
		| { type: 'soundDuck'; db: number; hz?: number; inS?: number; hold?: number; back?: number }
		| { type: 'soundRelease'; seconds?: number }
		/** a count is over: under the end of that sound (null: there was none) the music is heard again, softly, until soundRelease. `name`: the track, if the one before has been stopped */
		| { type: 'soundMusicUnder'; end: EndName | null; name?: BgmName }
		/** a title of the big-win banner: 1 BIG WIN to 4, 'max' the cap. `before`: the one it climbs from */
		| { type: 'soundTitle'; step: 1 | 2 | 3 | 4 | 'max'; before?: 1 | 2 | 3 | 4; /** seconds of its beginning that are left out */ skip?: number }
		| { type: 'soundTitleOver' }
		/** a round begins whose highest banner is of this level (game/sounds.ts bannerOf) */
		| { type: 'soundFanfares'; level: number };
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import { stateBetDerived, stateModal, stateSoundDerived } from 'state-shared';
	import { base } from '$app/paths';

	import { createAudioEngine, type AudioEngine } from '../game/audioEngine';
	import { getContext } from '../game/context';
	import { debugging } from '../game/debug';
	import { board } from '../game/stateGame.svelte';

	/**
	 * Where the show's sound events meet the player (game/audioEngine.ts). Two kinds of sound are not events but follow what
	 * is on the screen (the empty board, the lake), and the panels.
	 */
	const context = getContext();
	const played: { at: number; what: string; name: string; from: number }[] = [];
	const engine: AudioEngine | null = createAudioEngine({
		root: `${base}/assets/audio/lake`,
		log: debugging ? (entry) => played.push({ ...entry, at: +entry.at.toFixed(3), from: +entry.from.toFixed(3) }) : undefined,
	});
	/** the short sounds are decoded: a loop that was wanted before that can start now */
	let ready = $state(false);

	/** Reels that land together (stop button) are put this far apart on the audio clock, so six are heard. */
	const REEL_STOP_MIN_GAP = 0.06;
	let nextReelStop = 0;
	const reelStop = (name: SfxName, rate?: number) => {
		if (!engine) return;
		const now = engine.ctx.currentTime;
		const at = Math.max(now, nextReelStop);
		nextReelStop = at + REEL_STOP_MIN_GAP;
		engine.play(name, { rate, delay: at - now });
	};

	context.eventEmitter.subscribeOnMount({
		soundPressGeneral: () => engine?.play('ui_click'),
		soundPressBet: () => engine?.play('spin_press'),
		soundMusic: ({ name, delay }) => engine?.music(name, { delay }),
		soundMusicOff: ({ seconds }) => engine?.musicOff(seconds),
		soundMusicNext: ({ name }) => engine?.prepareMusic(name),
		soundOnce: ({ name, rate, delay, hitIn }) => (/^reel_stop_/.test(name) ? reelStop(name, rate) : engine?.play(name, { rate, delay, hitIn })),
		soundLoop: ({ name, fade, rate, level, after }) => engine?.loop(name, { fade, rate, level, after }),
		soundLoopEnd: ({ name, fade }) => engine?.endLoop(name, fade),
		soundDuck: ({ type: _type, ...how }) => engine?.duck(how),
		soundRelease: ({ seconds }) => engine?.release(seconds),
		soundMusicUnder: ({ end, name }) => engine?.under({ name, tail: end ? TAILS[end] : 0 }),
		soundTitle: ({ step, before, skip }) => (step === 'max' ? engine?.title('max_win', undefined, undefined, skip) : engine?.title(`bigwin_start_${step}`, `bigwin_loop_${step}`, before && `bigwin_loop_${before}`)),
		soundTitleOver: () => engine?.titleOver(),
		soundFanfares: ({ level }) => engine?.loadFanfares(level),
	});

	/** a loop that is on for as long as something is true, at the level it is given */
	const follow = (name: LoopName, level: () => number, fadeIn: number, fadeOut: number) => {
		$effect(() => {
			const to = ready ? level() : 0;
			if (to > 0) engine?.loop(name, { fade: fadeIn, level: to });
			else engine?.endLoop(name, fadeOut);
		});
	};

	const stateGame = context.stateGame;
	const hallShown = $derived(context.stateApp.loaded && !context.stateLayout.showLoadingScreen);
	const byTheLake = $derived(hallShown && !stateGame.featureSplashShow && !stateGame.winCelebrationShow);
	/** the old board is out and the answer has not come: heard only when it takes a while */
	const waiting = $derived(board.reels.every((reel) => reel.reelState.motion === 'empty'));
	let waitsLong = $state(false);
	$effect(() => {
		if (!waiting) return void (waitsLong = false);
		const timer = setTimeout(() => (waitsLong = true), 150);
		return () => clearTimeout(timer);
	});
	follow('wait_loop', () => (waitsLong ? 1 : 0), 0.1, 0.1);
	// the lake is heard while nothing else has the screen
	follow('lake_loop', () => (byTheLake ? 1 : 0), 0.6, 0.1);

	// ── the panels ──────────────────────────────────────────────────────────────────────────────────────────────────
	const BOOKS = ['gameRules', 'payTable', 'settings'];
	let openPanel: string | null = null;
	$effect(() => {
		const name = stateModal.modal?.name ?? null;
		if (name === openPanel) return;
		if (name === 'message' || name === 'error') engine?.play('ui_blip');
		else if (name === 'buyBonus' && openPanel !== 'buyBonusConfirm') engine?.play('buy_open');
		else if (name && BOOKS.includes(name)) engine?.play('ui_menu_open');
		else if (!name && openPanel === 'buyBonusConfirm') {
			engine?.play('buy_confirm');
			engine?.duck({ db: -4, hold: 1 });
		} else if (!name && openPanel && [...BOOKS, 'buyBonus'].includes(openPanel)) engine?.play('ui_menu_close');
		openPanel = name;
	});
	let wasAuto = false;
	$effect(() => {
		const auto = stateBetDerived.hasAutoBetCounter();
		if (wasAuto && !auto) engine?.play('autoplay_stop');
		wasAuto = auto;
	});

	// every sound follows the setting at once
	$effect(() => engine?.setVolumes(stateSoundDerived.volumeMusic(), stateSoundDerived.volumeSoundEffect()));

	// The sounds load with the pictures; the music waits for the hall. Once: from then on the round says what is played.
	let opened = false;
	$effect(() => {
		if (!hallShown || opened) return;
		opened = true;
		engine?.music('bgm_base');
		// the banner's files, a little later: the pictures and the music come first
		setTimeout(() => void engine?.fetchHeavy(), 3000);
	});

	onMount(() => {
		if (!engine) return;
		void engine.loadEffects().then(() => (ready = true));
		if (debugging) {
			// what really leaves the limiter, so a run can prove that something is heard: `level` of the last 46 ms, `peak` of the last 186
			const meter = engine.ctx.createAnalyser();
			meter.fftSize = 8192;
			engine.out.connect(meter);
			const wave = new Float32Array(meter.fftSize);
			(window as unknown as { __LAKE_AUDIO__: () => unknown }).__LAKE_AUDIO__ = () => {
				meter.getFloatTimeDomainData(wave);
				const last = wave.subarray(-2048);
				const peak = wave.reduce((most, x) => Math.max(most, Math.abs(x)), 0);
				return { ...engine.state(), level: +Math.sqrt(last.reduce((sum, x) => sum + x * x, 0) / last.length).toFixed(4), peak: +peak.toFixed(3), ready, played };
			};
		}
		return engine.destroy;
	});
</script>
