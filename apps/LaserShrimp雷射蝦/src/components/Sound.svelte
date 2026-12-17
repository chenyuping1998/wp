<script lang="ts" module>
	export type EmitterEventSound =
		| { type: 'soundOnce'; name: string; forcePlay?: boolean }
		| { type: 'soundMusic'; name: string }
		| { type: 'soundLoop'; name: string }
		| { type: 'soundStop'; name: string }
		| { type: 'soundFade'; name: string; from: number; to: number; duration: number }
		| { type: 'soundCue'; cue: string; variant?: unknown; turbo?: boolean; priority?: number }
		| { type: 'soundWinCount'; duration: number; signal: AbortSignal }
		| { type: 'soundBigWinBlast'; tier?: 1 | 2 | 3 | 4 | 5 }
		| { type: 'soundTransitionBlast' }
		| { type: 'soundUnlock' }
		| { type: 'soundLaserDucking'; active: boolean }
		| { type: 'soundScatterCounterIncrease' }
		| { type: 'soundScatterCounterClear' };
</script>

<script lang="ts">
	// The original build's audio, unchanged: one effects sprite with a cue table
	// (game/audio-cues.generated.json) and three loops — main, free, and the
	// count-up bed. Music crossfades on the beat between the two scenes and ducks
	// under the overlays.
	import { onMount } from 'svelte';
	import { assets } from '$app/paths';
	import { stateSoundDerived } from 'state-shared';
	import { getContext } from '../game/context';
	import { createSound } from '../game/laserSound.js';

	const context = getContext();
	const { entered }: { entered: boolean } = $props();
	const sound = createSound(assets + '/assets/audio/laser-shrimp/');

	onMount(() => {
		sound.prepare();
		const unlock = () => void sound.unlock();
		window.addEventListener('pointerdown', unlock, { passive: true, capture: true });
		window.addEventListener('keydown', unlock, { capture: true });
		return () => {
			window.removeEventListener('pointerdown', unlock, true);
			window.removeEventListener('keydown', unlock, true);
			sound.close();
		};
	});

	$effect(() => {
		sound.setLevels(stateSoundDerived.volumeSoundEffect(), stateSoundDerived.volumeMusic());
	});
	$effect(() => {
		if (entered) sound.music(context.stateGame.gameType === 'freegame' ? 'free' : 'main', .68);
	});

	let overlays = 0;
	let lasers = false;
	const syncDucking = () => sound.duck(overlays || lasers ? 0.42 : 1, 0.12);
	const overlay = (on: boolean) => {
		overlays = Math.max(0, overlays + (on ? 1 : -1));
		syncDucking();
	};

	const TIERS = ['tier1', 'tier2', 'tier3', 'tier3', 'tier3'];

	context.eventEmitter.subscribeOnMount({
		soundUnlock: () => void sound.unlock(),
		soundLaserDucking: ({ active }) => { lasers = active; syncDucking(); },
		laserReset: () => { lasers = false; syncDucking(); },
		soundOnce: ({ name }) => {
			if (name.startsWith('sfx_scatter')) sound.play('beacon', Math.min(4, context.stateGame.scatterCounter));
			else if (name === 'sfx_btn_spin') sound.play('spin');
			else if (name.startsWith('sfx_btn')) sound.play('consoleSelect', 1);
		},
		soundCue: ({ cue, variant }) => sound.play(cue, variant),
		soundBigWinBlast: ({ tier }) => sound.play(TIERS[(tier ?? 1) - 1]),
		soundWinCount: ({ duration, signal }) => {
			sound.counting(true);
			const stop = () => sound.counting(false);
			const timer = setTimeout(stop, duration);
			signal.addEventListener('abort', () => {
				clearTimeout(timer);
				stop();
			});
		},
		soundTransitionBlast: () => {},
		soundScatterCounterIncrease: () => context.stateGame.scatterCounter++,
		soundScatterCounterClear: () => (context.stateGame.scatterCounter = 0),
		winShow: () => overlay(true),
		winHide: () => overlay(false),
		freeSpinIntroShow: () => overlay(true),
		freeSpinIntroHide: () => overlay(false),
		freeSpinOutroShow: () => overlay(true),
		freeSpinOutroHide: () => overlay(false),
	});
</script>
