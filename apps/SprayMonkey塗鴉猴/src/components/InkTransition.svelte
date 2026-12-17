<script lang="ts">
	/**
	 * The way back from the free games (2026-11-27, user: take Ink Studio's transitions, improve them, put
	 * them in). Ink Studio (wp/library/ink-studio, MIT — src/webgl/transition-presets.mjs) mixes two images
	 * with a GLSL stage; ours is cut from the same ideas but drawn with plain pixi sprites, masks and
	 * Graphics (so it runs on WebGL and WebGPU alike), with the game's own matter on the moving edge:
	 *
	 *   spray    POSTER TEAR (from `strip-pull-apart`): the old screen is a wall of pasted posters; nine
	 *            bands are ripped off one after another, alternating left and right, accelerating like a
	 *            pull, each lifting a little and tilting as it goes, a torn white paper edge on its
	 *            trailing side and its shadow on the wall
	 *   gallery  THE CLOCK (from `clock-wipe`): a gilt clock hand sweeps once round from twelve, TICKING —
	 *            twelve eased steps, not a smooth wipe — and the new scene is behind it, warm light coming
	 *            up as it goes; a brass cap at the pivot
	 *   fjord    INK SOAK (from `ink-soak`): blots of the saga's ink spread over the old screen until it is
	 *            all ink, then the new scene seeps through the ink from the same blots, each opening with a
	 *            dark wet rim
	 *
	 * Order of play: freeze the old frame on top of everything → `onblack` straight away (the caller swaps the
	 * game underneath, unseen) → after HOLD the new scene is captured once (gallery/fjord reveal that still
	 * image; spray tears the old one away over the live scene) → reveal → unmount. Timers back up the frame
	 * loop so a hidden tab never strands the round.
	 */
	import { onMount } from 'svelte';
	import { Container, Graphics, Rectangle, Sprite, Texture } from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';
	import symbolManifest from '../game/artBriefSymbols.json';
	import { getContext } from '../game/context';

	type Props = { onblack?: () => void; oncomplete: () => void };
	const props: Props = $props();
	const app = getContextApp();
	const context = getContext();
	const THEME = (symbolManifest as { theme?: string }).theme ?? 'spray';

	/** ms the frozen frame is held before the reveal (the swap settles underneath) */
	const HOLD = THEME === 'fjord' ? 120 : 380;
	const REVEAL = THEME === 'gallery' ? 1200 : THEME === 'fjord' ? 1150 : 820;

	const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
	const easeIn = (u: number) => u * u * u;
	const easeOut = (u: number) => 1 - (1 - u) ** 3;
	const smooth = (u: number) => u * u * (3 - 2 * u);
	const hash = (i: number) => {
		const h = Math.sin(i * 12.9898 + 4.1) * 43758.5453;
		return h - Math.floor(h);
	};

	onMount(() => {
		const pixi = app.stateApp.pixiApplication;
		let finished = false;
		const finish = () => {
			if (finished) return;
			finished = true;
			props.oncomplete();
		};
		if (!pixi) {
			props.onblack?.();
			finish();
			return;
		}
		const { renderer, stage } = pixi;
		const W = renderer.screen.width;
		const H = renderer.screen.height;
		const res = Math.min(2, renderer.resolution);
		const grab = (hide?: Container) => {
			if (hide) hide.visible = false;
			const t = renderer.generateTexture({ target: stage, frame: new Rectangle(0, 0, W, H), resolution: res });
			if (hide) hide.visible = true;
			return t;
		};

		const from = grab();
		const overlay = new Container();
		overlay.label = 'ink-transition';
		stage.addChild(overlay);
		const textures: Texture[] = [from];

		// ── the frozen old frame, built per theme ──────────────────────────────────────
		type Band = { s: Sprite; edge: Graphics; shadow: Graphics; dir: number; delay: number; y: number; h: number };
		const bands: Band[] = [];
		let fromSprite: Sprite | null = null;
		const BANDS = 9;
		if (THEME === 'spray') {
			const bh = H / BANDS;
			for (let i = 0; i < BANDS; i++) {
				const y = i * bh;
				const tex = new Texture({ source: from.source, frame: new Rectangle(0, (y / H) * from.frame.height, from.frame.width, (bh / H) * from.frame.height) });
				const shadow = new Graphics().rect(0, 0, W, bh).fill({ color: 0x000000, alpha: 0.28 });
				const s = new Sprite(tex);
				s.width = W;
				s.height = bh + 1;
				// a torn white paper edge on the trailing side (drawn once, moved with the band)
				const dir = i % 2 ? 1 : -1;
				const edge = new Graphics();
				const teeth = 10;
				const pts: number[] = [0, 0];
				for (let k = 0; k <= teeth; k++) pts.push((k % 2 ? 7 : 2) + hash(i * 31 + k) * 9, (k / teeth) * bh);
				pts.push(0, bh);
				edge.poly(pts).fill({ color: 0xf4efe4 });
				edge.poly(pts.map((v, k) => (k % 2 ? v : v * 0.45))).fill({ color: 0xd9d1c1 });
				const band = new Container();
				band.addChild(shadow, s, edge);
				band.y = y;
				edge.x = dir > 0 ? -2 : W + 2;
				edge.scale.x = dir > 0 ? -1 : 1;
				edge.visible = false;
				shadow.alpha = 0;
				overlay.addChild(band);
				bands.push({ s, edge, shadow, dir, delay: (i * 0.55 + hash(i) * 1.6) * 34, y, h: bh });
				(s as Sprite & { band?: Container }).band = band;
			}
		} else {
			fromSprite = new Sprite(from);
			fromSprite.width = W;
			fromSprite.height = H;
			overlay.addChild(fromSprite);
		}

		// fjord's ink layer and the blots it spreads from (the same seeds open the new scene)
		const blots = Array.from({ length: 22 }, (_, i) => ({ x: hash(i * 7.1) * W, y: hash(i * 3.7 + 1) * H, d: hash(i * 5.3 + 2) * 0.35, k: 0.7 + hash(i * 9.9) * 0.6, wob: Array.from({ length: 14 }, (_, j) => 0.82 + hash(i * 17 + j) * 0.3) }));
		const ink = new Graphics();
		const DIAG = Math.hypot(W, H);
		const blotPath = (g: Graphics, b: (typeof blots)[number], r: number) => {
			const pts: number[] = [];
			for (let j = 0; j < b.wob.length; j++) {
				const a = (j / b.wob.length) * Math.PI * 2;
				pts.push(b.x + Math.cos(a) * r * b.wob[j], b.y + Math.sin(a) * r * b.wob[j]);
			}
			g.poly(pts);
		};
		if (THEME === 'fjord') overlay.addChild(ink);

		// the new scene (gallery, fjord), captured after the hold, revealed through a mask
		let to: Sprite | null = null;
		const toMask = new Graphics();
		const hand = new Graphics();
		const glow = new Sprite((app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.fxGlow as Texture ?? Texture.EMPTY);
		glow.anchor.set(0.5, 1);
		glow.blendMode = 'add';
		glow.tint = 0xffd98a;
		glow.visible = false;

		props.onblack?.();
		const start = performance.now();
		let raf = 0;
		let captured = false;
		let exitSound = false;
		const capture = () => {
			if (captured || THEME === 'spray') return;
			captured = true;
			const t = grab(overlay);
			textures.push(t);
			to = new Sprite(t);
			to.width = W;
			to.height = H;
			to.mask = toMask;
			overlay.addChild(to, toMask);
			if (THEME === 'gallery') overlay.addChild(glow, hand);
		};

		const step = (now: number) => {
			// stay above anything that mounted while the scene was swapped
			if (stage.children[stage.children.length - 1] !== overlay) stage.addChild(overlay);
			const ms = now - start;
			if (ms >= HOLD) {
				capture();
				// 11-28: the reveal's own sound (Lumina: the poster tearing / the clock winding and unlatching)
				if (!exitSound && THEME !== 'fjord') context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_theme_exit' });
				exitSound = true;
			}
			const u = clamp01((ms - HOLD) / REVEAL);

			if (THEME === 'spray') {
				for (const b of bands) {
					const band = (b.s as Sprite & { band?: Container }).band!;
					const v = clamp01((ms - HOLD - b.delay) / (REVEAL * 0.62));
					const pull = easeIn(v);
					band.x = b.dir * pull * W * 1.15;
					band.y = b.y - Math.sin(Math.PI * Math.min(1, v * 1.4)) * b.h * 0.06;
					band.rotation = b.dir * 0.035 * Math.sin(Math.PI * Math.min(1, v * 1.2));
					b.shadow.x = -b.dir * 6;
					b.shadow.y = 8;
					b.shadow.alpha = v > 0 ? 1 : 0;
					// the paper edge trails the band (left edge when it goes right, and vice versa)
					b.edge.x = b.dir > 0 ? -2 : W + 2;
					b.edge.scale.x = b.dir > 0 ? -1 : 1;
					b.edge.visible = v > 0;
				}
			} else if (THEME === 'gallery' && to) {
				// a clock hand that ticks: twelve eased steps round from twelve o'clock
				const ticks = 12;
				const f = u * ticks;
				const k = Math.floor(f);
				const turn = Math.min(1, (k + smooth(clamp01((f - k) / 0.35))) / ticks);
				const cx = W / 2;
				const cy = H / 2;
				const R = DIAG * 0.6;
				const a0 = -Math.PI / 2;
				const a1 = a0 + turn * Math.PI * 2;
				toMask.clear();
				if (turn > 0) {
					toMask.moveTo(cx, cy);
					const n = Math.max(2, Math.ceil(turn * 48));
					for (let i = 0; i <= n; i++) {
						const a = a0 + (a1 - a0) * (i / n);
						toMask.lineTo(cx + Math.cos(a) * R, cy + Math.sin(a) * R);
					}
					toMask.closePath().fill({ color: 0xffffff });
				}
				hand.clear();
				const on = u < 1 ? 1 : 0;
				if (on) {
					const hx = cx + Math.cos(a1) * R;
					const hy = cy + Math.sin(a1) * R;
					hand.moveTo(cx, cy).lineTo(hx, hy).stroke({ width: 9, color: 0x5a3a12, alpha: 0.55, cap: 'round' });
					hand.moveTo(cx, cy).lineTo(hx, hy).stroke({ width: 5, color: 0xe8c46a, cap: 'round' });
					hand.moveTo(cx, cy).lineTo(hx, hy).stroke({ width: 1.5, color: 0xfff1c4, cap: 'round' });
					hand.circle(cx, cy, 14).fill({ color: 0xb98a2c }).circle(cx, cy, 9).fill({ color: 0xe8c46a }).circle(cx - 3, cy - 3, 3).fill({ color: 0xfff6dc });
					glow.visible = true;
					glow.position.set(cx, cy);
					glow.rotation = a1 + Math.PI / 2;
					glow.width = 60;
					glow.height = R;
					glow.alpha = 0.45;
				} else glow.visible = false;
				// the warm light comes up on the new scene as the hand goes round, then settles to its own colours
				const warm = turn * (1 - smooth(clamp01((u - 0.85) / 0.15)));
				to.tint = (255 << 16) | (Math.round(255 - 38 * warm) << 8) | Math.round(255 - 90 * warm);
			} else if (THEME === 'fjord') {
				// 0 → 0.45: ink spreads over the old frame; 0.4 → 1: the new scene seeps through the same blots
				const spread = clamp01(u / 0.45);
				const seep = clamp01((u - 0.4) / 0.6);
				ink.clear();
				for (const b of blots) {
					const r = easeOut(clamp01((spread - b.d) / (1 - b.d))) * DIAG * 0.32 * b.k;
					if (r <= 0) continue;
					blotPath(ink, b, r * 1.04);
					ink.fill({ color: 0x0c0805 });
					blotPath(ink, b, r);
					ink.fill({ color: 0x1a120c });
				}
				if (spread >= 1) {
					ink.rect(0, 0, W, H).fill({ color: 0x1a120c });
				}
				toMask.clear();
				for (const b of blots) {
					const r = easeOut(clamp01((seep - b.d * 0.6) / (1 - b.d * 0.6))) * DIAG * 0.34 * b.k;
					if (r <= 0) continue;
					blotPath(toMask, b, r);
					toMask.fill({ color: 0xffffff });
				}
				if (fromSprite) fromSprite.visible = spread < 1;
			}

			if (ms < HOLD + REVEAL) raf = requestAnimationFrame(step);
			else done();
		};
		const done = () => {
			cancelAnimationFrame(raf);
			if (overlay.destroyed) return;
			overlay.destroy({ children: true });
			for (const t of textures) t.destroy(true);
			finish();
		};
		raf = requestAnimationFrame(step);
		// a hidden tab stops the frame loop: never strand the round behind a frozen frame
		const backup = setTimeout(done, HOLD + REVEAL + 400);
		return () => {
			clearTimeout(backup);
			done();
		};
	});
</script>
