<script lang="ts" module>
	/**
	 * The cast leaving the figure's prop and landing on the first person cell
	 * (2026-11-23). Resolves when it lands, which is when the cover starts on
	 * that cell (WildTransfer).
	 */
	export type EmitterEventCastStream =
		/** `flight`: seconds from the prop to the board, so that it arrives on the beat (bookEventHandlerMap) */
		| { type: 'wildTransferCast'; centre: { reel: number; row: number }; flight?: number }
		/** 11-29 (Gallery / Fjord): the hub at the board's centre reaches out to one converting card */
		| { type: 'wildTransferLink'; reel: number; row: number; size: number }
		/** the reveal is over: the hub fades */
		| { type: 'wildTransferHubEnd' };
</script>

<script lang="ts">
	/**
	 * trans_out springs and snaps the prop at the board and fires `cast_release`;
	 * CastAlchemy records the prop tip's canvas position (stateGame.castRelease)
	 * and this draws what leaves it, ending on the centre cell.
	 *
	 * 2026-11-27 (user: the three figures' cast must each be different — not all
	 * smoke). Until now all three flew the same arc of mist puffs, only tinted.
	 * Each game now has its own matter and its own motion, no smoke in any:
	 *   spray    the can sprays a painted stroke — a thick tag line that draws
	 *            itself along the arc in pink → cyan → yellow, outlined, glossy,
	 *            throwing paint droplets off its head; it lands with a splash of
	 *            drops, then the paint runs (drips) and the line wipes away from
	 *            its tail
	 *   gallery  the curator's lamp throws a beam — a straight cone of warm light
	 *            that grows out of the lamp aimed high, swings down and overshoots
	 *            onto the cell, dust drifting in it; on the cell it closes to a
	 *            pool of light, like a torch finding the exhibit
	 *   fjord    the rune stone calls lightning — a jagged bolt that leaps along a
	 *            flat arc in a third of a second, forking, re-striking (it
	 *            re-jags every 45 ms and flickers out), and splits into ground
	 *            arcs on the cell
	 * Lives inside BoardContainer but outside the board mask, so it can start over
	 * the figure; the canvas point is brought into board space with this layer's
	 * own transform.
	 */
	import { onDestroy } from 'svelte';
	import { Assets, Container, Graphics, Point, Rectangle, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { waitForTimeout } from 'utils-shared/wait';

	import { getContext } from '../game/context';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { featureScaled } from '../game/timeScale';
	import { waveBoard } from '../game/boardWave.svelte';
	import { castLamp } from '../game/castLamp';
	import { LightBeam, loadBeam } from '../game/lightBeam';
	import symbolManifest from '../game/artBriefSymbols.json';

	type Props = {
		/** the light has landed on the board (board space): the light it throws there is WildTransfer's */
		onstrike?: (at: { x: number; y: number }) => void;
	};
	const { onstrike }: Props = $props();

	const THEME = (symbolManifest as { theme?: string }).theme ?? 'spray';
	const context = getContext();
	const app = getContextApp();
	const parent = getContextParent();
	const root = new Container();
	root.label = 'wa-cast-stream';
	parent.addToParent(root);
	// 11-29: the hub (Gallery / Fjord) outlives the flight, so it has its own layer, over the cast
	const hubRoot = new Container();
	hubRoot.label = 'wa-cast-hub';
	parent.addToParent(hubRoot);
	onDestroy(() => {
		cancelAnimationFrame(raf);
		cancelAnimationFrame(hubRaf);
		root.destroy({ children: true });
		hubRoot.destroy({ children: true });
	});

	// 12-25 (user: strengthen the conversion with the effects library): the lamp's beam and the light its glass throws
	// (game/lightBeam.ts, design/build_unveil_fx.py)
	let folds: Texture[] = [];
	if (THEME === 'gallery') {
		void loadBeam();
		void Assets.load<Texture>(`${import.meta.env.BASE_URL}assets/sprites/wildAlchemyFx/gn_caustic.webp`).then((atlas) => {
			folds = [0, 1].map((i) => new Texture({ source: atlas.source, frame: new Rectangle(i * 256, 0, 256, 256) }));
		});
	}

	const S = SYMBOL_SIZE;
	/** seconds from the prop to the cell (lightning is quick, a beam takes a moment to find its mark) */
	const FLIGHT = THEME === 'fjord' ? 0.3 : THEME === 'gallery' ? 0.5 : 0.45;
	/** seconds the after-play keeps going once it has landed */
	const AFTER = THEME === 'fjord' ? 0.45 : THEME === 'gallery' ? 0.5 : 0.75;
	let raf = 0;

	type Pt = { x: number; y: number };
	type Drop = { x: number; y: number; vx: number; vy: number; r: number; c: number; age: number; life: number };

	const tex = (key: string) => (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[key] as Texture | undefined;
	const sprite = (key: string, add = false) => {
		const s = new Sprite(tex(key) ?? Texture.EMPTY);
		s.anchor.set(0.5);
		if (add) s.blendMode = 'add';
		root.addChild(s);
		return s;
	};
	const sized = (s: Sprite, px: number) => {
		const t = s.texture;
		s.scale.set(px / Math.max(1, t.width), px / Math.max(1, t.height));
	};
	const stretch = (s: Sprite, w: number, h: number) => {
		const t = s.texture;
		s.scale.set(w / Math.max(1, t.width), h / Math.max(1, t.height));
	};

	const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
	const quad = (a: number, b: number, c: number, u: number) => (1 - u) * (1 - u) * a + 2 * (1 - u) * u * b + u * u * c;
	/** slow off the prop, fast into the cell */
	const travel = (u: number) => 0.35 * u + 0.65 * u * u;
	const easeOut = (u: number) => 1 - (1 - u) ** 3;
	const easeIn = (u: number) => u * u * u;
	const smooth = (u: number) => u * u * (3 - 2 * u);
	const easeOutBack = (u: number) => {
		const c = 1.9;
		return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2;
	};
	const rnd = (a: number, b: number) => a + Math.random() * (b - a);
	const mixColor = (a: number, b: number, t: number) => {
		const ch = (s: number) => Math.round(((a >> s) & 255) * (1 - t) + ((b >> s) & 255) * t) << s;
		return ch(16) | ch(8) | ch(0);
	};

	/** a little particle field drawn as round drops into one Graphics (paint only: round, never stars) */
	const dropField = (g: Graphics, gravity: number) => {
		let drops: Drop[] = [];
		return {
			add: (d: Omit<Drop, 'age'>) => drops.push({ ...d, age: 0 }),
			step: (dt: number, alpha: number) => {
				g.clear();
				drops = drops.filter((d) => (d.age += dt) < d.life);
				for (const d of drops) {
					d.vy += gravity * dt;
					d.vx *= 1 - 1.6 * dt;
					d.x += d.vx * dt;
					d.y += d.vy * dt;
					const k = 1 - d.age / d.life;
					// a falling drop stretches a little along its path
					const sp = Math.hypot(d.vx, d.vy);
					const r = d.r * (0.55 + 0.45 * k);
					const ex = sp > 1 ? (d.vx / sp) * Math.min(r * 1.4, sp * 0.012) : 0;
					const ey = sp > 1 ? (d.vy / sp) * Math.min(r * 1.4, sp * 0.012) : 0;
					g.moveTo(d.x - ex, d.y - ey).lineTo(d.x + ex, d.y + ey).stroke({ width: r * 2, color: d.c, alpha: alpha * Math.sqrt(k), cap: 'round' });
				}
				return drops.length > 0;
			},
		};
	};

	type Run = { step: (ms: number, dt: number, now: number) => void };

	// ── spray: the painted stroke ─────────────────────────────────────────────
	const spray = (from: Pt, to: Pt, at: (u: number) => Pt, flightMs: number, afterMs: number): Run => {
		const PAINT = [0xff4f8b, 0x2ec4e6, 0xffd23f];
		const paintAt = (t: number) => {
			const x = clamp01(t) * 2;
			const i = Math.min(1, Math.floor(x));
			return mixColor(PAINT[i], PAINT[i + 1], x - i);
		};
		const stroke = new Graphics();
		root.addChild(stroke);
		const dg = new Graphics();
		root.addChild(dg);
		const drops = dropField(dg, 1500);
		const head = sprite('fxGlow', true);
		const flash = sprite('fxGlow', true);
		flash.visible = false;
		const W = S * 0.17;
		const N = 34;
		const widthAt = (a: number) => W * (0.3 + 0.7 * smooth(clamp01(a / 0.28)));
		/** where the paint runs once it has landed: along the line, each its own length and start */
		const DRIPS = [0.24, 0.43, 0.6, 0.79, 0.93].map((a, i) => ({ a, len: S * (0.2 + 0.09 * ((i * 3) % 5)), delay: 40 + i * 55 }));
		let landed = false;
		return {
			step: (ms, dt) => {
				const u = clamp01(ms / flightMs);
				const p = travel(u);
				const b = clamp01((ms - flightMs) / afterMs);
				// the line wipes away from its tail late in the after-play
				const tail = easeIn(clamp01((b - 0.42) / 0.58)) * 1.02;
				const fade = 1 - clamp01((b - 0.8) / 0.2);
				stroke.clear();
				if (p > tail) {
					const seg = (pass: number) => {
						for (let i = 0; i < N; i++) {
							const a0 = tail + ((p - tail) * i) / N;
							const a1 = tail + ((p - tail) * (i + 1)) / N;
							const q0 = at(a0);
							const q1 = at(a1);
							const w = widthAt(a1);
							if (pass === 0) stroke.moveTo(q0.x, q0.y).lineTo(q1.x, q1.y).stroke({ width: w + S * 0.055, color: 0x1b1033, alpha: 0.92 * fade, cap: 'round' });
							else if (pass === 1) stroke.moveTo(q0.x, q0.y).lineTo(q1.x, q1.y).stroke({ width: w, color: paintAt(a1), alpha: fade, cap: 'round' });
							else stroke.moveTo(q0.x, q0.y - w * 0.2).lineTo(q1.x, q1.y - w * 0.2).stroke({ width: w * 0.22, color: 0xffffff, alpha: 0.5 * fade, cap: 'round' });
						}
					};
					// the runs sit under the line's gloss but over its outline
					seg(0);
					for (const d of DRIPS) {
						if (d.a < tail || d.a > p) continue;
						const r = easeOut(clamp01((ms - flightMs - d.delay) / featureScaled(380)));
						if (r <= 0) continue;
						const q = at(d.a);
						const len = d.len * r;
						const w = widthAt(d.a) * 0.36;
						stroke.moveTo(q.x, q.y).lineTo(q.x, q.y + len).stroke({ width: w + S * 0.04, color: 0x1b1033, alpha: 0.92 * fade, cap: 'round' });
						stroke.moveTo(q.x, q.y).lineTo(q.x, q.y + len).stroke({ width: w, color: paintAt(d.a), alpha: fade, cap: 'round' });
						stroke.circle(q.x, q.y + len, w * 0.78).fill({ color: paintAt(d.a), alpha: fade });
					}
					seg(1);
					seg(2);
				}
				// the head: a soft glow in the paint it is laying down, droplets thrown off it
				const hq = at(p);
				head.visible = u < 1;
				head.position.set(hq.x, hq.y);
				head.tint = paintAt(p);
				sized(head, S * 1.15);
				head.alpha = 0.7;
				if (u < 1) {
					const back = at(Math.max(0, p - 0.03));
					const tx = hq.x - back.x;
					const ty = hq.y - back.y;
					const tl = Math.max(1e-3, Math.hypot(tx, ty));
					const n = Math.max(1, Math.round(dt * 110));
					for (let k = 0; k < n; k++) {
						const sp = rnd(180, 460);
						const side = rnd(-1, 1) * 190;
						drops.add({ x: hq.x, y: hq.y, vx: (tx / tl) * sp - (ty / tl) * side, vy: (ty / tl) * sp + (tx / tl) * side - 80, r: S * rnd(0.018, 0.045), c: paintAt(p + rnd(-0.08, 0.08)), life: rnd(0.3, 0.55) });
					}
				}
				if (u >= 1 && !landed) {
					landed = true;
					// the splash: drops thrown up and out, falling back
					for (let k = 0; k < 26; k++) {
						const ang = -Math.PI / 2 + rnd(-1.35, 1.35);
						const sp = rnd(260, 640);
						drops.add({ x: to.x, y: to.y, vx: Math.cos(ang) * sp, vy: Math.sin(ang) * sp, r: S * rnd(0.025, 0.065), c: PAINT[k % 3], life: rnd(0.45, 0.8) });
					}
				}
				drops.step(dt, 1);
				if (landed) {
					flash.visible = true;
					flash.position.set(to.x, to.y);
					sized(flash, S * 2.2);
					flash.tint = 0xfff1f6;
					flash.alpha = 0.85 * (1 - clamp01(b * 2.2));
				}
			},
		};
	};

	// ── gallery: the lamp's beam ──────────────────────────────────────────────
	const gallery = (lamp: () => Pt, to: Pt, flightMs: number, afterMs: number): Run => {
		// a haze round it, the cone itself, and a brighter one inside it whose light runs faster
		const haze = sprite('fxGlow', true);
		haze.tint = 0xffc060;
		const cone = new LightBeam(0xffe0a0);
		const core = new LightBeam(0xfff4d6);
		root.addChild(cone.mesh, core.mesh);
		const motes = Array.from({ length: 16 }, () => {
			const s = sprite('fxGlow', true);
			s.tint = 0xfff0c8;
			return { s, a: rnd(0.08, 0.95), l: rnd(-0.85, 0.85), sp: rnd(0.04, 0.12), ph: rnd(0, 6.28), k: rnd(0.06, 0.1) };
		});
		const pool = sprite('fxGlow', true);
		pool.tint = 0xffe0a0;
		const poolCore = sprite('fxGlow', true);
		poolCore.tint = 0xfffaf0;
		const aimed = (p: Pt) => ({ len: Math.hypot(to.x - p.x, to.y - p.y), ang: Math.atan2(to.y - p.y, to.x - p.x) });
		const ang0 = aimed(lamp()).ang;
		// aimed high first: of the two ways round, the one pointing further up
		const SWING = 0.6;
		const sweep = Math.sin(ang0 + SWING) < Math.sin(ang0 - SWING) ? 1 : -1;
		// 12-25: it comes down faster and faster over the cards and runs into the spot on the beat, rocks once past it and
		// is still. It used to be there a quarter of a second early and wait for the strike.
		const swing = (ms: number) => {
			const u = ms / flightMs;
			if (u < 1) return SWING * (1 - u ** 2.4);
			const t = (ms - flightMs) / 1000;
			return -0.1 * Math.sin(t * 26) * Math.exp(-t * 11);
		};
		return {
			step: (ms, dt, now) => {
				// 12-25: from where the lamp is NOW: the arm swings on while the beam finds the board, and carries it
				const from = lamp();
				const { len: len0, ang: aim } = aimed(from);
				const u = clamp01(ms / flightMs);
				const b = clamp01((ms - flightMs) / afterMs);
				const ext = easeOut(clamp01(u / 0.4));
				const ang = aim + sweep * swing(ms);
				const len = len0 * ext;
				const cx = Math.cos(ang);
				const cy = Math.sin(ang);
				// the shutter closes once it has found the cell: narrower, fainter
				const shut = 1 - 0.65 * easeIn(b);
				const fade = (1 - b) ** 1.4;
				const halfAt = (f: number) => (S * 0.12 + S * 0.62 * f) * shut;
				// it reaches a little past the spot it lights, so that the round end lies on it
				const end = { x: from.x + cx * (len + S * 0.42 * ext), y: from.y + cy * (len + S * 0.42 * ext) };
				const run = (ms / 1000) * 1.5;
				haze.position.set(from.x + (cx * len) / 2, from.y + (cy * len) / 2);
				haze.rotation = ang;
				stretch(haze, len * 1.35, S * 2.1 * shut);
				haze.alpha = 0.3 * fade;
				cone.draw(from, end, S * 0.05, S * 0.74 * shut, run, 0.8 * fade, S * 3.4);
				core.draw(from, end, S * 0.03, S * 0.4 * shut, run * 1.7 + 0.4, 0.85 * fade, S * 2.6);
				// dust drifting slowly down the beam, swaying across it
				for (const m of motes) {
					m.a += m.sp * dt;
					if (m.a > 0.98) m.a -= 0.9;
					const f = m.a;
					const lat = (m.l + 0.12 * Math.sin(now / 700 + m.ph)) * halfAt(f) * 0.8;
					m.s.visible = f * len0 < len;
					m.s.position.set(from.x + cx * len * f - cy * lat, from.y + cy * len * f + cx * lat);
					sized(m.s, S * m.k * (1.2 + 0.8 * f));
					m.s.alpha = 0.55 * fade * smooth(clamp01((0.98 - f) / 0.15)) * (0.75 + 0.25 * Math.sin(now / 450 + m.ph));
				}
				// the pool of light it carries over the cards, and leaves on the spot; it closes with the shutter
				const gather = smooth(ext) * (0.55 + 0.45 * u);
				const tip = { x: from.x + cx * len, y: from.y + cy * len };
				pool.position.set(tip.x, tip.y);
				sized(pool, S * (2.2 - 0.5 * b) * (0.6 + 0.4 * gather));
				pool.alpha = 0.6 * gather * (1 - b);
				poolCore.position.set(tip.x, tip.y);
				sized(poolCore, S * 1.05 * (0.7 + 0.3 * gather));
				poolCore.alpha = 0.7 * gather * (1 - clamp01(b * 2));
			},
		};
	};

	// ── fjord: the rune lightning ─────────────────────────────────────────────
	const fjord = (from: Pt, to: Pt, flightMs: number, afterMs: number): Run => {
		const g = new Graphics();
		g.blendMode = 'add';
		root.addChild(g);
		const blooms = Array.from({ length: 4 }, () => {
			const s = sprite('fxGlow', true);
			s.tint = 0x7fd6ff;
			return s;
		});
		const headGlow = sprite('fxGlow', true);
		headGlow.tint = 0xc8f2ff;
		const strike = sprite('fxGlow', true);
		strike.tint = 0xd8f6ff;
		strike.visible = false;
		const dist = Math.hypot(to.x - from.x, to.y - from.y);
		// a flat arc: lightning leaps, it does not lob
		const ctrl = { x: (from.x + to.x) / 2, y: Math.min(from.y, to.y) - Math.max(0.5 * S, dist * 0.14) };
		const along = (a: number) => ({ x: quad(from.x, ctrl.x, to.x, a), y: quad(from.y, ctrl.y, to.y, a) });
		const NJ = 16;
		let jag: number[] = [];
		let forks: { a: number; dir: number; turns: number[] }[] = [];
		let ground: { ang: number; len: number; turns: number[] }[] = [];
		let rolledAt = -1e9;
		const roll = () => {
			jag = Array.from({ length: NJ + 1 }, (_, i) => (i === 0 || i === NJ ? 0 : rnd(-1, 1)));
			forks = [0, 1].map((k) => ({ a: rnd(0.25, 0.75), dir: k ? 1 : -1, turns: [rnd(-0.6, 0.6), rnd(-0.6, 0.6), rnd(-0.6, 0.6)] }));
			ground = Array.from({ length: 5 }, (_, k) => ({ ang: Math.PI + (k / 4) * Math.PI + rnd(-0.25, 0.25), len: S * rnd(0.45, 0.85), turns: [rnd(-0.7, 0.7), rnd(-0.7, 0.7), rnd(-0.7, 0.7)] }));
		};
		const pointAt = (i: number) => {
			const a = i / NJ;
			const q = along(a);
			const q2 = along(Math.min(1, a + 0.01));
			const q1 = along(Math.max(0, a - 0.01));
			const tl = Math.max(1e-3, Math.hypot(q2.x - q1.x, q2.y - q1.y));
			const off = jag[i] * S * 0.24 * Math.sin(Math.PI * a);
			return { x: q.x - ((q2.y - q1.y) / tl) * off, y: q.y + ((q2.x - q1.x) / tl) * off };
		};
		const line = (pts: Pt[], A: number, k = 1) => {
			if (pts.length < 2 || A <= 0) return;
			const path = () => {
				g.moveTo(pts[0].x, pts[0].y);
				for (let i = 1; i < pts.length; i++) g.lineTo(pts[i].x, pts[i].y);
			};
			path();
			g.stroke({ width: S * 0.15 * k, color: 0x3fb4ff, alpha: 0.26 * A, cap: 'round', join: 'round' });
			path();
			g.stroke({ width: S * 0.05 * k, color: 0xaeeaff, alpha: 0.85 * A, cap: 'round', join: 'round' });
			path();
			g.stroke({ width: S * 0.018 * k, color: 0xffffff, alpha: A, cap: 'round', join: 'round' });
		};
		const branch = (o: Pt, ang: number, len: number, turns: number[]) => {
			const pts = [o];
			let a = ang;
			let p = o;
			for (const t of turns) {
				a += t;
				p = { x: p.x + Math.cos(a) * (len / turns.length), y: p.y + Math.sin(a) * (len / turns.length) };
				pts.push(p);
			}
			return pts;
		};
		// on, nearly off, on … out: the way a strike flickers
		const FLICK = [1, 0.3, 0.95, 0.15, 0.8, 0.1, 0.5, 0.05];
		return {
			step: (ms, _dt, now) => {
				if (now - rolledAt > 45) {
					roll();
					rolledAt = now;
				}
				const u = clamp01(ms / flightMs);
				const lead = easeOut(u);
				const b = clamp01((ms - flightMs) / afterMs);
				const A = u < 1 ? 1 : FLICK[Math.min(FLICK.length - 1, Math.floor(b * FLICK.length))] * (1 - b * 0.4);
				g.clear();
				// the leader runs out to its head, the rest of the bolt follows
				const n = Math.floor(lead * NJ);
				const pts: Pt[] = [];
				for (let i = 0; i <= n; i++) pts.push(pointAt(i));
				const head = lead >= 1 ? to : along(lead);
				if (lead < 1) pts.push(head);
				line(pts, A);
				for (const f of forks) {
					if (lead < f.a) continue;
					const i = Math.round(f.a * NJ);
					const o = pointAt(i);
					const q2 = along(Math.min(1, f.a + 0.02));
					const q1 = along(Math.max(0, f.a - 0.02));
					const ang = Math.atan2(q2.y - q1.y, q2.x - q1.x) + f.dir * 0.75;
					line(branch(o, ang, S * 0.55, f.turns), A * 0.8, 0.6);
				}
				// on the cell: the strike splits into the ground for a moment
				if (u >= 1 && b < 0.45) {
					const gA = A * (1 - b / 0.45);
					for (const r of ground) line(branch(to, r.ang, r.len * (0.6 + 0.4 * easeOut(clamp01(b * 5))), r.turns), gA, 0.55);
				}
				blooms.forEach((s, k) => {
					const a = 0.15 + k * 0.25;
					s.visible = lead >= a;
					const q = along(a);
					s.position.set(q.x, q.y);
					sized(s, S * 1.0);
					s.alpha = 0.35 * A;
				});
				headGlow.visible = u < 1;
				headGlow.position.set(head.x, head.y);
				sized(headGlow, S * 1.4);
				headGlow.alpha = 0.9;
				if (u >= 1) {
					strike.visible = true;
					strike.position.set(to.x, to.y);
					sized(strike, S * (2.6 + 0.6 * b));
					strike.alpha = 0.9 * A * (1 - b);
				}
			},
		};
	};

	// ── 11-29 (user, Gallery / Fjord: the cast should not hit just one of the cards — it should hit the board's
	// centre, and the conversions start from there one by one) ───────────────────────────────────────────
	// The cast now lands on the middle of the board and leaves a HUB there for the whole reveal; as each card
	// starts to gather, the hub reaches out to it, so every conversion is visibly caused from the centre:
	//   gallery  a hovering lamp-light: a warm glow that breathes, dust motes circling slowly in it; to each
	//            card a soft beam of light opens out (narrow at the hub, the card's width at the card), with a
	//            pool of light on the card, then fades
	//   fjord    a rune storm-ball: a cold flickering core with short arcs crawling round it; to each card a
	//            jagged bolt leaps (re-jagging every 45 ms, two flickers) and flashes on the card
	type Link = { to: Pt; at: number; seed: number; pool: Sprite; beam?: LightBeam };
	type Mote = { a: number; r: number; sp: number; z: number };
	let hubRaf = 0;
	let hub: null | {
		at: number;
		end: number;
		c: Pt;
		g: Graphics;
		halo: Sprite;
		core: Sprite;
		/** gallery: the folds of light the lamp's glass keeps throwing round the spot */
		thrown: Sprite[];
		/** gallery: the gilt ring the lamp projects on the wall, turning slowly behind all of it */
		rosette?: Sprite;
		links: Link[];
		motes: Mote[];
		jag: { t: number; arcs: Pt[][]; bolts: Map<number, Pt[]> };
	} = null;
	const HUB_FADE = 0.45;
	const LINK_S = THEME === 'fjord' ? 0.34 : 0.75;
	const hubSprite = (key: string, add = false) => {
		const sp = new Sprite(tex(key) ?? Texture.EMPTY);
		sp.anchor.set(0.5);
		if (add) sp.blendMode = 'add';
		hubRoot.addChild(sp);
		return sp;
	};
	/** a jagged line from a to b: n segments, offsets across it up to `amp`, pinned at both ends */
	const jagLine = (a: Pt, b: Pt, n: number, amp: number): Pt[] => {
		const dx = b.x - a.x;
		const dy = b.y - a.y;
		const len = Math.max(1, Math.hypot(dx, dy));
		const nx = -dy / len;
		const ny = dx / len;
		const pts: Pt[] = [];
		for (let i = 0; i <= n; i++) {
			const u = i / n;
			const o = i === 0 || i === n ? 0 : rnd(-amp, amp) * Math.sin(Math.PI * u);
			pts.push({ x: a.x + dx * u + nx * o, y: a.y + dy * u + ny * o });
		}
		return pts;
	};
	const poly = (g: Graphics, pts: Pt[], width: number, color: number, alpha: number) => {
		if (pts.length < 2 || alpha <= 0.002) return;
		g.moveTo(pts[0].x, pts[0].y);
		for (let i = 1; i < pts.length; i++) g.lineTo(pts[i].x, pts[i].y);
		g.stroke({ width, color, alpha, cap: 'round', join: 'round' });
	};

	const endHub = (fast = false) => {
		if (!hub) return;
		if (fast) {
			cancelAnimationFrame(hubRaf);
			hubRoot.removeChildren().forEach((c) => c.destroy());
			hub = null;
			return;
		}
		hub.end = Math.min(hub.end, (performance.now() - hub.at) / 1000);
	};

	const startHub = (c: Pt) => {
		cancelAnimationFrame(hubRaf);
		hubRoot.removeChildren().forEach((ch) => ch.destroy());
		const halo = hubSprite('fxGlow', true);
		const g = new Graphics();
		hubRoot.addChild(g);
		const core = hubSprite('fxGlow', true);
		halo.tint = THEME === 'fjord' ? 0x5fb8ff : 0xffcf7a;
		core.tint = THEME === 'fjord' ? 0xdff6ff : 0xfff4d8;
		hub = {
			at: performance.now(),
			end: 15,
			c,
			g,
			halo,
			core,
			thrown: folds.map((texture, k) => {
				const s = new Sprite(texture);
				s.anchor.set(0.5);
				s.blendMode = 'add';
				s.tint = k ? 0xffd890 : 0xffc870;
				hubRoot.addChildAt(s, 0);
				return s;
			}),
			rosette: THEME === 'gallery' ? hubSprite('efkCircle', true) : undefined,
			links: [],
			motes: Array.from({ length: THEME === 'fjord' ? 0 : 12 }, () => ({
				a: rnd(0, Math.PI * 2),
				r: rnd(0.35, 0.95),
				sp: rnd(0.25, 0.6) * (Math.random() < 0.5 ? -1 : 1),
				z: rnd(0, 1),
			})),
			jag: { t: -1, arcs: [], bolts: new Map() },
		};
		if (hub.rosette) {
			hub.rosette.tint = 0xffd890;
			hubRoot.setChildIndex(hub.rosette, 0);
		}
		// the board answers the arrival: the frames swing on their hooks / the planks stomp
		waveBoard(THEME === 'fjord' ? 0.7 : 0.5);
		onstrike?.(c);
		const step = (now: number) => {
			const h = hub;
			if (!h) return;
			const t = (now - h.at) / 1000;
			const fade = t <= h.end ? 1 : 1 - clamp01((t - h.end) / HUB_FADE);
			if (fade <= 0) {
				hubRoot.removeChildren().forEach((ch) => ch.destroy());
				hub = null;
				return;
			}
			const grow = easeOutBack(clamp01(t / 0.35));
			h.g.clear();
			if (THEME === 'fjord') {
				// re-jag the crawling arcs and the live bolts every 45 ms
				const rejag = t - h.jag.t >= 0.045;
				if (rejag) {
					h.jag.t = t;
					const arcs: Pt[][] = [];
					const count = Math.random() < 0.3 ? 2 : 3;
					for (let k = 0; k < count; k++) {
						const a0 = rnd(0, Math.PI * 2);
						const r0 = S * rnd(0.18, 0.28);
						const r1 = S * rnd(0.45, 0.7) * grow;
						const a1 = a0 + rnd(-0.7, 0.7);
						const p0 = { x: h.c.x + Math.cos(a0) * r0, y: h.c.y + Math.sin(a0) * r0 };
						const p1 = { x: h.c.x + Math.cos(a1) * r1, y: h.c.y + Math.sin(a1) * r1 };
						arcs.push(jagLine(p0, p1, 5, S * 0.06));
					}
					h.jag.arcs = arcs;
				}
				const flick = 0.75 + 0.25 * Math.sin(t * 53) * Math.sin(t * 31);
				h.halo.position.set(h.c.x, h.c.y);
				sized(h.halo, S * 2.2 * grow * (0.95 + 0.08 * flick));
				h.halo.alpha = 0.42 * fade * flick;
				h.core.position.set(h.c.x, h.c.y);
				sized(h.core, S * 0.75 * grow * (0.9 + 0.15 * flick));
				h.core.alpha = 0.95 * fade;
				for (const arc of h.jag.arcs) {
					poly(h.g, arc, 7, 0x5fb8ff, 0.25 * fade);
					poly(h.g, arc, 2, 0xeafaff, 0.9 * fade * flick);
				}
				for (const l of h.links) {
					const lt = (now - l.at) / 1000;
					if (lt < 0 || lt >= LINK_S) {
						l.pool.visible = false;
						continue;
					}
					const reach = easeOut(clamp01(lt / 0.06));
					// two flickers: on, a dark frame, on again, then it dies
					const on = lt < 0.12 || (lt > 0.16 && lt < 0.26) ? 1 : 0.15;
					const life = 1 - clamp01((lt - 0.2) / (LINK_S - 0.2));
					if (rejag || !h.jag.bolts.has(l.seed)) {
						const end = { x: h.c.x + (l.to.x - h.c.x) * reach, y: h.c.y + (l.to.y - h.c.y) * reach };
						const len = Math.hypot(end.x - h.c.x, end.y - h.c.y);
						h.jag.bolts.set(l.seed, jagLine(h.c, end, Math.max(4, Math.round(len / (S * 0.28))), S * 0.14));
					}
					const bolt = h.jag.bolts.get(l.seed);
					if (!bolt) continue;
					poly(h.g, bolt, 10, 0x5fb8ff, 0.28 * on * life * fade);
					poly(h.g, bolt, 2.6, 0xf2fbff, 0.95 * on * life * fade);
					// a fork off the middle
					if (bolt.length > 4 && on > 0.5) {
						const m = bolt[Math.floor(bolt.length / 2)];
						const ang = Math.atan2(l.to.y - h.c.y, l.to.x - h.c.x) + (l.seed % 2 ? 0.8 : -0.8);
						const tip = { x: m.x + Math.cos(ang) * S * 0.45, y: m.y + Math.sin(ang) * S * 0.45 };
						poly(h.g, jagLine(m, tip, 3, S * 0.05), 1.6, 0xdff6ff, 0.7 * life * fade);
					}
					// the flash on the card
					l.pool.visible = reach >= 1;
					l.pool.position.set(l.to.x, l.to.y);
					sized(l.pool, S * (1.3 + 0.4 * clamp01(lt / 0.15)));
					l.pool.alpha = 0.7 * on * life * fade;
				}
			} else {
				// gallery: the lamp-light breathes; motes drift round it
				const breath = 0.5 + 0.5 * Math.sin(t * 2.4);
				h.halo.position.set(h.c.x, h.c.y);
				sized(h.halo, S * (2.3 + 0.25 * breath) * grow);
				h.halo.alpha = (0.32 + 0.1 * breath) * fade;
				h.core.position.set(h.c.x, h.c.y - S * 0.03 * Math.sin(t * 1.3));
				sized(h.core, S * (0.8 + 0.08 * breath) * grow);
				// bright as it lands; while the cards are opened one after another it steps back behind them
				h.core.alpha = (0.85 - 0.35 * smooth(clamp01((t - 0.9) / 0.8))) * fade;
				if (h.rosette) {
					h.rosette.position.set(h.c.x, h.c.y);
					h.rosette.rotation = -0.24 * t;
					sized(h.rosette, S * 3.1 * (0.55 + 0.45 * easeOut(clamp01(t / 0.55))));
					h.rosette.alpha = (0.42 - 0.2 * smooth(clamp01((t - 0.6) / 0.9))) * smooth(clamp01(t / 0.2)) * fade;
				}
				h.thrown.forEach((s, k) => {
					s.position.set(h.c.x, h.c.y);
					s.rotation = (k ? -0.42 : 0.3) * t + k * 2.1;
					sized(s, S * (k ? 2.2 : 2.9) * (0.96 + 0.05 * Math.sin(t * (k ? 1.7 : 1.1) + k)) * grow);
					s.alpha = (k ? 0.4 : 0.34) * smooth(clamp01((t - 0.25) / 0.6)) * (0.8 + 0.2 * Math.sin(t * 2.4 + k * 2)) * fade;
				});
				for (const l of h.links) {
					const lt = (now - l.at) / 1000;
					if (lt < 0 || lt >= LINK_S) {
						l.pool.visible = false;
						if (l.beam) l.beam.mesh.visible = false;
						continue;
					}
					const reach = easeOut(clamp01(lt / 0.22));
					const life = 1 - smooth(clamp01((lt - 0.4) / (LINK_S - 0.4)));
					const ex = h.c.x + (l.to.x - h.c.x) * reach;
					const ey = h.c.y + (l.to.y - h.c.y) * reach;
					const len = Math.max(1, Math.hypot(ex - h.c.x, ey - h.c.y));
					const nx = -(ey - h.c.y) / len;
					const ny = (ex - h.c.x) / len;
					const w0 = S * 0.06;
					const w1 = S * (0.08 + 0.3 * reach);
					// 12-25: the same light as the lamp's own beam, only smaller
					l.beam?.draw(h.c, { x: ex, y: ey }, w0, w1 * 1.15, lt * 1.8 + l.seed * 0.37, 0.95 * life * fade, S * 2.4);
					// dust caught in the beam
					for (let i = 0; i < 5; i++) {
						const u = ((lt * 0.35 + i / 5 + l.seed * 0.13) % 1) * reach;
						const off = Math.sin(l.seed * 3.1 + i * 2.3) * w1 * 0.6 * u;
						const dx = h.c.x + (l.to.x - h.c.x) * u + nx * off;
						const dy = h.c.y + (l.to.y - h.c.y) * u + ny * off;
						h.g.circle(dx, dy, 1.6).fill({ color: 0xfff1cf, alpha: 0.7 * life * fade });
					}
					l.pool.visible = reach > 0.6;
					l.pool.position.set(l.to.x, l.to.y);
					sized(l.pool, S * (0.9 + 0.5 * reach));
					l.pool.alpha = 0.45 * life * fade * clamp01((reach - 0.6) / 0.4);
				}
				for (const m of h.motes) {
					m.a += m.sp * 0.016;
					const rr = S * m.r * grow;
					const x = h.c.x + Math.cos(m.a) * rr;
					const y = h.c.y + Math.sin(m.a) * rr * 0.6 - S * 0.1 * Math.sin(t * 0.7 + m.z * 6);
					h.g.circle(x, y, 1.2 + 1.2 * m.z).fill({ color: 0xfff1cf, alpha: (0.35 + 0.4 * m.z) * fade * (0.6 + 0.4 * Math.sin(t * 3 + m.z * 9)) });
				}
			}
			hubRaf = requestAnimationFrame(step);
		};
		hubRaf = requestAnimationFrame(step);
	};

	let linkSeed = 0;
	const linkTo = (reel: number, row: number, size: number) => {
		const h = hub;
		if (!h) return;
		const now = performance.now();
		// drop links that are long over, so the list stays short
		h.links = h.links.filter((l) => {
			const keep = (now - l.at) / 1000 < LINK_S + 0.1;
			if (!keep) {
				l.pool.destroy();
				l.beam?.destroy();
			}
			return keep;
		});
		const pool = hubSprite('fxGlow', true);
		pool.tint = THEME === 'fjord' ? 0xbfe8ff : 0xffe6b0;
		pool.visible = false;
		const cr = reel + (size - 1) / 2;
		const cw = row + (size - 1) / 2;
		linkSeed += 1;
		const beam = THEME === 'gallery' ? new LightBeam(0xffe6b4) : undefined;
		if (beam) hubRoot.addChildAt(beam.mesh, 0);
		h.links.push({ to: { x: (cr + 0.5) * S, y: (cw + 0.5) * S }, at: now, seed: linkSeed, pool, beam });
	};

	const LAUNCH_TINT = THEME === 'fjord' ? 0xd8f6ff : THEME === 'gallery' ? 0xfff2cc : 0xfff6d8;

	const fly = (centre: { reel: number; row: number }, seconds = FLIGHT) =>
		new Promise<void>((resolve) => {
			cancelAnimationFrame(raf);
			root.removeChildren().forEach((c) => c.destroy());
			const to = { x: (centre.reel + 0.5) * S, y: (centre.row + 0.5) * S };
			// where the prop was; a stale or missing point (no figure on screen) starts over the board's right edge
			const rel = context.stateGame.castRelease;
			const fresh = rel && performance.now() - rel.at < 1500;
			const p0 = fresh ? root.toLocal(new Point(rel.x, rel.y)) : { x: BOARD_DIMENSIONS.x * S + S * 0.8, y: -S * 0.6 };
			const from = { x: p0.x, y: p0.y };
			const dist = Math.hypot(to.x - from.x, to.y - from.y);
			const ctrl = { x: (from.x + to.x) / 2, y: Math.min(from.y, to.y) - Math.max(1.6 * S, dist * 0.35) };
			const at = (u: number) => ({ x: quad(from.x, ctrl.x, to.x, u), y: quad(from.y, ctrl.y, to.y, u) });

			const flightMs = featureScaled(seconds * 1000);
			const afterMs = featureScaled(AFTER * 1000);
			/** the lamp now, in board space; without a figure on screen, where it was released */
			const lamp = (): Pt => {
				if (!fresh || performance.now() - castLamp.at > 100) return from;
				const p = root.toLocal(new Point(castLamp.x, castLamp.y));
				return { x: p.x, y: p.y };
			};
			const run = THEME === 'gallery' ? gallery(lamp, to, flightMs, afterMs) : THEME === 'fjord' ? fjord(from, to, flightMs, afterMs) : spray(from, to, at, flightMs, afterMs);
			// the release flash at the prop, over everything
			const launch = sprite('fxGlow', true);
			// 11-28: its own sound as it leaves the prop (Lumina: the can's spray hiss / the rune lightning's crack)
			if (THEME !== 'gallery') context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_theme_cast' });
			// 12-25: the strike is a beat of the music (bookEventHandlerMap wildTransfer): booked on the audio clock now,
			// not played on whichever frame sees the light arrive
			context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_cast_impact', delay: flightMs / 1000 });
			launch.tint = LAUNCH_TINT;

			const start = performance.now();
			let last = start;
			let landed = false;
			const step = (now: number) => {
				const ms = now - start;
				const dt = Math.min(0.05, (now - last) / 1000);
				last = now;
				const l = clamp01(ms / featureScaled(220));
				const source = THEME === 'gallery' ? lamp() : from;
				launch.position.set(source.x, source.y);
				sized(launch, S * (0.9 + 0.8 * l));
				launch.alpha = 0.85 * (1 - l);
				run.step(ms, dt, now);
				if (ms >= flightMs && !landed) {
					landed = true;
					if (THEME !== 'spray') startHub(to);
					resolve();
				}
				if (ms < flightMs + afterMs) raf = requestAnimationFrame(step);
				else root.removeChildren().forEach((c) => c.destroy());
			};
			raf = requestAnimationFrame(step);
			// never hold the round up if frames stop (a hidden tab)
			void waitForTimeout(flightMs + 50).then(() => {
				if (!landed) {
					landed = true;
					resolve();
				}
			});
		});

	context.eventEmitter.subscribeOnMount({
		wildTransferCast: ({ centre, flight }) => fly(centre, flight),
		wildTransferLink: ({ reel, row, size }) => linkTo(reel, row, size),
		wildTransferHubEnd: () => endHub(),
		wildTransferClear: () => {
			cancelAnimationFrame(raf);
			root.removeChildren().forEach((c) => c.destroy());
			endHub(true);
		},
	});
</script>
