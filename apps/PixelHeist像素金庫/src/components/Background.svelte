<script lang="ts">
	import BackgroundLife from './BackgroundLife.svelte';
	import { Sprite, Rectangle } from 'pixi-svelte';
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
	const width = $derived(portrait ? 240 : 512);
	const height = $derived(portrait ? 427 : 288);
	const scale = $derived(Math.max(canvas.width / width, canvas.height / height));

	// 12-05 ("背景動態不夠多"): the six abstract ember squares gave way to BackgroundLife (flames, glow, lava,
	// embers off the torches, drips, a bat and a rat), on the plate's own pixel grid
	const plateX = $derived(Math.round((canvas.width - width * scale) / 2));
	const plateY = $derived(Math.round((canvas.height - height * scale) / 2));
</script>

<Rectangle {...canvas} backgroundColor={UI_COLORS.ink} zIndex={-4} />
<Sprite
	key={keys[scene][portrait ? 1 : 0]}
	x={plateX}
	y={plateY}
	width={Math.ceil(width * scale)}
	height={Math.ceil(height * scale)}
	roundPixels
	zIndex={-3}
/>
<BackgroundLife {scene} {portrait} x={plateX} y={plateY} {scale} />
