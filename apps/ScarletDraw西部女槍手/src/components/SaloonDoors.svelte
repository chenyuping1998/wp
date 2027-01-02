<script lang="ts">
	// The saloon's two batwing doors in their doorway (SaloonEntry.svelte), swinging into the room on their own hinges:
	// each leaf is a strip of slices set in depth, so the edge that swings away from us also grows smaller.
	// Coordinates are the front wall's: 140 to the metre, x 0 in the middle of the doorway, y 0 at eye level.
	import { Container as PixiContainer, Mesh, MeshGeometry, type Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { onDestroy } from 'svelte';

	/** `swing` in radians, 0 shut; `distance` metres from the eye to the wall */
	const props: { swing: number; distance: number } = $props();
	const app = getContextApp();
	const parent = getContextParent();
	const M = 140, N = 40; // fine enough that the slats stay straight while a leaf turns
	// where the leaf stands in its own 560 x 1000 picture (design/scarlet/saloon_front.py): 1000 px = 2.04 m, hinge x .5 - .5 m
	const PX = 1000 / 2.04, HINGE = 280 - 0.5 * PX, FOOT = 500 + 0.95 * PX;
	const uvs = new Float32Array((N + 1) * 4), indices = new Uint32Array(N * 6);
	for (let i = 0; i <= N; i++) {
		uvs.set([i / N, 0, i / N, 1], i * 4);
		if (i < N) indices.set([i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2], i * 6);
	}
	const root = new PixiContainer();
	root.label = 'saloon doors';
	parent.addToParent(root);
	const leaves = [-1, 1].map((side) => ({
		side, mesh: null as Mesh | null,
		geometry: new MeshGeometry({ positions: new Float32Array((N + 1) * 4), uvs: uvs.slice(), indices: indices.slice() }),
	}));
	$effect(() => {
		const { swing, distance } = props;
		const texture = app.stateApp.loadedAssets?.sdSaloonLeaf as Texture | undefined;
		if (!texture) return;
		for (const leaf of leaves) {
			// the right one follows a hair later, as two doors do
			const a = swing * (leaf.side < 0 ? 1 : 0.94), cos = Math.cos(a), sin = Math.sin(a);
			const buffer = leaf.geometry.getBuffer('aPosition'), p = buffer.data as Float32Array;
			for (let i = 0; i <= N; i++) {
				const out = (560 * i / N - HINGE) / PX;                     // metres from the hinge
				const near = distance / Math.max(0.3, distance + out * sin);
				const x = leaf.side * (1 - out * cos) * M * near;
				p.set([x, (1.75 - 0.62 - FOOT / PX) * M * near, x, (1.75 - 0.62 + (1000 - FOOT) / PX) * M * near], i * 4);
			}
			buffer.update();
			if (!leaf.mesh) {
				leaf.mesh = new Mesh({ geometry: leaf.geometry, texture });
				root.addChild(leaf.mesh);
			}
			// turning out of the evening light it goes darker
			const v = Math.round(255 * (0.5 + 0.5 * Math.abs(cos)));
			leaf.mesh.tint = (v << 16) | (Math.round(v * 0.94) << 8) | Math.round(v * 0.86);
		}
	});
	onDestroy(() => leaves.forEach((l) => l.geometry.destroy()));
</script>
