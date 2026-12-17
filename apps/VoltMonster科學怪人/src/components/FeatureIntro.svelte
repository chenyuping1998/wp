<script lang="ts">
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import { CanvasTextMetrics, TextStyle } from 'pixi.js';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { MainContainer } from 'components-layout';

	import { GAME_FONT, GAME_FONT_WEIGHT, BODY_FONT } from '../game/fonts';
	import { getContext } from '../game/context';
	import config from '../game/config';
	import { getSymbolInfo } from '../game/utils';
	import { SYMBOL_SIZE } from '../game/constants';
	import { SCARAB_LAYOUT, scarabSector } from '../game/scarabLayout';
	import SymbolMeshWin from './SymbolMeshWin.svelte';

	// The three-panel feature card shown once loading reaches 100%.
	//
	// The middle slot is the headline and it is the Volt Meter, not the trigger:
	// the climbing multiplier is the thing a player of another lines game would not
	// already know. The trigger sits left because it is the familiar half, and the
	// Tesla Wheel sits right because its max is the figure players scan for last.
	//
	// Copy is English-only, matching this app's loading tips. TripleWitching
	// localises its equivalent card through game/i18nText; GoBananas has never
	// localised its loading copy, and half-localising it would be worse than
	// either end. Every string avoids the social restricted list by hand —
	// design/check_social_words only scans literal markup, and everything here
	// lives in the script block where it cannot see it.

	const context = getContext();
	const props: { ondone?: () => void } = $props();

	// VOLT_ART_REQUIREMENTS §0.3: slate, copper and electric cyan.
	const GOLD = 0xf5c518;
	const TURQ = 0x4ff0c8;
	const SAND = 0xc47a3a;
	const CARMINE = 0xc8443a;
	const PANEL_INK = 0x1b2430;
	const CELL_OFF = 0x1b4651;
	const BODY_FILL = 0xe6f2f1;

	const layout = $derived(context.stateLayoutDerived.mainLayout());

	// Three columns need width. On portrait and square boxes they are too narrow
	// to hold a sentence, so the panels stack into rows and the art moves beside
	// the text instead of above it.
	const stacked = $derived(layout.width / layout.height < 1.2);

	const AREA = $derived(
		stacked
			? { top: layout.height * 0.27, bottom: layout.height * 0.86, left: layout.width * 0.07, right: layout.width * 0.93 }
			: { top: layout.height * 0.225, bottom: layout.height * 0.885, left: layout.width * 0.15, right: layout.width * 0.85 },
	);

	// ── illustrations ─────────────────────────────────────────────────────────

	/** 5x5 grid with four cells lit — the Scatter count that opens the feature. */
	const drawScatterGrid = (g: PixiGraphics, w: number, h: number) => {
		g.clear();
		const cell = Math.min(w / 6.2, h / 6.2);
		const gap = cell * 0.16;
		const span = 5 * (cell + gap) - gap;
		const x0 = (w - span) / 2;
		const y0 = (h - span) / 2;
		// which cells hold a Scatter — spread out, never adjacent, because that is
		// how they actually land and a clustered four reads as a cluster mechanic
		const lit = new Set(['0,1', '1,3', '3,0', '4,2']);
		for (let c = 0; c < 5; c++) {
			for (let r = 0; r < 5; r++) {
				const x = x0 + c * (cell + gap);
				const y = y0 + r * (cell + gap);
				const on = lit.has(`${c},${r}`);
				g.roundRect(x, y, cell, cell, cell * 0.16);
				g.fill({ color: on ? GOLD : CELL_OFF, alpha: on ? 0.85 : 0.6 });
				g.roundRect(x, y, cell, cell, cell * 0.16);
				g.stroke({ width: 1.5, color: on ? GOLD : SAND, alpha: on ? 0.95 : 0.35 });
			}
		}
	};

	// Illustrated Volt hardware: design/source/volt_delivery.
	/** The Volt Meter: a half arch of seven tiles on a plate, the top tile lit. */
	const drawArch = (g: PixiGraphics, w: number, h: number) => {
		g.clear();
		const cx = w * 0.5;
		const cy = h * 0.9;
		const rOut = Math.min(w * 0.46, h * 0.8);
		const rIn = rOut * 0.69;
		const n = 7;
		const step = Math.PI / n;
		for (let i = 0; i < n; i++) {
			const a0 = Math.PI - i * step - 0.02;
			const a1 = Math.PI - (i + 1) * step + 0.02;
			const lit = i === 3;
			g.moveTo(cx + Math.cos(a0) * rOut, cy - Math.sin(a0) * rOut);
			g.arc(cx, cy, rOut, -a0, -a1, false);
			g.lineTo(cx + Math.cos(a1) * rIn, cy - Math.sin(a1) * rIn);
			g.arc(cx, cy, rIn, -a1, -a0, true);
			g.closePath();
			g.fill({ color: lit ? TURQ : CELL_OFF, alpha: 0.92 });
		}
		g.arc(cx, cy, rOut, Math.PI, 0);
		g.stroke({ width: 2, color: SAND, alpha: 0.7 });
		g.circle(cx, cy, rIn * 0.78);
		g.fill({ color: PANEL_INK, alpha: 1 });
		g.circle(cx, cy, rIn * 0.78);
		g.stroke({ width: 2.5, color: TURQ, alpha: 0.9 });
		// the fixed pointer over the lit tile
		g.moveTo(cx, cy - rOut + 2);
		g.lineTo(cx - rOut * 0.08, cy - rOut - rOut * 0.16);
		g.lineTo(cx + rOut * 0.08, cy - rOut - rOut * 0.16);
		g.closePath();
		g.fill({ color: CARMINE, alpha: 0.95 });
	};

	/** The Tesla Wheel: twelve wedges, LEVEL UP on top, the needle from the hub. */
	const drawSun = (g: PixiGraphics, w: number, h: number) => {
		g.clear();
		const cx = w * 0.5;
		const cy = h * 0.52;
		const r = Math.min(w, h) * 0.4;
		const seg = (Math.PI * 2) / 12;
		for (let i = 0; i < 12; i++) {
			const a0 = -Math.PI / 2 + (i - 0.5) * seg;
			g.moveTo(cx, cy);
			g.arc(cx, cy, r, a0, a0 + seg);
			g.closePath();
			g.fill({ color: i === 0 ? TURQ : i === 6 ? GOLD : i % 2 ? PANEL_INK : CELL_OFF, alpha: 0.92 });
		}
		g.circle(cx, cy, r * 1.06);
		g.stroke({ width: 3, color: GOLD, alpha: 0.85 });
		const na = -Math.PI / 2 + seg * 0.15;
		g.moveTo(cx + Math.cos(na) * r * 0.78, cy + Math.sin(na) * r * 0.78);
		g.lineTo(cx + Math.cos(na + Math.PI / 2) * r * 0.07, cy + Math.sin(na + Math.PI / 2) * r * 0.07);
		g.lineTo(cx + Math.cos(na - Math.PI / 2) * r * 0.07, cy + Math.sin(na - Math.PI / 2) * r * 0.07);
		g.closePath();
		g.fill({ color: CARMINE, alpha: 0.95 });
		g.circle(cx, cy, r * 0.14);
		g.fill({ color: GOLD, alpha: 1 });
	};

	type Panel = {
		accent: number;
		title: string;
		body: string;
		figure: string;
		art: (g: PixiGraphics, w: number, h: number) => void;
		/** square symbol art, centred in the slot */
		symbolKey?: string;
		/** 1:5 panel art, sized off the slot height and pushed to the left of it */
		panelKey?: string;
		hero?: boolean;
	};

	// Bodies are one short sentence each — the copy is a caption for the art,
	// not the rules screen, which is one tap away and carries the full wording.
	const cfg = config as unknown as {
		scatterSpins?: Record<string, number>;
		fgWheelValues: number[];
		rouletteSegments: Record<number, (number | 'UP')[]>;
	};
	const spins = Object.values(cfg.scatterSpins ?? { 3: 10, 4: 12, 5: 15 }).join(', ');
	const wheelTop = Math.max(...cfg.fgWheelValues);
	const sunTop = Math.max(
		...Object.values(cfg.rouletteSegments).flatMap((s) => s.filter((v): v is number => v !== 'UP')),
	);

	const panels: Panel[] = [
		{
			accent: SAND,
			title: 'FREE SPINS',
			body: `3 / 4 / 5 Scatters award ${spins} Free Spins.`,
			figure: '3-5',
			art: drawScatterGrid,
			symbolKey: 'gbS',
		},
		{
			accent: TURQ,
			title: 'VOLT METER',
			body: 'Winning free spins turn the meter. The highest multiplier stays.',
			figure: `${wheelTop}X`,
			art: drawArch,
			hero: true,
		},
		{
			accent: GOLD,
			title: 'TESLA WHEEL',
			body: 'May appear after a base round. LEVEL UP reaches four tiers.',
			figure: `${sunTop.toLocaleString()}X`,
			art: drawSun,
		},
	];

	// ── the reveal (timed off the 2026-11-08 capture) ─────────────────────────
	// Three rolled scrolls rise from below one after another, settle, then unroll
	// one after another; each card's art pops in last and the prompt follows.
	const STAGGER = 0;      // 2026-11-15 user: the three scrolls move together, not one after another
	const RISE_AT = 120;
	const RISE_MS = 340;
	const OPEN_AT = 900;
	const OPEN_MS = 420;
	const ART_DELAY = 260;
	const ART_MS = 320;
	const TOTAL = OPEN_AT + STAGGER * 2 + ART_DELAY + ART_MS + 90;
	let clock = $state(0);
	$effect(() => {
		if (!context.stateApp.loaded) return;
		const start = performance.now();
		// an interval, not rAF: it is time-based and must still finish in a hidden tab
		let done = false;
		const id = setInterval(() => {
			const now = performance.now() - start;
			if (now < TOTAL) {
				clock = now;
				return;
			}
			if (!done) {
				done = true;
				clock = TOTAL;
				props.ondone?.();
			}
			// the cards' loop. Written only while something moves, so the still
			// stretches between performances cost nothing.
			const next = now - TOTAL - LOOP_DELAY;
			if (next >= 0 && (isActive(next) || isActive(loop))) loop = next;
		}, 16);
		return () => clearInterval(id);
	});
	const clamp01 = (v: number) => Math.max(0, Math.min(1, v));

	// ── the cards perform together (2026-11-15: was one at a time; the user wants all three moving at once) ───────────────────────────────────────
	// After the reveal each card demonstrates its own feature, in turn, with long
	// still stretches between: only one thing on the page moves at any moment.
	//   Free Spins   the Scatter's real win (the same mesh acting as on the board)
	//   Volt Meter   the strip spins, stops, and the plate's multiplier CLIMBS
	//   Tesla Wheel  the needle spins and stops on LEVEL UP, the wheel goes up a level
	const LOOP_DELAY = 500;
	const LOOP_MS = 5600;   // all three perform at once (~2.2 s), then a still stretch
	const S_END = 1500;
	const SCARAB_AT = 60;
	const SCARAB_SPIN = 1300;
	const SCARAB_HOLD = 560;
	const SUN_AT = 60;
	const SUN_SPIN = 1400;
	const SUN_HOLD = 800;
	let loop = $state(-1);
	const isActive = (v: number) => {
		if (v < 0) return false;
		const ph = v % LOOP_MS;
		return ph <= S_END + 60 || (ph >= SCARAB_AT && ph <= SCARAB_AT + SCARAB_SPIN + SCARAB_HOLD) || (ph >= SUN_AT && ph <= SUN_AT + SUN_SPIN + SUN_HOLD);
	};
	const cycle = $derived(loop < 0 ? -1 : Math.floor(loop / LOOP_MS));
	const phase = $derived(loop < 0 ? -1 : loop % LOOP_MS);
	const scatterActing = $derived(phase >= 0 && phase < S_END);
	const scatterInfo = getSymbolInfo({ rawSymbol: { name: 'S' } as never, state: 'win' });
	// A new arc path each frame, contained inside the plasma globe silhouette.
	const drawPlasma = (g: PixiGraphics, u: number) => {
		g.clear();
		const t = phase / 1000;
		for (let branch = 0; branch < 3; branch++) {
			const angle = t * 2.3 + branch * Math.PI * 2 / 3;
			const points = [0, -u * 0.05];
			for (let j = 1; j <= 7; j++) {
				const radius = u * 0.29 * j / 7;
				const wobble = Math.sin(t * 35 + branch * 4 + j * 2.7) * u * 0.023;
				points.push(Math.cos(angle) * radius - Math.sin(angle) * wobble, -u * 0.05 + Math.sin(angle) * radius + Math.cos(angle) * wobble);
			}
			g.poly(points, false).stroke({ width: Math.max(1, u * 0.009), color: 0x70ffef, alpha: 0.65 });
			g.poly(points, false).stroke({ width: Math.max(.6, u * 0.003), color: 0xf0ffff, alpha: 0.95 });
		}
	};

	// a spring back to 1 after `at`: 1 -> peak -> 1 over `ms`
	const popAt = (ph: number, at: number, ms: number, peak: number) => {
		const u = (ph - at) / ms;
		return u < 0 || u > 1 ? 1 : 1 + (peak - 1) * Math.sin(u * Math.PI);
	};

	// Scarab Wheel: fixed strip, each cycle lands on the next rung of the climb
	const scarabMultiplierColor = (v: number) => (v >= 32 ? 0x4ff0c8 : v >= 12 ? 0xffb199 : v >= 6 ? 0xf5c518 : 0xf3fafb);
	const STRIP = [4, 32, 2, 10, 16, 6, 12, 8, 14];
	const CLIMB = [2, 6, 16, 32];
	const mod = (a: number, n: number) => ((a % n) + n) % n;
	const stripEnd = (n: number) => STRIP.indexOf(CLIMB[mod(n, CLIMB.length)]) + n * 18;
	const scarab = $derived.by(() => {
		const n = Math.max(cycle, 0);
		const k = mod(n, CLIMB.length);
		const landAt = SCARAB_AT + SCARAB_SPIN;
		const landed = phase >= landAt;
		const spin = phase < SCARAB_AT ? 0 : clamp01((phase - SCARAB_AT) / SCARAB_SPIN);
		// before the very first spin nothing has moved: rest on the start of the climb
		const pos = cycle < 0 ? stripEnd(-1) : stripEnd(n - 1) + (stripEnd(n) - stripEnd(n - 1)) * outCubic(spin);
		const lit = landed ? clamp01(1 - (phase - landAt) / SCARAB_HOLD) : 0;
		return { pos, lit, shown: landed ? CLIMB[k] : k === 0 ? 1 : CLIMB[k - 1], pop: cycle < 0 ? 1 : popAt(phase, landAt, 300, 1.4) };
	});
	const scarabLook = (a: { w: number; h: number }) => {
		const W = Math.min(a.w, a.h / 0.79);
		const archH = W * 0.5375;
		const top = -(archH + W * 0.25) / 2;
		// the wheel is laid out in board widths: the arch is 0.864 of one
		const B = W / 0.864;
		const cx = 0;
		const cy = top + archH;
		const step = Math.PI / SCARAB_LAYOUT.visibleSegments;
		const centre = Math.round(scarab.pos);
		const tiles = [-4, -3, -2, -1, 0, 1, 2, 3, 4].flatMap((j) => {
			const idx = centre + j;
			const angle = Math.PI / 2 - (idx - scarab.pos) * step;
			const points = scarabSector(angle, B, cx, cy);
			if (!points.length) return [];
			const value = STRIP[mod(idx, STRIP.length)];
			const r = B * SCARAB_LAYOUT.labelRadius;
			return [{ idx, points, value, x: cx + Math.cos(angle) * r, y: cy - Math.sin(angle) * r, rot: Math.PI / 2 - angle, result: j === 0 }];
		});
		return { W, archH, top, B, cx, cy, tiles };
	};
	const drawTiles = (g: PixiGraphics, a: { w: number; h: number }) => {
		g.clear();
		const look = scarabLook(a);
		for (const tile of look.tiles) {
			g.poly(tile.points);
			g.fill({ color: tile.value >= 32 ? 0x8b2b26 : tile.value >= 12 ? 0x7a5c12 : 0x24323f });
			if (tile.result && scarab.lit > 0) {
				g.poly(tile.points);
				g.fill({ color: 0x4ff0c8, alpha: scarab.lit * 0.45 });
			}
			g.poly(tile.points);
			g.stroke({ color: 0x081c21, width: Math.max(1, look.B * 0.004), alpha: 0.85 });
		}
	};

	// Sun Wheel: lands on LEVEL UP three times, then on the top prize
	const SUN_LEVELS = 4;
	const needleEnd = (n: number) => (n < 0 ? 0.38 : mod(n, SUN_LEVELS) === SUN_LEVELS - 1 ? Math.PI : 0);
	const sun = $derived.by(() => {
		const n = Math.max(cycle, 0);
		const k = mod(n, SUN_LEVELS);
		const landAt = SUN_AT + SUN_SPIN;
		const landed = phase >= landAt;
		const spin = phase < SUN_AT ? 0 : clamp01((phase - SUN_AT) / SUN_SPIN);
		const from = cycle <= 0 ? (cycle < 0 ? 0.38 : needleEnd(-1)) : needleEnd(n - 1);
		const to = needleEnd(n);
		// always forward, at least two full turns
		const travel = mod(to - from, Math.PI * 2) + Math.PI * 4;
		const levelledUp = landed && k < SUN_LEVELS - 1;
		const u = landed ? (phase - landAt) / SUN_HOLD : -1;
		return {
			rot: cycle < 0 ? 0.38 : from + travel * outCubic(spin),
			level: levelledUp ? k + 2 : k + 1,
			discPop: levelledUp ? popAt(phase, landAt, 320, 1.08) : 1,
			banner: levelledUp && u <= 1 ? { alpha: u < 0.7 ? 1 : (1 - u) / 0.3, scale: 0.7 + 0.3 * outBack(clamp01(u / 0.3)) } : null,
			figure: landed && k === SUN_LEVELS - 1 ? popAt(phase, landAt, 340, 1.22) : 1,
		};
	});
	const outCubic = (v: number) => 1 - Math.pow(1 - v, 3);
	// overshoots by ~10 % and settles: the scroll lands, the art punches in
	const outBack = (v: number) => 1 + 2.70158 * Math.pow(v - 1, 3) + 1.70158 * Math.pow(v - 1, 2);
	const reveal = (i: number, t: number) => {
		const rise = clamp01((t - RISE_AT - i * STAGGER) / RISE_MS);
		const open = clamp01((t - OPEN_AT - i * STAGGER) / OPEN_MS);
		const art = clamp01((t - OPEN_AT - i * STAGGER - ART_DELAY) / ART_MS);
		return {
			// how far below its place the rolled scroll still is, 1 = off screen
			below: rise <= 0 ? 1 : 1 - outBack(rise),
			shown: rise > 0,
			open: outCubic(open),
			title: clamp01((open - 0.45) / 0.3),
			text: clamp01((open - 0.7) / 0.3),
			artAlpha: clamp01(art / 0.25),
			artScale: art <= 0 ? 1.4 : 1.4 - 0.4 * outBack(art),
		};
	};
	const reveals = $derived(panels.map((_, i) => reveal(i, clock)));

	// ── geometry ──────────────────────────────────────────────────────────────
	const boxes = $derived.by(() => {
		const areaW = AREA.right - AREA.left;
		const areaH = AREA.bottom - AREA.top;
		if (stacked) {
			const gap = areaH * 0.04;
			const h = (areaH - gap * 2) / 3;
			return panels.map((_, i) => ({ x: AREA.left, y: AREA.top + i * (h + gap), w: areaW, h }));
		}
		// all three the same size (the meter card used to stand taller)
		const gap = areaW * 0.07;
		const w = (areaW - gap * 2) / 3;
		return panels.map((_, i) => ({ x: AREA.left + i * (w + gap), y: AREA.top, w, h: areaH }));
	});

	const rodH = (box: { w: number; h: number }) => Math.min(box.w * 0.2, box.h * 0.16);
	// where the rods are right now: centred together, then apart as it unrolls
	const scroll = (i: number) => {
		const box = boxes[i];
		const r = reveals[i];
		const h = rodH(box);
		const cy = box.y + box.h / 2 + r.below * (layout.height - box.y - box.h / 2 + h * 2);
		const half = h * 0.42 + (box.h / 2 - h * 0.92) * r.open;
		return { cy, top: cy - half, bottom: cy + half, h, rodW: box.w * 1.16, cx: box.x + box.w / 2 };
	};

	// The unrolled cloth between the rods: dark, slightly ragged side edges (a
	// fixed wobble per row, so they do not crawl as it opens), accent lines inset.
	const drawPanelChrome = (g: PixiGraphics) => {
		g.clear();
		boxes.forEach((box, i) => {
			if (!reveals[i].shown || reveals[i].open <= 0) return;
			const s = scroll(i);
			const L = box.x;
			const R = box.x + box.w;
			const pts: number[] = [];
			const edge = (x: number, y0: number, y1: number, seed: number) => {
				const n = Math.max(2, Math.round(Math.abs(y1 - y0) / 16));
				for (let k = 0; k <= n; k++) {
					const y = y0 + ((y1 - y0) * k) / n;
					pts.push(x + 2.5 * Math.sin(Math.round(y / 16) * 2.3 + seed), y);
				}
			};
			edge(L, s.top, s.bottom, i * 1.7);
			edge(R, s.bottom, s.top, i * 2.9 + 1);
			g.poly(pts);
			g.fill({ color: PANEL_INK, alpha: 0.96 });
			g.poly(pts);
			g.stroke({ width: 2, color: 0x000000, alpha: 0.35 });
			const inset = box.w * 0.045;
			g.moveTo(L + inset, s.top + s.h * 0.5);
			g.lineTo(L + inset, s.bottom - s.h * 0.5);
			g.moveTo(R - inset, s.top + s.h * 0.5);
			g.lineTo(R - inset, s.bottom - s.h * 0.5);
			g.stroke({ width: 2, color: panels[i].accent, alpha: 0.55 });
		});
	};

	const titleSize = $derived(Math.round(stacked ? layout.width * 0.04 : layout.width * 0.0185));
	const bodySize = $derived(Math.round(stacked ? layout.width * 0.032 : layout.width * 0.0135));
	const figureSize = $derived(Math.round(layout.width * 0.028));

	// Wide: title, art, figure, body top to bottom, all centred, the same in all
	// three cards. Stacked: art beside the text.
	const slots = $derived(
		boxes.map((box) => {
			const rod = rodH(box);
			if (stacked) {
				const textX = box.x + box.w * 0.34;
				return {
					art: { x: box.x + box.w * 0.05, y: box.y + rod * 0.8, w: box.w * 0.26, h: box.h - rod * 1.6 },
					text: { x: textX, w: box.x + box.w * 0.95 - textX, titleY: box.y + rod * 0.95 },
					figureY: 0,
					bodyY: 0,
					centred: false,
				};
			}
			const titleY = box.y + rod * 0.98;
			const artY = titleY + titleSize * 1.4;
			const artH = box.h * 0.385;
			const figureY = artY + artH + box.h * 0.008;
			return {
				art: { x: box.x + box.w * 0.08, y: artY, w: box.w * 0.84, h: artH },
				text: { x: box.x + box.w * 0.09, w: box.w * 0.82, titleY },
				figureY,
				bodyY: figureY + figureSize * 1.2,
				centred: true,
			};
		}),
	);

	// each card's picture, in the art box's own units, centred on (0, 0)
	const artLayers = (i: number, a: { w: number; h: number }) => {
		const u = Math.min(a.w, a.h);
		if (i === 0) return [{ key: 'gbS', x: 0, y: 0, w: u, h: u, rot: 0, ax: 0.5, ay: 0.5 }];
		// the wheel as it stands in the game: disc, ring, needle, hub
		const d = u * 0.86 * sun.discPop;
		const needleH = u * 0.86 * 0.633;
		return [
			{ key: `mummySunDisc${sun.level}`, x: 0, y: 0, w: d, h: d, rot: 0, ax: 0.5, ay: 0.5 },
			{ key: 'mummySunRing', x: 0, y: 0, w: u, h: u, rot: 0, ax: 0.5, ay: 0.5 },
			{ key: 'mummySunNeedle', x: 0, y: 0, w: needleH * (280 / 760), h: needleH, rot: sun.rot, ax: 0.5, ay: 620 / 760 },
			{ key: 'mummySunHub', x: 0, y: 0, w: u * 0.232, h: u * 0.232, rot: 0, ax: 0.5, ay: 0.5 },
		];
	};

	// How far below the title the body starts, MEASURED rather than assumed.
	//
	// This was a constant number of title lines, and it was wrong twice in a row:
	// at two lines it wasted a line under the short titles, and at one line
	// "GROWING WILDS" — which fits one line in the wide centred panels but wraps
	// in the hero's narrower side-by-side column — printed the body straight
	// through its second line. There is no constant that is right for both, so
	// each panel now reserves exactly what its own title occupies at its own
	// column width.
	const titleHeights = $derived(
		panels.map((panel, i) => {
			const slot = slots[i];
			const measured = CanvasTextMetrics.measureText(
				panel.title,
				new TextStyle({
					fontFamily: GAME_FONT,
					fontSize: titleSize,
					fontWeight: GAME_FONT_WEIGHT,
					letterSpacing: 1,
					wordWrap: true,
					wordWrapWidth: slot.text.w,
					align: slot.centred ? 'center' : 'left',
				}),
			).height;
			// floor at one line, in case this measures before the display face loads
			const floor = titleSize * 1.2;
			return Math.max(measured, floor) + bodySize * 0.5;
		}),
	);
