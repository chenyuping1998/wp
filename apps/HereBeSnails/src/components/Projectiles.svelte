<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	import { easeIn, easeInOut } from '../game/animate';
	import { beastShow, groupInk, type Card, type Throw } from '../game/beastShow.svelte';
	import { getContext } from '../game/context';
	import { marginTime, progress, useMarginTime } from '../game/marginClock.svelte';
	import { cellCentre } from '../game/marginLayout';
	import { symbolInfoOf } from '../game/constants';
	import { CARD_SHARE } from '../game/symbolCards';
	import { burstId, winBursts } from '../game/winBursts.svelte';
	import BigWild, { underBig, wonBig } from './BigWild.svelte';
	import SymbolWarp, { lastWin, warpOf } from './SymbolWarp.svelte';

	/**
	 * Everything between the board and the margin, canvas px: the groups that wait to be thrown, what flies and the ink it
	 * draws, what bursts where it lands, the cards that jump from a beast to the board, the big WILD that lies on it.
	 */
	const context = getContext();
	onMount(useMarginTime);
	const page = $derived(context.stateGameDerived.page());

	type Point = { x: number; y: number };
	/** along the throw: a shallow arc over the page */
	const along = ({ from, to }: { from: Point; to: Point }, u: number, lift: number): Point => ({
		x: from.x + (to.x - from.x) * u,
		y: from.y + (to.y - from.y) * u - Math.sin(Math.PI * u) * lift * Math.hypot(to.x - from.x, to.y - from.y),
	});
	/** no two of them lie the same way */
	const leanOf = (n: number) => 0.3 * Math.sin(n * 3.1);
	const LIFT = 0.1;
	/** the first one is there after this much of the time the group flies, the last one at its end: that is when it counts */
	const AHEAD = 0.7;

	/** a stroke behind each, times its size: at 0.4 of it a flight of swords was a flight of red brooms */
	const TRAIL = { length: 1.5, width: 0.2, alpha: 0.8 };

	/** number `n` of a group: it jumps off its cell, then flies. */
	const throwAt = (item: Throw, n: number) => {
		const age = marginTime.t - item.at;
		const last = Math.max(1, item.cells.length - 1);
		const leaves = item.gather + (item.fly * (1 - AHEAD) * n) / last;
		const fly = Math.max(0, age - leaves) / (item.fly * AHEAD);
		const path = { from: item.cells[n], to: item.to };
		// each on an arc of its own
		const lift = LIFT * (0.5 + 0.9 * ((n * 0.618) % 1));
		const u = easeIn(Math.min(1, fly)) * 0.6 + Math.min(1, fly) * 0.4;
		// a line of ink; its end leaves late, catches up with what draws it, and is there when that lands: everything may stand
		// still in that moment
		const tail = Math.max(0, fly - 0.45) / 0.55;
		const head = along(path, u, lift);
		const end = along(path, Math.min(1, tail) ** 2.2, lift);
		const ahead = along(path, Math.min(1, u + 0.02), lift);
		const before = along(path, Math.max(0, u - 0.02), lift);
		/** 0 to 1 while it is still on its cell */
		const jump = Math.min(1, age / leaves);
		return { jump, flying: fly > 0 && fly < 1, head, turn: Math.atan2(ahead.y - before.y, ahead.x - before.x), end, inked: fly > 0 && fly < 1, length: Math.hypot(head.x - end.x, head.y - end.y), slope: Math.atan2(head.y - end.y, head.x - end.x) };
	};
	/** up off the board and larger: what it stood on has gone off under it */
	const jumpOf = (u: number) => ({ scale: 1 + 0.16 * easeInOut(u), lift: 0.12 * easeInOut(u) });
	const cardAt = (card: Card) => {
		const u = easeInOut(progress(card.at, card.seconds));
		return { ...along(card, u, card.lift), size: card.size + (card.endSize - card.size) * u, turn: card.lift ? 0.35 * Math.sin(Math.PI * u) * (card.to.x < card.from.x ? -1 : 1) : 0 };
	};
	const waiting = $derived(beastShow.lit?.frame != null ? beastShow.lit : null);
	/** a cell of a group that is still on the board: its picture as it stood there, a big WILD in one piece on the first of its cells */
	const partOf = ({ symbol, cells }: Throw, n: number) => {
		const { x, y, wild } = cells[n];
		const big = wild ? wonBig({ x, y }, page.cell) : undefined;
		if (big) return cells.findIndex((cell) => cell.wild && wonBig(cell, page.cell) === big) === n ? { x: big.x, y: big.y, key: 'maWBig', name: 'wild_big' as const, act: big, size: 1 + CARD_SHARE } : null;
		const { assetKey: key, sizeRatios } = symbolInfoOf({ name: wild ? 'W' : symbol }).static;
		const name = warpOf(key)!;
		return { x, y, key, name, act: lastWin(name), size: sizeRatios.width };
	};
	/** a burst's drawings are held as long as each other; a single blot dries */
	const frameOf = (frames: number, u: number) => Math.min(frames, 1 + Math.floor(u * frames));
