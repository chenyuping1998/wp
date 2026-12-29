<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import { easeInOut } from '../game/animate';
	import { BOSS_MARKS, HUD_ART } from '../game/artMetrics';
	import { beastShow } from '../game/beastShow.svelte';
	import config from '../game/config';
	import { getContext } from '../game/context';
	import { marginTime, progress, useMarginTime } from '../game/marginClock.svelte';
	import { placeOf } from '../game/beastPlace';
	import { bossSign, centreOf } from '../game/marginLayout';
	import InkText from './InkText.svelte';
	import MarginSign from './MarginSign.svelte';

	/**
	 * What the LION or the OWL gives at the end of a spin: one amount, that of the last of its four marks that was reached.
	 * The first three stand before the boss, each larger than the one before. The fourth has the board to itself: from the
	 * beaten beast the chest jumps over to the middle of it, and then the amount is read.
	 */
	const context = getContext();
	onMount(useMarginTime);
	const page = $derived(context.stateGameDerived.page());
	const prize = $derived(beastShow.prize?.stage ? beastShow.prize : null);
	const stages = config.feature.bossStages;
	const art = HUD_ART.bossPrize;

	const place = $derived.by(() => {
		if (!prize) return null;
		const { reels } = page;
		if (prize.stage === 4) return { ...centreOf(reels), y: reels.y + reels.height * 0.68, width: Math.min(reels.width * 0.62, reels.height) };
		const sign = bossSign(page, prize.slot, prize.stage, art.w / art.h, context.stateLayoutDerived.canvasSizes().width);
		return { ...centreOf(sign), width: sign.width };
	});
	/** s the chest is in the air, and the amount waits for it */
	const JUMP = 0.42;
	const chest = $derived.by(() => {
		if (prize?.stage !== 4 || prize.at === null) return null;
		const u = easeInOut(progress(prize.at, JUMP));
		const { reels } = page;
		const width = reels.height * 0.4;
		const from = placeOf(prize.slot).heart;
		const to = { x: reels.x + reels.width / 2, y: reels.y + reels.height * 0.5 };
		// it lands on its foot, and gives a little
		const flat = 0.12 * Math.sin(Math.PI * progress(prize.at + JUMP * 0.92, 0.18));
		return { x: from.x + (to.x - from.x) * u, y: from.y + (to.y - from.y) * u - Math.sin(Math.PI * u) * reels.height * 0.2, width: width * (0.25 + 0.75 * u), turn: 0.3 * Math.sin(Math.PI * u), flat };
	});
</script>

{#if prize && place && prize.at !== null}
	{@const { amount, stage, fly } = prize}
	{@const at = prize.at + (stage === 4 ? JUMP : 0)}
	<Container>
		{#if chest && !fly}
			<Container x={chest.x} y={chest.y} rotation={chest.turn} scale={{ x: 1 + chest.flat, y: 1 - chest.flat }}>
				<Sprite key="maChest" anchor={{ x: 0.5, y: 1 }} width={chest.width} height={(chest.width * 310) / 420} />
			</Container>
		{/if}
	</Container>
	<!-- it is not there before it is due -->
	<Container visible={marginTime.t >= at}>
		<MarginSign {at} {fly} {place}>
			{#snippet children(width)}
				{@const height = (width * art.h) / art.w}
				<Sprite key={art.key} anchor={0.5} {width} {height} />
				<InkText y={height * (art.fieldCy - 0.5)} text={bookEventAmountToCurrencyString(amount)} fontSize={height * art.fieldH * 0.8} maxWidth={width * art.fieldW} fill={0x8c2a17} />
				{#each stages as other, i (other.stage)}
					<!-- one shell in each hole of the wood; only the one it pays for is lit -->
					{@const lit = other.stage === stage}
					{@const size = ((BOSS_MARKS.size * (lit ? 0.98 : 0.8)) / art.w) * width}
					<Sprite key={lit ? 'maHpPip' : 'maHpPipOff'} anchor={0.5} x={(BOSS_MARKS.x[i] / art.w - 0.5) * width} y={(BOSS_MARKS.y / art.h - 0.5) * height} width={size} height={size} />
				{/each}
			{/snippet}
		</MarginSign>
	</Container>
{/if}
