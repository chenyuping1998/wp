<script lang="ts">
	/**
	 * One win line drawn with a painted strip (ported from Hairpin Heat's WinRope, 12-04; its 12-03 review said
	 * "The line and symbol win animations lack polish"; house-rules D8: no code-drawn lines). The source app's
	 * lines were two stroked Graphics polylines; now the painted rope (ypRope, art batch B feature-props b, a
	 * seamless stretch of it) is laid along the payline behind the running star.
	 *
	 * A pixi MeshRope follows the payline through the cell centres, textured with the hand-drawn strip
	 * repeated along its length (tint white = the cord's own colours).
	 * `progress` (0..1 of the path length) reveals it from the left, behind the runner car; the points ahead of
	 * the head are collapsed onto it so the rope keeps one point count.
	 */
	import * as PIXI from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { onDestroy } from 'svelte';

	type Point = { x: number; y: number };
	type Props = {
		points: Point[];
		color: number;
		/** 0..1 of the path drawn */
		progress: number;
		/** band thickness in board units */
		thickness: number;
		textureKey: string;
		alpha?: number;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();

	// dense points: a rope bends at its points, so each hop between reels is split into SUB pieces; the corners
	// get one extra point each side so the band turns over a short arc instead of folding
	const SUB = 14;
	const base: Point[] = [];
	{
		const pts = props.points;
		for (let i = 0; i < pts.length - 1; i++) {
			const a = pts[i], b = pts[i + 1];
			for (let s = 0; s < SUB; s++) base.push({ x: a.x + ((b.x - a.x) * s) / SUB, y: a.y + ((b.y - a.y) * s) / SUB });
		}
		base.push(pts[pts.length - 1]);
		// MeshRope narrows its last tenth of points to nothing: six 1-unit points past the end carry that taper,
		// so the band ends square at the last reel's centre
		const a = pts[pts.length - 2], b = pts[pts.length - 1];
		const len = Math.hypot(b.x - a.x, b.y - a.y) || 1;
		for (let k = 1; k <= 6; k++) base.push({ x: b.x + ((b.x - a.x) / len) * k, y: b.y + ((b.y - a.y) / len) * k });
	}
	const cum: number[] = [0];
	for (let i = 1; i < base.length; i++) cum.push(cum[i - 1] + Math.hypot(base[i].x - base[i - 1].x, base[i].y - base[i - 1].y));
	const total = cum[cum.length - 1] || 1;

	const ropePoints = base.map((p) => new PIXI.Point(p.x, p.y));
	const texture = (app.stateApp.loadedAssets?.[props.textureKey] as PIXI.Texture | undefined) ?? PIXI.Texture.WHITE;
	const rope = new PIXI.MeshRope({ texture, points: ropePoints, textureScale: props.thickness / Math.max(1, texture.height) });
	rope.label = 'win-rope';
	parent.addToParent(rope);
	// Mesh.destroy (run by addToParent on unmount) only drops its geometry reference: free the buffers here, a rope is
	// built per line on every show and every idle replay pass
	const geometry = rope.geometry;
	onDestroy(() => geometry.destroy());

	$effect(() => {
		const d = Math.max(0, Math.min(1, props.progress)) * total;
		// the head: where the drawn part ends
		let head = base[base.length - 1];
		for (let i = 1; i < base.length; i++) {
			if (cum[i] >= d) {
				const f = (d - cum[i - 1]) / Math.max(1e-6, cum[i] - cum[i - 1]);
				head = { x: base[i - 1].x + (base[i].x - base[i - 1].x) * f, y: base[i - 1].y + (base[i].y - base[i - 1].y) * f };
				break;
			}
		}
		for (let i = 0; i < base.length; i++) {
			const p = cum[i] <= d ? base[i] : head;
			ropePoints[i].set(p.x, p.y);
		}
		rope.tint = props.color;
		rope.alpha = props.alpha ?? 1;
		rope.visible = d > 1;
	});
</script>
