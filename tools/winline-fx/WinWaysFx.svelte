<script lang="ts" module>
	/** One ways win to present: the winning cells, reel by reel (reel order left to right). */
	export type WaysWin = { cells: { reel: number; row: number }[]; startedAt: number };
	/** Atlas keys this template expects (render_ways.py + pack_ways.py, frames in packed_ways/ways.json). */
	export const WAYS_FX_KEYS = ['waysPillarCore', 'waysPillarGlow', 'waysBloomCore', 'waysBloomGlow', 'waysPulseCore', 'waysPulseGlow', 'waysFlareCore', 'waysFlareGlow'] as const;
</script>

<script lang="ts">
	// WAYS win presentation (template; copy into an app's components and wire it up). For a ways win there is no
	// line to draw: the eye has to follow the WAY. So it is shown reel by reel, left to right:
	//   pillar  a soft column of light rises up each reel that holds part of the win, one after another
	//   bloom   at the same beat a soft backlight swells behind that reel's winning cells (draw this component
	//           UNDER the symbols for the bloom, or pass layer="over" for the pillar / pulses / flare on top)
	//   pulse   from every winning cell on a reel a bead of light runs to every winning cell on the next reel
	//   flare   when the last reel is lit, a horizontal streak opens at `amountAt` (under the win amount)
	// Everything is white light on transparent: `tint` colours the glow, the core stays white. No hard rings, no
	// sparkles. Source of truth: wp/tools/winline-fx (render_ways.py, pack_ways.py); catalogue: wp/library.
	//
	// Wiring: register the eight atlases (WAYS_FX_KEYS) in assets.ts from packed_ways/, give `cellCenter`
	// (board-space centre of a cell), `cellSize`, `boardTop` / `boardHeight` (the reel column the pillar fills) and
	// push a WaysWin per win into `wins` as the presentation starts. Turbo: pass speed (e.g. winTimeScale()).
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Container as PixiContainer, Rectangle, Sprite as PixiSprite, Texture } from 'pixi.js';

	type Props = {
		wins: WaysWin[];
		cellCenter: (reel: number, row: number) => { x: number; y: number };
		cellSize: number;
		boardTop: number;
		boardHeight: number;
		tint: number;
		layer?: 'under' | 'over';
		amountAt?: { x: number; y: number; width: number };
		speed?: number;
	};
	const props: Props = $props();
	const app = getContextApp(), parent = getContextParent();
	// frame layout: packed_ways/ways.json
	const BOOK = {
		pillar: { n: 20, cols: 10, w: 128, h: 512, fps: 30 },
		bloom: { n: 18, cols: 6, w: 256, h: 256, fps: 30 },
		pulse: { n: 16, cols: 4, w: 256, h: 64, fps: 24 },
		flare: { n: 18, cols: 3, w: 512, h: 128, fps: 30 },
	} as const;
	const REEL_STEP = 0.16;             // seconds between one reel lighting and the next
	const PULSE_TIME = 0.32;            // how long a bead takes to reach the next reel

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
		const root = new PixiContainer(); root.label = `ways fx ${props.layer ?? 'over'}`;
		parent.addToParent(root);
		const pool: PixiSprite[] = []; let used = 0;
		const sprite = (tex: Texture, glow: boolean) => {
			const s = pool[used] ?? (pool[used] = root.addChild(new PixiSprite()));
			used++; s.visible = true; s.texture = tex; s.anchor.set(0.5); s.rotation = 0; s.alpha = 1;
			s.blendMode = 'add'; s.tint = glow ? props.tint : 0xffffff; return s;
		};
		const draw = (kind: keyof typeof BOOK, age: number, place: (s: PixiSprite) => void, loop = false) => {
			const b = BOOK[kind]; let f = Math.floor(age * b.fps);
			if (age < 0 || (!loop && f >= b.n)) return;
			f = ((f % b.n) + b.n) % b.n;
			if (fx[kind].glow.length) place(sprite(fx[kind].glow[f], true));
			if (fx[kind].core.length) place(sprite(fx[kind].core[f], false));
		};
		const update = () => {
			used = 0;
			const now = performance.now(), speed = props.speed ?? 1, over = (props.layer ?? 'over') === 'over';
			for (const win of props.wins) {
				const t = ((now - win.startedAt) / 1000) * speed;
				const reels = [...new Set(win.cells.map((c) => c.reel))].sort((a, b) => a - b);
				reels.forEach((reel, i) => {
					const at = t - i * REEL_STEP;
					const mine = win.cells.filter((c) => c.reel === reel);
					if (!over) {
						for (const c of mine) draw('bloom', at, (s) => { const p = props.cellCenter(c.reel, c.row); s.position.set(p.x, p.y); s.setSize(props.cellSize * 1.55); });
						return;
					}
					const x = props.cellCenter(reel, mine[0].row).x;
					draw('pillar', at, (s) => { s.position.set(x, props.boardTop + props.boardHeight / 2); s.width = props.cellSize * 0.9; s.height = props.boardHeight * 1.05; s.alpha = 0.85; });
					const next = reels[i + 1];
					if (next === undefined) return;
					const theirs = win.cells.filter((c) => c.reel === next);
					const runAge = at - 0.05;
					if (runAge < 0 || runAge > PULSE_TIME + 0.25) return;
					for (const a of mine) for (const b of theirs) {
						const pa = props.cellCenter(a.reel, a.row), pb = props.cellCenter(b.reel, b.row);
						const dx = pb.x - pa.x, dy = pb.y - pa.y, len = Math.hypot(dx, dy);
						// the bead's frame index walks it along the ribbon; the ribbon fades once it has arrived
						const u = Math.min(1, runAge / PULSE_TIME), fade = 1 - Math.max(0, (runAge - PULSE_TIME) / 0.25);
						draw('pulse', u * (BOOK.pulse.n / BOOK.pulse.fps) * 0.999, (s) => {
							s.position.set(pa.x + dx / 2, pa.y + dy / 2); s.rotation = Math.atan2(dy, dx);
							s.width = len; s.height = props.cellSize * 0.32; s.alpha = fade;
						}, true);
					}
				});
				if (over && props.amountAt) {
					draw('flare', t - reels.length * REEL_STEP, (s) => { s.position.set(props.amountAt!.x, props.amountAt!.y); s.width = props.amountAt!.width; s.height = props.amountAt!.width / 4; });
				}
			}
			for (let i = used; i < pool.length; i++) pool[i].visible = false;
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => {
			ticker.remove(update); root.destroy({ children: true });
			for (const k of Object.values(fx)) for (const t of [...k.core, ...k.glow]) t.destroy(false);
		};
	});
</script>
