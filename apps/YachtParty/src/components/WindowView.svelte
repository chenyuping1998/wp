<script lang="ts">
	/**
	 * v23 (2026-12-26): the yacht rocks, so the view through the lounge's window tips a little: the far side of the
	 * window (at the screen's left) rides up and down, the side by the board (landscape) or by the captain (portrait)
	 * stays where it is, so nothing slides behind either (house-rules C2).
	 *
	 * It is the plate itself drawn once more over its own window, with the picture moved inside a fixed outline: the
	 * shift fades to nothing at the window's top and bottom, where there is only flat sky and flat sea to stretch.
	 */
	import { Container, MeshPlane, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { onDestroy } from 'svelte';
	import { clock } from '../game/clock.svelte';
	import { rock, type Pane } from '../game/backgroundScene';

	type Props = {
		pane: Pane;
		plate: 'ypBgBonus' | 'ypBgBonusPortrait';
		/** plate px -> screen px */
		x: number;
		y: number;
		scale: number;
		/** plate x where the view stands still */
		still: number;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();
	const texture = (app.stateApp.loadedAssets?.[props.plate] as Texture | undefined) ?? Texture.EMPTY;
	const root = new Container();
	root.label = 'window-view';
	parent.addToParent(root);
	const NX = 17, NY = 23;
	const mesh = new MeshPlane({ texture, verticesX: NX, verticesY: NY });
	root.addChild(mesh);
	const geometry = mesh.geometry;
	const position = geometry.getAttribute('aPosition').buffer, uv = geometry.getAttribute('aUV').buffer;
	onDestroy(() => geometry.destroy());

	/** grid point (0..1, 0..1) in plate px: straight between the window's four corners */
	const at = (p: Pane, u: number, v: number) => {
		const x0 = p.topLeft + (p.bottomLeft - p.topLeft) * v;
		return { x: x0 + (p.right - x0) * u, y: p.top + (p.bottom - p.top) * v };
	};
	const smooth = (v: number) => {
		const u = Math.max(0, Math.min(1, v));
		return u * u * (3 - 2 * u);
	};

	$effect(() => {
		const t = clock.now / 1000;
		const { pane } = props;
		mesh.visible = props.still > pane.bottomLeft + 80 && texture !== Texture.EMPTY;
		if (!mesh.visible) return;
		mesh.scale.set(props.scale);
		mesh.position.set(props.x, props.y);
		const P = position.data as Float32Array, U = uv.data as Float32Array;
		const right = Math.min(pane.right, props.still);
		for (let j = 0, k = 0; j < NY; j++) {
			for (let i = 0; i < NX; i++, k += 2) {
				const p = at({ ...pane, right }, i / (NX - 1), j / (NY - 1));
				const ease = smooth((p.y - pane.top) / pane.easeTop) * smooth((pane.bottom - p.y) / pane.easeBottom);
				P[k] = p.x;
				P[k + 1] = p.y;
				U[k] = p.x / pane.w;
				U[k + 1] = (p.y - rock(t, p.x, pane, props.still) * ease) / pane.h;
			}
		}
		position.update();
		uv.update();
	});
</script>