</script>

<Container>
	{#each beastShow.bigs as big (`${big.x},${big.y},${big.at}`)}
		<BigWild {big} cell={page.cell} />
	{/each}
</Container>
<Container>
	{#if waiting}
		{#each waiting.cells as { reel, row } (`${reel},${row}`)}
			<!-- a cell that still plays its win has its frame already, under its picture (WinBursts) -->
			{#if !underBig({ reel, row }) && !winBursts.grounds[burstId({ reel, row })]}
				<Sprite key="maWinFrame" anchor={0.5} {...cellCentre(page, reel, row)} width={page.cell * 1.03} height={page.cell * 1.03} tint={typeof waiting.frame === 'number' ? waiting.frame : groupInk({ reel, row })} />
			{/if}
		{/each}
	{/if}
</Container>
<Container>
	{#each beastShow.targets as target (`${target.x},${target.y}`)}
		{@const u = easeInOut(progress(target.at, target.seconds))}
		<Sprite key="maCell_empty" anchor={0.5} x={target.x} y={target.y} width={page.cell * CARD_SHARE} height={page.cell * CARD_SHARE} />
		<Sprite key={target.key} anchor={0.5} x={target.x} y={target.y} width={page.cell * (1 - 0.45 * u)} height={page.cell * (1 - 0.45 * u)} alpha={1 - 0.45 * u} />
	{/each}
</Container>
{#snippet splashes(under: boolean)}
	{#each beastShow.splashes.filter((item) => !!item.under === under) as item (item.id)}
		{@const u = progress(item.at, item.seconds)}
		{#if u < 1}
			<Sprite key={item.frames > 1 ? `${item.key}_f${frameOf(item.frames, u)}` : item.key} anchor={0.5} x={item.x} y={item.y} width={item.size * (0.86 + 0.14 * Math.min(1, u * 5))} height={item.size * (0.86 + 0.14 * Math.min(1, u * 5))} alpha={u < 0.7 ? 1 : (1 - u) / 0.3} />
		{/if}
	{/each}
{/snippet}

<Container>{@render splashes(true)}</Container>
<Container>
	{#each beastShow.throws as item (item.id)}
		<Container>
			{#each item.cells as cell, n (`${cell.x},${cell.y}`)}
				{@const now = throwAt(item, n)}
				{#if now.inked && now.length > 1}
					<!-- the brush's thin end is where the line began -->
					<Sprite key="maTrail" anchor={{ x: 1, y: 0.5 }} x={now.head.x} y={now.head.y} width={Math.min(now.length, item.size * TRAIL.length)} height={item.size * TRAIL.width} rotation={now.slope} tint={item.ink} alpha={TRAIL.alpha} />
				{/if}
			{/each}
		</Container>
		<Container>
			{#each item.cells as cell, n (`${cell.x},${cell.y}`)}
				{@const now = throwAt(item, n)}
				{#if now.jump < 1}
					{@const part = partOf(item, n)}
					{#if part}
						{@const { scale, lift } = jumpOf(now.jump)}
						<Container x={part.x} y={part.y - lift * page.cell} {scale} rotation={leanOf(n) * 0.5 * now.jump}>
							{#if part.act}
								<SymbolWarp name={part.name} track={part.act.track} start={part.act.start} size={page.cell * part.size} shadow={false} />
							{:else}
								<Sprite key={part.key} anchor={0.5} width={page.cell * part.size} height={page.cell * part.size} />
							{/if}
						</Container>
					{/if}
				{:else if now.flying}
					<Sprite key={`maThrow_${item.symbol.toLowerCase()}`} anchor={0.5} x={now.head.x} y={now.head.y} width={item.size} height={item.size} rotation={now.turn} />
				{/if}
			{/each}
		</Container>
	{/each}
</Container>
<Container>
	{#each beastShow.cards as card (card.id)}
		{#if marginTime.t - card.at < card.seconds}
			{@const now = cardAt(card)}
			<Container x={now.x} y={now.y} rotation={now.turn}>
				<Container>
					{#if card.backed}
						<Sprite key="maRewardGoldCard" anchor={0.5} width={now.size * 0.94} height={now.size * 0.94} />
					{/if}
				</Container>
				<Sprite key={card.key} anchor={0.5} width={now.size} height={now.size} />
			</Container>
		{/if}
	{/each}
</Container>
<Container>{@render splashes(false)}</Container>
