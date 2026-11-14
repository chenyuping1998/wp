import { Container, Sprite, Texture, TextureSource } from 'pixi.js';
import { BACKGROUND_SIZE } from './backgroundMotion';

// Obsidian Sun backdrops (gen-order-1112, 1920x1080): the pyramid-top plaza in the morning for
// the base game, the sun temple hall at noon for the free game, crossfaded on setNight. The
// right side of both is plain floor and sky where the cast stands (cast-reads-off-background).
//
// Background must move (house rule C2), with the painted objects delivered as separate layers:
// on the plaza, two cloud bands breathing in the sky, the feather banners on their poles, the
// copal fire in both braziers (with its smoke rising, drawn in code: the painted smoke keyed to
// pink fragments) and a scarlet macaw that now and then crosses the sky; in the
// hall, the feather garlands under the beams, the fire in both wall torches and the patch of
// skylight on the floor, torch smoke climbing to the beams. Nothing that moves reaches the cast strip right of FX_RIGHT; the
// middle third (what a phone held upright shows) has its own bird, garland and light patch.

/** the painted props, loaded with the backdrops */
export const PROP_KEYS = ['bgMgCloud1', 'bgMgCloud2', 'bgMgBanner1', 'bgMgBanner2', 'bgMgFlame', 'bgMgBirdUp', 'bgMgBirdDown',
	'bgFgGarland1', 'bgFgGarland2', 'bgFgGarland3', 'bgFgTorchFlame', 'bgFgLightpatch'] as const;

/** nothing that moves may reach the cast strip right of this backdrop x */
export const FX_RIGHT = 1500;

type Cloud = { s: Sprite; x: number; y: number; drift: number; phase: number; alpha: number };
type Hanging = { s: Sprite; phase: number; amp: number; speed: number };
type Fire = { s: Sprite; k: number; phase: number };
type Puff = { s: Sprite; x: number; y: number; k: number; a: number; life: number; offset: number; seed: number };
type Flight = { up: Sprite; down: Sprite; from: [number, number]; to: [number, number]; k: number; every: number; offset: number; dur: number };

// the braziers, poles, torches and beams as painted (measured on the 16:9 backdrops)
const BRAZIERS = [{ x: 163, y: 452, k: 0.92 }, { x: 281, y: 505, k: 0.66 }];
const BANNERS = [{ key: 'bgMgBanner1', x: 286, y: 34, k: 1 }, { key: 'bgMgBanner2', x: 166, y: 232, k: 0.72 }];
const TORCHES = [{ x: 98, y: 414, k: 1.25 }, { x: 333, y: 497, k: 0.85 }];
const GARLANDS = [{ key: 'bgFgGarland1', x: 205, y: 150, k: 0.9 }, { key: 'bgFgGarland3', x: 282, y: 168, k: 0.72 }, { key: 'bgFgGarland2', x: 1180, y: -6, k: 0.62 }];

/** smoke puffs use the game's soft white glow (fx_glow.png), tinted per backdrop. (A canvas-drawn
 *  puff was tried: WebGPU drew it fully clear.) */
export const SMOKE_KEY = 'fxGlow';
const SMOKE_SIZE = 128;

