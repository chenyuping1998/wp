/**
 * The light and the gold leaf of the WILD conversion (2026-12-25, user: strengthen it with the effects library).
 *
 * One idea runs through the whole act: the lamp's light is caught behind the velvet and breaks out as gold.
 *   strike    the beam lands on the board: shafts run out from the spot, the lamp's glass throws its folds of light round it
 *   gather    light seeps through the seam of the drawn curtains and under their hem, and narrows to a thread for the last
 *             tenth of a second (a breath drawn in)
 *   gold      the curtains are thrown open: shafts break out from behind the card, a turning reflection of the gold runs
 *             over the wall round it, and curls of leaf fly off its edge as it turns
 *   land      the card comes down: leaf is blown out from under it
 *   hold      a person stays: the light behind the curtain dies at once
 *   payoff    three or more: every new WILD flares together and throws leaf into the air
 * Whether a card will convert does not show before its outcome: gather is the same for both (user, 11-29).
 *
 * Pictures: design/build_unveil_fx.py (Effekseer CC0 samples, design/CREDITS_EFFEKSEER.md). All of it is plain sprites in
 * board space, drawn over the cells by UnveilLight.svelte; the clock runs only while something is live.
 */
import { Assets, Container, Rectangle, Sprite, Texture } from 'pixi.js';

import { SYMBOL_SIZE } from './constants';

const S = SYMBOL_SIZE;
/** the part of a card that is on the board: centre and size, board space */
export type LightBox = { x: number; y: number; w: number; h: number };

type Act = (now: number) => boolean;
type Leaf = {
	s: Sprite;
	x: number;
	y: number;
	vx: number;
	vy: number;
	rot: number;
	spin: number;
	size: number;
	/** tumbling: phase and rate (rad, rad/s); swaying: phase and rate */
	turn: number;
	turnRate: number;
	sway: number;
	swayRate: number;
	at: number;
	life: number;
};

const SHAFTS = 4;
const CURLS = 16;
/** leaf in the air at once, at most (a free spin can turn a dozen cards) */
const MOST_LEAVES = 80;
const LEAF_LIGHT = 0xffffff;
const LEAF_DARK = 0xd79a3e;

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const smooth = (v: number) => v * v * (3 - 2 * v);
const easeOut = (v: number) => 1 - (1 - v) ** 3;
const rnd = (a: number, b: number) => a + Math.random() * (b - a);

const url = (stem: string) => `${import.meta.env.BASE_URL}assets/sprites/wildAlchemyFx/${stem}.webp`;
const cut = (atlas: Texture, x: number, y: number, w: number, h: number) => new Texture({ source: atlas.source, frame: new Rectangle(x, y, w, h) });

export class UnveilLight {
	private readonly glows = new Container({ label: 'unveil-glows' });
	private readonly folds = new Container({ label: 'unveil-folds' });
	private readonly rays = new Container({ label: 'unveil-shafts' });
	private readonly leafLayer = new Container({ label: 'unveil-leaf' });
	private readonly spare = new Map<Container, Sprite[]>();
	private shafts: Texture[] = [];
	private caustics: Texture[] = [];
	private curls: Texture[] = [];
	private acts: Act[] = [];
	private leaves: Leaf[] = [];
	/** the light behind each drawn curtain, until its outcome puts it out */
	private seams = new Map<string, { out: number; seed: number }>();
	private raf = 0;
	private last = 0;
	private dead = false;

	constructor(
		root: Container,
		private readonly glow: () => Texture | undefined,
	) {
		root.addChild(this.glows, this.folds, this.rays, this.leafLayer);
		void Promise.all(['light_shafts', 'gn_caustic', 'gold_curls'].map((stem) => Assets.load<Texture>(url(stem)))).then(([shafts, folds, curls]) => {
			if (this.dead) return;
			this.shafts = Array.from({ length: SHAFTS }, (_, i) => cut(shafts, i * 64, 0, 64, 256));
			this.caustics = [0, 1].map((i) => cut(folds, i * 256, 0, 256, 256));
			this.curls = Array.from({ length: CURLS }, (_, i) => cut(curls, (i % 4) * 64, Math.floor(i / 4) * 64, 64, 64));
		});
	}

