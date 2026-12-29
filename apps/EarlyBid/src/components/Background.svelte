<script lang="ts">
	import { Rectangle, Sprite } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';

	import { getContext } from '../game/context';
	import type { SceneName } from '../game/sceneLayout';
	import SceneLife from './SceneLife.svelte';

	/** The hall by day, in the evening (RISING RESERVE), the salon (WHITE GLOVE SALE). They change behind the closed doors. */
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const tall = $derived(canvas.height > canvas.width);
	const plate = $derived.by(() => {
		const [w, h] = tall ? [1080, 1920] : [1920, 1080];
		const scale = Math.max(canvas.width / w, canvas.height / h);
		return { scale, x: (canvas.width - w * scale) / 2, y: (canvas.height - h * scale) / 2, crop: (w * scale - canvas.width) / 2 / scale };
	});
	const SCENES: SceneName[] = ['mg', 'fg', 'sale'];
	const now = $derived(context.stateGame.scene);

	/**
	 * Both figures are white birds in dark cloth, and the halls are printed in the same inks: cream curtains, white pots and
	 * lamps, dark ironwork. So the hall gives way where they stand: a flat middle tone, lighter than the coat and darker than the
	 * feathers, that thickens towards their side. Its slope lies behind the board, no edge of it is ever on the screen.
	 */
	const CALM: Record<SceneName, { tint: number; alpha: number }> = {
		mg: { tint: 0x5f958b, alpha: 0.56 },
		fg: { tint: 0x23606a, alpha: 0.58 },
		sale: { tint: 0x5f8f86, alpha: 0.6 },
	};
</script>

<Rectangle {...canvas} backgroundColor={0x2b211c} zIndex={-3} />
{#each SCENES as scene (scene)}
	<FadeContainer show={now === scene} duration={200} zIndex={-2}>
		<SceneLife {scene} {tall} {...plate} active={now === scene} />
		<Sprite key={tall ? 'fxCalmTall' : 'fxCalm'} width={canvas.width} height={canvas.height} {...CALM[scene]} />
	</FadeContainer>
{/each}
