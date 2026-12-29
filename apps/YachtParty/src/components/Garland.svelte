<script lang="ts">
	/**
	 * v23 (2026-12-26): the pennants flap. The painted swag (ypBgBunting) used to rock as one stiff picture; here it is a
	 * cloth: its cord heaves a little and every pennant streams from it, one gust running along the whole string.
	 * The string fills the free sky from `x0` to `x1` with as many swags as keep each no wider than `maxWidth`.
	 *
	 * The meshes are made once and only their points move: rebuilding a mesh on a change had cut pictures into strips
	 * (Tan Lines v13).
	 */
	import { Container, MeshPlane, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { onDestroy } from 'svelte';
	import { clock } from '../game/clock.svelte';

	/** `wind` 1 on deck; less in the lounge, where only the yacht's roll moves the string */
	type Props = { x0: number; x1: number; y: number; maxWidth: number; wind?: number };
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();

	const texture = (app.stateApp.loadedAssets?.ypBgBunting as Texture | undefined) ?? Texture.EMPTY;
	const root = new Container();
	root.label = 'garland';
	parent.addToParent(root);
	const TW = texture.width || 1, TH = texture.height || 1;
	/** the cord on the sheet: its ends near the top, its middle this far down (share of the height) */
	const CORD_END = 0.04, CORD_MID = 0.54;
	const MAX = 6;
	const swags = Array.from({ length: MAX }, () => {
		const mesh = new MeshPlane({ texture, verticesX: 37, verticesY: 6 });
		const buffer = mesh.geometry.getAttribute('aPosition').buffer;
		const rest = Float32Array.from(buffer.data as Float32Array);
		root.addChild(mesh);
		return { mesh, buffer, rest };
	});
	const geometries = swags.map((s) => s.mesh.geometry);
	onDestroy(() => geometries.forEach((g) => g.destroy()));

	$effect(() => {
		const t = clock.now / 1000;
		const span = props.x1 - props.x0;
		const n = span > 120 ? Math.min(MAX, Math.max(1, Math.ceil(span / Math.max(80, props.maxWidth)))) : 0;
		const w = n ? span / n : 0;
		const s = w / TW;
		// one wind for the string: it freshens and drops over some seconds
		const gust = (props.wind ?? 1) * (0.78 + 0.22 * Math.sin(t * 0.71) + 0.12 * Math.sin(t * 1.53 + 1));
		swags.forEach(({ mesh, buffer, rest }, i) => {
			mesh.visible = i < n;
			if (i >= n) return;
			mesh.scale.set(s);
			mesh.position.set(props.x0 + i * w, props.y);
			const now = buffer.data as Float32Array;
			for (let j = 0; j < rest.length; j += 2) {
				const x = rest[j], y = rest[j + 1];
				const across = x / TW;
				const cord = TH * (CORD_END + (CORD_MID - CORD_END) * 4 * across * (1 - across));
				const hang = Math.max(0, y - cord) / (TH * 0.46);          // 0 on the cord, 1 at a pennant's tip
				const run = (i + across) * 7.4 - t * 3.6;                  // the gust, travelling along the string
				const heave = Math.sin((i + across) * 3.1 - t * 1.3) * 5 * 4 * across * (1 - across);
				now[j] = x + hang * (10 + 15 * Math.sin(run) + 5 * Math.sin(run * 2.1 + 1)) * gust;
				now[j + 1] = y + heave - hang * (4 + 7 * Math.sin(run + 0.9)) * gust;
			}
			buffer.update();
		});
	});
</script>
