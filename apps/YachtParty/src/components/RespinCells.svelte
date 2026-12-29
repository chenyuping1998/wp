<script lang="ts">
	/**
	 * The cells that spin on their own (a respin, a reel-in): each one is a little reel of its own, a strip of the
	 * plain symbols running down through that cell only, blurred along the run like the full reels
	 * (ReelMotion.svelte). Symbol.svelte hides the cell's own symbol until its stop, then lands it.
	 * 12-06: replaces the greybox stand-in (one half-transparent symbol flickering in place).
	 * Board units, drawn by Board.svelte over the reels and under the unmasked layer (held scatters stand over it).
	 * One mask for all of them (a union of the cells), always mounted: a pixi-svelte mask that unmounts leaves
	 * its parent's mask dangling.
	 */
	import { BlurFilter } from 'pixi.js';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import { fx } from '../game/stateFx.svelte';
	import { clock } from '../game/clock.svelte';
	import { SYMBOL_SIZE, SYMBOL_SCALE, SYMBOL_KEY } from '../game/constants';

	const S = SYMBOL_SIZE;
	const TILE = S * SYMBOL_SCALE;
	/** the plain symbols only (a scatter or a guest running by would read as a landing) */
	const KEYS = (['H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4', 'L5'] as const).map((n) => SYMBOL_KEY[n]);
	/** ms for one symbol to run through the cell */
	const PER = 80;
	/** the cell window, inset so the run stays inside the painted well, with the tiles' round corners */
	const INSET = (S - TILE) / 2 + 2;
	const now = $derived(clock.now);
	const live = $derived.by(() => {
		const r = fx.respin;
		if (!r) return [];
		return r.cells
			.filter((k) => now >= r.start && now < (r.stops[k] ?? Infinity))
			.map((k) => {
				const [reel, row] = k.split(',').map(Number);
				return { k, reel, row, seed: reel * 3 + row * 5 };
			});
	});
	const step = $derived(Math.floor(now / PER));
	const frac = $derived((now % PER) / PER);
	/** the symbol in slot j (-1 above, 0 in the cell, 1 below) of a cell's strip; it moves down one slot per step */
	const keyAt = (seed: number, j: number) => KEYS[(((step - j + seed) % KEYS.length) + KEYS.length) % KEYS.length];
	const filter = new BlurFilter({ strengthX: 0, strengthY: 14, quality: 3, kernelSize: 9 });
	const filters = [filter];
	const SLOTS = [-1, 0, 1];
</script>

<Container filters={live.length ? filters : []}>
	<Graphics
		isMask
		draw={(g) => {
			if (!live.length) {
				g.rect(0, 0, 1, 1).fill(0xffffff);
				return;
			}
			for (const c of live) g.roundRect(c.reel * S + INSET, c.row * S + INSET, S - 2 * INSET, S - 2 * INSET, (S - 2 * INSET) * 0.14).fill(0xffffff);
		}}
	/>
	{#each live as c (c.k)}
		{#each SLOTS as j (j)}
			<Sprite key={keyAt(c.seed, j)} anchor={0.5} x={S * (c.reel + 0.5)} y={S * (c.row + 0.5 + j + frac)} width={TILE} height={TILE} />
		{/each}
	{/each}
</Container>
