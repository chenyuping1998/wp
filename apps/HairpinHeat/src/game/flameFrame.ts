import * as PIXI from 'pixi.js';

import { drawKerbFrame, drawCheckerKerbFrame } from './featureStage';
import { UI_COLORS, GOLD_LIGHT } from './palette';

/**
 * The warning frame round a rectangle (Hairpin Heat, brief 1123C; 1123D: old gold + cream, red is kept
 * for the car's own omen in CarRun): a gold-and-cream racing kerb that crawls
 * round the edge (featureStage.drawKerbFrame) with sparks (fx/spark_0..5) leaping off it, normal blend.
 * Replaces the source game's flame rows; the export names are kept so its three users (the scatter tease in
 * Anticipations, the SLASH line in SlashMeter, the score preview in BoardFrame) did not change.
 * 12-09 B2: variant `chequer` is the SUPER-chance tease frame (superChance.svelte.ts): the gold chequered-flag kerb
 * (featureStage.drawCheckerKerbFrame) with half as many sparks again, bigger and tinted old gold.
 */
export type FlameFrameVariant = 'kerb' | 'chequer';
const CHEQUER_SPARKS = { count: 1.5, scale: 1.25, tint: GOLD_LIGHT } as const;
export const FLAME_KEYS = [0, 1, 2, 3, 4, 5].map((i) => `hhSpark${i}`);
const SPARK_FPS = 10;

type Rect = { x: number; y: number; width: number; height: number };

export const createFlameFrame = (assets: Record<string, unknown>, variant: FlameFrameVariant = 'kerb') => {
	const chequer = variant === 'chequer';
	const textures = FLAME_KEYS.map((key) => (assets[key] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY);
	const view = new PIXI.Container();
	const kerb = new PIXI.Graphics();
	const sparks = new PIXI.Container();
	view.addChild(kerb, sparks);
	const pool: PIXI.Sprite[] = [];
	const sprite = (i: number) => {
		while (pool.length <= i) {
			const s = new PIXI.Sprite(textures[0]);
			s.anchor.set(0.5, 1);
			if (chequer) s.tint = CHEQUER_SPARKS.tint;
			sparks.addChild(s);
			pool.push(s);
		}
		return pool[i];
	};

	const draw = (rect: Rect, t: number, alpha: number, strength = 1) => {
		view.visible = alpha > 0.01;
		if (!view.visible) {
			kerb.clear();
			return;
		}
		if (chequer) drawCheckerKerbFrame(kerb, rect, t, alpha, strength);
		else drawKerbFrame(kerb, rect, t, alpha, strength, UI_COLORS.gold);
		// sparks: a few spots along the edge flare in turn, pointing outward
		const tick = Math.floor(t * SPARK_FPS);
		const per = Math.max(2, Math.round(((rect.width + rect.height) / 120) * (chequer ? CHEQUER_SPARKS.count : 1)));
		const sparkScale = 0.32 * strength * (chequer ? CHEQUER_SPARKS.scale : 1);
		let n = 0;
		const place = (x: number, y: number, rotation: number, phase: number) => {
			const life = (t * SPARK_FPS * 0.35 + phase) % 1;
			const s = sprite(n++);
			s.visible = life < 0.55;
			s.texture = textures[(tick + n) % textures.length];
			s.position.set(x, y);
			s.rotation = rotation;
			s.scale.set(sparkScale * (0.7 + 0.6 * life));
			s.alpha = alpha * (1 - life / 0.55);
		};
		for (let i = 0; i < per; i++) {
			const u = (i + 0.5) / per;
			place(rect.x + rect.width * u, rect.y - 4, 0, u * 1.7);
			place(rect.x + rect.width * (1 - u), rect.y + rect.height + 4, Math.PI, u * 2.3 + 0.4);
			place(rect.x - 4, rect.y + rect.height * u, -Math.PI / 2, u * 1.3 + 0.7);
			place(rect.x + rect.width + 4, rect.y + rect.height * (1 - u), Math.PI / 2, u * 2.9 + 0.2);
		}
		for (let i = n; i < pool.length; i++) pool[i].visible = false;
	};

	return { view, draw };
};
