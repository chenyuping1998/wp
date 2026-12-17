<script lang="ts">
	// Small box beside the board frame listing every ammunition type fired this spin, so the player can
	// still read which rounds were used after the per-shot name card has gone. Repeats stack as ×2, ×3.
	import { Container, Graphics, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { Tween } from 'svelte/motion';
	import { cubicOut } from 'svelte/easing';
	import { getContext } from '../game/context';
	import { GAME_FONT } from '../game/fonts';
	import { AMMO } from '../game/ammoFx';
	import { BOARD_BEZEL, BOARD_SIZES } from '../game/constants';
	import { reducedMotion } from '../game/motion';
	import type { AmmoKind } from '../game/typesBookEvent';
	import BoardContainer from './BoardContainer.svelte';

	const context = getContext();
	const W = 176, ROW = 30, HEAD = 40;
	const portrait = $derived(context.stateLayoutDerived.mainLayout().height > context.stateLayoutDerived.mainLayout().width);
	const rows = $derived.by(() => {
		const list: { kind: AmmoKind; count: number }[] = [];
		for (const kind of context.stateGame.ammoLog as AmmoKind[]) {
			const row = list.find((entry) => entry.kind === kind);
			if (row) row.count++;
			else list.push({ kind, count: 1 });
		}
		return list;
	});
	// Pop the row that just changed.
	const pop = new Tween(1);
	let fresh = $state<AmmoKind | ''>('');
	let seen = 0;
	$effect(() => {
		const log = context.stateGame.ammoLog;
		if (log.length > seen) {
			fresh = log[log.length - 1] as AmmoKind;
			if (!reducedMotion()) void pop.set(0, { duration: 0 }).then(() => pop.set(1, { duration: 320, easing: cubicOut }));
		}
		seen = log.length;
	});

	// Landscape: right of the frame, top-aligned with it. Portrait: under the frame, rows laid out in a strip.
	const height = $derived(HEAD + Math.max(1, rows.length) * ROW + 8);
	const at = $derived(portrait
		? { x: BOARD_SIZES.width / 2 - W / 2, y: BOARD_SIZES.height + BOARD_BEZEL.overhang.y + 64 }
		: { x: BOARD_SIZES.width + BOARD_BEZEL.overhang.x + 14, y: -BOARD_BEZEL.overhang.y + 10 });

	function plate(g: PixiGraphics, h: number) {
		g.clear();
		const cut = 9;
		const shape = [cut, 0, W - cut, 0, W, cut, W, h - cut, W - cut, h, cut, h, 0, h - cut, 0, cut];
		g.poly(shape).fill({ color: 0x08202b, alpha: .94 }).stroke({ color: 0x02090f, width: 5 });
		g.poly(shape).stroke({ color: 0xd5a148, width: 2, alpha: .9 });
		g.circle(12, 12, 2.6).fill(0xffc361);
		g.circle(W - 12, 12, 2.6).fill(0xffc361);
		g.moveTo(18, HEAD - 8).lineTo(W - 18, HEAD - 8).stroke({ color: 0x3d6c74, width: 1 });
	}
</script>

<BoardContainer>
	<Container label="Ammunition log" x={at.x} y={at.y}>
		<Graphics draw={(g) => plate(g, height)} />
		<Text text="AMMO" anchor={.5} x={W / 2} y={17} style={{ fontFamily: GAME_FONT, fontSize: 16, fill: 0xffe0a0, letterSpacing: 2 }} />
		{#if !rows.length}
			<Text text="—" anchor={.5} x={W / 2} y={HEAD + ROW / 2} alpha={.5} style={{ fontFamily: GAME_FONT, fontSize: 18, fill: 0x7d9aa6 }} />
		{/if}
		{#each rows as row, i (row.kind)}
			{@const style = AMMO[row.kind]}
			{@const p = row.kind === fresh ? pop.current : 1}
			<Container x={W / 2} y={HEAD + ROW * i + ROW / 2} scale={1 + (1 - p) * .2}>
				<Graphics draw={(g) => {
					g.clear();
					g.roundRect(-W / 2 + 10, -12, W - 20, 24, 6).fill({ color: style.color, alpha: .12 + (1 - p) * .35 });
					g.roundRect(-W / 2 + 14, -8, 6, 16, 3).fill({ color: style.color });
				}} />
				<Text text={style.title} anchor={{ x: 0, y: .5 }} x={-W / 2 + 28} style={{ fontFamily: GAME_FONT, fontSize: 17, fill: style.color }} />
				{#if row.count > 1}
					<Text text={'×' + row.count} anchor={{ x: 1, y: .5 }} x={W / 2 - 16} style={{ fontFamily: GAME_FONT, fontSize: 17, fill: 0xffffff }} />
				{/if}
			</Container>
		{/each}
	</Container>
</BoardContainer>
