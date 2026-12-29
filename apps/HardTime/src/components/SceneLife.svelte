<script lang="ts">
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { CanvasSource, Rectangle, Sprite, Texture } from 'pixi.js';

	/**
	 * What moves in the backdrop (house rule B22; Engine 2026-12-24 on a sister game: "The background is too static").
	 *
	 * The light moves, the plate does not: the plate is laid over itself once more (twice its brightness), then a small
	 * light map multiplies the pair back down. A cell of the map at half is the plate as it was painted, at full it is
	 * twice as bright, so every stone the light passes over is the plate's own pixel. 64 x 36 cells worked out per frame;
	 * the scene's blur smooths them. A second map of the same size adds coloured haze where the plate is too dark for
	 * light alone to show (the lockdown's beacons, the fires). No new picture, no shader, no mask.
	 *
	 * On top, as before: the lamps and flames themselves flicker, by their own pixels.
	 */
	type Mode = 'base' | 'lockdown' | 'riot' | 'breakout';
	type Props = { assetKey: string; mode: Mode; x: number; y: number; width: number; height: number; time: number };
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();
	// The caller spreads the moving box after these two, and a prop looked up behind a spread reads the spread too: read straight
	// in the effect below they made it build the maps anew at every step of the camera (1,500 times in four minutes).
	const assetKey = $derived(props.assetKey);
	const mode = $derived(props.mode);

	// Fixture/flame rectangles measured in the approved 1920x1080 plates.
	const PLATE_W = 1920;
	const PLATE_H = 1080;
	const regions = {
		base: [[112, 302, 48, 80], [1710, 309, 50, 86], [1512, 371, 30, 52]],
		lockdown: [[94, 360, 40, 88], [1780, 340, 46, 85], [1571, 52, 35, 48]],
		riot: [[235, 282, 138, 136], [1515, 288, 140, 130]],
		breakout: [[62, 16, 235, 190], [1775, 123, 103, 150]],
	} as const;

	const W = 64;
	const H = 36;
	const soft = (v: number) => (v <= 0 ? 0 : v >= 1 ? 1 : v * v * (3 - 2 * v));
	const wave = (t: number, seconds: number, phase = 0) => Math.sin((t / seconds + phase) * Math.PI * 2);

	/** a lamp on a cable above the frame: a cone of light swinging about its hook, brightest in the middle */
	const cone = (u: number, v: number, aspect: number, hook: number, angle: number, half: number) => {
		const dy = v * PLATE_H + 220;
		const at = Math.atan2((u - hook) * PLATE_H * aspect, dy);
		return soft(1 - Math.abs(at - angle) / half);
	};
	const blob = (u: number, v: number, cu: number, cv: number, ru: number, rv: number) =>
		soft(1 - Math.hypot((u - cu) / ru, (v - cv) / rv));
	/** drifting clouds: three slow waves that never line up twice */
	const cloud = (u: number, v: number, t: number) =>
		0.5 + 0.5 * (Math.sin(u * 9 - t * 1.5 + v * 3) * 0.5 + Math.sin(u * 5.3 - t * 0.9 - v * 6 + 1.7) * 0.32 + Math.sin(u * 15 - t * 2.3 + v * 2 + 4) * 0.18);
	/** a fire's brightness: quick, uneven, never off */
	const fire = (t: number, p: number) => 0.52 + 0.48 * (Math.sin(t * 5.1 + p) * 0.5 + Math.sin(t * 8.7 + p * 2.3) * 0.3 + Math.sin(t * 2.3 + p * 0.7) * 0.2);

	/** [light 0..1 (0 = the plate as painted, 1 = twice as bright), haze 0..1] for one cell; `s` is worked out once a frame.
	 *  u and v run over the screen (the plate is fitted to it); `aspect` is its width over its height, so a phone held
	 *  upright gets round lamps and wide beams, not thin upright stripes. */
	type Light = { frame: (t: number) => number[]; cell: (u: number, v: number, s: number[], t: number, aspect: number) => readonly [number, number]; haze: readonly [number, number, number] };
	const LIGHT: Record<Mode, Light> = {
		// the cell block: three lamps swinging in the draught, each on its own beat
		base: {
			frame: (t) => {
				const swell = 1 + 0.16 * wave(t, 17);
				return [0.36 * swell * wave(t, 3.5), 0.33 * swell * wave(t, 3.9, 0.31), 0.3 * wave(t, 3.7, 0.62)];
			},
			cell: (u, v, s, _t, a) => {
				const l = Math.max(cone(u, v, a, 0.115, s[0], 0.27), cone(u, v, a, 0.885, s[1], 0.27), cone(u, v, a, 0.5, s[2], 0.27));
				return [l, l * 0.5];
			},
			haze: [26, 19, 10],
		},
		// power out: two emergency beacons turning, their beams crossing the dark
		lockdown: {
			frame: (t) => [((t / 3.1) % 1) * 1.7 - 0.35, 1.35 - ((t / 3.6 + 0.4) % 1) * 1.7],
			cell: (u, v, s, _t, a) => {
				const half = a < 1 ? 0.42 : 0.2;
				const lean = a < 1 ? 0.8 : 0.12;
				const l = Math.max(soft(1 - Math.abs(u + (v - 0.15) * lean - s[0]) / half), soft(1 - Math.abs(u - (v - 0.15) * lean - s[1]) / half));
				return [l, l * (0.55 + 0.45 * v)];
			},
			haze: [62, 9, 7],
		},
		// the riot: firelight from both sides, thrown up the walls and along the wet floor
		riot: {
			frame: (t) => [fire(t, 0), fire(t, 2.6), wave(t, 4.3) * 0.03],
			cell: (u, v, s, _t, a) => {
				const cv = a < 1 ? 0.24 : 0.52;
				const ru = a < 1 ? 0.75 : 0.4;
				const l = Math.max(blob(u, v, 0.13 + s[2], cv, ru, 0.86) * s[0], blob(u, v, 0.87 - s[2], cv, ru, 0.86) * s[1]);
				return [l, l * 0.7];
			},
			haze: [46, 20, 6],
		},
		// the break: cloud shadow passing over the yard under the moon
		breakout: {
			frame: () => [],
			cell: (u, v, _s, t) => {
				const l = soft((cloud(u, v, t) - 0.28) / 0.44);
				return [l, l * 0.4];
			},
			haze: [15, 19, 27],
		},
	};

	type LightMap = { cells: Uint8ClampedArray; sprite: Sprite; show: () => void };
	type Life = {
		boost: Sprite;
		light: LightMap;
		haze: LightMap;
		patches: { sprite: Sprite; box: readonly number[] }[];
	};
	let life = $state.raw<Life | null>(null);

	/** one map: cells to write into, `show` to hand them to the picture. (A raw-buffer texture drew nothing here.) */
	const map = (blendMode: 'multiply' | 'add'): LightMap => {
		const canvas = document.createElement('canvas');
		canvas.width = W;
		canvas.height = H;
		const pen = canvas.getContext('2d', { willReadFrequently: true });
		const image = new ImageData(W, H);
		for (let i = 3; i < image.data.length; i += 4) image.data[i] = 255;
		const source = new CanvasSource({ resource: canvas, scaleMode: 'linear' });
		return {
			cells: image.data,
			sprite: new Sprite({ texture: new Texture({ source }), blendMode }),
			show: () => {
				pen?.putImageData(image, 0, 0);
				source.update();
			},
		};
	};

	$effect(() => {
		const texture = app.stateApp.loadedAssets[assetKey] as Texture | undefined;
		if (!texture?.source) return;
		const boost = new Sprite({ texture, blendMode: 'add' });
		const light = map('multiply');
		const haze = map('add');
		const patches = regions[mode].map((box) => {
			const [x, y, w, h] = box;
			const crop = new Texture({ source: texture.source, frame: new Rectangle(x, y, w, h) });
			return { sprite: new Sprite({ texture: crop, blendMode: 'add' }), box };
		});
		const all = [boost, light.sprite, haze.sprite, ...patches.map((p) => p.sprite)];
		for (const sprite of all) {
			sprite.label = `ht-scene-${mode}`;
			parent.parent.addChild(sprite);
		}
		life = { boost, light, haze, patches };
		return () => {
			life = null;
			for (const sprite of all) sprite.removeFromParent();
			boost.destroy();
			for (const { sprite } of [light, haze]) sprite.destroy({ texture: true, textureSource: true });
			for (const { sprite } of patches) sprite.destroy({ texture: true, textureSource: false });
		};
	});

	$effect(() => {
		if (!life) return;
		const { x: left, y: top, width, height, time: t } = props;
		const { frame, cell, haze: colour } = LIGHT[mode];
		const s = frame(t);
		const aspect = width / Math.max(1, height);
		for (let row = 0, i = 0; row < H; row++) {
			for (let column = 0; column < W; column++, i += 4) {
				const [l, h] = cell((column + 0.5) / W, (row + 0.5) / H, s, t, aspect);
				life.light.cells[i] = life.light.cells[i + 1] = life.light.cells[i + 2] = 127.5 + 127.5 * l;
				life.haze.cells[i] = colour[0] * h;
				life.haze.cells[i + 1] = colour[1] * h;
				life.haze.cells[i + 2] = colour[2] * h;
			}
		}
		life.light.show();
		life.haze.show();
		for (const sprite of [life.boost, life.light.sprite, life.haze.sprite]) {
			sprite.position.set(left, top);
			sprite.setSize(width, height);
		}
		const sx = width / PLATE_W;
		const sy = height / PLATE_H;
		life.patches.forEach(({ sprite, box }, i) => {
			const [x, y, w, h] = box;
			sprite.position.set(left + x * sx, top + y * sy);
			sprite.setSize(w * sx, h * sy);
			if (mode === 'riot') sprite.alpha = 0.12 + 0.32 * (0.5 + 0.5 * Math.sin(t * 7.3 + i * 2)) * (0.65 + 0.35 * Math.sin(t * 13.7 + i));
			else if (mode === 'lockdown') sprite.alpha = 0.12 + 0.55 * Math.max(0, Math.sin(t * 2.4 + i * 2)) ** 5;
			else if (mode === 'breakout') sprite.alpha = 0.06 + 0.3 * Math.max(0, Math.sin(t * 0.85 + i * 2.7)) ** 8;
			else sprite.alpha = 0.05 + 0.22 * (0.5 + 0.5 * Math.sin(t * 1.7 + i)) * (Math.sin(t * 11 + i) > 0.91 ? 0.25 : 1);
		});
	});
</script>
