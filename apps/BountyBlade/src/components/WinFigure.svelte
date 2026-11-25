<script lang="ts">
	/**
	 * A big-win figure that keeps moving for as long as its level is on screen
	 * (self-check 2026-11-17 H25: the fox / butcher / boss were stills). One
	 * drawing on a mesh, warped by game/winFigureMotion.ts — sway from the
	 * ankles, breath, the head a beat behind, the figure's own extra — plus a
	 * slow push-in from the soles that restarts with each level.
	 *
	 * Placed like the Sprite it replaces in Win.svelte: anchor bottom-centre at
	 * (x, y), drawn at width x height. Never drawn smaller than that.
	 */
	import { Container, MeshPlane, type Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import { pushAt, warpAt, type WinFigureKind } from '../game/winFigureMotion';

	type Props = {
		key: string;
		kind: WinFigureKind;
		x: number;
		y: number;
		width: number;
		height: number;
	};
	const props: Props = $props();
	const app = getContextApp();

	/** mesh resolution: enough for smooth bends at full-screen height */
	const COLS = 14;
	const ROWS = 36;

	const holder = new Container({ label: 'bb-win-figure' });
	getContextParent().addToParent(holder);

	let mesh: MeshPlane | null = null;
	let base: Float32Array | null = null;
	let texW = 1;
	let texH = 1;
	/** performance.now() at the current figure's first frame (push-in and phase restart per level) */
	let start = 0;

	$effect(() => {
		const texture = app.stateApp.loadedAssets?.[props.key] as Texture | undefined;
		if (!texture) return;
		const plane = new MeshPlane({ texture, verticesX: COLS, verticesY: ROWS });
		plane.label = `bb-win-figure:${props.kind}`;
		texW = texture.width;
		texH = texture.height;
		plane.position.set(-texW / 2, -texH);
		base = Float32Array.from(plane.geometry.positions);
		mesh = plane;
		holder.addChild(plane);
		start = performance.now();
		return () => {
			holder.removeChild(plane);
			plane.destroy();
			if (mesh === plane) {
				mesh = null;
				base = null;
			}
		};
	});

	$effect(() => {
		holder.position.set(props.x, props.y);
		// the drawn size from the first frame on (the loop below keeps it, with the push-in)
		holder.scale.set((props.height / texH) * pushAt((performance.now() - start) / 1000));
	});

	$effect(() => {
		let raf = 0;
		const frame = (now: number) => {
			raf = requestAnimationFrame(frame);
			if (!mesh || !base) return;
			const t = (now - start) / 1000;
			const k = (props.height / texH) * pushAt(t);
			holder.scale.set(k);
			const pos = mesh.geometry.positions;
			for (let i = 0; i < base.length; i += 2) {
				const [dx, dy] = warpAt(props.kind, t, base[i] / texW, base[i + 1] / texH);
				pos[i] = base[i] + dx * texH;
				pos[i + 1] = base[i + 1] + dy * texH;
			}
			mesh.geometry.getBuffer('aPosition').update();
		};
		raf = requestAnimationFrame(frame);
		return () => cancelAnimationFrame(raf);
	});
</script>
