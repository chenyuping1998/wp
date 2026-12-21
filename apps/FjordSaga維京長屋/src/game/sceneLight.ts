/**
 * Background light (2026-11-23): Blender relights of this scene's own painting
 * (wp/tools/blender-fx/render_wa_light.py → pack_wa_light.py → sceneLight.json
 * and artBriefMotion/<scene>/light/*.webp), drawn additively right above the
 * painted base and under every moving object, so the walls and floors answer
 * the lamps, fires and moon the loop already shows.
 *
 * Each pass is the painting lit by one source, cropped to where that light
 * falls and faded to nothing toward the board (background-fx-sides-only).
 * What moves is driven here:
 *   flicker  a fire: two renders with the flame light in two places, cross-faded
 *            by layered noise, brightness wavering with it
 *   breathe  a steady source (chandelier, neon spill, moonlight) swelling slowly
 *   blink    a beacon: a short pulse every period
 *   sweep    a moving light (a guard's torch, passing headlights): the lit render
 *            seen through a soft spot that crosses it now and then
 * plus `buzz` on any pass: now and then the source stutters off and back on.
 * Pure TS with pixi only; no game state, the scene clock drives it.
 */
import { Assets, Container, Sprite, Texture } from 'pixi.js';

export type LightPass = {
	id: string;
	mode: 'flicker' | 'breathe' | 'blink' | 'sweep';
	/** textures (relative to the scene folder) and where they go, canvas px [x, y, w, h] */
	tex: string;
	texB?: string;
	box: number[];
	/** overall strength of the add (0..1) */
	strength: number;
	/** breathe / blink period, s */
	period?: number;
	/** sweep: every [min, max] s, crossing for `dur` s, the spot `size` px, along y = path[1], x from path[0] to path[2] */
	every?: number[];
	dur?: number;
	size?: number[];
	path?: number[];
	/** occasional stutter: every [min, max] s */
	buzz?: number[];
	tint?: number;
};
export type SceneLightSpec = { passes: LightPass[] };

const hash = (n: number) => {
	const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
	return s - Math.floor(s);
};
/** smooth layered noise in -1..1 */
const noise = (t: number, seed: number) =>
	0.5 * Math.sin(t * 7.3 + seed) + 0.3 * Math.sin(t * 13.1 + seed * 2.1) + 0.2 * Math.sin(t * 23.7 + seed * 3.7);
/** a stutter envelope lasting 0.7 s (off, on, off, on) */
const stutter = (u: number) => {
	if (u < 0 || u > 1) return 1;
	const keys = [1, 0.15, 0.9, 0.05, 0.6, 1, 1];
	const x = u * (keys.length - 1);
	const i = Math.floor(x);
	return keys[i] + (keys[Math.min(keys.length - 1, i + 1)] - keys[i]) * (x - i);
};

let spotTexture: Texture | null = null;
/** a soft round spot: bright middle, long falloff (made once, on a canvas) */
const spot = () => {
	if (spotTexture) return spotTexture;
	const c = document.createElement('canvas');
	c.width = c.height = 128;
	const g = c.getContext('2d')!;
	const r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
	r.addColorStop(0, 'rgba(255,255,255,1)');
	r.addColorStop(0.35, 'rgba(255,255,255,0.75)');
	r.addColorStop(0.7, 'rgba(255,255,255,0.22)');
	r.addColorStop(1, 'rgba(255,255,255,0)');
	g.fillStyle = r;
	g.fillRect(0, 0, 128, 128);
	spotTexture = Texture.from(c);
	return spotTexture;
};

