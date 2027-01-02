<script lang="ts">
	import { onMount } from 'svelte';
	import { OnMount } from 'components-shared';
	import { SECOND } from 'constants-shared/time';

	import { getContext } from '../game/context';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { BOARD_ART_DOT as U, SYMBOL_WIDTH, BOARD_SIZES } from '../game/constants';
	import BoardContainer from './BoardContainer.svelte';

	/**
	 * Two story books down: each later reel is teased one at a time between two strips of wolf tracks: the prints come up
	 * the strips one after the other (whole art px). They go when the reel stops.
	 */
	const context = getContext();

	const framed = $derived(
		context.stateGame.board.map(
			(reel, i) =>
				reel.reelState.anticipating && reel.reelState.motion !== 'stopped',
		),
	);
	const teasing = $derived(context.stateGame.board.some((reel) => reel.reelState.anticipating && reel.reelState.motion !== 'stopped'));

	let t = $state(0);
	onMount(() => {
		let raf = 0;
		const start = performance.now();
		const tick = (now: number) => {
			t = (now - start) / 1000;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const drawTracks = (g: PixiGraphics) => {
		g.clear();
		const at = Math.floor(t * 10);
		const PAW = ['.x.x.', 'x...x', '.xxx.', 'xxxxx', '.x.x.'];
		framed.forEach((on, reel) => {
			if (!on) return;
			const x = reel * SYMBOL_WIDTH;
			const n = Math.floor(BOARD_SIZES.height / (14 * U));
			[x, x + SYMBOL_WIDTH - 9 * U].forEach((left, side) => {
				g.rect(left, 0, 9 * U, BOARD_SIZES.height).fill(0x2b1a1e);
				g.rect(left + U, 0, 7 * U, BOARD_SIZES.height).fill(0x1f2348);
				for (let i = 0; i < n; i++) {
					// counted from the floor up; the newest print is the bright one
					const age = (((at - i * 2 - side) % (n * 2)) + n * 2) % (n * 2);
					const color = age < 2 ? 0xfff0b8 : age < 6 ? 0xf8cf52 : 0x343b73;
					const top = BOARD_SIZES.height - (i * 14 + 11) * U;
					PAW.forEach((row, j) => [...row].forEach((c, m) => c === 'x' && g.rect(left + (2 + m) * U, top + j * U, U, U)));
					g.fill(color);
				}
			});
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
	<Graphics draw={drawTracks} zIndex={12} />
</BoardContainer>