</script>

<MainContainer>
	<Graphics draw={drawPanelChrome} />

	{#each panels as panel, i (i)}
		{@const box = boxes[i]}
		{@const slot = slots[i]}
		{@const r = reveals[i]}
		{@const s = scroll(i)}
		{#if r.artAlpha > 0}
			<Container label={`Volt loading card ${i + 1}`} x={slot.art.x + slot.art.w / 2} y={slot.art.y + slot.art.h / 2} alpha={r.artAlpha} scale={r.artScale}>
				{#if i === 0 && scatterActing}
					{@const u = Math.min(slot.art.w, slot.art.h)}
					{#key cycle}
						<Container scale={u / (SYMBOL_SIZE * scatterInfo.sizeRatios.height)}>
							<SymbolMeshWin symbolInfo={scatterInfo} symbolName="S" showWinFrame={false} x={0} y={0} />
						</Container>
					{/key}
					<Graphics draw={(g: PixiGraphics) => drawPlasma(g, u)} />
				{:else if i === 1}
					{@const look = scarabLook(slot.art)}
					<Sprite key="mummyArch" x={0} y={look.top + look.archH / 2} width={look.W} height={look.archH} anchor={0.5} />
					<Graphics draw={(g: PixiGraphics) => drawTiles(g, slot.art)} />
					{#each look.tiles as tile (tile.idx)}
						<Text
							label={`Volt loading meter tile ${tile.idx}`}
							text={`${tile.value}X`}
							anchor={0.5}
							x={tile.x}
							y={tile.y}
							rotation={tile.rot}
							style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: look.B * SCARAB_LAYOUT.labelSize, fill: scarabMultiplierColor(tile.value), stroke: { color: 0x2a1600, width: 2 } }}
						/>
					{/each}
					<Sprite key="mummyPlate" x={look.cx} y={look.cy} width={look.W * 0.5} height={look.W * 0.5} anchor={0.5} />
					<Text
						label="Volt loading multiplier"
						text={`${scarab.shown}X`}
						anchor={0.5}
						x={look.cx}
						y={look.cy + look.B * SCARAB_LAYOUT.plateY}
						scale={scarab.pop}
						style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: look.B * SCARAB_LAYOUT.plateSize, fill: scarabMultiplierColor(scarab.shown), stroke: { color: 0x2a1600, width: 3 } }}
					/>
					<Sprite key="mummyPointer" x={look.cx} y={look.cy - look.B * 0.4 + look.B * 0.035} anchor={{ x: 0.5, y: 1 }} width={look.B * 0.075} height={look.B * 0.105} />
				{:else}
					{#each artLayers(i, slot.art) as l, n (n)}
							<Sprite label={`Volt loading ${l.key}`} key={l.key} x={l.x} y={l.y} width={l.w} height={l.h} rotation={l.rot} anchor={{ x: l.ax, y: l.ay }} />
					{/each}
					{#if i === 2 && sun.banner}
						{@const u = Math.min(slot.art.w, slot.art.h)}
						<Sprite key="mummyLevelUp" x={0} y={0} anchor={0.5} width={u * 1.05 * sun.banner.scale} height={u * 0.441 * sun.banner.scale} alpha={sun.banner.alpha} />
					{/if}
				{/if}
			</Container>
		{/if}

		<!-- Wide: the figure sits between the art and the body. Stacked (portrait,
		     square): on the title's own line, right-aligned in the text column. -->
		<Text
			text={panel.figure}
			alpha={r.text}
			scale={i === 2 ? sun.figure : 1}
			anchor={stacked ? { x: 1, y: 0 } : { x: 0.5, y: 0 }}
			x={stacked ? slot.text.x + slot.text.w : box.x + box.w / 2}
			y={stacked ? slot.text.titleY : slot.figureY}
			style={{
				fontFamily: GAME_FONT,
				fontSize: figureSize,
				fontWeight: GAME_FONT_WEIGHT,
				fill: panel.accent,
			}}
		/>

		<Text
			text={panel.title}
			alpha={r.title}
			anchor={{ x: slot.centred ? 0.5 : 0, y: 0 }}
			x={slot.centred ? box.x + box.w / 2 : slot.text.x}
			y={slot.text.titleY}
			style={{
				fontFamily: GAME_FONT,
				fontSize: titleSize,
				fontWeight: GAME_FONT_WEIGHT,
				letterSpacing: 1,
				fill: panel.accent,
				align: slot.centred ? 'center' : 'left',
				wordWrap: true,
				wordWrapWidth: slot.text.w,
			}}
		/>

		<Text
			text={panel.body}
			alpha={r.text}
			anchor={{ x: slot.centred ? 0.5 : 0, y: 0 }}
			x={slot.centred ? box.x + box.w / 2 : slot.text.x}
			y={stacked ? slot.text.titleY + titleHeights[i] : slot.bodyY}
			style={{
				fontFamily: BODY_FONT,
				fontSize: bodySize,
				fontWeight: '600',
				fill: BODY_FILL,
				align: slot.centred ? 'center' : 'left',
				wordWrap: true,
				wordWrapWidth: slot.text.w,
				lineHeight: bodySize * 1.42,
			}}
		/>

		{#if r.shown}
			<!-- the two rods, over everything in the card: cap, shaft, cap -->
			{#each ['top', 'bottom'] as side (side)}
				{@const y = side === 'top' ? s.top : s.bottom}
				<Sprite key="mummyIntroRodMid" anchor={0.5} x={s.cx} {y} width={s.rodW - s.h * 1.2} height={s.h * 0.5} />
				<Sprite key="mummyIntroRodCap" anchor={0.5} x={s.cx - s.rodW / 2 + s.h / 2} {y} width={s.h} height={s.h} />
				<Sprite key="mummyIntroRodCap" anchor={0.5} x={s.cx + s.rodW / 2 - s.h / 2} {y} width={s.h} height={s.h} />
			{/each}
		{/if}
	{/each}
</MainContainer>
