<script lang="ts">
	/**
	 * A sprite that can be bent: along a flow-warp grid (game/flowWarp.ts), and as a whole from its foot (`bend`, what the
	 * letters do when they pay). With neither it is one quad, the same picture a <Sprite anchor={0.5}> of that size draws.
	 */
	import * as PIXI from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import type { Warp } from '../game/flowWarp';

	type Props = {
		key: string;
		width: number;
		height: number;
		x?: number;
		y?: number;
		alpha?: number;
		tint?: number;
		blendMode?: PIXI.BLEND_MODES;
		warp?: Warp | null;
		/** how far the top leans over, in widths; the foot stays where it is */
		bend?: number;
	};
	const props: Props = $props();
	const context = getContextApp();
	const parent = getContextParent();
	const BEND_ROWS = 8;

	const build = (cols: number, rows: number) => {
		const nx = cols + 1;
		const uvs = new Float32Array(nx * (rows + 1) * 2);
		for (let r = 0; r <= rows; r++)
			for (let c = 0; c <= cols; c++) {
				uvs[(r * nx + c) * 2] = c / cols;
				uvs[(r * nx + c) * 2 + 1] = r / rows;
			}
		const indices = new Uint32Array(cols * rows * 6);
		let k = 0;
		for (let r = 0; r < rows; r++)
			for (let c = 0; c < cols; c++) {
				const a = r * nx + c;
				indices.set([a, a + 1, a + nx, a + 1, a + nx + 1, a + nx], k);
				k += 6;
			}
		const geometry = new PIXI.MeshGeometry({ positions: new Float32Array(nx * (rows + 1) * 2), uvs, indices });
		// one batch with the sprites around it, whatever the grid's size (the default batches only small meshes)
		geometry.batchMode = 'batch';
		return geometry;
	};

	let cols = 1;
	let rows = 1;
	const mesh = new PIXI.Mesh({ geometry: build(1, 1), texture: PIXI.Texture.EMPTY });
	// One geometry per grid size, kept as long as the sprite lives. pixi's MeshPipe notices a new geometry only by its LENGTH:
	// a grid put away and rebuilt at the same size between two frames left it drawing the destroyed one, and the swan came
	// out in shreds for some frames (seen 12-24 in the close-up). The structure flag covers two grids of the same length.
	const sizes = new Map<string, PIXI.MeshGeometry>([['1x1', mesh.geometry]]);
	const sized = (c: number, r: number) => {
		const known = sizes.get(`${c}x${r}`) ?? build(c, r);
		sizes.set(`${c}x${r}`, known);
		return known;
	};
	$effect(() => () => sizes.forEach((geometry) => geometry !== mesh.geometry && geometry.destroy()));

	$effect(() => {
		mesh.texture = (context.stateApp.loadedAssets?.[props.key] as PIXI.Texture) || PIXI.Texture.EMPTY;
	});
	$effect(() => {
		const { width, height, warp, bend = 0 } = props;
		const bent = Math.abs(bend) > 1e-4;
		const c = warp ? warp.grid.cols : 1;
		const r = warp ? warp.grid.rows : bent ? BEND_ROWS : 1;
		if (c !== cols || r !== rows) {
			mesh.geometry = sized(c, r);
			const group = mesh.parentRenderGroup;
			if (group) group.structureDidChange = true;
			cols = c;
			rows = r;
		}
		const pos = mesh.geometry.positions;
		const nx = c + 1;
		const kx = warp ? (width / warp.grid.tw) * warp.amount : 0;
		const ky = warp ? (height / warp.grid.th) * warp.amount : 0;
		const d = warp?.grid.d;
		for (let j = 0; j <= r; j++) {
			const up = 1 - j / r;
			// a rod held at its foot: the further up, the more it leans, and it comes down a little as it does
			const lean = bent ? bend * up ** 1.7 * width : 0;
			const sink = bent ? bend * bend * 0.4 * up * height : 0;
			for (let i = 0; i <= c; i++) {
				const v = (j * nx + i) * 2;
				pos[v] = (i / c - 0.5) * width + (d ? d[v] * kx : 0) + lean;
				pos[v + 1] = (j / r - 0.5) * height + (d ? d[v + 1] * ky : 0) + sink;
			}
		}
		mesh.geometry.getBuffer('aPosition').update();
	});
	$effect(() => {
		mesh.position.set(props.x ?? 0, props.y ?? 0);
		mesh.alpha = props.alpha ?? 1;
		mesh.tint = props.tint ?? 0xffffff;
		mesh.blendMode = props.blendMode ?? 'normal';
	});

	parent.addToParent(mesh);
</script>
