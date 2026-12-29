<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Rectangle, Sprite } from 'pixi-svelte';

	import { LOGO_ART } from '../game/artMetrics';
	import { getContext } from '../game/context';
	import { useShowTime } from '../game/showTime.svelte';
	import { roomUp, wallDown } from '../game/sceneLayout';
	import { roomSize, underBeams, wallNow } from '../game/wallNow.svelte';

	/**
	 * The game's name, painted: only where the page leaves it a place of its own (game/pageLayout.ts). Every room has it in letters that are
	 * read on that room's wall. In TALLER THAN THE DOOR the ceiling comes down behind it, as light as the day's wall, and after it the sky:
	 * its first line is paper there, and what of it stands on those is in the day's ink. The second line is dark enough for all of them.
	 * Where the ceiling cracks the hole is right behind it, as dark as its letters: it goes with the plaster and is back when the sky is.
	 */
	const context = getContext();
	onMount(() => useShowTime());
	const box = $derived(context.stateGameDerived.page().logo);
	const scene = $derived(context.stateGame.scene);
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const loaded = $derived(context.stateApp.loadedAssets as Record<string, unknown> | undefined);
	/** a feature's own is fetched after the game has begun */
	const own = $derived(scene !== 'mg' && loaded?.[`lkLogo_${scene}`] ? (`lkLogo_${scene}` as const) : 'lkLogo');
	const there = $derived(scene === 'big' ? 1 - underBeams() : 1);
	/** px of its first line, from above, that have the ceiling or the sky behind them */
	const above = $derived.by(() => {
		if (scene !== 'big' || !box) return 0;
		const { height } = roomSize(canvas);
		const up = roomUp(context.stateGameDerived.page(), canvas);
		return Math.max(0, Math.min((box.height * LOGO_ART.line) / LOGO_ART.h, canvas.height / 2 - up - height / 2 + wallDown(wallNow().at, height, up) - box.y));
	});
</script>

{#if box}
	<Container visible={above === 0}>
		<Sprite key={own} {...box} alpha={there} />
	</Container>
	<Container visible={above > 0}>
		<Rectangle isMask x={box.x} y={box.y + above} width={box.width} height={Math.max(1, box.height - above)} />
		<Sprite key={own} {...box} alpha={there} />
	</Container>
	<Container visible={above > 0}>
		<Rectangle isMask x={box.x} y={box.y} width={box.width} height={Math.max(1, above)} />
		<Sprite key="lkLogo" {...box} alpha={there} />
	</Container>
{/if}
