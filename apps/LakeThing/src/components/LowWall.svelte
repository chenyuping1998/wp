<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	import { easeOut } from '../game/animate';
	import { DUST_ART, LOW_ART } from '../game/artMetrics';
	import { getContext } from '../game/context';
	import { BEHIND } from '../game/pageLayout';
	import { seconds, showTier } from '../game/showClock';
	import { nowTime, showTime, useShowTime } from '../game/showTime.svelte';
	import { COMES_IN, comesIn } from '../game/showTiming';
	import { cast } from '../game/stateGame.svelte';
	import Figure from './Figure.svelte';

	/**
	 * An upright page of a tall phone (game/pageLayout.ts `behind`): the lead, and in front of it the low wall that the cabinet stands
	 * against, from its birch rail down to the foot of the page. It hides the lead from the waist down.
	 *
	 * When a feature's card goes, the neighbour comes in from the left and puts her board down on the rail. Not when the page is
	 * turned, or opened in the middle of a round: then she is there already. She feels the knock: one nod in the frame the board touches the rail.
	 */
	const context = getContext();
	const page = $derived(context.stateGameDerived.page());
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const scene = $derived(context.stateGame.scene);
	const who = $derived(scene === 'mg' ? 'host' : 'neighbour');
	const card = $derived(context.stateGame.featureSplashShow);
	const loaded = $derived(context.stateApp.loadedAssets as Record<string, unknown> | undefined);
	/** a feature's own wall is fetched after the game has begun */
	const wall = $derived(loaded?.[`lkLow_${scene}`] ? `lkLow_${scene}` : 'lkLow_mg');

	onMount(() => useShowTime());

	/** the last entrance, and the speed it began at */
	let came = $state.raw<{ at: number; tier: 0 | 1 | 2 } | null>(null);
	let covered = false;
	$effect(() => {
		const goes = covered && !card;
		covered = card;
		if (!goes) return;
		untrack(() => {
			came = who === 'neighbour' && page.behind ? { at: nowTime(), tier: showTier() } : null;
			if (came) context.eventEmitter.broadcast({ type: 'soundOnce', name: 'lake_rise_1', hitIn: seconds(COMES_IN.walk) + seconds(COMES_IN.down) });
		});
	});
	const way = $derived(came && who === 'neighbour' ? comesIn(showTime.t - came.at, came.tier) : { away: 0, up: 0, knock: 0 });
	/** the entrance whose knock she has been told of */
	let told = -1;
	$effect(() => {
		if (!came || told === came.at || way.knock <= 0 || !page.behind) return;
		told = came.at;
		untrack(() => cast('nod'));
	});
	/**
	 * A big win's page goes up with the lead that stood on it (Win.svelte), and nobody is here until it is gone: then this one comes up from
	 * behind the rail, seconds. There in one frame he would have jumped into the picture.
	 */
	const RISES = 0.18;
	let rose = $state(-1);
	let onPage = false;
	$effect(() => {
		const back = onPage && !context.stateGame.leadOnPage;
		onPage = context.stateGame.leadOnPage;
		if (back) untrack(() => (rose = nowTime()));
	});
	const ducks = $derived(rose < 0 ? 0 : 1 - easeOut(Math.min(1, Math.max(0, showTime.t - rose) / RISES)));
	/** how far the knock presses her together, over the edge the board stands on */
	const PRESS = 0.035;
</script>

{#if page.behind && page.lead}
	{@const { rail, shown, lift } = page.behind}
	{@const { lead } = page}
	<!-- the figure, turned over the edge of the rail: what is under it goes down behind the wall. Two sprites, there from the first frame -->
	<Container x={lead.foot - way.away * (shown.x + shown.width * 1.05)} y={rail.y - way.up * lift + ducks * shown.height} scale={{ x: 1 + way.knock * PRESS * 0.4, y: 1 - way.knock * PRESS }} visible={!card && !context.stateGame.leadOnPage}>
		<Container y={BEHIND[who].rail * lead.height}>
			<Figure {who} height={lead.height} travel={page.travel} />
		</Container>
	</Container>
	<Sprite key={wall} y={rail.y} width={canvas.width} height={(canvas.width * LOW_ART.h) / LOW_ART.w} />
	{@const puff = shown.width * (1.5 - way.knock * 0.4)}
	<Sprite key="lkDust" anchor={{ x: 0.5, y: 0.92 }} x={lead.foot} y={rail.y + rail.height * 0.5} width={puff} height={(puff * DUST_ART.h) / DUST_ART.w} alpha={0.8 * way.knock ** 1.4} visible={way.knock > 0 && !card} />
{/if}
