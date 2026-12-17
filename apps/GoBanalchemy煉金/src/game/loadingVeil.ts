/**
 * THE LOADING SCREEN'S VEIL (2026-11-15, user: 「現在的蓋一層灰色的有點醜」).
 *
 * It was one flat rectangle of near-black over the whole room (0.42 in the laboratory), which greys the painting evenly and
 * reads as a dimmer switch, not as design. This is a lit stage instead: the room stays clear in the middle where
 * the eye goes, the corners fall away into the laboratory's deep teal, and two soft bands — under the title and under
 * the progress column / continue line — give the type something to sit on. Same job (legibility), no grey.
 *
 * One small canvas texture, built once and stretched to the screen (the gradients are smooth at any scale).
 */
import { Texture } from 'pixi.js';

type Tone = { deep: string; band: string };
let cached: { key: string; tex: Texture } | null = null;

export const loadingVeil = (tone: Tone, aspect: number) => {
	// one texture per aspect class: the vignette is elliptical to the screen, so portrait and landscape differ
	const a = Math.round(Math.max(0.4, Math.min(2.4, aspect)) * 10) / 10;
	const key = `${tone.deep}|${tone.band}|${a}`;
	if (cached?.key === key) return cached.tex;
	const H = 512, W = Math.round(H * a);
	const c = document.createElement('canvas');
	c.width = W; c.height = H;
	const g = c.getContext('2d')!;
	// the vignette: clear in the middle, the corners into the deep tone
	g.save();
	g.translate(W / 2, H * 0.46);
	g.scale(W / H, 1);
	const r = g.createRadialGradient(0, 0, H * 0.18, 0, 0, H * 0.82);
	r.addColorStop(0, `${tone.deep}00`);
	r.addColorStop(0.55, `${tone.deep}55`);
	r.addColorStop(1, `${tone.deep}e6`);
	g.fillStyle = r;
	g.fillRect(-W, -H, W * 3, H * 3);
	g.restore();
	// the band behind the title: soft at both edges, darkest a little above the title's line
	const top = g.createLinearGradient(0, 0, 0, H * 0.34);
	top.addColorStop(0, `${tone.band}b0`);
	top.addColorStop(0.45, `${tone.band}70`);
	top.addColorStop(1, `${tone.band}00`);
	g.fillStyle = top;
	g.fillRect(0, 0, W, H * 0.34);
	// the band at the foot, under the progress column and the continue line
	const foot = g.createLinearGradient(0, H * 0.58, 0, H);
	foot.addColorStop(0, `${tone.band}00`);
	foot.addColorStop(0.6, `${tone.band}90`);
	foot.addColorStop(1, `${tone.band}d0`);
	g.fillStyle = foot;
	g.fillRect(0, H * 0.58, W, H * 0.42);
	cached?.tex.destroy(true);
	cached = { key, tex: Texture.from(c) };
	return cached.tex;
};
