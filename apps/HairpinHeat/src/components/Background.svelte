<script lang="ts">
	import { Rectangle, Sprite } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { SECOND } from 'constants-shared/time';

	import { getContext } from '../game/context';
	import { UI_COLORS } from '../game/palette';
	import SceneLife from './SceneLife.svelte';

	/**
	 * The three scenes (Hairpin Heat, export 1123): base game = the start/finish straight by the harbour
	 * (mg), free games = the coastal hairpin at golden hour (fg), super free games = the long straight
	 * under the control tower (sfg). Each is a 1920x1080 plate (portrait: its own 1080x1920 plate) plus
	 * the cut object layers, placed by game/sceneLayout.json and moved by SceneLife.svelte; the plate is
	 * cover-fitted (cropped at the sides on a narrower screen, the side objects slide in by the crop).
	 * Scenes cross-fade when the game type changes; only the visible one runs its clock.
	 */
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const scene = $derived<'mg' | 'fg' | 'sfg'>(
		context.stateGame.gameType !== 'freegame' ? 'mg' : context.stateGame.bonusType === 'SFG' ? 'sfg' : 'fg',
	);
	const orient = $derived<'land' | 'port'>(canvas.height > canvas.width ? 'port' : 'land');

	const SCENES = ['mg', 'fg', 'sfg'] as const;
	const W = $derived(orient === 'port' ? 1080 : 1920);
	const H = $derived(orient === 'port' ? 1920 : 1080);
	const plate = $derived.by(() => {
		const scale = Math.max(canvas.width / W, canvas.height / H);
		const slackX = W * scale - canvas.width;
		const slackY = H * scale - canvas.height;
		// landscape: anchor the plate a little low so the sky strip above the board stays visible
		return { scale, x: -slackX / 2, y: -slackY * (orient === 'land' ? 0.5 : 0.35), crop: slackX / 2 / scale };
	});
</script>

<Rectangle {...canvas} backgroundColor={UI_COLORS.ink} zIndex={-4} />
<!-- The side driver stands on the right in front of the scene's own sky blue (the SFG driver's
     racing blue is close to it: export-1123/cast_on_scenes.jpg), so the scene is knocked back toward
     paper: a little everywhere, most across the band on the right where the driver stands, as one
     smooth cream gradient (scene/veil_right.png, #f4ead2, alpha 0.08 -> 0.52 left to right) with no
     edge and no texture (never a pale panel behind the figure). Landscape only: portrait stands the
     driver under the board, on the road. -->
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
