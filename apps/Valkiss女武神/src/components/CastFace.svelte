<script lang="ts">
	// Her expressions: the animations name them, FaceMotion moves the features from one to the next.
	import { onMount } from 'svelte';
	import { getContextSpine } from 'pixi-svelte';
	import { FaceMotion } from '../game/castFaces';
	import type { HostessId } from '../game/hostessPlay.svelte';

	const props: { hostess: HostessId; originX: number; scale: number; speed: number } = $props();
	const spine = getContextSpine();

	onMount(() => {
		const before = spine.beforeUpdateWorldTransforms;
		const face = new FaceMotion(spine.skeleton as never, props.hostess, props.originX, props.scale);
		let last = performance.now();
		spine.beforeUpdateWorldTransforms = (object) => {
			before?.(object);
			const now = performance.now();
			face.update(Math.min(0.05, (now - last) / 1000) * props.speed);
			last = now;
		};
		return () => { spine.beforeUpdateWorldTransforms = before; };
	});
</script>
