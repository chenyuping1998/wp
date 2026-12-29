<script lang="ts" module>
	export type EmitterEventScatterBurst = {
		type: 'scatterBurst';
		positions: { reel: number; row: number }[];
	};
</script>

<script lang="ts">
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE } from '../game/constants';
	import { stateGame } from '../game/stateGame.svelte';
	import type { Position } from '../game/types';
	import { getSymbolX } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';
	import FxBurst from './FxBurst.svelte';

	// Free-game trigger celebration: painted stars thrown off every Scatter, staggered left to right so the board lights up
	// as a wave. One burst per Scatter the player SEES: a 2x2 Scatter is four entries in `positions` and used to throw four,
	// each with two code-drawn rings and a grey glow, and all of them one row too high (rows here are 0-based, there are no
	// padding rows in this game's books). Found on film 12-22; the ring and glow are gone, the win beat and the gold frame
	// already say which symbol it is.
	const context = getContext();

	type Burst = { id: number; x: number; y: number; scale: number; delay: number };
	let bursts = $state<Burst[]>([]);
	let nextId = 0;

	const mean = (values: number[]) => values.reduce((sum, v) => sum + v, 0) / values.length;

	const symbolsOf = (positions: Position[]) => {
		const groups = new Map<string, { size: number; cells: Position[] }>();
		for (const pos of positions) {
			const bar = stateGame.bars.find((b) => b.size > 1 && pos.reel >= b.reel && pos.reel < b.reel + b.size);
			const key = bar ? `${bar.reel}:${Math.floor((pos.row + bar.offset) / bar.size)}` : `${pos.reel},${pos.row}`;
			const group = groups.get(key) ?? { size: bar?.size ?? 1, cells: [] };
			group.cells.push(pos);
			groups.set(key, group);
		}
		return [...groups.values()].sort((a, b) => a.cells[0].reel - b.cells[0].reel);
	};

	context.eventEmitter.subscribeOnMount({
		scatterBurst: ({ positions }) => {
			bursts = [
				...bursts,
				...symbolsOf(positions).map(({ size, cells }, index) => ({
					id: nextId++,
					// the middle of what is on the board: a block may be cut by its top or bottom edge
					x: mean(cells.map((cell) => getSymbolX(cell.reel))),
					y: mean(cells.map((cell) => (cell.row + 0.5) * SYMBOL_SIZE)),
					scale: Math.min(2.4, 0.5 + 0.65 * size),
					delay: index * 110,
				})),
			];
		},
	});
</script>

<BoardContainer>
	{#each bursts as burst (burst.id)}
		<FxBurst
			x={burst.x}
			y={burst.y}
			scale={burst.scale}
			starsOnly
			delay={burst.delay}
			oncomplete={() => (bursts = bursts.filter((b) => b.id !== burst.id))}
		/>
	{/each}
</BoardContainer>
