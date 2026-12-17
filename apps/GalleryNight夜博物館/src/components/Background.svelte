<script lang="ts">
	import { Rectangle } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { SECOND } from 'constants-shared/time';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import { housingRect } from '../game/cornerLogo';
	import { scenePlateLayout, ceilingPlacement } from '../game/sceneFloor';
	import SceneLife from './SceneLife.svelte';

	const context = getContext();
	// Two scenes (SPEC §3): the gallery in the base game and the atrium in free games. Each is a plate plus its
	// delivered object layers, moving on their own (SceneLife.svelte).
	const isFeature = $derived(context.stateGame.gameType === 'freegame');

	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const board = $derived(housingRect(context));
	const chandelier = $derived(ceilingPlacement(canvas.width, canvas.height, board, 'mg'));
	const moon = $derived(ceilingPlacement(canvas.width, canvas.height, board, 'fg'));
	let clock = $state(0);
	const plate = $derived.by(() => {
		const fit = scenePlateLayout(canvas.width, canvas.height);
		return {
			...fit,
			x: fit.x + Math.sin(clock * 0.05) * fit.drift,
		};
	});

	onMount(() => {
		let raf = 0;
		let last = performance.now();
		const tick = (now: number) => {
			clock += Math.min(0.05, (now - last) / 1000);
			last = now;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

</script>

<!--
	Letterbox fill, seen only if the plate ever fails to reach an edge: the
	plates' own paper tone, not a dark slab.
-->
<Rectangle {...canvas} backgroundColor={0xead6b0} zIndex={-3} />

<FadeContainer show={!isFeature} duration={SECOND} zIndex={-2}>
	<SceneLife scene="mg" {...plate} ceiling={chandelier} active={!isFeature} />
</FadeContainer>

<FadeContainer show={isFeature} duration={SECOND} zIndex={-1}>
	<SceneLife scene="fg" {...plate} ceiling={moon} active={isFeature} />
</FadeContainer>
