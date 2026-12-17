<script lang="ts">
	/**
	 * What streams over the spinning reels (2026-11-27, Effekseer CC0 textures; refined the same
	 * day after a look at the running game — the first pass laid one texture over each whole
	 * column and read as a grey drizzle with hard edges). Each game its own matter and motion:
	 *   spray    comic speed lines (AndrewFM actionlines.png, tail faded): a few narrow bundles
	 *            per column at random places and lengths, rushing down much faster than the strip,
	 *            jittering sideways a pixel or two every 80 ms like hand-drawn lines boiling
	 *   gallery  ghost light (Pierre Line1.png, one clean curving strand): two thin strands per
	 *            column streaking UP, swaying, deep moon-blue and lamp-gold, additive (pale and slow
	 *            they read as smoke)
	 *   fjord    a draught (Pierre Line_2.png cut to a cel-shaded gust stroke): a few wind strokes
	 *            gusting ACROSS the whole board on a downward slant, the way a cartoon draws wind
	 * Every layer rises as its reels start and is gone the moment they land, so a stop reads
	 * clean. Board space, under the board mask; the clock runs only while some reel moves.
	 */
	import { onDestroy } from 'svelte';
	import { Assets, Container, Sprite, Texture } from 'pixi.js';
	import { getContextParent } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import symbolManifest from '../game/artBriefSymbols.json';

	const THEME = (symbolManifest as { theme?: string }).theme ?? 'spray';
	const STEM = THEME === 'gallery' ? 'efk_wisp' : THEME === 'fjord' ? 'efk_wind' : 'efk_speedlines';
	const context = getContext();
	const parent = getContextParent();
	const root = new Container();
	root.label = 'wa-reel-spin-fx';
	parent.addToParent(root);

	const S = SYMBOL_SIZE;
	const COLS = BOARD_DIMENSIONS.x;
	const W = COLS * S;
	const H = BOARD_DIMENSIONS.y * S;
	const rnd = (a: number, b: number) => a + Math.random() * (b - a);
	// strongly coloured so the strands read as light, never as white smoke (checked in the running game)
	const GALLERY_TINT = [0x86b4ff, 0xffc865];

	/** one moving piece: spray bundle, gallery strand (per column) or fjord gust (whole board) */
	type Bit = { s: Sprite; x: number; y: number; w: number; h: number; v: number; ph: number; age: number; life: number };
	let tex: Texture | null = null;
	const levels: number[] = Array.from({ length: COLS }, () => 0);
	const lanes: Bit[][] = Array.from({ length: COLS }, () => []);
	let gusts: Bit[] = [];
	let gustSpawn = 0;
	let raf = 0;
	let last = 0;
	let clock = 0;
	let jitterAt = 0;

	const make = () => {
		const s = new Sprite(tex ?? Texture.EMPTY);
		s.anchor.set(0.5);
		if (THEME === 'gallery') s.blendMode = 'add';
		root.addChild(s);
		return s;
	};
	/** a fresh piece for a column, placed so the column fills evenly from the first frame */
	const reseed = (b: Bit, reel: number, first: boolean) => {
		const cx = (reel + 0.5) * S;
		if (THEME === 'gallery') {
			b.w = S * rnd(0.26, 0.36);
			b.h = S * rnd(2.6, 3.4);
			b.v = -S * rnd(2.6, 3.6);
			b.x = cx + rnd(-0.28, 0.28) * S;
			b.y = first ? rnd(0, H + b.h) : H + b.h / 2;
			b.s.tint = GALLERY_TINT[Math.random() < 0.5 ? 0 : 1];
			b.s.scale.x = Math.random() < 0.5 ? -1 : 1;
		} else {
			b.w = S * rnd(0.26, 0.48);
			b.h = S * rnd(1.3, 2.3);
			b.v = S * rnd(9, 13);
			b.x = cx + rnd(-0.32, 0.32) * S;
			b.y = first ? rnd(-b.h / 2, H) : -b.h / 2 - rnd(0, S);
		}
		b.ph = rnd(0, 6.28);
	};
	const sizeTo = (s: Sprite, w: number, h: number) => {
		const t = s.texture;
		s.scale.set((Math.sign(s.scale.x) || 1) * (w / Math.max(1, t.width)), h / Math.max(1, t.height));
	};

	void Assets.load<Texture>(`${import.meta.env.BASE_URL}assets/sprites/wildAlchemyFx/${STEM}.png`).then((t) => {
		if (root.destroyed) return;
		tex = t;
		if (THEME === 'fjord') return;
		const per = THEME === 'gallery' ? 2 : 3;
		lanes.forEach((lane, reel) => {
			for (let k = 0; k < per; k++) {
				const b: Bit = { s: make(), x: 0, y: 0, w: 0, h: 0, v: 0, ph: 0, age: 0, life: 0 };
				b.s.visible = false;
				reseed(b, reel, true);
				lane.push(b);
			}
		});
	});

	const tick = (now: number) => {
		const dt = Math.min(0.05, (now - last) / 1000);
		last = now;
		clock += dt;
		let live = false;
		let moving = 0;
		const jitter = now - jitterAt > 80;
		if (jitter) jitterAt = now;
		for (let reel = 0; reel < COLS; reel++) {
			const motion = context.stateGame.board[reel]?.reelState.motion;
			const goal = motion === 'spinning' ? 1 : 0;
			if (goal) moving += 1;
			// in quickly, out faster still: the landing should read clean
			levels[reel] += (goal - levels[reel]) * Math.min(1, dt * (goal > levels[reel] ? 10 : 18));
			if (levels[reel] < 0.01 && !goal) levels[reel] = 0;
			if (levels[reel] > 0) live = true;
			for (const b of lanes[reel]) {
				b.s.visible = levels[reel] > 0;
				if (!b.s.visible) continue;
				b.y += b.v * dt;
				if (THEME === 'gallery') {
					if (b.y < -b.h / 2) reseed(b, reel, false);
					sizeTo(b.s, b.w, b.h);
					b.s.x = b.x + Math.sin(clock * 1.1 + b.ph) * S * 0.1;
					b.s.y = b.y;
					// brightest mid-board, gone at the top and bottom
					const mid = 1 - Math.abs(b.y / H - 0.5) * 2;
					b.s.alpha = 0.55 * levels[reel] * Math.max(0, mid) ** 0.6;
				} else {
					if (b.y - b.h / 2 > H) reseed(b, reel, false);
					sizeTo(b.s, b.w, b.h);
					if (jitter) b.s.x = b.x + rnd(-2, 2);
					b.s.y = b.y;
					b.s.alpha = 0.6 * levels[reel];
				}
			}
		}
		if (THEME === 'fjord' && tex) {
			const share = moving / COLS;
			gustSpawn += dt * 6 * share;
			while (gustSpawn >= 1) {
				gustSpawn -= 1;
				const w = S * rnd(1.9, 2.9);
				const s = make();
				gusts.push({ s, x: rnd(-0.6, 0.5) * W, y: rnd(0.05, 0.8) * H, w, h: w * 0.25, v: S * rnd(8, 11), ph: Math.random() < 0.5 ? -1 : 1, age: 0, life: rnd(0.45, 0.6) });
			}
			gusts = gusts.filter((g) => {
				g.age += dt;
				const u = g.age / g.life;
				if (u >= 1) {
					g.s.destroy();
					return false;
				}
				// across and a little down; the stroke stretches as it goes and thins out at the end
				g.x += g.v * dt;
				g.y += g.v * 0.22 * dt;
				g.s.rotation = 0.22;
				sizeTo(g.s, g.w * (0.7 + 0.5 * u), g.h * (1 - 0.35 * u));
				g.s.x = g.x;
				g.s.y = g.y;
				g.s.alpha = 0.75 * Math.min(1, u * 5) * (1 - u) ** 0.8;
				return true;
			});
			if (gusts.length) live = true;
		}
		raf = live ? requestAnimationFrame(tick) : 0;
	};

	// wake when any reel starts spinning
	$effect(() => {
		const spinning = context.stateGame.board.some((r) => r.reelState.motion === 'spinning');
		if (spinning && !raf) {
			last = performance.now();
			raf = requestAnimationFrame(tick);
		}
	});

	onDestroy(() => {
		cancelAnimationFrame(raf);
		root.destroy({ children: true });
	});
</script>
