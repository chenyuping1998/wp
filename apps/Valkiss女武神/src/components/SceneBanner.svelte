<script lang="ts">
	// A cloth banner under its rod: the rod and rings are still, the cloth sways more the further down it hangs.
	import { onDestroy } from 'svelte';
	import { Mesh, MeshGeometry, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	const props: { x: number; y: number; width: number; height: number; time: number; wind: number } = $props();
	const app = getContextApp(), parent = getContextParent();
	const COLS = 6, ROWS = 18, ROD = .13;
	const positions = new Float32Array((COLS + 1) * (ROWS + 1) * 2), uvs = new Float32Array(positions.length), indices: number[] = [];
	for (let r = 0; r <= ROWS; r++) for (let c = 0; c <= COLS; c++) { const i = (r * (COLS + 1) + c) * 2; uvs[i] = c / COLS; uvs[i + 1] = r / ROWS; }
	for (let r = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++) { const a = r * (COLS + 1) + c, b = a + COLS + 1; indices.push(a, a + 1, b + 1, a, b + 1, b); }
	const geometry = new MeshGeometry({ positions, uvs, indices: new Uint32Array(indices) });
	const mesh = new Mesh({ geometry, texture: Texture.EMPTY });
	mesh.eventMode = 'none';
	parent.addToParent(mesh);
	onDestroy(() => geometry.destroy());
	$effect(() => { mesh.texture = (app.stateApp.loadedAssets?.vkBanner as Texture | undefined) ?? Texture.EMPTY; });
	$effect(() => {
		mesh.position.set(props.x, props.y);
		for (let r = 0; r <= ROWS; r++) for (let c = 0; c <= COLS; c++) {
			const i = (r * (COLS + 1) + c) * 2, u = c / COLS, v = r / ROWS;
			const free = Math.max(0, (v - ROD) / (1 - ROD)), a = free * props.wind;
			const phase = props.time * 2.2 - free * 4 + u * .8;
			positions[i] = (u + (Math.sin(phase) * .1 + .12 * free) * a) * props.width;
			positions[i + 1] = (v - .03 * a * free + Math.sin(phase + 1.2) * .008 * a) * props.height;
		}
		geometry.getBuffer('aPosition').update();
	});
</script>
