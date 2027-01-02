<script lang="ts">
	import { onMount } from 'svelte';

	/**
	 * A drawn (cel) animation in the HTML panels (12-12: the opening card, the rules and the buy menu).
	 * Either a pixi spritesheet atlas (`atlas`: its JSON url; frames in key order, each with its anchor) or a list
	 * of single images on one canvas (`frames`: url + where it sits). Played on a hold table (60 fps frames per
	 * step) or at `fps`, with an optional rest on the first drawing between loops. Drawn on a canvas at art size
	 * and scaled by CSS with pixelated rendering, so the pixels stay square.
	 */
	type Img = { src: string; x?: number; y?: number };
	type Props = {
		atlas?: string;
		/** pick these frames of the atlas, in this order (default: all, in key order) */
		names?: readonly string[];
		frames?: Img[];
		/** canvas size (art px) for `frames` */
		w?: number;
		h?: number;
		sequence?: readonly number[];
		holds?: readonly number[];
		fps?: number;
		/** ms on drawing 0 between loops */
		pauseMs?: number;
		/** ms before the first loop (staggers several on one page) */
		delayMs?: number;
		/** play only while hovered (the parent sets it), resting on drawing 0 otherwise */
		active?: boolean;
		flip?: boolean;
		class?: string;
		label?: string;
	};
	const props: Props = $props();

	let canvas = $state<HTMLCanvasElement>();
	type Cel = { img: HTMLImageElement; sx: number; sy: number; sw: number; sh: number; dx: number; dy: number };
	let cels: Cel[] = [];
	let size = $state({ w: props.w ?? 1, h: props.h ?? 1 });

	const load = (src: string) =>
		new Promise<HTMLImageElement>((resolve, reject) => {
			const img = new Image();
			img.onload = () => resolve(img);
			img.onerror = reject;
			img.src = src;
		});

	const prepare = async () => {
		if (props.atlas) {
			const json = await (await fetch(props.atlas)).json();
			const img = await load(new URL(json.meta.image, new URL(props.atlas, location.href)).href);
			type F = { frame: { x: number; y: number; w: number; h: number } };
			const all = json.frames as Record<string, F>;
			const list = props.names ? props.names.map((n) => all[n]).filter(Boolean) : Object.values(all);
			const fw = list[0].frame.w;
			const fh = list[0].frame.h;
			size = { w: fw, h: fh };
			cels = list.map((f) => ({ img, sx: f.frame.x, sy: f.frame.y, sw: f.frame.w, sh: f.frame.h, dx: 0, dy: 0 }));
		} else if (props.frames) {
			const imgs = await Promise.all(props.frames.map((f) => load(f.src)));
			cels = imgs.map((img, i) => ({
				img, sx: 0, sy: 0, sw: img.naturalWidth, sh: img.naturalHeight,
				dx: props.frames![i].x ?? 0, dy: props.frames![i].y ?? 0,
			}));
			size = { w: props.w ?? imgs[0].naturalWidth, h: props.h ?? imgs[0].naturalHeight };
		}
	};

	const draw = (i: number) => {
		const ctx = canvas?.getContext('2d');
		const c = cels[i];
		if (!ctx || !c) return;
		ctx.imageSmoothingEnabled = false;
		ctx.clearRect(0, 0, size.w, size.h);
		ctx.drawImage(c.img, c.sx, c.sy, c.sw, c.sh, c.dx, c.dy, c.sw, c.sh);
	};

	onMount(() => {
		let raf = 0;
		let shown = -1;
		let start = performance.now() + (props.delayMs ?? 0);
		let wasActive = false;
		const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
		prepare().then(() => {
			const tick = (now: number) => {
				raf = requestAnimationFrame(tick);
				if (!cels.length) return;
				const seq = props.sequence ?? cels.map((_, i) => i);
				const holds = props.holds ?? seq.map(() => 60 / (props.fps ?? 10));
				const len = holds.reduce((a, b) => a + b, 0);
				const active = props.active ?? true;
				if (active && !wasActive && props.active !== undefined) start = now;
				wasActive = active;
				let step = 0;
				if (active && !reduced && now >= start) {
					const period = len + ((props.pauseMs ?? 0) * 60) / 1000;
					let f = (((now - start) / 1000) * 60) % period;
					if (f < len) {
						for (let i = 0; i < holds.length; i++) {
							if (f < holds[i]) { step = i; break; }
							f -= holds[i];
						}
					}
				}
				const index = (seq[step] ?? 0) % cels.length;
				if (index !== shown) {
					shown = index;
					draw(index);
				}
			};
			raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
</script>

<canvas
	bind:this={canvas}
	class={props.class}
	width={size.w}
	height={size.h}
	style:--drawn={size.w}
	style:aspect-ratio={`${size.w} / ${size.h}`}
	style:transform={props.flip ? 'scaleX(-1)' : undefined}
	role={props.label ? 'img' : undefined}
	aria-label={props.label}
	aria-hidden={props.label ? undefined : 'true'}
></canvas>

<style>
	canvas {
		display: block;
		image-rendering: pixelated;
	}
</style>
