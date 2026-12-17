<script lang="ts">
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { BOARD_SIZES, CELL_W } from '../game/constants';
	import { getContext } from '../game/context';
	import { ease, reducedMotion } from '../game/motion';
	import { cellCenter } from '../game/utils';

	const { stateGame, eventEmitter } = getContext();
	const reel = $derived(stateGame.gameType === 'basegame' && stateGame.landedBeacons.length === 3
		? stateGame.board.findIndex(({ reelState }) => reelState.anticipating && reelState.motion === 'spinning')
		: -1);
	let elapsed = $state(0);

	$effect(() => {
		if (reel < 0) return;
		const start = performance.now();
		elapsed = 0;
		if (reducedMotion()) return;
		let frame = 0;
		const tick = (now: number) => {
			elapsed = now - start;
			frame = requestAnimationFrame(tick);
		};
		frame = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(frame);
	});

	const listening = $derived(reel >= 0);
	$effect(() => {
		if (!listening) return;
		eventEmitter.broadcast({ type: 'soundCue', cue: 'beaconLink', variant: 2 });
		eventEmitter.broadcast({ type: 'soundCue', cue: 'tension' });
		// The shrimp leans in to watch the last reel, then lets go when it stops.
		eventEmitter.broadcast({ type: 'castPlay', name: 'lookout' });
		return () => eventEmitter.broadcast({ type: 'castPlay', name: 'idle' });
	});

	function draw(g: PixiGraphics) {
		const x = reel * CELL_W;
		const gold = 0xffbc56;
		const pulse = reducedMotion() ? .65 : .5 + .5 * Math.sin(elapsed / 105);
		const scanner = 10 + (BOARD_SIZES.height - 20) * ease((elapsed % 740) / 740);
		g.roundRect(x + 6, 6, CELL_W - 12, BOARD_SIZES.height - 12, 11)
			.fill({ color: gold, alpha: .07 + .07 * pulse })
			.stroke({ color: gold, width: 7, alpha: .25 + .24 * pulse });
		g.roundRect(x + 9, 9, CELL_W - 18, BOARD_SIZES.height - 18, 8)
			.stroke({ color: 0xffedba, width: 1.8, alpha: .63 + .30 * pulse });
		for (const edge of [x + 8, x + CELL_W - 8]) {
			g.moveTo(edge, Math.max(9, scanner - 70)).lineTo(edge, scanner)
				.stroke({ color: gold, width: 11, alpha: .24, cap: 'round' });
			g.moveTo(edge, Math.max(9, scanner - 27)).lineTo(edge, scanner)
				.stroke({ color: 0xfff2c9, width: 3.6, alpha: .88, cap: 'round' });
		}
		for (const [i, position] of stateGame.landedBeacons.entries()) {
			const { x, y } = cellCenter(position);
			const wave = reducedMotion() ? .30 : ((elapsed + i * 97) % 660) / 660;
			g.ellipse(x, y + 30, 47, 12).fill({ color: gold, alpha: .15 + .14 * pulse });
			g.ellipse(x, y, 44 + 11 * wave, 43 + 11 * wave)
				.stroke({ color: gold, width: 3.4, alpha: .80 * (1 - wave) });
		}
	}
</script>

{#if listening}
	<Graphics label="Beacon anticipation" blendMode="add" {draw} />
{/if}
