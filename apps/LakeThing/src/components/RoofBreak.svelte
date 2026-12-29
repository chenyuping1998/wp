<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { SCENE_ART, pieceKey } from '../game/sceneArt';
	import { roomSize, sinceRoof } from '../game/wallNow.svelte';

	/**
	 * TALLER THAN THE DOOR goes through the roof: the plaster that comes down with it, once in a feature. It starts all along the
	 * ceiling, behind the cabinet and the board, and falls out of the page. When: game/wallNow.svelte.ts.
	 */
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const size = $derived(roomSize(canvas));
	const since = $derived(sinceRoof());
	const loaded = $derived(context.stateApp.loadedAssets as Record<string, unknown> | undefined);
	const PIECES = ['dawn_chip1', 'dawn_chip2', 'dawn_chip3', 'dawn_chip4'] as const;
	const there = $derived(PIECES.every((name) => loaded?.[pieceKey(name)]));
	const COUNT = 22;
	const hash = (n: number) => {
		const v = Math.sin(n * 91.7 + 47.3) * 43758.5453;
		return v - Math.floor(v);
	};
	const chips = Array.from({ length: COUNT }, (_, n) => ({
		name: PIECES[n % PIECES.length],
		x: (n + 0.5 + (hash(n) - 0.5) * 0.8) / COUNT,
		late: 0.12 * hash(n + 50),
		up: 0.05 + 0.22 * hash(n + 100),
		aside: (hash(n + 150) - 0.5) * 0.16,
		turn: (hash(n + 200) - 0.5) * 14,
		size: 0.8 + 1.1 * hash(n + 250),
	}));
	/** heights of the page a second, and a second more of it every second */
	const FALLS = 1.9;
</script>

<Container visible={since !== null}>
	<!-- order-ok: nothing else is in here. A feature's pictures come after the game has begun, and a sprite asked for before that is an error -->
	{#each there ? chips : [] as { name, x, late, up, aside, turn, size: large }, n (n)}
		{@const t = Math.max(0, (since ?? 0) - late)}
		{@const { w, h } = SCENE_ART[name]}
		{@const k = (size.height / (canvas.height > canvas.width ? 1920 : 1080)) * large}
		<Sprite
			key={pieceKey(name)}
			anchor={0.5}
			visible={t > 0}
			x={(x + aside * t) * canvas.width}
			y={(0.17 - up * t + (FALLS / 2) * t * t) * canvas.height}
			width={w * k}
			height={h * k}
			rotation={turn * t}
		/>
	{/each}
</Container>
