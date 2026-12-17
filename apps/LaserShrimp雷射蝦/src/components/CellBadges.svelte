<script lang="ts">
	// The live cell multipliers (×2..×16) as tags in each charged cell's corner,
	// and a brass lock frame round every free-game Wild held in place.
	import { onDestroy } from 'svelte';
	import { Container, Graphics, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, CELL_W } from '../game/constants';
	import { drawFactorPlate, factorBadge, factorTextStyle } from '../game/factorBadge';
	import { ease, playMotion } from '../game/motion';

	const { eventEmitter } = getContext();
	let landing = $state.raw<{ key: string; progress: number } | null>(null);
	let token = 0;
	function clearLanding() {
		token++;
		landing = null;
	}
	onDestroy(clearLanding);
	eventEmitter.subscribeOnMount({
		laserReset: clearLanding,
		factorBadgeDock: ({ key, turbo }) => {
			const mine = ++token;
			const duration = turbo ? 166 : 250;
			landing = { key, progress: 0 };
			void playMotion(duration, (age) => {
				landing = { key, progress: age / duration };
			}, () => token === mine).then(() => {
				if (token === mine) landing = null;
			});
		},
	});

	function drawDock(g: PixiGraphics, factor: number, progress: number) {
		const { width, edge, shine, power } = factorBadge(factor);
		const p = ease(progress);
		const opacity = Math.sin(Math.PI * progress) * (.31 + power * .60);
		for (const side of [-1, 1]) {
			const x = side * (width * .31 + (13 + 15 * power) * p);
			g.moveTo(x, 10 + 4 * p).lineTo(x + side * (5 + 9 * power * p), 7 + 5 * p)
				.stroke({ color: edge, width: 1.8 + 1.9 * power, alpha: opacity, cap: 'round' });
			if (factor >= 8) {
				const y = -8 - 15 * p;
				g.moveTo(x, y).lineTo(x + side * 8 * power, y - 3)
					.stroke({ color: shine, width: 1.7, alpha: opacity * .81, cap: 'round' });
			}
		}
		g.ellipse(0, 11, width * (.32 + .24 * p), 5 + 3 * p).fill({ color: edge, alpha: opacity * .33 });
	}

	const cells = $derived(
		Object.entries(stateGame.cellFactors).map(([key, factor]) => {
			const [reel, row] = key.split(',').map(Number);
			return { key, reel, row, factor, locked: key in stateGame.locks };
		}),
	);
</script>

{#each cells as cell (cell.key)}
	{@const x = cell.reel * CELL_W}
	{@const y = (cell.row - 1) * SYMBOL_SIZE}
	{@const tag = factorBadge(cell.factor)}
	<Container {x} {y}>
		{#if cell.locked}
			<Graphics
				draw={(g) => {
					g.roundRect(5, 4, CELL_W - 10, SYMBOL_SIZE - 8, 12).stroke({ color: 0xffc94a, width: 4, alpha: 0.95 });
					g.roundRect(9, 8, CELL_W - 18, SYMBOL_SIZE - 16, 9).stroke({ color: 0x3a2306, width: 2, alpha: 0.7 });
				}}
			/>
		{/if}
		{#if stateGame.flightKey !== cell.key}
			{@const p = landing?.key === cell.key ? landing.progress : 1}
			{@const spring = Math.sin(p * Math.PI * 2) * (1 - p) ** 2}
			<Container x={tag.x} y={tag.y}>
				{#if p < 1}
					<Graphics blendMode="add" draw={(g) => drawDock(g, cell.factor, p)} />
				{/if}
				{#if cell.factor < 4}
				<Container scale={{ x: 1 + .22 * spring, y: 1 - .26 * spring }}>
					<Graphics draw={(g) => drawFactorPlate(g, cell.factor)} />
					<Text
						anchor={0.5}
						text={'×' + cell.factor}
						style={factorTextStyle(cell.factor)}
					/>
				</Container>
				{/if}
			</Container>
		{/if}
	</Container>
{/each}
