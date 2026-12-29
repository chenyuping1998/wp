<script lang="ts">
	import { Sprite } from 'pixi-svelte';

	import { SYMBOL_SIZE } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import { winLines } from '../game/winLines.svelte';

	/**
	 * Feathers and brass tokens fly up from every paying cell as the bird passes, turn over and sink: the painted pieces of
	 * the big win, a few of them. Fewer per cell when the board is full, so it stays a flutter.
	 */
	const PIECES = ['swFall_feather1', 'swFall_token1', 'swFall_feather3', 'swFall_feather2', 'swFall_token2', 'swFall_feather5'] as const;
	const LIFE = 820;
	const hash = (n: number) => {
		const v = Math.sin(n * 91.7 + 47.3) * 15731.743;
		return v - Math.floor(v);
	};
	const flecks = $derived.by(() => {
		const cells = Object.entries(winLines.passes);
		const each = cells.length <= 4 ? 4 : cells.length <= 7 ? 3 : 2;
		return cells.flatMap(([id, [at]]) => {
			const [reel, row] = id.split(',').map(Number);
			return Array.from({ length: each }, (_, i) => {
				const seed = reel * 31 + row * 7 + i * 13;
				const angle = -Math.PI / 2 + ((i + 0.5) / each - 0.5) * 2.5 + (hash(seed) - 0.5) * 0.4;
				return {
					id: `${id},${i}`,
					key: PIECES[(reel * 2 + row * 3 + i) % PIECES.length],
					at: at + 60 + 30 * i,
					x: getSymbolX(reel),
					y: (row + 0.42) * SYMBOL_SIZE,
					vx: Math.cos(angle) * (150 + 90 * hash(seed + 1)),
					vy: Math.sin(angle) * (190 + 90 * hash(seed + 2)),
					turn: (hash(seed + 3) - 0.5) * 9,
					start: hash(seed + 4) * 6,
					size: 27 + 13 * hash(seed + 5),
				};
			});
		});
	});
</script>

{#each flecks as fleck (fleck.id)}
	{@const u = (winLines.at - fleck.at) / LIFE}
	{@const s = (Math.max(0, u) * LIFE) / 1000}
	<Sprite
		key={fleck.key}
		visible={u > 0 && u < 1}
		anchor={0.5}
		x={fleck.x + fleck.vx * s * (1 - 0.35 * u)}
		y={fleck.y + fleck.vy * s + 260 * s * s}
		width={fleck.size * Math.min(1, u * 7)}
		height={fleck.size * Math.min(1, u * 7) * (0.35 + 0.65 * Math.abs(Math.cos(fleck.start + u * 5)))}
		rotation={fleck.start + fleck.turn * s}
		alpha={u > 0.72 ? Math.max(0, (1 - u) / 0.28) : 1}
	/>
{/each}
