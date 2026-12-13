import { Container, Sprite, Texture, TextureSource } from 'pixi.js';
import { BACKGROUND_SIZE } from './backgroundMotion';

// Fishnet Fatale backdrops (art 2026-12-13-batch1 D2 bases + D object sheets, built by
// design/fishnet/build_fishnet_art.py backgrounds): the showroom stage (turquoise sequin curtain, a navy wall at the
// left, coral booths) for the base game; the midnight lounge (grand piano, the Strip through tall windows, the curtain
// at the right) for the free game. Crossfaded on setNight.
//
// Background must move (house rule C2), the props delivered as separate layers:
// base game: the neon star sign on the navy wall breathes and now and then flickers, the neon arrow under it blinks,
// five neon stars light up one by one, two chrome Googie chandeliers sway, two follow-spot beams sweep across the
// curtain, sequins on the curtain catch the light. Free game: the moon and a neon star outside the windows glow, the
// city lights twinkle and their reflections shimmer on the water, two chandeliers sway, the neon cocktail sign on the
// curtain hums, the curtain's sequins glint.
// A phone held upright sees the middle third above the board: the curtain glints and the top of the beams are there.
//
// Nothing that moves reaches the cast strip right of FX_RIGHT (design/check_background.mjs).

/** the painted props, loaded with the backdrops */
export const PROP_KEYS = ['bgMgChandelier', 'bgMgStarSign', 'bgMgArrow', 'bgMgStar', 'bgMgBeam',
	'bgFgChandelier', 'bgFgStarSign', 'bgFgMoon', 'bgFgCocktail'] as const;

/** nothing that moves may reach the cast strip right of this backdrop x */
export const FX_RIGHT = 1500;

/** glints, sign glows and city lights use the game's soft white glow (fx_glow.png) */
export const SMOKE_KEY = 'fxGlow';
const GLOW_SIZE = 128;

type Swing = { s: Sprite; phase: number; amp: number; speed: number };
type Glint = { s: Sprite; x: number; y: number; size: number; period: number; phase: number; a: number; stretch: number };

