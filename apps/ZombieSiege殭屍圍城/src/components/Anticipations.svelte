<script lang="ts">
	import { onMount } from 'svelte';
	import { OnMount } from 'components-shared';
	import { SECOND } from 'constants-shared/time';

	import { getContext } from '../game/context';
	import { musicClock } from '../game/musicClock';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { BOARD_ART_DOT as U, SYMBOL_WIDTH, BOARD_SIZES } from '../game/constants';
	import BoardContainer from './BoardContainer.svelte';

	/**
	 * Two flares down: each later reel is teased one at a time between two strings of flare lights burning down towards
	 * the floor (whole art px, one in three lit). They go out when the reel stops.
	 */
	const context = getContext();

	const framed = $derived(
		context.stateGame.board.map(
			(reel, i) =>
				reel.reelState.anticipating && reel.reelState.motion !== 'stopped',
		),
	);
	const teasing = $derived(context.stateGame.board.some((reel) => reel.reelState.anticipating && reel.reelState.motion !== 'stopped'));

	let beats = $state(0);
	onMount(() => {
		let raf = 0;
		const start = performance.now();
		const tick = (now: number) => {
			beats = musicClock.beatsAt(now) ?? (now - start) / musicClock.beatMs();
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const drawLamps = (g: PixiGraphics) => {
		g.clear();
		// down a lamp every sixteenth, with the heart
		const at = Math.floor(beats * 4);
		framed.forEach((on, reel) => {
			if (!on) return;
			const x = reel * SYMBOL_WIDTH;
			const n = Math.floor(BOARD_SIZES.height / (8 * U));
			for (const left of [x + U, x + SYMBOL_WIDTH - 5 * U]) {
				g.rect(left, 0, 4 * U, BOARD_SIZES.height).fill(0x1c0618);
				for (let i = 0; i < n; i++) {
					const lit = (i + n * 3 - at) % 3 === 0;
					g.rect(left + U, (i * 8 + 2) * U, 2 * U, 4 * U).fill(lit ? 0xfc8718 : 0x652c23);
				}
			}
		});
	};
</script>

{#if teasing}
	<OnMount
		onmount={() => {
			context.eventEmitter.broadcast({ type: 'soundLoop', name: 'sfx_anticipation' });
			context.eventEmitter.broadcast({ type: 'soundFade', name: 'sfx_anticipation', from: 0, to: 1, duration: SECOND });
			context.eventEmitter.broadcast({ type: 'soundMusicDuck' });
			context.stateGame.castReaction = { kind: 'watch', seq: context.stateGame.castReaction.seq + 1 };
			return () => {
				context.eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_anticipation' });
				context.eventEmitter.broadcast({ type: 'soundMusicRelease' });
			};
		}}
	/>
{/if}

<BoardContainer>
	<Graphics draw={drawLamps} zIndex={12} />
</BoardContainer>
