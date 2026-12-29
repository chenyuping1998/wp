<script lang="ts">
	/**
	 * One pay line as a painted silk ribbon (static/assets/sprites/swan/ribbon, cut by new-games/early-bid/art/tools/line_win.py):
	 * a strip mesh along the line between two x, the painting repeated along its length. It ripples: a wave runs along it from
	 * the bird to its tail, the folds of the painting travel with the wave, and it is drawn a little narrower where it turns
	 * away. Nothing here is stroked by code (house-rules D8, preflight A36).
	 */
	import * as PIXI from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import { lineY, type WinLine } from '../game/winLines.svelte';

	type Props = {
		line: WinLine;
		/** the stretch that is out, board units */
		from: number;
		to: number;
		/** board units, the painted edge included */
		width: number;
		/** ms, the clock of the ripple */
		at: number;
		alpha?: number;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();

	const COLS = 64;
	const geometry = (() => {
		const uvs = new Float32Array((COLS + 1) * 4);
		const indices = new Uint32Array(COLS * 6);
		for (let i = 0; i < COLS; i++) indices.set([i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2], i * 6);
		const made = new PIXI.MeshGeometry({ positions: new Float32Array((COLS + 1) * 4), uvs, indices });
		made.batchMode = 'batch';
		return made;
	})();
	const mesh = new PIXI.Mesh({ geometry, texture: PIXI.Texture.EMPTY });
	mesh.label = 'win-ribbon';
	/** the swallow tail at the ribbon's free end */
	const tail = new PIXI.Sprite(PIXI.Texture.EMPTY);
	tail.anchor.set(1, 0.5);
	parent.addToParent(mesh);
	parent.addToParent(tail);
	$effect(() => () => geometry.destroy());

	const loaded = (key: string) => (app.stateApp.loadedAssets?.[key] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY;
	$effect(() => {
		const texture = loaded(`swRibbon${props.line.ribbon}`);
		if (texture !== PIXI.Texture.EMPTY) texture.source.style.addressModeU = 'repeat';
		mesh.texture = texture;
		tail.texture = loaded(`swRibbonTail${props.line.ribbon}`);
	});

	/** one wave of the ripple: length in board units, period in ms, height as a share of the ribbon's width */
	const WAVE = { length: 150, period: 620, height: 0.17 };
	$effect(() => {
		const { line, from, to, width, at } = props;
		const out = to - from;
		mesh.visible = tail.visible = out > 2 && (props.alpha ?? 1) > 0.01;
		if (!mesh.visible) return;
		const phase = (x: number) => (Math.PI * 2 * x) / WAVE.length + (Math.PI * 2 * at) / WAVE.period + line.lineIndex * 1.7;
		/** held at the bird's feet, loose from there on */
		const loose = (x: number) => Math.min(1, (to - x) / 90 + 0.15);
		const y = (x: number) => lineY(line.ys, x) + Math.sin(phase(x)) * WAVE.height * width * loose(x);
		const texture = mesh.texture;
		const perUnit = texture.height / (width * Math.max(1, texture.width));
		const pos = geometry.positions;
		const uvs = geometry.uvs;
		let run = 0;
		let last = { x: from, y: y(from) };
		for (let i = 0; i <= COLS; i++) {
			const x = from + (out * i) / COLS;
			const here = { x, y: y(x) };
			run += Math.hypot(here.x - last.x, here.y - last.y);
			last = here;
			const slope = (y(x + 2) - y(x - 2)) / 4;
			const n = Math.hypot(1, slope);
			const half = (width / 2) * (1 - 0.13 * loose(x) * (0.5 + 0.5 * Math.cos(phase(x))));
			const k = i * 4;
			pos[k] = x + (slope / n) * half;
			pos[k + 1] = here.y - half / n;
			pos[k + 2] = x - (slope / n) * half;
			pos[k + 3] = here.y + half / n;
			// the folds go with the wave, not with the end that is running out
			const u = (from + run) * perUnit + (at / WAVE.period) * WAVE.length * perUnit * 0.5;
			uvs[k] = u;
			uvs[k + 2] = u;
			uvs[k + 1] = 0;
			uvs[k + 3] = 1;
		}
		geometry.getBuffer('aPosition').update();
		geometry.getBuffer('aUV').update();
		const slope0 = (y(from + 3) - y(from)) / 3;
		const k = width / Math.max(1, texture.height);
		tail.scale.set(k);
		tail.position.set(from + 1.5, y(from));
		tail.rotation = Math.atan(slope0);
		mesh.alpha = tail.alpha = props.alpha ?? 1;
	});
</script>
