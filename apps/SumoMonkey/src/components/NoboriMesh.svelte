<script lang="ts">
	import { Container, MeshPlane, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { onDestroy } from 'svelte';

	// A nobori banner whose cloth ripples while its pole stands still: a MeshPlane
	// over the painted banner, each vertex pushed sideways by a travelling wave
	// whose strength grows with the distance from the pole (the pole is the
	// painting's left 9%). Drawn in plate pixels by SumoArenaObjects.
	type Props = { textureKey: string; x: number; y: number; height: number; time: number; phase?: number; strength?: number };
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();
	// addToParent only works while the component initialises (it registers an
	// onMount), so the mesh hangs on a root added now and is attached once the
	// texture is there
	const root = new Container();
	root.label = 'nobori root';
	root.eventMode = 'none';
	parent.addToParent(root);
	const POLE = 0.09;
	const COLS = 12;
	const ROWS = 8;

	let mesh: MeshPlane | null = null;
	let rest: Float32Array | null = null;

	$effect(() => {
		const loaded = app.stateApp.loadedAssets;
		if (!loaded || mesh) return;
		const texture = loaded[props.textureKey as keyof typeof loaded] as Texture | undefined;
		if (!texture) return;
		mesh = new MeshPlane({ texture, verticesX: COLS, verticesY: ROWS });
		mesh.label = `nobori ${props.textureKey}`;
		mesh.eventMode = 'none';
		root.addChild(mesh);
		rest = new Float32Array(mesh.geometry.getBuffer('aPosition').data as Float32Array);
	});

	$effect(() => {
		if (!mesh || !rest || mesh.destroyed || !mesh.texture) return;
		const s = props.height / mesh.texture.height;
		mesh.position.set(props.x, props.y);
		mesh.scale.set(s);
		const W = mesh.texture.width;
		const H = mesh.texture.height;
		const buffer = mesh.geometry.getBuffer('aPosition');
		const pos = buffer.data as Float32Array;
		const t = props.time + (props.phase ?? 0);
		const k = props.strength ?? 1;
		for (let i = 0; i < pos.length; i += 2) {
			const u = Math.max(0, (rest[i] / W - POLE) / (1 - POLE));
			const v = rest[i + 1] / H;
			// a slow swell plus a quicker ripple running down the cloth
			const wave = Math.sin(t * 1.7 - v * 4.2) * 0.65 + Math.sin(t * 3.1 - v * 7.5 + u * 2) * 0.35;
			pos[i] = rest[i] + wave * W * 0.06 * u * k * (0.35 + 0.65 * v);
			pos[i + 1] = rest[i + 1] + Math.sin(t * 2.3 - u * 3) * H * 0.006 * u * k;
		}
		buffer.update();
	});

	onDestroy(() => {
		const m = mesh;
		mesh = null;
		rest = null;
		// the parent container may have destroyed it already (destroy({children:true}))
		if (m && !m.destroyed) m.destroy();
	});
</script>
