<script lang="ts">
	import { untrack } from 'svelte';
	import { Tween } from 'svelte/motion';
	import { Container } from 'pixi-svelte';

	import { easeInOut } from '../game/animate';
	import { getContext } from '../game/context';
	import { goesBack } from '../game/fullPage';
	import { millis } from '../game/showClock';
	import { GOES_BACK } from '../game/showTiming';
	import Figure from './Figure.svelte';

	/** The left margin's figure: one in the main game, another one in both features. Off the page while a full-screen card
	 *  shows the bigger one, so one figure moves at a time; and while the one of the win banner steps off its page (Win.svelte).
	 *  When the card of a feature goes with nothing over the page she is where she stood on it, as large as she was there, and goes back from there. */
	const context = getContext();
	const page = $derived(context.stateGameDerived.page());
	/** upright it stands behind the low wall (LowWall.svelte) */
	const box = $derived(page.behind ? null : page.lead);
	const who = $derived(context.stateGame.scene === 'mg' ? 'host' : 'neighbour');
	const home = $derived(box && { x: box.foot, y: box.y + box.height, height: box.height });
	/** how much of the way from the card there is left */
	const left = new Tween(0, { easing: easeInOut });
	context.eventEmitter.subscribeOnMount({
		featureCardHide: () =>
			untrack(() => {
				if (!home || !context.stateGame.leadOnCard) return;
				void left.set(1, { duration: 0 });
				void left.set(0, { duration: millis(GOES_BACK) });
			}),
	});
	const stands = $derived(home && (left.current > 0 && context.stateGame.leadOnCard ? goesBack(context.stateGame.leadOnCard, home, left.current) : home));
</script>

{#if box && stands && !context.stateGame.featureSplashShow}
	<Container x={stands.x} y={stands.y} scale={stands.height / box.height} visible={!context.stateGame.leadOnPage}>
		<Figure {who} height={box.height} travel={page.travel} />
	</Container>
{/if}
