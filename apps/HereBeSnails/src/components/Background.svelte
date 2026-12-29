<script lang="ts">
	import { Rectangle } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';

	import { getContext } from '../game/context';
	import type { Scene } from '../game/marginLayout';
	import { INK_DEEP } from '../game/palette';
	import { actorsOf, MG_TALL_VINE_END } from '../game/sceneLayout';
	import { featureBarLeft } from './ui/mummyBarGeometry';
	import PageLife from './PageLife.svelte';

	/** The open page: the main game's, HEAD COUNT's, GILT TRIP's. They change while the leaf covers the screen. */
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const tall = $derived(canvas.height > canvas.width);
	const placeOf = (scene: Scene) => {
		const [w, h] = tall ? [1080, 1920] : [1920, 1080];
		const scale = Math.max(canvas.width / w, canvas.height / h);
		if (tall && scene === 'mg') {
			// a painted vine crosses the top of the upright page: it goes over the edge (the clock stands there)
			const larger = Math.max(scale, canvas.height / (h - MG_TALL_VINE_END));
			return { scale: larger, x: (canvas.width - w * larger) / 2, y: -MG_TALL_VINE_END * larger };
		}
		return { scale, x: (canvas.width - w * scale) / 2, y: (canvas.height - h * scale) / 2 };
	};
	const barLeft = $derived(featureBarLeft(canvas, context.stateLayoutDerived.mainLayoutStandard()));
	const SCENES: Scene[] = ['mg', 'headcount', 'gilt'];
	const now = $derived(context.stateGame.scene);
	/** what grows from behind the board's frame waits until there is a board: the loading page has none */
	const bare = $derived(context.stateLayout.showLoadingScreen);
	const standing = (scene: Scene) => actorsOf({ scene, page: context.stateGameDerived.pageOf(scene), canvas, barLeft }).filter((actor) => !(bare && 'tucked' in actor && actor.tucked));
</script>

<Rectangle {...canvas} backgroundColor={INK_DEEP} zIndex={-3} />
{#each SCENES as scene (scene)}
	<FadeContainer show={now === scene} duration={200} zIndex={-2}>
		<PageLife {scene} {tall} {...placeOf(scene)} actors={standing(scene)} active={now === scene} />
	</FadeContainer>
{/each}
