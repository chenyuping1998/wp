<script lang="ts">
	import { onMount } from 'svelte';
	import { Tween } from 'svelte/motion';
	import { Container, Rectangle, Sprite } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import type { Scene } from '../game/pageLayout';
	import { FARTHER, INK_DEEP } from '../game/palette';
	import { useShowTime } from '../game/showTime.svelte';
	import { LOFT, roomUp, wallDown } from '../game/sceneLayout';
	import { FLOOR, wallKeys } from '../game/tallWall';
	import { roomSize, wallNow } from '../game/wallNow.svelte';
	import RoofBreak from './RoofBreak.svelte';
	import SceneLife from './SceneLife.svelte';
	import TreeShade from './TreeShade.svelte';

	/**
	 * The page behind everything: the main game's, LEAVE IT UP's, TALLER THAN THE DOOR's. They change while the cover is over the screen.
	 * The third one scrolls down behind the cabinet as the numbers in it go up (game/tallWall.ts), and nothing waits for it; the floor
	 * the neighbour stands on stays where it is.
	 *
	 * The pictures here are of empty rooms. What is in them moves, and is drawn over them thing by thing (components/SceneLife.svelte).
	 */
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const tall = $derived(canvas.height > canvas.width);
	const size = $derived(roomSize(canvas));
	const SCENES: Scene[] = ['mg', 'hold', 'big'];
	/** upright on a tall phone all of this is behind the low wall (LowWall.svelte): each room as much darker as it needs */
	const behind = $derived(!!context.stateGameDerived.page().behind && !context.stateLayout.showLoadingScreen);
	const tintOf = (scene: Scene) => (behind ? FARTHER[scene] : 0xffffff);
	const now = $derived(context.stateGame.scene);
	/** a picture that has not come yet is not drawn: most of these are fetched after the game has begun */
	const loaded = $derived(context.stateApp.loadedAssets as Record<string, unknown> | undefined);
	const there = (key: string) => !!loaded?.[key];
	const shown: Record<Scene, Tween<number>> = { mg: new Tween(1, { duration: 200 }), hold: new Tween(0, { duration: 200 }), big: new Tween(0, { duration: 200 }) };
	$effect(() => {
		for (const scene of SCENES) void shown[scene].set(now === scene ? 1 : 0);
	});

	onMount(() => useShowTime());
	const up = $derived(roomUp(context.stateGameDerived.page(), canvas));
	const middle = $derived({ x: canvas.width / 2, y: canvas.height / 2 - up });
	/** how far the wall has scrolled now, and whether the ceiling is cracked */
	const wall = $derived(now === 'big' ? wallNow() : { at: 0, crack: 0 });
	/** ... px */
	const down = $derived(wallDown(wall.at, size.height, up));
	const [WALL, ROOF, CRACK, SKY, GROUND] = [0, 1, 2, 3, 4];
	const keys = $derived(wallKeys('big', tall));
	/** the edge between two pictures is never seen */
	const LAP = 1;
	/** the picture of the sky, twice, one over the other: as many of them as the page can show at once */
	const skies = $derived.by(() => {
		const from = Math.max(0, Math.floor(wall.at - 2));
		return [from, from + 1];
	});
</script>

<Rectangle {...canvas} backgroundColor={INK_DEEP} zIndex={-3} />
<!-- order-ok: two rows, there from the first frame -->
{#each ['mg', 'hold'] as const as scene (scene)}
	{@const key = wallKeys(scene, tall)[0]}
	<Container visible={shown[scene].current > 0} alpha={shown[scene].current} zIndex={-2}>
		<!-- a feature's picture comes later than what is in front of it -->
		<Container>
			{#if there(key)}
				<Sprite {key} anchor={0.5} {...middle} {...size} tint={tintOf(scene)} />
			{/if}
		</Container>
		<Container>
			{#if shown[scene].current > 0}
				<TreeShade {scene} />
			{/if}
		</Container>
		<Container>
			{#if shown[scene].current > 0}
				<SceneLife {scene} tint={tintOf(scene)} />
			{/if}
		</Container>
	</Container>
{/each}
<Container visible={shown.big.current > 0} alpha={shown.big.current} zIndex={-2}>
	<Container>
		{#if keys.every(there)}
			{@const top = middle.y - size.height / 2 + down}
			<Sprite key={keys[WALL]} anchor={{ x: 0.5, y: 0 }} x={middle.x} y={top} {...size} tint={tintOf('big')} visible={wall.at < 1} />
			<!-- on the wall, and so under the ceiling and the floor -->
			<Container visible={wall.at < 1}>
				<TreeShade scene="big" {down} />
			</Container>
			<Container y={top - size.height} visible={wall.at < 2}>
				<Sprite key={keys[ROOF]} anchor={{ x: 0.5, y: 0 }} x={middle.x} width={size.width} height={size.height + LAP} tint={tintOf('big')} />
				<Sprite key={keys[CRACK]} anchor={{ x: 0.5, y: 0 }} x={middle.x} width={size.width} height={size.height} alpha={wall.crack} />
			</Container>
			{#each [0, 1] as i (i)}
				{@const n = skies[i]}
				<Sprite key={keys[SKY]} anchor={{ x: 0.5, y: 0 }} x={middle.x} y={top - (n + 2) * size.height} width={size.width} height={size.height + LAP} visible={wall.at > n + 1} />
			{/each}
			<Sprite key={keys[GROUND]} anchor={{ x: 0.5, y: 1 }} x={middle.x} y={middle.y + size.height / 2} width={size.width} height={size.height * FLOOR} />
		{/if}
	</Container>
	<Container>
		{#if shown.big.current > 0}
			<SceneLife scene="big" tint={tintOf('big')} {down} {up} skyFrom={middle.y - size.height * (0.5 + LOFT) + down} />
		{/if}
	</Container>
	<RoofBreak />
</Container>
