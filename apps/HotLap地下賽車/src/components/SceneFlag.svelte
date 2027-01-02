<script lang="ts">
	// The chequered flag: the pole is still, the cloth waves away from it (amplitude grows toward the free edge).
	import { onDestroy } from 'svelte';
	import { Mesh, MeshGeometry, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	const props: { x: number; y: number; width: number; height: number; time: number; wind: number } = $props();
	const app = getContextApp(), parent = getContextParent();
	const COLS = 20, ROWS = 8, POLE = .14;
	const positions = new Float32Array((COLS + 1) * (ROWS + 1) * 2), uvs = new Float32Array(positions.length), indices: number[] = [];
	for (let r = 0; r <= ROWS; r++) for (let c = 0; c <= COLS; c++) { const i = (r * (COLS + 1) + c) * 2; uvs[i] = c / COLS; uvs[i + 1] = r / ROWS; }
	for (let r = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++) { const a = r * (COLS + 1) + c, b = a + COLS + 1; indices.push(a, a + 1, b + 1, a, b + 1, b); }
	const geometry = new MeshGeometry({ positions, uvs, indices: new Uint32Array(indices) });
	const mesh = new Mesh({ geometry, texture: Texture.EMPTY });
	mesh.eventMode = 'none';
	parent.addToParent(mesh);
	onDestroy(() => geometry.destroy());
	$effect(() => { mesh.texture = (app.stateApp.loadedAssets?.hlFlag as Texture | undefined) ?? Texture.EMPTY; });
	$effect(() => {
		mesh.position.set(props.x, props.y);
		for (let r = 0; r <= ROWS; r++) for (let c = 0; c <= COLS; c++) {
			const i = (r * (COLS + 1) + c) * 2, u = c / COLS, v = r / ROWS;
			const free = Math.max(0, (u - POLE) / (1 - POLE)), a = free * props.wind;
			const phase = props.time * 3.9 - free * 5.2 + v * .7;
			const ripple = Math.sin(phase*2.17+v*1.8-free*1.2);
			positions[i] = (u + Math.sin(phase * .5) * .021 * a + .014 * ripple * a) * props.width;
			positions[i + 1] = (v + (Math.sin(phase)*.058+.016*ripple*free)*a + .045*free*(1-props.wind)) * props.height;
		}
		geometry.getBuffer('aPosition').update();
	});
</script>