	destroy() {
		this.dead = true;
		this.clear();
		for (const list of this.spare.values()) for (const s of list) s.destroy();
		this.spare.clear();
	}

	clear() {
		cancelAnimationFrame(this.raf);
		this.raf = 0;
		this.acts = [];
		this.seams.clear();
		this.leaves = [];
		for (const layer of [this.glows, this.folds, this.rays, this.leafLayer]) for (const s of [...layer.children]) this.give(layer, s as Sprite);
	}

	// ── sprites are kept and used again ────────────────────────────────────────────────────────────────────────
	private take(layer: Container, texture: Texture | undefined, tint: number, add = true): Sprite {
		const s = this.spare.get(layer)?.pop() ?? new Sprite();
		s.texture = texture ?? Texture.EMPTY;
		s.anchor.set(0.5);
		s.tint = tint;
		s.blendMode = add ? 'add' : 'normal';
		s.alpha = 0;
		s.rotation = 0;
		s.visible = true;
		layer.addChild(s);
		return s;
	}

	private give(layer: Container, s: Sprite) {
		layer.removeChild(s);
		if (this.dead) return s.destroy();
		const list = this.spare.get(layer);
		if (list) list.push(s);
		else this.spare.set(layer, [s]);
	}

	private play(act: Act) {
		this.acts.push(act);
		this.wake();
	}

	private wake() {
		if (this.raf || this.dead) return;
		this.last = performance.now();
		this.raf = requestAnimationFrame(this.tick);
	}

	private readonly tick = (now: number) => {
		const dt = Math.min(0.05, Math.max(0, (now - this.last) / 1000));
		this.last = now;
		this.acts = this.acts.filter((act) => act(now));
		this.fall(now, dt);
		this.raf = this.acts.length || this.leaves.length ? requestAnimationFrame(this.tick) : 0;
	};

	// ── the pieces ─────────────────────────────────────────────────────────────────────────────────────────────
	private size(s: Sprite, w: number, h: number) {
		s.scale.set(w / Math.max(1, s.texture.width), h / Math.max(1, s.texture.height));
	}

	/**
	 * Shafts of light running out all round a box, their feet on its outline: out in a tenth of a second, then they leave
	 * the edge, narrow and fade; neighbours turn slowly against each other, so the gaps between them open and close.
	 * `reach`, `foot`: length and width of a shaft in cells.
	 */
	private burst(box: LightBox, at: number, { count, reach, foot = 0.5, life = 0.56, power = 1, tint = 0xffe6ae }: { count: number; reach: number; foot?: number; life?: number; power?: number; tint?: number }) {
		const start = rnd(0, 1);
		const parts = Array.from({ length: count }, (_, i) => {
			const long = i % 2 === 0;
			const s = this.take(this.rays, this.shafts[(i * 3 + (long ? 0 : 1)) % SHAFTS], tint);
			s.anchor.set(0.5, 1);
			return {
				s,
				a: ((i + start + rnd(-0.28, 0.28)) / count) * Math.PI * 2,
				len: reach * (long ? rnd(0.86, 1.14) : rnd(0.46, 0.7)),
				wide: foot * (long ? rnd(0.8, 1.15) : rnd(0.55, 0.85)),
				drift: (i % 2 ? 1 : -1) * rnd(0.05, 0.14),
				late: long ? 0 : rnd(0.01, 0.05),
			};
		});
		this.play((now) => {
			const t = (now - at) / 1000;
			const over = t >= life + 0.05;
			for (const p of parts) {
				if (over) {
					this.give(this.rays, p.s);
					continue;
				}
				const s = t - p.late;
				if (s < 0) {
					p.s.alpha = 0;
					continue;
				}
				const out = easeOut(clamp01(s / 0.13));
				const go = clamp01((s - 0.1) / (life - 0.1));
				const a = p.a + p.drift * easeOut(clamp01(s / life));
				// the outline of the box in this direction (0 = up, clockwise), then away from it
				const sin = Math.sin(a);
				const cos = Math.cos(a);
				const edge = Math.min((box.w / 2) / Math.max(1e-3, Math.abs(sin)), (box.h / 2) / Math.max(1e-3, Math.abs(cos)));
				const from = edge * 0.93 + S * 0.62 * go * go;
				p.s.position.set(box.x + sin * from, box.y - cos * from);
				p.s.rotation = a;
				this.size(p.s, S * p.wide * (1 - 0.72 * smooth(go)), S * p.len * (0.25 + 0.75 * out) * (1 - 0.25 * go));
				p.s.alpha = power * (1 - go) ** 1.15;
			}
			return !over;
		});
	}

