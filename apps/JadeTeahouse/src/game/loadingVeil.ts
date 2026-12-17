/**
 * THE LOADING POSTER'S VEIL (2026-11-22, the vampire's loading page as the model —
 * FangFrenzy LoadingPoster; method from GoBananeon's loadingVeil.ts). Not a flat
 * grey over the backdrop: the middle stays clear where the eye goes, the corners
 * fall away into the game's ink, and two soft bands give the title and the loader
 * something to sit on. `k` scales every alpha (a daylight backdrop wants less).
 *
 * One small canvas texture, built once per aspect class and stretched to the screen.
 */
import { Texture } from 'pixi.js';

type Tone = { deep: string; band: string; k?: number };
let cached: { key: string; tex: Texture } | null = null;

export const loadingVeil = (tone: Tone, aspect: number) => {
	const a = Math.round(Math.max(0.4, Math.min(2.4, aspect)) * 10) / 10;
	const k = tone.k ?? 1;
	const key = `${tone.deep}|${tone.band}|${k}|${a}`;
	if (cached?.key === key) return cached.tex;
	const hex = (v: number) => Math.round(Math.max(0, Math.min(1, v * k)) * 255).toString(16).padStart(2, '0');
	const H = 512, W = Math.round(H * a);
	const c = document.createElement('canvas');
	c.width = W;
	c.height = H;
	const g = c.getContext('2d')!;
	// the vignette: clear in the middle, the corners into the deep tone
	g.save();
	g.translate(W / 2, H * 0.48);
	g.scale(W / H, 1);
	const r = g.createRadialGradient(0, 0, H * 0.2, 0, 0, H * 0.84);
	r.addColorStop(0, `${tone.deep}00`);
	r.addColorStop(0.55, `${tone.deep}${hex(0.3)}`);
	r.addColorStop(1, `${tone.deep}${hex(0.86)}`);
	g.fillStyle = r;
	g.fillRect(-W, -H, W * 3, H * 3);
	g.restore();
	// behind the title
	const top = g.createLinearGradient(0, 0, 0, H * 0.32);
	top.addColorStop(0, `${tone.band}${hex(0.62)}`);
	top.addColorStop(0.5, `${tone.band}${hex(0.32)}`);
	top.addColorStop(1, `${tone.band}00`);
	g.fillStyle = top;
	g.fillRect(0, 0, W, H * 0.32);
	// at the foot, under the loader and the continue line
	const foot = g.createLinearGradient(0, H * 0.5, 0, H);
	foot.addColorStop(0, `${tone.band}00`);
	foot.addColorStop(0.55, `${tone.band}${hex(0.5)}`);
	foot.addColorStop(1, `${tone.band}${hex(0.78)}`);
	g.fillStyle = foot;
	g.fillRect(0, H * 0.5, W, H * 0.5);
	cached?.tex.destroy(true);
	cached = { key, tex: Texture.from(c) };
	return cached.tex;
};
