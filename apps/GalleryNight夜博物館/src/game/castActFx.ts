/**
 * Light on the figure's prop while it acts (2026-11-25, "人物動作時可以加上動畫效果").
 *
 * The prop (spray can / curator's lamp / rune stone) carries a soft additive light
 * that follows the prop bone's tip every frame, in four phases taken from the clip
 * on the base track and its measured release (castActFx.json, design/qa_cast/
 * act_fx_table.mjs: the fastest frame of the prop tip):
 *   idle     a faint breathing light;
 *   charge   the 0.35 s before the release: the light gathers (brighter, tighter);
 *   release  the snap: a bloom that swells and fades, and while the prop moves fast
 *            a short trail of light behind it;
 *   decay    back to the idle light over ~0.3 s.
 * Soft fx_glow only, in the theme's warm (or rune-cold) colour: no stars, no hard
 * rings (the user's rule). Drawn in the figure's own view, above its parts, so it
 * moves, scales and fades with the figure.
 *
 * 2026-11-27 (user: the three figures' cast must each be different, and more particles):
 * on top of the light, each prop has its own matter while it charges and snaps —
 *   spray    the can spits paint: drops sputter from the nozzle as it gathers, and the snap
 *            fires a cone of drops the way the can is swinging, falling under gravity;
 *   gallery  the lamp draws light in: soft motes spiral down into the flame as it gathers,
 *            then the flame flares (the bloom);
 *   fjord    the rune stone crackles: little jagged arcs crawl round it, re-jagging every
 *            50 ms, more of them and longer as it gathers; the snap throws six out at once.
 */
import { Container, Graphics, Sprite, Texture } from 'pixi.js';
import table from './castActFx.json';
import type { CastSpine43 } from './castSpine43';

type Spec = { duration: number; release: number; strength: number };
const COLOR: Record<string, { core: number; bloom: number }> = {
	spray: { core: 0xffc27a, bloom: 0xff8fb8 },
	gallery: { core: 0xffe3a8, bloom: 0xffcf80 },
	fjord: { core: 0xa8ecff, bloom: 0x7fd6ff },
};
const TRAIL = 6;
type Drop = { x: number; y: number; vx: number; vy: number; r: number; c: number; age: number; life: number };
const SPRAY_PAINT = [0xff4f8b, 0x2ec4e6, 0xffd23f];
const rnd = (a: number, b: number) => a + Math.random() * (b - a);
const clamp01 = (v: number) => Math.max(0, Math.min(1, v));

export class CastActFx {
	readonly layer = new Container({ label: 'cast-act-fx' });
	private readonly core: Sprite;
	private readonly halo: Sprite;
	private readonly bloom: Sprite;
	private readonly trail: Sprite[];
	private readonly hist: { x: number; y: number }[] = [];
	private readonly specs: Record<string, Spec>;
	private lastClip: string | null = null;
	private lastTime = 0;
	private released = false;
	private bloomT = -1;
	private bloomK = 0;
	private clock = 0;
	private readonly theme: string;
	/** the theme's own matter (spray drops, rune arcs), in the figure's units */
	private readonly fx = new Graphics();
	private drops: Drop[] = [];
	private spit = 0;
	private readonly motes: { s: Sprite; ang: number; r: number; sp: number }[] = [];
	private arcsAt = -1;
	private arcs: { ang: number; len: number; turns: number[] }[] = [];
	private burstT = -1;

	constructor(
		private readonly figure: CastSpine43,
		who: string,
		glow: Texture,
		theme: string,
	) {
		const c = COLOR[theme] ?? COLOR.spray;
		const make = (tint: number) => {
			const s = new Sprite(glow);
			s.anchor.set(0.5);
			s.tint = tint;
			s.blendMode = 'add';
			s.alpha = 0;
			this.layer.addChild(s);
			return s;
		};
		this.trail = Array.from({ length: TRAIL }, () => make(c.core));
		this.halo = make(c.bloom);
		this.bloom = make(c.bloom);
		this.core = make(c.core);
		this.theme = theme;
		if (theme === 'fjord') this.fx.blendMode = 'add';
		this.layer.addChild(this.fx);
		if (theme === 'gallery') for (let k = 0; k < 9; k++) this.motes.push({ s: make(0xfff0c8), ang: (k / 9) * Math.PI * 2, r: rnd(0.8, 1.2), sp: rnd(2.2, 3.4) });
		this.specs = ((table as { figures: Record<string, Record<string, Spec>> }).figures[who] ?? {}) as Record<string, Spec>;
		figure.view.addChild(this.layer);
	}