	/** a soft light that comes up at once and goes */
	private flash(x: number, y: number, w: number, h: number, at: number, seconds: number, alpha: number, tint: number) {
		const s = this.take(this.glows, this.glow(), tint);
		s.position.set(x, y);
		this.play((now) => {
			const u = clamp01((now - at) / 1000 / seconds);
			if (u >= 1) {
				this.give(this.glows, s);
				return false;
			}
			this.size(s, w * (0.8 + 0.2 * easeOut(u)), h * (0.8 + 0.2 * easeOut(u)));
			s.alpha = now < at ? 0 : alpha * (1 - u) ** 1.5;
			return true;
		});
	}

	/** folds of thrown light: `alpha`, `size` (px) and turn follow u = 0..1 over `seconds` */
	private fold(which: number, x: number, y: number, at: number, seconds: number, shape: (u: number) => { size: number; alpha: number; turn: number }, tint = 0xffdf9a) {
		const s = this.take(this.folds, this.caustics[which % 2], tint);
		s.position.set(x, y);
		this.play((now) => {
			const u = (now - at) / 1000 / seconds;
			if (u >= 1) {
				this.give(this.folds, s);
				return false;
			}
			const q = shape(clamp01(u));
			this.size(s, q.size, q.size);
			s.rotation = q.turn;
			s.alpha = u < 0 ? 0 : q.alpha;
			return true;
		});
	}

	/** curls of gold leaf let go at (x, y); speeds in cells per second */
	private leaf(x: number, y: number, vx: number, vy: number, late = 0) {
		if (!this.curls.length || this.leaves.length >= MOST_LEAVES) return;
		const s = this.take(this.leafLayer, this.curls[Math.floor(Math.random() * CURLS)], LEAF_LIGHT, false);
		this.leaves.push({
			s, x, y, vx: vx * S, vy: vy * S,
			rot: rnd(0, Math.PI * 2), spin: rnd(-5, 5), size: S * rnd(0.17, 0.32),
			turn: rnd(0, Math.PI * 2), turnRate: rnd(5, 11), sway: rnd(0, Math.PI * 2), swayRate: rnd(5, 8),
			at: performance.now() + late * 1000, life: rnd(1.0, 1.55),
		});
		this.wake();
	}

	/** leaf weighs nothing: the air stops it within a third of a second, then it rocks down, turning over */
	private fall(now: number, dt: number) {
		this.leaves = this.leaves.filter((p) => {
			const t = (now - p.at) / 1000;
			if (t < 0) return true;
			if (t >= p.life) {
				this.give(this.leafLayer, p.s);
				return false;
			}
			const drag = Math.exp(-3.4 * dt);
			p.vx *= drag;
			p.vy = p.vy * drag + 6.2 * S * dt;
			const settle = clamp01(t / 0.5);
			p.x += p.vx * dt + Math.cos(p.sway + p.swayRate * t) * S * 1.1 * settle * dt;
			p.y += p.vy * dt - Math.abs(Math.sin(p.sway + p.swayRate * t)) * S * 0.7 * settle * dt;
			p.spin *= Math.exp(-1.6 * dt);
			p.rot += (p.spin + 2.2 * Math.sin(p.sway + p.swayRate * t) * settle) * dt;
			const face = Math.cos(p.turn + p.turnRate * t);
			p.s.position.set(p.x, p.y);
			p.s.rotation = p.rot;
			p.s.tint = face > 0 ? LEAF_LIGHT : LEAF_DARK;
			const k = (p.size / 64) * smooth(clamp01(t / 0.07));
			p.s.scale.set(k * Math.sign(face || 1) * Math.max(0.2, Math.abs(face)), k);
			p.s.alpha = 1 - smooth(clamp01((t - p.life + 0.35) / 0.35));
			return true;
		});
	}

