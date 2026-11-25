<script lang="ts">
	import { Rectangle, Sprite } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { SECOND } from 'constants-shared/time';

	import { getContext } from '../game/context';
	import SceneLife from './SceneLife.svelte';

	/**
	 * The three scenes (design/ASSETS_1114.md): base game = the town street by
	 * day (mg), BOUNTY HUNT = the bamboo grove under the moon (fg), SUPER BOUNTY
	 * HUNT = the boss's gate at dusk (sfg). Each is its 1920x1080 plate plus the
	 * cut object layers, placed by game/sceneLayout.json and moved by
	 * SceneLife.svelte; the plate is cover-fitted (cropped at the sides on a
	 * narrower screen, the side objects slide in by the crop). Scenes cross-fade
	 * when the game type changes; only the visible one runs its clock.
	 */
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const scene = $derived<'mg' | 'fg' | 'sfg'>(
		context.stateGame.gameType !== 'freegame' ? 'mg' : context.stateGame.bonusType === 'SFG' ? 'sfg' : 'fg',
	);
	const orient = $derived<'land' | 'port'>(canvas.height > canvas.width ? 'port' : 'land');

	const SCENES = ['mg', 'fg', 'sfg'] as const;
	const W = 1920;
	const H = 1080;
	const plate = $derived.by(() => {
		const scale = Math.max(canvas.width / W, canvas.height / H);
		const slackX = W * scale - canvas.width;
		const slackY = H * scale - canvas.height;
		// landscape: anchor the plate a little low so the sky strip above the board stays visible
		return { scale, x: -slackX / 2, y: -slackY * (orient === 'land' ? 0.5 : 0.35), crop: slackX / 2 / scale };
	});
</script>

<Rectangle {...canvas} backgroundColor={0x2a2b30} zIndex={-4} />
<!-- The side character wears the scene's own inks (indigo, steel blue), so the scene is knocked
     back toward paper: a little everywhere, most across the band on the right where the character
     stands, as one smooth gradient with no edge (never a pale panel behind the figure). Landscape
     only: portrait does not draw the character. -->
{#if orient === 'land'}
	<Sprite key="bbSceneVeil" x={0} y={0} width={canvas.width} height={canvas.height} zIndex={-2} />
{/if}

{#each SCENES as sceneName (sceneName)}
	<FadeContainer show={scene === sceneName} duration={SECOND} zIndex={-3}>
		<SceneLife
			scene={sceneName}
			{orient}
			x={plate.x}
			y={plate.y}
			scale={plate.scale}
			cropL={plate.crop}
			cropR={plate.crop}
			active={scene === sceneName}
		/>
	</FadeContainer>
{/each}