	update(dt: number) {
		this.clock += dt;
		const tip = this.figure.pointOn('prop', 130);
		this.layer.visible = !!tip;
		if (!tip) return;
		const track = this.figure.state.getTrack(0);
		const clip = track?.animation?.name ?? null;
		const dur = track?.animation?.duration ?? 0;
		const time = track ? (track.loop && dur > 0 ? track.trackTime % dur : track.trackTime) : 0;
		// a new clip, or the same one starting again, re-arms the release
		if (clip !== this.lastClip || time < this.lastTime) this.released = false;
		this.lastClip = clip;
		this.lastTime = time;

		const spec = clip ? this.specs[clip] : undefined;
		let env = 0;
		let gathering = 0;
		if (spec) {
			const r = spec.release;
			if (time < r) {
				gathering = clamp01((time - (r - 0.35)) / 0.35);
				env = spec.strength * gathering * gathering;
			} else {
				env = spec.strength * Math.exp(-(time - r) / 0.28);
				if (!this.released) {
					this.released = true;
					if (spec.strength >= 0.4) {
						this.bloomT = 0;
						this.bloomK = spec.strength;
						this.burstT = 0;
					}
				}
			}
		}
		// 12-25: the lamp drinks the light in from the raise until the throw, breathing with the beat (the loop runs a
		// beat a second), and flares with every stroke while the cards are turned
		if (clip?.startsWith('trans_loop') || clip?.startsWith('trans_in')) {
			const full = clip.startsWith('trans_loop') ? 1 : clamp01(time / Math.max(0.1, dur));
			gathering = 0.65 * full;
			env = full * (0.35 + 0.2 * (1 - (time % 1)) ** 2);
		} else if (clip?.startsWith('trans_out') && spec && time < spec.release) {
			gathering = 0.65 + 0.35 * clamp01(time / spec.release);
			env = 0.35 + 0.65 * clamp01(time / spec.release) ** 2;
		} else if (clip?.startsWith('trans_released')) env = 0.8 * this.figure.spark;
		const idle = 0.14 + 0.05 * Math.sin(this.clock * 2.1);
		// the core: brighter as it gathers, and tighter (the energy pulled in), wide again after the snap
		this.core.position.set(tip.x, tip.y);
		this.core.alpha = Math.min(1, idle + 0.75 * env);
		this.core.scale.set(1.1 * (0.75 + 0.45 * env - 0.2 * gathering));
		this.halo.position.set(tip.x, tip.y);
		this.halo.alpha = 0.3 * env;
		this.halo.scale.set(1.1 * (1.8 + 1.4 * env));
		// the release bloom
		if (this.bloomT >= 0) {
			this.bloomT += dt;
			const u = this.bloomT / 0.5;
			if (u >= 1) {
				this.bloomT = -1;
				this.bloom.alpha = 0;
			} else {
				this.bloom.position.set(tip.x, tip.y);
				this.bloom.scale.set(1.1 * (1 + 4.2 * (1 - (1 - u) ** 3)));
				this.bloom.alpha = 0.6 * this.bloomK * (1 - u) ** 2;
			}
		}
		// the trail: the prop's last positions, only while it moves fast
		this.hist.unshift({ x: tip.x, y: tip.y });
		if (this.hist.length > TRAIL + 1) this.hist.length = TRAIL + 1;
		const speed = this.hist.length > 1 && dt > 0 ? Math.hypot(this.hist[0].x - this.hist[1].x, this.hist[0].y - this.hist[1].y) / dt : 0;
		const fast = clamp01((speed - 500) / 1500) * clamp01(env * 2.5);
		this.trail.forEach((s, k) => {
			const p = this.hist[k + 1];
			if (!p) {
				s.alpha = 0;
				return;
			}
			const fade = 1 - (k + 1) / (TRAIL + 1);
			s.position.set(p.x, p.y);
			s.alpha = 0.45 * fast * fade;
			s.scale.set(1.1 * (0.55 + 0.25 * fade));
		});
		this.matter(dt, tip, gathering, env);
	}