	// ── the act ────────────────────────────────────────────────────────────────────────────────────────────────
	/** the beam has landed on the board */
	strike(x: number, y: number) {
		const at = performance.now();
		this.flash(x, y, S * 5.4, S * 5.4, at, 0.42, 0.62, 0xffc766);
		this.flash(x, y, S * 1.9, S * 1.9, at, 0.2, 0.85, 0xfff4dc);
		// their feet a little way out from the spot: the light in its middle is the lamp's, not theirs piled up
		this.burst({ x, y, w: S * 0.85, h: S * 0.85 }, at, { count: 18, reach: 2.4, foot: 0.6, life: 0.6, power: 0.8 });
		for (const k of [0, 1]) {
			const turn = rnd(0, 6.28);
			this.fold(k, x, y, at, 0.95, (u) => ({
				size: S * (1.2 + (k ? 4.2 : 5.2) * easeOut(u)),
				alpha: 0.85 * smooth(clamp01(u / 0.08)) * (1 - u) ** 1.3,
				turn: turn + (k ? -1 : 1) * 0.9 * easeOut(u),
			}));
		}
	}

	/** a drawn curtain with light behind it, from `at` until its outcome at `hitAt` (performance.now ms) */
	gather(key: string, box: LightBox, at: number, hitAt: number) {
		const seam = { out: 0, seed: rnd(0, 6.28) };
		this.seams.set(key, seam);
		const wash = this.take(this.glows, this.glow(), 0xff9a2e);
		const wide = this.take(this.glows, this.glow(), 0xffb84a);
		const thread = this.take(this.glows, this.glow(), 0xfff3cf);
		const hem = [-0.2, 0.02, 0.22].map((x, i) => {
			const s = this.take(this.rays, this.shafts[(i * 2 + 1) % SHAFTS], 0xffcf7a);
			s.anchor.set(0.5, 1);
			return { s, x, a: Math.PI + (i - 1) * -0.24 };
		});
		const { x, y, w, h } = box;
		this.play((now) => {
			const u = clamp01((now - at) / Math.max(1, hitAt - at));
			// the outcome puts it out: at once on a gold (it breaks out), within a tenth of a second on a hold
			const gone = seam.out ? clamp01((now - seam.out) / 110) : now > hitAt + 400 ? 1 : 0;
			if (gone >= 1) {
				for (const s of [wash, wide, thread]) this.give(this.glows, s);
				for (const p of hem) this.give(this.rays, p.s);
				if (this.seams.get(key) === seam) this.seams.delete(key);
				return false;
			}
			const t = (now - at) / 1000;
			const grow = smooth(clamp01(u / 0.85));
			const breath = smooth(clamp01((u - 0.86) / 0.12));
			const flicker = 1 + 0.1 * Math.sin(t * 17 + seam.seed) + 0.06 * Math.sin(t * 29 + seam.seed * 2);
			const open = grow * flicker * (1 - 0.72 * breath) * (1 - gone);
			for (const s of [wash, wide, thread]) s.position.set(x, y);
			this.size(wash, w * (0.8 + 0.7 * grow), h * 1.5);
			wash.alpha = 0.34 * grow * (1 - gone) * (1 - 0.4 * breath);
			this.size(wide, w * (0.05 + 0.42 * open), h * 1.25);
			wide.alpha = 0.75 * grow * (1 - gone);
			this.size(thread, w * (0.025 + 0.12 * open), h * 1.16);
			thread.alpha = clamp01(u * 5) * (1 - gone);
			for (const p of hem) {
				p.s.position.set(x + p.x * w, y + h * 0.47);
				p.s.rotation = p.a;
				this.size(p.s, w * 0.36, h * (0.12 + 0.34 * open));
				p.s.alpha = 0.6 * grow * (1 - gone) * (1 - 0.7 * breath);
			}
			return true;
		});
	}

