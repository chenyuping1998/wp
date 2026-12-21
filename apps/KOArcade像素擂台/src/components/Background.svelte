<script lang="ts">
	import KoSceneLife from './KoSceneLife.svelte';
	import { Rectangle } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { UI_COLORS } from '../game/palette';

	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(canvas.height > canvas.width);
	const scene = $derived(context.stateGame.gameType !== 'freegame'
		? 'mg' : context.stateGame.bonusType === 'SFG' ? 'sfg' : 'fg');
	const keys = {
		mg: ['bbSceneMg', 'hhSceneMgPort'],
		fg: ['bbSceneFg', 'hhSceneFgPort'],
		sfg: ['bbSceneSfg', 'hhSceneSfgPort'],
	} as const;
	// KO Arcade 12-18 batch 3: all three scenes have their own pixel plates, landscape 512×300 and portrait 292×512
	// (night-market rooftop / underground ring / storm rooftop, design/cels/build_ko_batch3_cels.py)
	const width = $derived(portrait ? 292 : 512);
	const height = $derived(portrait ? 512 : 300);
	const scale = $derived(Math.max(canvas.width / width, canvas.height / height));

	// the scene's own life (lanterns, cat, neon, lamps, crowd, beacon, rain…) on the plate's pixel grid, sides only
	const plateX = $derived(Math.round((canvas.width - width * scale) / 2));
	const plateY = $derived(Math.round((canvas.height - height * scale) / 2));
</script>

<Rectangle {...canvas} backgroundColor={UI_COLORS.ink} zIndex={-4} />
<!-- 12-19: the plate is drawn by KoSceneLife with its life, at a whole-number scale (uneven pixel grid fix) -->
<KoSceneLife {scene} {portrait} plateKey={keys[scene][portrait ? 1 : 0]} x={plateX} y={plateY} {scale} {width} {height} />