	private matter(dt: number, tip: { x: number; y: number }, gathering: number, env: number) {
		const burst = this.burstT === 0;
		if (this.burstT >= 0) this.burstT += dt;
		if (this.burstT > 0.25) this.burstT = -1;
		const g = this.fx;
		g.clear();
		if (this.theme === 'gallery') {
			// motes spiralling into the flame as it gathers
			for (const m of this.motes) {
				m.ang += m.sp * dt * (1 + 2 * gathering);
				const r = 40 + 170 * m.r * (1 - gathering);
				m.s.position.set(tip.x + Math.cos(m.ang) * r, tip.y + Math.sin(m.ang) * r * 0.8);
				m.s.scale.set(0.16 + 0.12 * gathering);
				m.s.alpha = 0.7 * gathering * (0.7 + 0.3 * Math.sin(this.clock * 5 + m.ang));
			}
			return;
		}
		if (this.theme === 'fjord') {
			const live = gathering > 0.05 || this.burstT >= 0;
			if (!live) return;
			if (this.clock - this.arcsAt > 0.05 || burst) {
				this.arcsAt = this.clock;
				const n = this.burstT >= 0 ? 6 : 1 + Math.round(gathering * 3);
				const reach = this.burstT >= 0 ? 170 : 50 + 70 * gathering;
				this.arcs = Array.from({ length: n }, () => ({ ang: rnd(0, Math.PI * 2), len: reach * rnd(0.7, 1.1), turns: [rnd(-0.8, 0.8), rnd(-0.8, 0.8), rnd(-0.8, 0.8), rnd(-0.8, 0.8)] }));
			}
			const A = this.burstT >= 0 ? 1 - this.burstT / 0.25 : 0.4 + 0.6 * gathering;
			for (const a of this.arcs) {
				const path = () => {
					let ang = a.ang;
					let x = tip.x + Math.cos(ang) * 18;
					let y = tip.y + Math.sin(ang) * 18;
					g.moveTo(x, y);
					for (const t of a.turns) {
						ang += t;
						x += Math.cos(ang) * (a.len / a.turns.length);
						y += Math.sin(ang) * (a.len / a.turns.length);
						g.lineTo(x, y);
					}
				};
				path();
				g.stroke({ width: 16, color: 0x3fb4ff, alpha: 0.25 * A, cap: 'round', join: 'round' });
				path();
				g.stroke({ width: 5, color: 0xbff0ff, alpha: 0.9 * A, cap: 'round', join: 'round' });
				path();
				g.stroke({ width: 2, color: 0xffffff, alpha: A, cap: 'round', join: 'round' });
			}
			return;
		}
		// spray: sputter while gathering, a cone on the snap (the way the can is moving)
		if (gathering > 0.05 && env > 0) {
			this.spit += dt * 45 * gathering;
			while (this.spit >= 1) {
				this.spit -= 1;
				this.drops.push({ x: tip.x, y: tip.y, vx: rnd(-160, 160), vy: rnd(-420, -180), r: rnd(5, 9), c: SPRAY_PAINT[Math.floor(rnd(0, 3))], age: 0, life: rnd(0.3, 0.5) });
			}
		}
		if (burst) {
			const a = this.hist[0];
			const b = this.hist[2] ?? this.hist[1];
			let dx = a && b ? a.x - b.x : 0;
			let dy = a && b ? a.y - b.y : -1;
			const l = Math.hypot(dx, dy) || 1;
			dx /= l;
			dy /= l;
			for (let k = 0; k < 26; k++) {
				const spread = rnd(-0.4, 0.4);
				const c = Math.cos(spread);
				const sn = Math.sin(spread);
				const sp = rnd(500, 1150);
				this.drops.push({ x: tip.x, y: tip.y, vx: (dx * c - dy * sn) * sp, vy: (dx * sn + dy * c) * sp, r: rnd(6, 12), c: SPRAY_PAINT[k % 3], age: 0, life: rnd(0.35, 0.55) });
			}
		}
		this.drops = this.drops.filter((d) => (d.age += dt) < d.life);
		for (const d of this.drops) {
			d.vy += 1600 * dt;
			d.x += d.vx * dt;
			d.y += d.vy * dt;
			const k = 1 - d.age / d.life;
			g.circle(d.x, d.y, d.r * (0.5 + 0.5 * k)).fill({ color: d.c, alpha: Math.sqrt(k) });
		}
	}

	destroy() {
		this.layer.destroy({ children: true });
	}
}
