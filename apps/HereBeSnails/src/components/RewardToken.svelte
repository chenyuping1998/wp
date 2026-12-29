<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { HUD_ART } from '../game/artMetrics';
	import { beastShow, SNAIL_SLOT } from '../game/beastShow.svelte';
	import { marginTime, progress } from '../game/marginClock.svelte';
	import InkText from './InkText.svelte';

	/** What a fallen beast owes floats over it until it is paid. Nothing in it is ever empty: a sealed one has the snail's shell in
	 *  its ring, shut, whatever is inside; a prize is a chest, because its amount is only read when it is paid. */
	const props: { who: number; at: { x: number; y: number; size: number } } = $props();
	const seat = $derived(beastShow.seats[props.who]);
	const reward = $derived(props.who === SNAIL_SLOT && beastShow.shell ? null : seat.reward);
	const risen = $derived(progress(seat.token.at, seat.token.seconds));
	const hop = $derived(Math.sin(Math.PI * progress(seat.token.hopAt, 0.2)));
	const up = $derived(1 - (1 - risen) ** 3);
</script>

{#if reward && risen > 0}
	{@const { size } = props.at}
	<Container x={props.at.x} y={props.at.y + size * (0.55 * (1 - up) - 0.28 * hop) + Math.sin(marginTime.t * 2.4 + props.who) * size * 0.05} scale={(0.45 + 0.55 * up) * (1 + 0.18 * hop)}>
		<Sprite key="maRewardRing" anchor={0.5} width={size} height={size} />
		{#if reward.reward === 'wild'}
			<Sprite key="maW" anchor={0.5} width={size * 0.6} height={size * 0.6} />
		{:else if reward.reward === 'bigWild'}
			<Sprite key="maWBig" anchor={0.5} width={size * 0.74} height={size * 0.74} />
		{:else if reward.reward === 'symbols' && reward.toSymbol}
			<Sprite key="maRewardGoldCard" anchor={0.5} width={size * 0.6} height={size * 0.6} />
			<Sprite key={`ma${reward.toSymbol}`} anchor={0.5} width={size * 0.62} height={size * 0.62} />
		{:else if reward.reward === 'prize'}
			<Sprite key="maChest" anchor={0.5} width={size * 0.76} height={(size * 0.76 * 310) / 420} />
		{:else if reward.reward === 'addSpins'}
			<Sprite key="maRewardSpins" anchor={0.5} width={size * 0.9} height={(size * 0.9 * 160) / 256} />
			<InkText y={size * 0.9 * (160 / 256) * (HUD_ART.spins.fieldCy - 0.5)} text={`+${reward.spins}`} fontSize={size * 0.3} />
		{:else}
			<Sprite key="maRewardShell" anchor={0.5} width={(size * 0.54 * 484) / 440} height={size * 0.54} />
		{/if}
	</Container>
{/if}