export function createSceneLight(
	spec: SceneLightSpec | undefined,
	prefix: string,
	/** the caller's loader, so it can unload these with the rest of its scene */
	load: (url: string) => Promise<Texture> = (url) => Assets.load<Texture>(url),
) {
	const container = new Container();
	container.label = 'scene-light';
	if (!spec?.passes.length) return { container, update: (_t: number) => {} };
	type Live = { pass: LightPass; a: Sprite; b: Sprite | null; mask: Sprite | null; seed: number; next: number; started: number; buzzNext: number; buzzAt: number };
	const live: Live[] = [];
	let ready = false;
	void Promise.all(
		spec.passes.map(async (pass, i) => {
			const [ta, tb] = await Promise.all([load(prefix + pass.tex), pass.texB ? load(prefix + pass.texB) : null]);
			const make = (t: Texture) => {
				const s = new Sprite(t);
				s.blendMode = 'add';
				s.position.set(pass.box[0], pass.box[1]);
				s.width = pass.box[2];
				s.height = pass.box[3];
				if (pass.tint !== undefined) s.tint = pass.tint;
				s.alpha = 0;
				container.addChild(s);
				return s;
			};
			const a = make(ta);
			const b = tb ? make(tb) : null;
			let mask: Sprite | null = null;
			if (pass.mode === 'sweep') {
				mask = new Sprite(spot());
				mask.anchor.set(0.5);
				mask.visible = false;
				container.addChild(mask);
				a.mask = mask;
			}
			const seed = hash(i + 1) * 100;
			live.push({ pass, a, b, mask, seed, next: 3 + hash(i + 7) * 6, started: -1, buzzNext: 6 + hash(i + 11) * 10, buzzAt: -1 });
		}),
	)
		.then(() => (ready = true))
		.catch((e) => console.error('Scene light failed', e));

	const update = (t: number) => {
		if (!ready) return;
		for (const L of live) {
			const p = L.pass;
			// an occasional stutter on top of whatever the source does
			let env = 1;
			if (p.buzz) {
				if (L.buzzAt < 0 && t >= L.buzzNext) L.buzzAt = t;
				if (L.buzzAt >= 0) {
					const u = (t - L.buzzAt) / 0.7;
					env = stutter(u);
					if (u > 1) {
						L.buzzAt = -1;
						L.buzzNext = t + p.buzz[0] + hash(t) * (p.buzz[1] - p.buzz[0]);
					}
				}
			}
			if (p.mode === 'flicker') {
				const k = p.strength * env * (0.84 + 0.16 * noise(t, L.seed));
				const w = 0.5 + 0.5 * noise(t * 0.8, L.seed + 9);
				L.a.alpha = L.b ? k * (1 - w) : k;
				if (L.b) L.b.alpha = k * w;
			} else if (p.mode === 'breathe') {
				const per = p.period ?? 6;
				L.a.alpha = p.strength * env * (0.82 + 0.18 * Math.sin((2 * Math.PI * t) / per + L.seed));
			} else if (p.mode === 'blink') {
				const per = p.period ?? 2;
				const u = (t % per) / per;
				L.a.alpha = p.strength * env * (u < 0.12 ? Math.sin((Math.PI * u) / 0.12) : 0);
			} else if (p.mode === 'sweep' && L.mask && p.path && p.size && p.every) {
				if (L.started < 0 && t >= L.next) L.started = t;
				const dur = p.dur ?? 3;
				const u = L.started < 0 ? -1 : (t - L.started) / dur;
				if (u < 0 || u > 1) {
					L.a.alpha = 0;
					L.mask.visible = false;
					if (u > 1) {
						L.started = -1;
						L.next = t + p.every[0] + hash(t + L.seed) * (p.every[1] - p.every[0]);
					}
					continue;
				}
				// fades in, crosses with an eased drift and a slight bob, fades out
				const e = u * u * (3 - 2 * u);
				const fade = Math.min(1, u / 0.15, (1 - u) / 0.15);
				L.mask.visible = true;
				L.mask.position.set(p.path[0] + (p.path[2] - p.path[0]) * e, p.path[1] + 18 * Math.sin(u * Math.PI * 2 + L.seed));
				L.mask.width = p.size[0];
				L.mask.height = p.size[1];
				L.a.alpha = p.strength * env * fade;
			}
		}
	};
	return { container, update };
}
