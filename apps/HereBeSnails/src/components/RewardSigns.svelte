<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import { easeInOut, overshoot } from '../game/animate';
	import { HUD_ART } from '../game/artMetrics';
	import { placeOf, zoneAt } from '../game/beastPlace';
	import { beastShow, SNAIL_SLOT } from '../game/beastShow.svelte';
	import { getContext } from '../game/context';
	import { marginTime, progress, useMarginTime } from '../game/marginClock.svelte';
	import { centreOf } from '../game/marginLayout';
	import { say } from '../game/say';
	import InkText from './InkText.svelte';
	import MarginSign from './MarginSign.svelte';

	/** What a small beast hands over: an amount, more spins, or the badge that was in the snail's shell. */
	const context = getContext();
	onMount(useMarginTime);
	const page = $derived(context.stateGameDerived.page());
	const signAt = (slot: number, wanted: number) => {
		const { margin } = page;
		const { token } = placeOf(slot);
		const width = Math.min(wanted, margin.width);
		return { width, y: token.y, x: Math.min(Math.max(token.x, margin.x + width / 2), margin.x + margin.width - width / 2) };
	};
	/** a plate hangs over its own beast, no wider than the place it has: the one beside it keeps its head and its health */
	const plateFor = (slot: number) => {
		const { x0, x1 } = zoneAt(slot);
		return Math.min(page.cell * 1.5, x1 - x0);
	};
	const own = $derived(beastShow.prize && !beastShow.prize.stage ? beastShow.prize : null);
	const ownAt = $derived(own?.at ?? null);

	/** it jumps out of the shell, large, and stays over the snail's place, small, until the page turns */
	const badge = $derived.by(() => {
		if (!beastShow.badge || context.stateGame.scene !== 'mg' || context.stateGame.featureSplashShow) return null;
		const { feature, at } = beastShow.badge;
		const out = overshoot(1.5)(progress(at, 0.32));
		const settled = easeInOut(progress(at + 1.1, 0.3));
		const big = signAt(SNAIL_SLOT, page.cell * 1.5);
		const size = big.width * (0.25 + 0.75 * out);
		const { token } = placeOf(SNAIL_SLOT);
		return { key: feature === 'season' ? 'maBadgeHeadcount' : 'maBadgeGilt', x: big.x + (token.x - big.x) * settled, y: big.y + (1 - out) * page.cell * 0.4 - settled * token.size * 0.25, size: size + (token.size * 1.05 - size) * settled, turn: 0.05 * Math.sin(marginTime.t * 2.2), burst: progress(at, 0.5) };
	});
</script>

<Container>
	{#if badge}
		<Container x={badge.x} y={badge.y}>
			<Container>
				{#if badge.burst < 1}
					<Sprite key="maWinBurst" anchor={0.5} width={badge.size * (0.9 + 0.8 * badge.burst)} height={badge.size * (0.9 + 0.8 * badge.burst)} alpha={1 - badge.burst} />
				{/if}
			</Container>
			<Sprite key={badge.key} anchor={0.5} width={badge.size} height={badge.size} rotation={badge.turn} />
		</Container>
	{/if}
</Container>
<Container>
	{#if own && ownAt !== null}
		{@const art = HUD_ART.prize}
		<MarginSign at={ownAt} fly={own.fly} place={signAt(own.slot, plateFor(own.slot))}>
			{#snippet children(width)}
				{@const height = (width * art.h) / art.w}
				<Sprite key={art.key} anchor={0.5} {width} {height} />
				<InkText y={height * (art.fieldCy - 0.5)} text={bookEventAmountToCurrencyString(own.amount)} fontSize={height * art.fieldH * 0.86} maxWidth={width * art.fieldW} fill={0x8c2a17} />
			{/snippet}
		</MarginSign>
	{/if}
</Container>
<Container>
	{#if beastShow.gift}
		{@const { slot, spins, at, fly } = beastShow.gift}
		{@const art = HUD_ART.spins}
		<MarginSign {at} {fly} place={signAt(slot, plateFor(slot))} to={page.spins ? centreOf(page.spins) : undefined}>
			{#snippet children(width)}
				{@const height = (width * art.h) / art.w}
				<Sprite key={art.key} anchor={0.5} {width} {height} />
				<InkText y={height * (art.fieldCy - 0.5)} text={say('ui.moreSpins', { n: spins })} fontSize={height * art.fieldH} maxWidth={width * art.fieldW} />
			{/snippet}
		</MarginSign>
	{/if}
</Container>