export function createBackgroundScene(textures: Record<string, Texture>) {
	const root = new Container(); root.label = 'Fishnet Fatale / showroom + midnight lounge'; root.eventMode = 'none';
	const stage = new Sprite(textures.mgBgBase), lounge = new Sprite(textures.mgBgFree);
	for (const sprite of [stage, lounge]) { sprite.width = BACKGROUND_SIZE.width; sprite.height = BACKGROUND_SIZE.height; root.addChild(sprite); }
	lounge.alpha = 0;
	const tex = (key: string) => textures[key] ?? Texture.EMPTY;   // a missing prop draws nothing rather than throwing
	const rnd = (i: number, k: number) => { const s = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return s - Math.floor(s); };
	const glowTex = textures[SMOKE_KEY] ?? new Texture({ source: new TextureSource({ width: GLOW_SIZE, height: GLOW_SIZE }) });

	/** a prop scaled to `height` (or `width`), anchored at (ax, ay) */
	const prop = (parent: Container, key: string, x: number, y: number, size: { height?: number; width?: number }, ax = 0.5, ay = 0.5) => {
		const s = new Sprite(tex(key)); s.anchor.set(ax, ay);
		const t = s.texture;
		const k = size.height ? size.height / Math.max(1, t.height || size.height) : (size.width ?? 100) / Math.max(1, t.width || (size.width ?? 100));
		s.scale.set(k); s.position.set(x, y); parent.addChild(s);
		return s;
	};
	/** a soft additive glow behind or over a prop */
	const glow = (parent: Container, x: number, y: number, size: number, tint: number) => {
		const s = new Sprite(glowTex); s.anchor.set(0.5); s.position.set(x, y); s.scale.set(size / GLOW_SIZE);
		s.tint = tint; s.blendMode = 'add'; s.alpha = 0; parent.addChild(s);
		return s;
	};
	/** sparkles at fixed points that flash briefly in turn */
	const glints = (parent: Container, n: number, seed: number, area: [number, number, number, number], size: [number, number],
		tints: number[], period: [number, number], stretch = 1): Glint[] =>
		Array.from({ length: n }, (_, i) => {
			const [x0, y0, x1, y1] = area;
			const s = new Sprite(glowTex); s.anchor.set(0.5); s.blendMode = 'add'; s.alpha = 0;
			s.tint = tints[i % tints.length]; parent.addChild(s);
			return {
				s, x: x0 + rnd(i, seed) * (x1 - x0), y: y0 + rnd(i, seed + 1) * (y1 - y0),
				size: size[0] + rnd(i, seed + 2) * (size[1] - size[0]),
				period: period[0] + rnd(i, seed + 3) * (period[1] - period[0]), phase: rnd(i, seed + 4), a: 0.55 + rnd(i, seed + 5) * 0.4, stretch,
			};
		});
	const glintAt = (g: Glint, t: number, k = 1) => {
		// a quick flash (rise 0.18 of a short window, fall the rest), dark the rest of the period
		const p = ((t / g.period + g.phase) % 1) * g.period, on = 0.55;
		const f = p < on ? Math.sin((p / on) * Math.PI) ** 2 : 0;
		g.s.position.set(g.x, g.y);
		g.s.scale.set((g.size * (0.6 + 0.4 * f) * g.stretch) / GLOW_SIZE, (g.size * (0.6 + 0.4 * f)) / GLOW_SIZE);
		g.s.alpha = Math.min(1, g.a * f * k);
	};

	// --- base game: the showroom --------------------------------------------------------------------
	const showFx = new Container(); showFx.label = 'Signs / chandeliers / follow-spots / curtain sequins'; root.addChild(showFx);
	// two follow-spot beams sweeping across the curtain from the rig above (flat cream cones, added on top); pixi turns
	// clockwise for a positive angle, so the left beam leans right (negative) and the right beam leans left
	const beams = [
		{ x: 430, base: -0.2, swing: 0.11, speed: 0.21, phase: 0 },
		{ x: 1140, base: 0.16, swing: 0.1, speed: 0.17, phase: 2.4 },
	].map((b) => {
		const s = prop(showFx, 'bgMgBeam', b.x, -30, { height: 840 }, 0.5, 0);
		s.scale.x = 300 / Math.max(1, s.texture.width || 300); s.tint = 0xfff0c8; s.blendMode = 'add'; s.alpha = 0.16;
		return { s, ...b };
	});
	const curtainGlints = glints(showFx, 34, 11, [300, 30, 1470, 780], [16, 30], [0xffffff, 0xc8fff8, 0xfff2d0], [2.6, 5.2]);
	// the chandeliers hang from the top edge and sway from their rods
	const chandeliers: Swing[] = [
		{ s: prop(showFx, 'bgMgChandelier', 420, -12, { height: 232 }, 0.5, 0), phase: 0, amp: 0.022, speed: 0.95 },
		{ s: prop(showFx, 'bgMgChandelier', 1360, -12, { height: 190 }, 0.5, 0), phase: 1.7, amp: 0.026, speed: 1.1 },
	];
	const chromeGlints = glints(showFx, 10, 31, [320, 40, 520, 200], [10, 18], [0xffffff], [1.8, 3.4]);
	const chromeGlints2 = glints(showFx, 8, 41, [1280, 30, 1440, 160], [9, 16], [0xffffff], [1.9, 3.6]);
	// the neon on the navy wall (left of the booths)
	const signGlow = glow(showFx, 140, 175, 300, 0x3fe6df);
	const sign = prop(showFx, 'bgMgStarSign', 140, 175, { height: 200 });
	const arrowGlow = glow(showFx, 140, 370, 240, 0xff8a6a);
	const arrow = prop(showFx, 'bgMgArrow', 140, 370, { width: 210 });
	const stars = [0, 1, 2, 3, 4].map((i) => {
		const x = 60 + i * 40, y = 460;
		return { g: glow(showFx, x, y, 70, 0x3fe6df), s: prop(showFx, 'bgMgStar', x, y, { height: 34 }) };
	});

	// --- free game: the midnight lounge ----------------------------------------------------------------
	const loungeFx = new Container(); loungeFx.label = 'Moon + neon outside / city lights / chandeliers / cocktail sign'; root.addChild(loungeFx);
	const cityLights = glints(loungeFx, 44, 51, [90, 330, 1230, 545], [7, 15], [0xffd9a0, 0x7ff5ee, 0xff9b80], [1.6, 4.2]);
	const water = glints(loungeFx, 16, 61, [90, 560, 1230, 600], [9, 15], [0xffd9a0, 0x7ff5ee], [1.2, 2.6], 3.2);
	const moonGlow = glow(loungeFx, 230, 215, 220, 0xffe2a0);
	const moon = prop(loungeFx, 'bgFgMoon', 230, 215, { height: 118 });
	const starOutGlow = glow(loungeFx, 450, 300, 170, 0x3fe6df);
	const starOut = prop(loungeFx, 'bgFgStarSign', 450, 300, { height: 108 });
	const loungeChandeliers: Swing[] = [
		{ s: prop(loungeFx, 'bgFgChandelier', 430, -10, { height: 176 }, 0.5, 0), phase: 0.6, amp: 0.02, speed: 0.8 },
		{ s: prop(loungeFx, 'bgFgChandelier', 1250, -10, { height: 156 }, 0.5, 0), phase: 2.2, amp: 0.024, speed: 0.92 },
	];
	const loungeCurtain = glints(loungeFx, 14, 71, [1260, 20, 1470, 860], [14, 26], [0xffffff, 0xc8fff8], [2.4, 4.8]);
	const cocktail = prop(loungeFx, 'bgFgCocktail', 1415, 300, { width: 140 });
	const cocktailGlow = glow(loungeFx, 1415, 302, 150, 0xff8a6a);

	let elapsed = 0, nightness = 0, target = 0, reduced = false, disposed = false, burstAge = 2;
	function update(seconds: number) {
		if (disposed) return;
		const dt = Math.min(0.1, Math.max(0, seconds));
		if (!reduced) { elapsed += dt; burstAge = Math.min(2, burstAge + dt); }
		nightness += Math.sign(target - nightness) * Math.min(Math.abs(target - nightness), dt / 0.7);
		lounge.alpha = nightness;
		const t = elapsed, burst = 1 + 0.6 * Math.max(0, 1 - burstAge / 1.5);
		showFx.alpha = 1 - nightness; showFx.visible = nightness < 0.999;
		loungeFx.alpha = nightness; loungeFx.visible = nightness > 0.001;

		// base game
		for (const b of beams) {
			b.s.rotation = b.base + b.swing * Math.sin(t * b.speed + b.phase);
			b.s.alpha = Math.min(1, (0.13 + 0.05 * Math.sin(t * 0.5 + b.phase)) * burst);
		}
		for (const g of curtainGlints) glintAt(g, t, burst);
		for (const c of chandeliers) c.s.rotation = c.amp * Math.sin(t * c.speed + c.phase) * burst;
		for (const g of chromeGlints) glintAt(g, t);
		for (const g of chromeGlints2) glintAt(g, t);
		{
			// the star sign breathes, and every 9 s it stutters off twice (a tired neon tube)
			const into = (t + 3) % 9, stutter = into < 0.32 && Math.floor(into / 0.08) % 2 === 1;
			sign.alpha = stutter ? 0.55 : 1;
			signGlow.alpha = stutter ? 0.08 : Math.min(1, (0.34 + 0.12 * Math.sin(t * 1.4)) * burst);
		}
		{
			// the arrow blinks: lit 1.2 s, dim 0.4 s
			const lit = (t % 1.6) < 1.2 || burst > 1.05;
			arrow.alpha = lit ? 1 : 0.5; arrowGlow.alpha = lit ? Math.min(1, 0.32 * burst) : 0.04;
		}
		{
			// the five stars light one by one, hold all lit, go dark, again (3.4 s)
			const p = t % 3.4;
			stars.forEach((st, i) => {
				const lit = (p >= i * 0.28 && p < 2.9) || burst > 1.05;
				st.s.alpha = lit ? 1 : 0.38; st.g.alpha = lit ? Math.min(1, 0.4 * burst) : 0;
			});
		}

		// free game
		for (const g of cityLights) glintAt(g, t);
		for (const g of water) glintAt(g, t);
		moonGlow.alpha = Math.min(1, (0.32 + 0.1 * Math.sin(t * 0.7)) * burst);
		moon.alpha = 0.92 + 0.08 * Math.sin(t * 0.7);
		{
			const into = (t + 5) % 11, stutter = into < 0.24 && Math.floor(into / 0.08) % 2 === 1;
			starOut.alpha = stutter ? 0.5 : 1;
			starOutGlow.alpha = stutter ? 0.05 : Math.min(1, (0.3 + 0.1 * Math.sin(t * 1.2 + 1)) * burst);
		}
		for (const c of loungeChandeliers) c.s.rotation = c.amp * Math.sin(t * c.speed + c.phase) * burst;
		for (const g of loungeCurtain) glintAt(g, t, burst);
		cocktailGlow.alpha = Math.min(1, (0.26 + 0.08 * Math.sin(t * 2.3) + 0.04 * Math.sin(t * 7.1)) * burst);
		cocktail.alpha = 1;
	}
	function setBounds(width: number, height: number) {
		const scale = Math.max(width / BACKGROUND_SIZE.width, height / BACKGROUND_SIZE.height);
		root.scale.set(scale); root.position.set((width - BACKGROUND_SIZE.width * scale) / 2, (height - BACKGROUND_SIZE.height * scale) / 2);
		update(0);
	}
	update(0);
	return {
		root, update, setBounds,
		setNight(value: boolean) { target = value ? 1 : 0; },
		setReducedMotion(value: boolean) { reduced = value; update(0); },
		/** big win: every sign lights fully, the beams and glints swell and the chandeliers swing harder for a moment */
		burstProps() { if (disposed || reduced || burstAge < 2) return false; burstAge = 0; update(0); return true; },
		snapshot() { return { elapsed, nightness, burstAge, reduced }; },
		destroy() { if (disposed) return; disposed = true; root.destroy({ children: true }); },
	};
}
