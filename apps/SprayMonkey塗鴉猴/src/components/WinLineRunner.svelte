<script lang="ts" module>
	type Point = { x: number; y: number };
	export type SprayHit = { from: Point; to: Point; start: number; at: number };
</script>

<script lang="ts">
	/**
	 * The paying line, sprayed (Spray Monkey only).
	 *
	 * 2026-12-19 rewrite (task: make the line more fun, but fine and not cartoonish — memory winline-style-finesse —
	 * and unlike any other game's line). The old line was a 10 px outlined stroke under a pink cone, a fat splat of
	 * lobes at every cell and a painted impact flipbook: read as a cartoon. Now it is a fine aerosol line:
	 *
	 *   the hand   the nozzle eases off each cell, travels, overshoots the next one a hair and settles back
	 *              (anticipation → move → overshoot → settle); the spray fans wide where the hand is slow and
	 *              tightens to a jet where it is fast, as a real can does
	 *   the line   a 2.4 px core with a thin wet highlight on top and a faint contact shadow under it; overspray
	 *              is a mist of sub-pixel dots either side, denser where the hand lingered
	 *   the cell   when the nozzle stops, a quick tapered tick is signed under the symbol (thick → thin, flicked
	 *              up at the end) and one drip runs down after it, late (follow-through), slowing as it goes
	 *   drying     the wet highlight fades first, then the whole mark fades out
	 *
	 * 2026-12-20 (user: make it read as ONE line of paint sprayed to the right): the can now sweeps the whole line in
 * one continuous pass — eased off at the first cell, steady through the middle, overshooting a hair at the last —
 * instead of stopping at every cell, and it SPRAYS: a jet of fine droplets leaves the nozzle along the direction of
 * travel and lands ahead of it, so the paint visibly flies rightward. The line itself got an aerosol edge (a faint
 * soft halo and a mid pass under the core) and a feathered leading tip where the paint is still arriving.
 *
 * 2026-12-20 (2): the user did not want the mint (blue) strokes — the tick signed under each cell and the
 * flourish beside the score are gone — and wants the line itself in colour: every pass of the paint (halo, body,
 * tip, mist, jet, drips) takes its colour from where it sits across the board, a warm spray-can run of pink →
 * orange → yellow → lime → violet (no blue), so the sweep changes cans as it travels right.
 *
 * No outline, no splat lobes, no flipbook, no stars: dots and thin strokes only (the impact atlas is no longer
	 * loaded). Jade Teahouse writes its ways in a gold brush and Swing Monkey in its own way; this is the only aerosol.
	 */
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';

	const props: { hits: SprayHit[]; progress: number; periodMs: number; connected: boolean; plate: Point; scoreAt: number } = $props();

	const CREAM = 0xffe6de;
	const SHADOW = 0x1b0d1f;
	const cell = SYMBOL_SIZE;
	/** the cans, left to right across the board (no blue) */
	const CANS = [0xff4c89, 0xff8a3d, 0xffd23f, 0x8ee05a, 0xb46cff];
	const RAINBOW = -1;
	const mix = (a: number, b: number, t: number) => {
		const ch = (s: number) => Math.round(((a >> s) & 255) + (((b >> s) & 255) - ((a >> s) & 255)) * t);
		return (ch(16) << 16) | (ch(8) << 8) | ch(0);
	};
	const colorAt = (x: number) => {
		const f = Math.min(1, Math.max(0, x / BOARD_SIZES.width)) * (CANS.length - 1);
		const k = Math.min(CANS.length - 2, Math.floor(f));
		return mix(CANS[k], CANS[k + 1], f - k);
	};
	const clamp = (p: number) => Math.min(1, Math.max(0, p));
	const ease = (p: number) => 1 - (1 - clamp(p)) ** 3;
	/** stable pseudo-random 0..1 */
	const hash = (n: number) => {
		const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
		return x - Math.floor(x);
	};

	function paintedPoint(hit: SprayHit, u: number): Point {
		return {
			x: hit.from.x + (hit.to.x - hit.from.x) * u,
			y: hit.from.y + (hit.to.y - hit.from.y) * u + cell * (.30 + .052 * Math.sin(u * Math.PI)),
		};
	}

	/**
	 * Where the nozzle is along one hop, 0..~1.04. A connected line is ONE sweep: only the first hop eases off and
	 * only the last eases in with a small overshoot; the hops between run at a steady speed so the can never stops.
	 */
	type Leg = { first: boolean; last: boolean };
	const SOLO: Leg = { first: true, last: true };
	function hand(u: number, leg: Leg = SOLO) {
		const s = clamp(u);
		let base: number;
		if (leg.first && leg.last) base = s * s * (3 - 2 * s);
		else if (leg.first) base = s * s * (2 - s); // from rest, leaves at the sweep's speed
		else if (leg.last) base = s * (1 + s - s * s); // arrives at the sweep's speed, comes to rest
		else base = s;
		const over = leg.last && s > .7 ? .04 * Math.sin(Math.PI * (s - .7) / .3) : 0;
		return base + over;
	}

	function line(g: PixiGraphics, hit: SprayHit, from: number, to: number, width: number, color: number, alpha: number, offset = 0) {
		if (to <= from || alpha <= 0.01) return;
		const n = Math.max(2, Math.ceil((to - from) * 12));
		if (color === RAINBOW) {
			// one short stroke per segment, each in the colour of where it sits
			let prev = paintedPoint(hit, from);
			for (let i = 1; i <= n; i++) {
				const p = paintedPoint(hit, from + (to - from) * i / n);
				g.moveTo(prev.x, prev.y + offset).lineTo(p.x, p.y + offset)
					.stroke({ width, color: colorAt((prev.x + p.x) / 2), alpha, cap: 'round' });
				prev = p;
			}
			return;
		}
		for (let i = 0; i <= n; i++) {
			const p = paintedPoint(hit, from + (to - from) * i / n);
			if (i === 0) g.moveTo(p.x, p.y + offset);
			else g.lineTo(p.x, p.y + offset);
		}
		g.stroke({ width, color, alpha, cap: 'round', join: 'round' });
	}

	/** the overspray: sub-pixel dots either side of the painted part, wider where the hand was slow */
	function mist(g: PixiGraphics, hit: SprayHit, seed: number, to: number, alpha: number) {
		if (to <= 0 || alpha <= 0.01) return;
		const count = Math.ceil(26 * to);
		for (let k = 0; k < count; k++) {
			const s = (k + hash(seed + k)) / 26;
			if (s > to) break;
			// the hand is slowest at both ends of a hop
			const slow = 1 - Math.sin(Math.PI * clamp(s));
			const spread = 2.6 + 4.2 * slow;
			const p = paintedPoint(hit, s);
			const side = (hash(seed * 3 + k * 7) - .5) * 2;
			const r = .55 + .7 * hash(seed * 5 + k);
			g.circle(p.x + side * .25 * spread, p.y + side * spread, r).fill({ color: k % 5 ? colorAt(p.x) : CREAM, alpha: alpha * (.32 + .3 * hash(seed + k * 13)) });
		}
	}

	/** the can at work: a fan of fine dots ahead of the nozzle, wide when slow, a jet when fast */
	function nozzle(g: PixiGraphics, hit: SprayHit, u: number, clock: number, alpha: number, leg: Leg = SOLO) {
		const e = hand(u, leg);
		const head = paintedPoint(hit, e);
		const ahead = paintedPoint(hit, Math.min(1.1, e + .04));
		const dir = Math.atan2(ahead.y - head.y, ahead.x - head.x);
		const speed = Math.abs(hand(u + .02, leg) - hand(u - .02, leg)) / .04;
		const fan = .16 + .5 * (1 - clamp(speed / 1.4));
		const flicker = Math.floor(clock / 34);
		for (let i = 0; i < 16; i++) {
			const a = dir + (hash(flicker * 31 + i) - .5) * 2 * fan;
			const d = 2 + 11 * hash(flicker * 17 + i * 3);
			g.circle(head.x + Math.cos(a) * d, head.y + Math.sin(a) * d, .5 + .6 * hash(i + flicker)).fill({ color: colorAt(head.x), alpha: alpha * (.5 - d / 30) });
		}
		g.circle(head.x, head.y, 1.6).fill({ color: CREAM, alpha: alpha * .95 });
	}

	/** one drip: starts late, runs down fast, slows, a bead at its foot */
	function drip(g: PixiGraphics, x: number, y: number, age: number, alpha: number, reach: number) {
		const t = age - 120;
		if (t <= 0) return;
		const len = reach * (1 - Math.exp(-t / 300)) + .0025 * t;
		const foot = Math.min(BOARD_SIZES.height - 3, y + len);
		const c = colorAt(x);
		g.moveTo(x, y).lineTo(x + .3, foot).stroke({ width: 1.6, color: c, alpha: alpha * .9, cap: 'round' });
		g.circle(x + .3, foot, 1.75).fill({ color: c, alpha: alpha * .95 });
		g.circle(x - .2, foot - .6, .6).fill({ color: CREAM, alpha: alpha * .7 * Math.exp(-t / 500) });
	}

	function draw(g: PixiGraphics) {
		const { hits, progress, connected } = props;
		const lastAt = hits[hits.length - 1].at;
		const clock = progress * props.periodMs;
		const out = 1 - ease((progress - .76) / .24);
		// which hop of the sweep each hit is (cells sharing a reel are drawn from the same previous cell)
		const firstAt = hits[0].at;
		const legOf = (i: number): Leg => (connected ? { first: hits[i].at === firstAt, last: hits[i].at === lastAt } : SOLO);
		/** the nozzle of hit i at a progress value, or null outside its hop */
		const headAt = (i: number, pr: number): { p: Point; dir: number } | null => {
			const hit = hits[i];
			if (pr < hit.start || pr > hit.at) return null;
			const u = clamp((pr - hit.start) / (hit.at - hit.start));
			const e = hand(u, legOf(i));
			const p = paintedPoint(hit, e);
			const q = paintedPoint(hit, e + .03);
			return { p, dir: Math.atan2(q.y - p.y, q.x - p.x) };
		};
		/**
		 * The spray itself: droplets leave the nozzle every 9 ms along the direction of travel (a narrow cone,
		 * right-leaning), fly ahead of it with drag and fade as they land. Each droplet is drawn as a short streak along
		 * its velocity, so the jet reads as paint in flight rather than a cloud around a point.
		 */
		const jet = (g: PixiGraphics, i: number, now: number, alpha: number) => {
			const EMIT = 9, LIFE = 150;
			const step = Math.floor(now / EMIT);
			for (let k = 0; k * EMIT < LIFE; k++) {
				const born = (step - k) * EMIT;
				const a = now - born;
				const head = headAt(i, born / props.periodMs);
				if (!head) continue;
				for (let j = 0; j < 3; j++) {
					const seed = (step - k) * 7 + j;
					const ang = head.dir + (hash(seed) - .5) * .5 - .04;
					const v = .2 + .22 * hash(seed * 3 + 1); // px per ms
					const d = v * 70 * (1 - Math.exp(-a / 70)); // drag
					const x = head.p.x + Math.cos(ang) * d, y = head.p.y + Math.sin(ang) * d + .00004 * a * a;
					const tail = Math.min(d, v * 7 * Math.exp(-a / 70));
					const fade = alpha * (1 - a / LIFE) * (.45 + .4 * hash(seed * 5));
					if (fade <= .01) continue;
					g.moveTo(x - Math.cos(ang) * tail, y - Math.sin(ang) * tail).lineTo(x, y)
						.stroke({ width: .7 + .6 * hash(seed * 11), color: j === 2 ? CREAM : colorAt(x), alpha: fade, cap: 'round' });
				}
			}
		};
		for (const [i, hit] of hits.entries()) {
			if (progress < hit.start) continue;
			const age = (progress - hit.at) * props.periodMs;
			const u = clamp((progress - hit.start) / (hit.at - hit.start));
			// wet → dry: the highlight goes first
			const dry = clamp(age / 650);
			const leg = legOf(i);
			const reachedLeg = Math.min(1, hand(u, leg));
			if (reachedLeg > 0) {
				// the paint still arriving: the last stretch behind the nozzle is thinner and lighter
				const tip = age < 0 ? Math.min(reachedLeg, .07) : 0;
				const body = reachedLeg - tip;
				line(g, hit, 0, reachedLeg, 8, RAINBOW, out * .07 * (1 - .4 * dry));
				line(g, hit, 0, reachedLeg, 3.4, SHADOW, out * .22, 1.4);
				line(g, hit, 0, reachedLeg, 4.4, RAINBOW, out * .3);
				line(g, hit, 0, body, 2.4, RAINBOW, out * .95);
				if (tip > 0) line(g, hit, body, reachedLeg, 1.3, RAINBOW, out * .7);
				line(g, hit, .04, Math.max(.04, body - .02), .9, CREAM, out * .75 * (1 - dry), -.8);
				mist(g, hit, i * 101, reachedLeg, out * (1 - .5 * dry));
			}
			if (age < 0) {
				jet(g, i, clock, out * clamp(u * 6));
				nozzle(g, hit, u, clock, out * clamp(u * 6), leg);
				continue;
			}
			const at = paintedPoint(hit, 1);
			const hero = hit.at === lastAt && (connected || hits.length <= 3);
			// a puff of fine overspray where the hand stopped, settling
			const puff = clamp(age / 260);
			if (puff < 1) {
				for (let k = 0; k < (hero ? 14 : 9); k++) {
					const a = hash(i * 41 + k) * Math.PI * 2;
					const d = (3 + 9 * hash(i * 7 + k * 3)) * (.4 + .6 * ease(puff));
					g.circle(at.x + Math.cos(a) * d, at.y + Math.sin(a) * d * .6 + 3 * puff, .7).fill({ color: k % 4 ? colorAt(at.x) : CREAM, alpha: out * .55 * (1 - puff) });
				}
			}
			drip(g, at.x + (hash(i * 3) - .5) * cell * .16, at.y + 2, age, out, hero ? 13 : 9);
			if (hero) drip(g, at.x + cell * .14, at.y + 4, age - 90, out, 8);
		}
	}
</script>

<Graphics label="sprayJet" {draw} />