export function createBackgroundScene(textures: Record<string, Texture>) {
	const root = new Container(); root.label = 'Obsidian Sun / pyramid plaza + sun temple hall'; root.eventMode = 'none';
	const plaza = new Sprite(textures.mgBgBase), hall = new Sprite(textures.mgBgFree);
	for (const sprite of [plaza, hall]) { sprite.width = BACKGROUND_SIZE.width; sprite.height = BACKGROUND_SIZE.height; root.addChild(sprite); }
	hall.alpha = 0;
	const tex = (key: string) => textures[key] ?? Texture.EMPTY;   // a missing prop draws nothing rather than throwing

	// --- base game ----------------------------------------------------------------------------
	const plazaFx = new Container(); plazaFx.label = 'Clouds / banners / brazier fire / macaw'; root.addChild(plazaFx);
	// cloud bands: cropped to the left of the cast strip, they breathe and drift a little
	const clouds: Cloud[] = [['bgMgCloud2', 92, 0.5, 18], ['bgMgCloud1', 150, 0.7, 26]].map(([key, y, alpha, drift], i) => {
		const s = new Sprite(tex(key as string)); s.anchor.set(0, 0.5);
		const k = 1330 / Math.max(1, s.texture.width) * (i ? 1 : 0.9); s.scale.set(k, k * (i ? 0.6 : 0.9)); s.alpha = alpha as number;
		plazaFx.addChild(s);
		return { s, x: 40, y: y as number, drift: drift as number, phase: i * 2.3, alpha: alpha as number };
	});
	const banners: Hanging[] = BANNERS.map(({ key, x, y, k }, i) => {
		const s = new Sprite(tex(key)); s.anchor.set(0.5, 0.02); s.position.set(x, y); s.scale.set(k); plazaFx.addChild(s);
		return { s, phase: i * 1.7, amp: 0.045 - i * 0.01, speed: 0.95 + i * 0.2 };
	});
	// (the node bounds check passes no glow: a blank of the glow's size keeps its numbers honest)
	const smoke = textures[SMOKE_KEY] ?? new Texture({ source: new TextureSource({ width: SMOKE_SIZE, height: SMOKE_SIZE }) });
	// smoke from a fire: puffs born at the flame tip rise, widen, lean with the breeze and fade (seven
	// per fire, evenly spaced in a 5 s life, so the column is continuous); drawn behind the flame
	const puffs: Puff[] = [];
	const smokeFrom = (layer: Container, x: number, y: number, k: number, flameKey: string, tint: number, a: number, phase: number) => {
		const top = y - (tex(flameKey).height || 120) * k * 0.95;
		for (let i = 0; i < 7; i++) {
			const s = new Sprite(smoke); s.anchor.set(0.5); s.tint = tint; s.alpha = 0; layer.addChild(s);
			puffs.push({ s, x, y: top, k, a, life: 5, offset: phase + i * 5 / 7, seed: phase * 3.1 + i * 1.37 });
		}
	};
	for (const [i, { x, y, k }] of BRAZIERS.entries()) smokeFrom(plazaFx, x, y, k, 'bgMgFlame', 0xb8b0a6, 0.62, i * 1.3);
	const braziers: Fire[] = BRAZIERS.map(({ x, y, k }, i) => {
		const s = new Sprite(tex('bgMgFlame')); s.anchor.set(0.5, 0.97); s.position.set(x, y); s.scale.set(k); plazaFx.addChild(s);
		return { s, k, phase: i * 2.4 };
	});
	// a macaw crosses the sky left of the board every 13 s, a far one over the middle every 17 s
	const flights: Flight[] = [
		{ from: [380, 330], to: [-160, 250], k: 0.62, every: 13, offset: 4, dur: 3.4 },
		{ from: [1260, 150], to: [660, 95], k: 0.32, every: 17, offset: 11, dur: 5.2 },
	].map((f) => {
		const up = new Sprite(tex('bgMgBirdUp')), down = new Sprite(tex('bgMgBirdDown'));
		for (const s of [up, down]) { s.anchor.set(0.5); s.alpha = 0; plazaFx.addChild(s); }
		return { up, down, ...(f as Omit<Flight, 'up' | 'down'>) };
	});

	// --- free game ----------------------------------------------------------------------------
	const hallFx = new Container(); hallFx.label = 'Skylight patch / garlands / torch fire'; root.addChild(hallFx);
	const patches = [{ x: 330, y: 905, k: 1, a: 0.16 }, { x: 1010, y: 990, k: 0.8, a: 0.12 }].map(({ x, y, k, a }, i) => {
		const s = new Sprite(tex('bgFgLightpatch')); s.anchor.set(0.5); s.position.set(x, y); s.scale.set(k); s.blendMode = 'add'; s.tint = 0xffe2a8;
		hallFx.addChild(s);
		return { s, a, phase: i * 1.9 };
	});
	const garlands: Hanging[] = GARLANDS.map(({ key, x, y, k }, i) => {
		const s = new Sprite(tex(key)); s.anchor.set(0.5, 0.01); s.position.set(x, y); s.scale.set(k); hallFx.addChild(s);
		return { s, phase: i * 2.1, amp: 0.05, speed: 0.8 + i * 0.15 };
	});
	for (const [i, { x, y, k }] of TORCHES.entries()) smokeFrom(hallFx, x, y, k, 'bgFgTorchFlame', 0xcdbfaa, 0.5, 0.6 + i * 1.9);
	const torches: Fire[] = TORCHES.map(({ x, y, k }, i) => {
		const s = new Sprite(tex('bgFgTorchFlame')); s.anchor.set(0.5, 0.97); s.position.set(x, y); s.scale.set(k); hallFx.addChild(s);
		return { s, k, phase: 1 + i * 2.7 };
	});

	let elapsed = 0, nightness = 0, target = 0, reduced = false, disposed = false, burstAge = 2;
	const flicker = (f: Fire, t: number, burst: number) => {
		const a = Math.sin(t * 9.1 + f.phase), b = Math.sin(t * 13.7 + f.phase * 1.7), c = Math.sin(t * 5.3 + f.phase * 0.6);
		f.s.scale.set(f.k * (1 + 0.035 * b) * (1 + 0.12 * (burst - 1)), f.k * (1 + 0.07 * a + 0.04 * c) * burst);
		f.s.skew.x = 0.06 * Math.sin(t * 3.1 + f.phase);
	};
	function update(seconds: number) {
		if (disposed) return;
		const dt = Math.min(0.1, Math.max(0, seconds));
		if (!reduced) { elapsed += dt; burstAge = Math.min(2, burstAge + dt); }
		nightness += Math.sign(target - nightness) * Math.min(Math.abs(target - nightness), dt / 0.7);
		hall.alpha = nightness;
		const t = elapsed, burst = 1 + 0.35 * Math.max(0, 1 - burstAge / 1.5);
		plazaFx.alpha = 1 - nightness; plazaFx.visible = nightness < 0.999;
		hallFx.alpha = nightness; hallFx.visible = nightness > 0.001;
		for (const c of clouds) {
			c.s.position.set(c.x + Math.sin(t * 0.05 + c.phase) * c.drift, c.y + Math.sin(t * 0.21 + c.phase) * 3);
			c.s.alpha = c.alpha * (0.9 + 0.1 * Math.sin(t * 0.13 + c.phase));
		}
		for (const h of [...banners, ...garlands]) {
			// hung from the top: a slow sway with a quicker flutter on top of it
			h.s.rotation = (Math.sin(t * h.speed + h.phase) * h.amp + Math.sin(t * h.speed * 2.7 + h.phase) * h.amp * 0.25) * burst;
		}
		for (const f of [...braziers, ...torches]) flicker(f, t, burst);
		for (const p of puffs) {
			const age = ((t + p.offset) % p.life) / p.life;
			const lean = (Math.sin(t * 0.6 + p.seed) * 9 * age + age * age * 30) * p.k;
			p.s.position.set(p.x + lean, p.y - age * 230 * p.k);
			const sc = (0.6 + 2.0 * age) * p.k;
			p.s.scale.set(sc * (1 + 0.12 * Math.sin(p.seed + t * 0.8)), sc);
			p.s.rotation = p.seed + age * 0.7;
			p.s.alpha = p.a * Math.min(1, age / 0.25) * (1 - age) ** 0.8;
		}
		for (const f of flights) {
			const into = (t + f.offset) % f.every, live = !reduced && into < f.dur, p = into / f.dur;
			const alpha = live ? Math.min(1, into / 0.3, (f.dur - into) / 0.3) : 0;
			const x = f.from[0] + (f.to[0] - f.from[0]) * p, y = f.from[1] + (f.to[1] - f.from[1]) * p + Math.sin(p * Math.PI * 3) * 8;
			const wingsUp = Math.floor(into / 0.17) % 2 === 0;
			f.up.alpha = wingsUp ? alpha : 0; f.down.alpha = wingsUp ? 0 : alpha;
			for (const s of [f.up, f.down]) { s.position.set(x, y); s.scale.set(f.k); }
		}
		for (const p of patches) p.s.alpha = p.a * (0.8 + 0.2 * Math.sin(t * 0.35 + p.phase)) * burst;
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
		/** big win: the fires flare and the banners and garlands swing for a moment */
		burstProps() { if (disposed || reduced || burstAge < 2) return false; burstAge = 0; update(0); return true; },
		snapshot() { return { elapsed, nightness, burstAge, reduced }; },
		destroy() { if (disposed) return; disposed = true; root.destroy({ children: true }); },
	};
}
