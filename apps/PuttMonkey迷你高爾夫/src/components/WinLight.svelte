<script lang="ts">
	// One layer of the win light (game/winLight.ts): `under` draws the cell
	// backlights (mount it in Board.svelte right after WinScrim, so it lies on the
	// dimmed losing cells and under the winning symbols), `over` the beads, beams
	// and flares (mount it in WinWays' BoardContainer). Both draw in board space.
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Container as PixiContainer, Rectangle, Sprite as PixiSprite, Texture } from 'pixi.js';
	import { SYMBOL_SIZE, REEL_PADDING, BOARD_SIZES } from '../game/constants';
	import { BEAD_FADE, BLOOM_HOLD, BOOK, winLight, type Cell } from '../game/winLight';

	type Props = {
		layer: 'under' | 'over';
		/** the glow's colour (cores stay white) */
		tint: number;
		/** the beam's colour, if different */
		beamTint?: number;
		/** overall strength: additive light reads weaker on a light board */
		strength?: number;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();

	// same formulas as WinScrim / getSymbolX: a cell's centre in board space
	const centre = (c: Cell) => ({ x: SYMBOL_SIZE * (c.reel + REEL_PADDING), y: SYMBOL_SIZE * (c.row - 0.5) });

	onMount(() => {
		const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, Texture>;
		const cut = (key: string, b: (typeof BOOK)[keyof typeof BOOK]) => {
			const atlas = assets[key];
			return atlas ? Array.from({ length: b.n }, (_, i) => new Texture({ source: atlas.source, frame: new Rectangle((i % b.cols) * b.w, Math.floor(i / b.cols) * b.h, b.w, b.h) })) : [];
		};
		const fx = Object.fromEntries((Object.keys(BOOK) as (keyof typeof BOOK)[]).map((k) => {
			const cap = k[0].toUpperCase() + k.slice(1);
			return [k, { core: cut(`ways${cap}Core`, BOOK[k]), glow: cut(`ways${cap}Glow`, BOOK[k]) }];
		})) as Record<keyof typeof BOOK, { core: Texture[]; glow: Texture[] }>;
		const root = new PixiContainer();
		root.label = `win light ${props.layer}`;
		parent.addToParent(root);
		const pool: PixiSprite[] = [];
		let used = 0;
		const sprite = (tex: Texture, tint: number | null) => {
			const s = pool[used] ?? (pool[used] = root.addChild(new PixiSprite()));
			used++;
			s.visible = true;
			s.texture = tex;
			s.anchor.set(0.5);
			s.rotation = 0;
			s.alpha = 1;
			s.blendMode = 'add';
			s.tint = tint ?? 0xffffff;
			return s;
		};
		const draw = (kind: keyof typeof BOOK, frame: number, tint: number, place: (s: PixiSprite) => void) => {
			const k = fx[kind];
			if (k.glow.length) place(sprite(k.glow[frame], tint));
			if (k.core.length) place(sprite(k.core[frame], null));
		};
		const update = () => {
			used = 0;
			const now = performance.now();
			const strength = props.strength ?? 1;
			for (const it of winLight.items) {
				if (props.layer === 'under') {
					if (it.kind !== 'glow' || now < it.at) continue;
					const f = now < it.until
						? Math.min(BLOOM_HOLD, Math.floor(((now - it.at) / 1000) * BOOK.bloom.fps))
						: BLOOM_HOLD + Math.floor(((now - it.until) / 1000) * BOOK.bloom.fps);
					if (f >= BOOK.bloom.n) continue;
					const p = centre(it.cell);
					draw('bloom', f, props.tint, (s) => {
						s.position.set(p.x, p.y);
						s.setSize(SYMBOL_SIZE * 1.55);
						s.alpha = strength * (it.alpha ?? 1);
					});
					continue;
				}
				if (it.kind === 'bead') {
					const run = now - it.at;
					if (run < 0 || run > it.dur + BEAD_FADE) continue;
					const a = centre(it.from), b = centre(it.to);
					const dx = b.x - a.x, dy = b.y - a.y;
					const u = Math.min(1, run / Math.max(1, it.dur));
					// eased: it leaves gently and arrives on the beat
					const e = u < 0.5 ? 2 * u * u : 1 - 2 * (1 - u) * (1 - u);
					const fade = 1 - Math.max(0, (run - it.dur) / BEAD_FADE);
					draw('pulse', Math.min(BOOK.pulse.n - 1, Math.floor(e * BOOK.pulse.n * 0.999)), props.tint, (s) => {
						s.position.set(a.x + dx / 2, a.y + dy / 2);
						s.rotation = Math.atan2(dy, dx);
						s.width = Math.hypot(dx, dy);
						s.height = SYMBOL_SIZE * 0.3;
						s.alpha = strength * fade;
					});
				} else if (it.kind === 'beam') {
					const f = Math.floor(((now - it.at) / 1000) * BOOK.pillar.fps);
					if (f < 0 || f >= BOOK.pillar.n) continue;
					const x = centre({ reel: it.reel, row: 1 }).x;
					draw('pillar', f, props.beamTint ?? props.tint, (s) => {
						s.position.set(x, BOARD_SIZES.height / 2);
						s.width = SYMBOL_SIZE * 0.9;
						s.height = BOARD_SIZES.height * 1.05;
						s.alpha = 0.8 * strength;
					});
				} else if (it.kind === 'impact') {
					const progress = (now - it.at) / it.dur;
					if (progress < 0 || progress >= 1) continue;
					const firstFrame = 5;
					const f = firstFrame + Math.floor(progress * (BOOK.bloom.n - firstFrame));
					draw('bloom', f, props.tint, (s) => {
						s.position.set(it.x, it.y);
						s.width = it.width;
						s.height = it.width * 0.57;
						s.alpha = strength * it.alpha;
					});
				} else if (it.kind === 'flare') {
					const age = now - it.at;
					if (age < 0) continue;
					const f = 4 + Math.floor(age * BOOK.flare.fps / 1000);
					if (f >= BOOK.flare.n) continue;
					draw('flare', f, props.tint, (s) => {
						s.position.set(it.x, it.y);
						s.width = it.width;
						s.height = it.width / 4;
						s.alpha = strength;
					});
				}
			}
			for (let i = used; i < pool.length; i++) pool[i].visible = false;
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => {
			ticker.remove(update);
			root.destroy({ children: true });
			for (const k of Object.values(fx)) for (const t of [...k.core, ...k.glow]) t.destroy(false);
		};
	});
</script>