	/** a person holds: the light goes out behind the curtain */
	hold(key: string) {
		const seam = this.seams.get(key);
		if (seam) seam.out = performance.now();
	}

	/** the curtains fly open on a gold; it turns for `flip` seconds; `rung` 1..5, how many of this reveal have turned */
	gold(key: string, box: LightBox, flip: number, rung: number) {
		const at = performance.now();
		this.hold(key);
		const big = Math.max(box.w, box.h) / S;
		const { x, y, w, h } = box;
		this.flash(x, y, w * 1.9, h * 1.9, at, 0.16, 1, 0xfff6dc);
		this.flash(x, y, w * 2.9, h * 2.9, at, 0.5, 0.6, 0xffae3c);
		this.burst(box, at, { count: big > 1 ? 20 : 14, reach: (0.86 + 0.05 * rung) * (big > 1 ? 1.35 : 1), foot: big > 1 ? 0.72 : 0.54 });
		// the gold turns, and what it throws back goes round the wall with it
		const turn = rnd(0, 6.28);
		this.fold(rung, x, y, at, flip * 1.1, (u) => ({ size: S * big * (1.9 + 0.7 * u), alpha: 0.5 * Math.sin(Math.PI * u) ** 0.8, turn: turn + 1.9 * smooth(u) }));
		// leaf comes off its two edges as they swing past
		const count = big > 1 ? 12 : 7;
		for (let i = 0; i < count; i++) {
			const side = i % 2 ? 1 : -1;
			this.leaf(x + side * w * rnd(0.3, 0.5), y + h * rnd(-0.45, 0.4), side * rnd(1.4, 4.2), rnd(-4.6, -1.2), flip * rnd(0.12, 0.62));
		}
	}

	/** the card comes down on the wall */
	land(box: LightBox, rung: number) {
		const at = performance.now();
		const big = Math.max(box.w, box.h) / S;
		const { x, y, w, h } = box;
		this.flash(x, y, w * 2.3, h * 2.3, at, 0.3, 0.55, 0xffc25a);
		const count = (big > 1 ? 12 : 7) + Math.min(3, rung - 1);
		for (let i = 0; i < count; i++) {
			// out from under all four sides, upward more than down
			const a = ((i + rnd(0.1, 0.9)) / count) * Math.PI * 2;
			const sin = Math.sin(a);
			const cos = Math.cos(a);
			const speed = rnd(2.6, 5.4) * (big > 1 ? 1.25 : 1);
			this.leaf(x + sin * w * 0.48, y - cos * h * 0.48, sin * speed, -cos * speed * 0.8 - 1.6);
		}
	}

	/** three or more in one reveal: they all flare at once */
	payoff(boxes: LightBox[]) {
		const at = performance.now();
		const each = Math.max(4, Math.floor(44 / boxes.length));
		for (const box of boxes) {
			const big = Math.max(box.w, box.h) / S;
			this.flash(box.x, box.y, box.w * 2.6, box.h * 2.6, at, 0.45, 0.7, 0xffb84a);
			this.burst(box, at, { count: big > 1 ? 18 : 12, reach: 1.15 * (big > 1 ? 1.3 : 1), foot: big > 1 ? 0.7 : 0.52, life: 0.7, power: 0.9 });
			for (let i = 0; i < each; i++) this.leaf(box.x + box.w * rnd(-0.45, 0.45), box.y - box.h * rnd(0.1, 0.5), rnd(-2.6, 2.6), rnd(-8.4, -4.2), rnd(0, 0.09));
		}
	}
}
