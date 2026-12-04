<script lang="ts">
	/**
	 * The BONUS board (greybox): RESPINS and TOTAL along the top, five columns of three seats,
	 * and the booth row under them (EVENTS.md). Empty seats spin with each round and stop a
	 * column at a time; a guest sits down with her value on her tag; the champagne tower stands
	 * over its column; a full column walks into its booth. Every value shown is the maths' own
	 * (the reveal, the events' multipliers and booth totals); counts in between are only for show.
	 */
	import { Container, Sprite, Text, Rectangle } from 'pixi-svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import { getContext } from '../game/context';
	import { fx } from '../game/stateFx.svelte';
	import { clock } from '../game/clock.svelte';
	import { kickOffset } from '../game/impact';
	import { BONUS, GREY, bonusColX, bonusRowY, guestKey } from '../game/constants';
	import { GAME_FONT, NUMBER_FONT } from '../game/fonts';
	import { gameText } from '../game/i18nText';
	import { copy } from '../game/copy';
	import { cellKey } from '../game/stateGame.svelte';
	import type { BonusCell } from '../game/types';
	import FxLayer from './FxLayer.svelte';

	const context = getContext();
	const b = $derived(context.stateGame.bonus);
	const layout = $derived(context.stateGameDerived.bonusLayout());
	const now = $derived(clock.now);
	const C = BONUS.cell;
	const SEAT_KEYS = ['ypF1', 'ypF2', 'ypF3', 'ypF4', 'ypL1', 'ypH2'];

	const shownValue = (cell: BonusCell) => {
		let v = cell.multiplier ?? 0;
		for (const s of cell.steps ?? []) if (now >= s.at) v = s.value;
		return v;
	};
	const popScale = (cell: BonusCell) => {
		if (!cell.at) return 1;
		if (now < cell.at) return 0;
		const p = (now - cell.at) / 400;
		return p >= 1 ? 1 : 1 + (cell.pop ? 0.3 : 0.15) * Math.sin(p * Math.PI) * (1 - p);
	};
	/** an empty seat spinning this round: a blur of tiles until its column stops */
	const spinning = (col: number, row: number) => {
		const s = fx.bonusSpin;
		return !!s && s.cells.includes(cellKey(col, row)) && now >= s.start && now < s.stops[col];
	};
	const spinKey = (col: number, row: number) => SEAT_KEYS[(Math.floor(now / 70) + col * 2 + row) % SEAT_KEYS.length];
	const label = (size: number, fill = GREY.paper) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill });
	const num = (size: number, fill = GREY.ink) => ({ fontFamily: NUMBER_FONT, fontSize: size, fill });
	const fit = (w: number, max: number) => Math.min(1, max / Math.max(1, w));
	let tagW = $state<Record<string, number>>({});
	const towerAge = $derived(fx.tower ? (now - fx.tower.start) / 1000 : 0);
	/** the tower's title is wider than a column: on an edge column it slides in to stay on the board */
	const towerTitleShift = $derived.by(() => {
		if (!fx.tower) return 0;
		const x = bonusColX(fx.tower.reel);
		const half = C * 1.1 + 6;
		return Math.min(BONUS.width - half, Math.max(half, x)) - x;
	});
</script>

<Container x={layout.x} y={layout.y + kickOffset(now)} scale={layout.scale} pivot={{ x: BONUS.width / 2, y: BONUS.height / 2 }}>
	<Rectangle width={BONUS.width} height={BONUS.height} backgroundColor={GREY.dark} borderRadius={24} />
	<!-- RESPINS / TOTAL -->
	<Rectangle x={10} y={BONUS.countersY - 28} width={BONUS.width - 20} height={56} backgroundColor={GREY.ink} borderRadius={14} />
	<Text anchor={{ x: 0, y: 0.5 }} x={30} y={BONUS.countersY} text={`${gameText('respins')} ${b.respins}`} style={label(26)} />
	<Text anchor={{ x: 1, y: 0.5 }} x={BONUS.width - 30} y={BONUS.countersY} text={`${gameText('total')} ${bookEventAmountToCurrencyString(Math.round(b.total * 100))}`} style={label(24, GREY.light)} />
	{#each b.grid as column, col (col)}
		{#each column as cell, row (row)}
			{@const booth = row === BONUS.seats}
			<Container x={bonusColX(col)} y={bonusRowY(row)}>
				<Sprite key={booth ? 'ypBOOTH' : 'ypSEAT'} anchor={0.5} width={C} height={C} alpha={booth && cell.name !== 'BOOTH' ? 0.35 : 1} />
				{#if !booth && spinning(col, row)}
					<Sprite key={spinKey(col, row)} anchor={0.5} width={C * 0.8} height={C * 0.95} alpha={0.55} />
				{:else if cell.name === 'F'}
					<Container scale={popScale(cell)}>
						<Sprite key={guestKey(cell.multiplier, true)} anchor={0.5} width={C * 0.94} height={C * 0.94} />
						<Container y={C * 0.29} scale={fit(tagW[`${col},${row}`] ?? 1, C * 0.62)}>
							<Text
								anchor={0.5}
								text={bookEventAmountToCurrencyString(shownValue(cell) * 100)}
								style={num(24)}
								onresize={({ width }) => (tagW[`${col},${row}`] = width)}
							/>
						</Container>
					</Container>
				{:else if cell.name === 'BOOTH' && shownValue(cell) > 0}
					<!-- a booth shows its figure once the first guest has walked in, not a bare $0.00 -->
					<Container y={C * 0.12} scale={popScale(cell) * fit(tagW[`b${col}`] ?? 1, C * 0.7)}>
						<Text
							anchor={0.5}
							text={bookEventAmountToCurrencyString(shownValue(cell) * 100)}
							style={num(26)}
							onresize={({ width }) => (tagW[`b${col}`] = width)}
						/>
					</Container>
				{/if}
			</Container>
		{/each}
	{/each}
	{#if fx.tower}
		<!-- the champagne tower over its column: glasses stacking up, then it pours or topples -->
		<Container x={bonusColX(fx.tower.reel)} y={bonusRowY(1)} alpha={Math.min(1, towerAge / 0.3)}>
			<Rectangle x={-C * 0.55} y={-C * 1.75} width={C * 1.1} height={C * 3.5} backgroundColor={GREY.light} borderRadius={16} alpha={0.35} />
			{#each [0, 1, 2, 3] as level (level)}
				{#if towerAge > 0.3 + level * 0.35}
					{#each [0, 1, 2, 3].slice(0, 4 - level) as glass (glass)}
						<Rectangle x={(glass - (3 - level) / 2) * 24 - 10} y={C * 0.9 - level * 34} width={20} height={30} backgroundColor={GREY.paper} borderRadius={4} />
					{/each}
				{/if}
			{/each}
			<Container x={towerTitleShift} y={-C * 1.4}>
				<Rectangle anchor={0.5} width={C * 2.2} height={34} backgroundColor={GREY.ink} borderRadius={10} alpha={0.85} />
				<Text anchor={0.5} text={copy('champagneTower')} style={label(22)} />
			</Container>
		</Container>
	{/if}
	<FxLayer space="bonus" />
</Container>
