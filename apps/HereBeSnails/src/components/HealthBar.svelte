<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import { HP_ART, SEG_ART } from '../game/artMetrics';
	import { WORN_HP } from '../game/beastActs';
	import { FLAG, SLIP } from '../game/beastBox';
	import type { BeastPlace } from '../game/beastPlace';
	import { beastShow, FEARS, INKS, isBoss } from '../game/beastShow.svelte';
	import config from '../game/config';
	import { slipWidth } from '../game/groupSlips';
	import { marginTime, progress } from '../game/marginClock.svelte';
	import InkText from './InkText.svelte';
	import NineSlice from './NineSlice.svelte';

	/**
	 * What a beast is afraid of, and its health beside it. One cell of the bar is one symbol of a group: they go one after the
	 * other, from the right. A place too narrow for cells has one stretch of health with a mark at every cell; a boss always
	 * has, with a mark over each of its four stages; what the next one pays hangs over its crown.
	 */
	const props: { who: number; place: BeastPlace } = $props();
	const seat = $derived(beastShow.seats[props.who]);
	const boss = $derived(isBoss(props.who));
	const ink = $derived(INKS[props.who]);
	const art = $derived(boss ? HP_ART.boss : HP_ART.beast);
	const track = $derived(props.place.track);
	const badge = $derived(props.place.badge);

	const PER_CELL = config.feature.damagePerSymbol;
	const count = $derived(seat.maxHp / PER_CELL);
	const from = $derived(seat.bar.from / PER_CELL);
	const to = $derived(seat.hp / PER_CELL);
	const u = $derived(progress(seat.bar.at, seat.bar.seconds));
	/** how many cells are full right now, with a part of one */
	const full = $derived(from + (to - from) * u);
	const inCells = $derived(!boss && props.place.bar.width >= 72);

	/** a lost cell drops out of the bar */
	const FALL = 1.6;
	const cells = $derived(
		Array.from({ length: inCells ? count : 0 }, (_, n) => {
			const gone = Math.max(0, n + 1 - full);
			const lost = n >= to && n < from;
			const v = lost ? Math.min(1, u < 1 ? gone / FALL : gone / FALL + (marginTime.t - seat.bar.at - seat.bar.seconds) * 6) : 0;
			return { n, shown: lost ? v < 1 : n + 0.5 <= full, v };
		}),
	);
	const cellW = $derived(track.width / count);

	const taken = $derived(seat.maxHp - seat.hp);
	const stages = $derived(boss ? config.feature.bossStages : []);
	const next = $derived(stages.find(({ damage }) => taken < damage));
	const worn = $derived(!boss && !seat.down && seat.hp > 0 && seat.hp <= WORN_HP && u >= 1);
	/** it swells and shrinks, and can be read all the time */
	const swell = $derived(1 + FLAG.swell * (0.5 + 0.5 * Math.sin(marginTime.t * 11)));
	const label = $derived(next ? bookEventAmountToCurrencyString(next.prize * 100) : '');
	/** too long for its place at a size that can be read: not shown at all. The number a hit has taken goes up right there: the slip
	 *  is back when that has been read. A boss that came past a mark may hold out its prize right after that: then that one counts, and
	 *  what is next is there after it. And a boss that is called takes a step nearer, with its crown and its brow where the slip hangs
	 *  (upright, HEAD COUNT, 28 Dec 2026): the slip is out of its way until it has been hit */
	const offer = $derived.by(() => {
		const { prize } = props.place;
		if (!prize || !label || beastShow.prize?.slot === props.who) return null;
		const size = Math.min(prize.size, prize.width / slipWidth(label, 1, Infinity));
		return size < prize.least ? null : { ...prize, size, there: progress(Math.max(seat.lost.at + seat.lost.seconds + 0.1, seat.marked.at + seat.marked.seconds + 0.35, seat.paidAt + 0.1), 0.25) * (seat.afraid === null ? 1 : 1 - progress(seat.afraid, 0.12)) };
	});
	/** its symbol is lit: the badge jumps, and goes on nodding until it is hit */
	const scare = $derived.by(() => {
		if (seat.afraid === null) return 1;
		const t = marginTime.t - seat.afraid;
		return 1.18 + 0.32 * Math.sin(Math.PI * Math.min(1, t / 0.26)) + 0.05 * Math.sin(t * 16);
	});
</script>

<Sprite key={art.key} x={props.place.bar.x} y={props.place.bar.y} width={props.place.bar.width} height={props.place.bar.height} />
<Container>
	{#each cells as cell (cell.n)}
		<Container x={track.x + (cell.n + 0.5) * cellW} y={track.y + track.height / 2}>
			<Sprite key="maHpSegOff" anchor={0.5} width={cellW * 0.94} height={track.height * 0.94} />
			<Sprite key="maHpSeg" anchor={0.5} y={cell.v ** 2 * track.height * 1.8} rotation={cell.v * 0.9} width={cellW * 0.94} height={track.height} tint={ink} alpha={1 - cell.v ** 2} visible={cell.shown} />
		</Container>
	{/each}
</Container>
<Container>
	{#if !inCells && full > 0.05}
		<NineSlice key={boss ? 'maHpSegBoss' : 'maHpSeg'} x={track.x} y={track.y} width={Math.max(track.height * 0.5, (track.width * full) / count)} height={track.height} slice={SEG_ART.slice} k={track.height / SEG_ART.h} tint={ink} />
	{/if}
</Container>
<Container>
	{#if !inCells && !boss}
		{#each { length: count - 1 } as _, n (n)}
			<Sprite key="maTally" anchor={0.5} x={track.x + ((n + 1) * track.width) / count} y={track.y + track.height / 2} width={Math.max(1, track.height * 0.12)} height={track.height * 0.8} alpha={0.45} />
		{/each}
	{/if}
</Container>
<Container>
	<!-- the four marks of a boss: the prize it gives at the end of the spin is that of the last one lit -->
	{#each props.place.marks as mark, i (i)}
		{@const { stage, damage } = config.feature.bossStages[i]}
		{@const passed = taken >= damage}
		{@const fresh = passed && next?.stage === (stage < 4 ? stage + 1 : undefined) ? 1 - progress(seat.marked.at, seat.marked.seconds) : 0}
		{@const size = props.place.pip * (1 + 0.9 * Math.sin(Math.PI * fresh))}
		<!-- it swells upwards, off the health -->
		<Sprite key={passed ? 'maHpPip' : 'maHpPipOff'} anchor={0.5} x={mark.x} y={mark.y - (size - props.place.pip) / 2} width={size} height={size} />
	{/each}
</Container>
<Container>
	{#if worn && props.place.flag}
		{@const { x, y, size } = props.place.flag}
		<Container {x} {y} scale={swell}>
			<Sprite key="maHpLow" anchor={0.5} width={size} height={size} />
			<InkText text={seat.hp} fontSize={size * FLAG.text} fill={0xfff6df} edge={0x5e1c10} edgeWidth={0.12} />
		</Container>
	{/if}
</Container>
<Container x={badge.x} y={badge.y} scale={scare}>
	<Sprite key="maHpBadge" anchor={0.5} width={badge.size} height={badge.size} />
	<Sprite key={`maFear_${FEARS[props.who].toLowerCase()}`} anchor={0.5} width={badge.size * 0.84} height={badge.size * 0.84} />
</Container>
<Container>
	{#if offer}
		<!-- it only says what could be next: it fades in, it does not pop like something that was won -->
		<Container x={offer.x} y={offer.y} alpha={offer.there}>
			<InkText text={label} fontSize={offer.size} slip={SLIP} />
		</Container>
	{/if}
</Container>
