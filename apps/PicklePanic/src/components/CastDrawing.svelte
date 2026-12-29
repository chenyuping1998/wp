<script lang="ts">
	/**
	 * One hand-drawn cast drawing on a mesh (2026-12-29), so it can lean into the next one (game/castWarp.ts). The picture,
	 * its place and its size are the Sprite's it replaces: anchored on the rig origin, `scale` rig units a pixel.
	 * Mascot's ticker calls `pose` after every rig update; nothing here runs on its own clock.
	 */
	import { Container, Mesh, MeshGeometry, type Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { onDestroy, untrack } from 'svelte';

	import { holdBreath, sampleWarp, warpAt, warpFor, type CastWarps } from '../game/castWarp';
	import type { DrawnFrame } from '../game/castDrawn';

	/** a drawing `at` seconds into its `hold`, with the drawings before and after it (null = the rig) and their holds */
	export type DrawnPose = { frame: DrawnFrame; at: number; hold: number; before: [DrawnFrame, number] | null; after: [DrawnFrame, number] | null };

	type Props = { onready: (pose: (p: DrawnPose) => void) => void; first: DrawnPose; warps: CastWarps | null };
	const props: Props = $props();
	const app = getContextApp();

	// the table's grid is 28 x 40 over the whole canvas; this one covers a drawing at about the same pitch
	const VX = 25;
	const VY = 37;
	const uvs = new Float32Array(VX * VY * 2);
	const indices: number[] = [];
	for (let j = 0; j < VY; j++)
		for (let i = 0; i < VX; i++) {
			const k = j * VX + i;
			uvs[k * 2] = i / (VX - 1);
			uvs[k * 2 + 1] = j / (VY - 1);
			if (i < VX - 1 && j < VY - 1) indices.push(k, k + 1, k + VX, k + 1, k + VX + 1, k + VX);
		}
	const geometry = new MeshGeometry({ positions: new Float32Array(VX * VY * 2), uvs, indices: new Uint32Array(indices) });
	const textureOf = (key: string) => app.stateApp.loadedAssets?.[key] as Texture | undefined;

	const root = new Container();
	root.label = 'castDrawing';
	let mesh: Mesh<MeshGeometry> | null = null;
	const moved: [number, number] = [0, 0];

	const pose = ({ frame, at, hold, before, after }: DrawnPose) => {
		const texture = textureOf(frame.key);
		if (!texture) return;
		if (!mesh) root.addChild((mesh = new Mesh({ geometry, texture })));
		else if (mesh.texture !== texture) mesh.texture = texture;
		const other = (n: [DrawnFrame, number] | null) => (n && n[0].name !== frame.name ? n[1] : null);
		const w = warpAt(at, hold, other(before), other(after));
		const to = w.toward < 0 ? before : w.toward > 0 ? after : null;
		const warp = to && w.amount > 0 ? warpFor(props.warps, frame, to[0]) : null;
		const vertices = geometry.positions;
		for (let j = 0; j < VY; j++)
			for (let i = 0; i < VX; i++) {
				const k = (j * VX + i) * 2;
				let x = (i / (VX - 1) - frame.ax) * texture.width;
				let y = (j / (VY - 1) - frame.ay) * texture.height;
				if (warp) {
					sampleWarp(warp, x, y, moved);
					x += w.amount * moved[0];
					y += w.amount * moved[1];
				}
				vertices[k] = x;
				vertices[k + 1] = y;
			}
		geometry.getBuffer('aPosition').update();
		const [bx, by] = holdBreath(at, hold);
		root.scale.set(frame.scale * bx, frame.scale * by);
	};

	getContextParent().addToParent(root); // destroys the root (and the mesh in it) on unmount
	untrack(() => {
		pose(props.first);
		props.onready(pose);
	});
	onDestroy(() => geometry.destroy());
</script>
