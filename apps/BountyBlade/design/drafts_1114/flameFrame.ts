import * as PIXI from 'pixi.js';

import { UI_COLORS } from './palette';

/**
 * A flame frame round a rectangle from the fx/flame_0..7 loop (200x300, eight
 * drawings at 12 a second): a row of flames standing on each edge, pointing
 * outward, each one a drawing ahead of its neighbour so the row never pulses
 * as one. Used by the scatter tease, the VOLLEY reel and the score preview.
 */
export const FLAME_KEYS = [0, 1, 2, 3, 4, 5, 6, 7].map((i) => `bbFlame${i}`);
const FLAME_FPS = 12;

type Rect = { x: number; y: number; width: number; height: number };

export const createFlameFrame = (assets: Record<string, unknown>) => {
	const textures = FLAME_KEYS.map((key) => (assets[key] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY);
	const view = new PIXI.Container();
	const line = new PIXI.Graphics();
	const flames = new PIXI.Container();
	view.addChild(flames, line);
	const pool: PIXI.Sprite[] = [];
	const sprite = (i: number) => {
		while (pool.length <= i) {
			const s = new PIXI.Sprite(textures[0]);
			s.anchor.set(0.5, 0.92);
			s.blendMode = 'add';
			flames.addChild(s);
			pool.push(s);
		}
		return pool[i];
	};

	const draw = (rect: Rect, t: number, alpha: number, strength = 1) => {
		line.clear();
		view.visible = alpha > 0.01;
		if (!view.visible) return;
		line.roundRect(rect.x - 3, rect.y - 3, rect.width + 6, rect.height + 6, 6).stroke({ width: 5, color: UI_COLORS.vermilion, alpha });
		const size = 46 * strength;
		const step = 34 * Math.max(0.8, strength * 0.8);
		const drawing = Math.floor(t * FLAME_FPS);
		let n = 0;
		const place = (x: number, y: number, rotation: number) => {
			const s = sprite(n);
			s.visible = true;
			s.texture = textures[(drawing + n * 3) % textures.length];
			s.x = x;
			s.y = y;
			s.rotation = rotation;
			s.height = size * (0.85 + 0.15 * Math.sin(t * 7 + n));
			s.width = (s.height * 200) / 300;
			s.alpha = alpha;
			n++;
		};
		const across = Math.max(2, Math.round(rect.width / step));
		const down = Math.max(2, Math.round(rect.height / step));
		for (let i = 0; i <= across; i++) {
			const x = rect.x + (rect.width * i) / across;
			place(x, rect.y, 0);
			place(x, rect.y + rect.height, Math.PI);
		}
		for (let i = 1; i < down; i++) {
			const y = rect.y + (rect.height * i) / down;
			place(rect.x, y, -Math.PI / 2);
			place(rect.x + rect.width, y, Math.PI / 2);
		}
		for (let i = n; i < pool.length; i++) pool[i].visible = false;
	};

	return { view, draw };
};
