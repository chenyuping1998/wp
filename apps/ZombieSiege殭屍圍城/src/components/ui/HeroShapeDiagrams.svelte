<script lang="ts">
	import assets from '../../game/assets';
	import { HERO_NAME, HERO_OF_SHAPE, HERO_SKILL, type HeroShape } from '../../game/featureRules';

	/**
	 * Hero Squad rules page (12-11): the three shapes at their three levels as mini boards, the HERO cell as the
	 * owner's badge and the covered cells as its WILD tiles. One definition with the maths: hero_area() in
	 * math-sdk/games/HeroSquad英雄小隊/game_config.py (column / row L3 take the next reel / row, the previous at the edge).
	 */
	const N = 5;
	type Cell = [number, number];
	const area = (shape: HeroShape, level: number, reel: number, row: number): Cell[] => {
		const out: Cell[] = [];
		const add = (c: number, r: number) => {
			if (c >= 0 && c < N && r >= 0 && r < N && !out.some(([a, b]) => a === c && b === r)) out.push([c, r]);
		};
		if (shape === 'column') {
			if (level === 1) for (let r = row; r < N; r++) add(reel, r);
			else {
				const reels = level >= 3 ? [reel, reel < N - 1 ? reel + 1 : reel - 1] : [reel];
				reels.forEach((c) => { for (let r = 0; r < N; r++) add(c, r); });
			}
		} else if (shape === 'row') {
			if (level === 1) for (let c = reel; c < N; c++) add(c, row);
			else {
				const rows = level >= 3 ? [row, row < N - 1 ? row + 1 : row - 1] : [row];
				rows.forEach((r) => { for (let c = 0; c < N; c++) add(c, r); });
			}
		} else if (level === 1) {
			[[0, 0], [-1, 0], [1, 0], [0, -1], [0, 1]].forEach(([dc, dr]) => add(reel + dc, row + dr));
		} else {
			for (let dc = -1; dc <= 1; dc++) for (let dr = -1; dr <= 1; dr++) add(reel + dc, row + dr);
			if (level >= 3) [[-2, 0], [2, 0], [0, -2], [0, 2]].forEach(([dc, dr]) => add(reel + dc, row + dr));
		}
		return out;
	};
	// example anchors: the column and row shapes from a cell near the start, the cross in the middle
	const ANCHOR: Record<HeroShape, Cell> = { column: [1, 1], row: [1, 1], cross: [2, 2] };
	const SHAPES: HeroShape[] = ['column', 'row', 'cross'];
	const src = (key: string) => (assets as unknown as Record<string, { src?: string }>)[key]?.src ?? '';
	const TILE: Record<string, string> = { knight: 'hsKnightTile', mage: 'hsMageTile', archer: 'hsArcherTile' };
	const BADGE: Record<string, string> = { knight: 'hhCarRest', mage: 'hsHeroBadgeM', archer: 'hsHeroBadgeA' };
	const rows = SHAPES.map((shape) => {
		const hero = HERO_OF_SHAPE[shape];
		const [ar, aw] = ANCHOR[shape];
		return {
			shape,
			hero,
			tile: src(TILE[hero]),
			badge: src(BADGE[hero]),
			levels: [1, 2, 3].map((level) => ({ level, cells: area(shape, level, ar, aw), anchor: ANCHOR[shape] })),
		};
	});
	const isIn = (cells: Cell[], c: number, r: number) => cells.some(([a, b]) => a === c && b === r);
</script>

<div class="hs-shapes">
	{#each rows as row (row.shape)}
		<div class="hs-shape-row">
			<div class="hs-shape-who">
				<img src={row.badge} alt="" aria-hidden="true" />
				<span class="hs-shape-name">{HERO_NAME[row.hero]}</span>
				<span class="hs-shape-skill">{HERO_SKILL[row.hero]}</span>
			</div>
			{#each row.levels as lv (lv.level)}
				<figure class="hs-shape">
					<div class="hs-grid">
						{#each Array(N) as _, r (r)}
							{#each Array(N) as _, c (c)}
								{#if lv.anchor[0] === c && lv.anchor[1] === r}
									<span class="hs-cell hero" style:background-image={`url(${row.badge})`}></span>
								{:else if isIn(lv.cells, c, r)}
									<span class="hs-cell wild" style:background-image={`url(${row.tile})`}></span>
								{:else}
									<span class="hs-cell"></span>
								{/if}
							{/each}
						{/each}
					</div>
					<figcaption>Lv {lv.level}</figcaption>
				</figure>
			{/each}
		</div>
	{/each}
</div>

<style>
	.hs-shapes {
		display: flex;
		flex-direction: column;
		gap: 0.7rem;
		margin-top: 0.6rem;
	}
	.hs-shape-row {
		display: grid;
		grid-template-columns: 5.2rem repeat(3, minmax(0, 4.6rem));
		gap: 0.55rem;
		align-items: center;
	}
	.hs-shape-who {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.1rem;
		text-align: center;
	}
	.hs-shape-who img {
		width: 2.4rem;
		height: 2.4rem;
		image-rendering: pixelated;
	}
	.hs-shape-name {
		font-weight: 700;
		letter-spacing: 0.08em;
		font-size: 0.8rem;
	}
	.hs-shape-skill {
		font-size: 0.66rem;
		letter-spacing: 0.06em;
		opacity: 0.75;
	}
	.hs-shape {
		margin: 0;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.2rem;
	}
	.hs-grid {
		display: grid;
		grid-template-columns: repeat(5, 1fr);
		gap: 2px;
		width: 100%;
		aspect-ratio: 1;
	}
	.hs-cell {
		background: rgba(255, 255, 255, 0.08);
		border-radius: 1px;
		background-size: cover;
		background-position: center;
		image-rendering: pixelated;
	}
	.hs-cell.hero {
		background-color: rgba(255, 255, 255, 0.18);
		background-size: 92%;
		background-repeat: no-repeat;
	}
	figcaption {
		font-size: 0.7rem;
		letter-spacing: 0.08em;
		opacity: 0.8;
	}
</style>
