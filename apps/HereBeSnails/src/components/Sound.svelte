<script lang="ts" module>
	import type { BgmName, LoopName, SfxName } from '../game/sounds';

	export type EmitterEventSound =
		/** the music that belongs to where the round is now. Asking for the running track changes nothing, so it is asked every spin */
		| { type: 'soundMusic'; name: BgmName; delay?: number }
		| { type: 'soundMusicOff'; seconds: number }
		/** it will be asked for soon: have it decoded */
		| { type: 'soundMusicNext'; name: BgmName }
		/** GILT TRIP: how much of its second layer is heard, 0 to 1 */
		| { type: 'soundGiltDrive'; level: number }
		/** `hitIn`: the stroke in the file falls that many seconds from now */
		| { type: 'soundOnce'; name: SfxName; rate?: number; delay?: number; hitIn?: number }
		| { type: 'soundLoop'; name: LoopName; fade?: number; rate?: number; level?: number; after?: LoopName }
		| { type: 'soundLoopEnd'; name: LoopName; fade?: number }
		/** the music steps back; `hold`: and returns by itself */
		| { type: 'soundDuck'; db: number; hz?: number; inS?: number; hold?: number; back?: number }
		| { type: 'soundRelease'; seconds?: number }
		/** a title of the big-win banner: 1 BIG WIN to 4, 'max' the cap. `before`: the one it climbs from */
		| { type: 'soundTitle'; step: 1 | 2 | 3 | 4 | 'max'; before?: 1 | 2 | 3 | 4 }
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
	import { beastShow } from '../game/beastShow.svelte';
	import { debugging } from '../game/debug';
	import { board } from '../game/stateGame.svelte';

	/**
	 * Where the show's sound events meet the player (game/audioEngine.ts). Two kinds of sound are not events but follow what
	 * is on the screen (the empty page's rustle, the quill in the margin, a reward that waits), and the panels.
	 */
	const context = getContext();
	const played: { at: number; what: string; name: string; from: number }[] = [];
	const engine: AudioEngine | null = createAudioEngine({
		root: `${base}/assets/audio/marg`,
		log: debugging ? (entry) => played.push({ ...entry, at: +entry.at.toFixed(3), from: +entry.from.toFixed(3) }) : undefined,
	});
	/** the short sounds are decoded: a loop that was wanted before that can start now */
	let ready = $state(false);

	/** Reels that land together (stop button) are put this far apart on the audio clock, so seven are heard. */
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
		soundGiltDrive: ({ level }) => engine?.setDrive(level),
		soundOnce: ({ name, rate, delay, hitIn }) => (/^reel_stop_/.test(name) ? reelStop(name, rate) : engine?.play(name, { rate, delay, hitIn })),
		soundLoop: ({ name, fade, rate, level, after }) => engine?.loop(name, { fade, rate, level, after }),
		soundLoopEnd: ({ name, fade }) => engine?.endLoop(name, fade),
		soundDuck: ({ type: _type, ...how }) => engine?.duck(how),
		soundRelease: ({ seconds }) => engine?.release(seconds),
		soundTitle: ({ step, before }) => (step === 'max' ? engine?.title('max_win') : engine?.title(`bigwin_start_${step}`, `bigwin_loop_${step}`, before && `bigwin_loop_${before}`)),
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
	const reading = $derived(hallShown && stateGame.scene === 'mg' && !stateGame.featureSplashShow && !stateGame.winCelebrationShow);
	/** the old board is out and the answer has not come: heard only when it takes a while */
	const waiting = $derived(board.reels.every((reel) => reel.reelState.motion === 'empty'));
	let waitsLong = $state(false);
	$effect(() => {
		if (!waiting) return void (waitsLong = false);
		const timer = setTimeout(() => (waitsLong = true), 150);
		return () => clearTimeout(timer);
	});
	follow('wait_rustle', () => (waitsLong ? 1 : 0), 0.1, 0.1);
	// the margin goes quiet while a reward is opened
	follow('margin_loop', () => (reading && !beastShow.shell && !beastShow.prize ? 1 : 0), 0.6, 0.1);
	follow('token_hover', () => (beastShow.seats.some((seat) => seat.reward) ? 1 : 0), 0.2, 0.15);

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
			// `level`: what really leaves the limiter, so a run can prove that something is heard
			const meter = engine.ctx.createAnalyser();
			meter.fftSize = 2048;
			engine.out.connect(meter);
			const wave = new Float32Array(meter.fftSize);
			(window as unknown as { __SNAILS_AUDIO__: () => unknown }).__SNAILS_AUDIO__ = () => {
				meter.getFloatTimeDomainData(wave);
				return { ...engine.state(), level: +Math.sqrt(wave.reduce((sum, x) => sum + x * x, 0) / wave.length).toFixed(4), ready, played };
			};
		}
		return engine.destroy;
	});
</script>
