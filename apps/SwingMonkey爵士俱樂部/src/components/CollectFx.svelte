<script lang="ts" module>
	type Point = { x: number; y: number };
	/** all times in performance.now() */
	export type CollectFxPlan = {
		/** a record on its way: it leaves, and is caught on the beat */
		flights: { from: Point; to: Point; leave: number; catchAt: number }[];
		/** ink off the horn: a catch, or the stamp (big) */
		splashes: { at: number; x: number; y: number; size: number; kind: number; tint?: number }[];
		/** a blare to both sides of the bandleader */
		blares: { at: number; x: number; y: number }[];
	};
	/** where a record is on its way, u 0..1: thrown up, then faster and faster into the horn */
	export const flightPoint = (f: { from: Point; to: Point }, u: number): Point => {
		const e = 0.42 * u + 0.58 * u ** 2.6;
		return { x: f.from.x + (f.to.x - f.from.x) * e, y: f.from.y + (f.to.y - f.from.y) * e - Math.sin(Math.PI * u) * 84 };
	};
</script>

<script lang="ts">
	/**
	 * What a collection leaves on the air (2026-12-26): every record draws its tune behind it, a strip of sheet music
	 * with its notes on, which the Bandleader reels in; each catch knocks a splash of printer's ink off him, and the last
	 * chord blares out to both sides. The splashes and the sound line are Effekseer's (design/build_swing_ink.py), cut
	 * to the club's flat inks.
	 */
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Container, Graphics, Rectangle, Sprite, Texture } from 'pixi.js';

	const props: { plan: CollectFxPlan } = $props();
	const app = getContextApp();
	const parent = getContextParent();
	const PAPER = 0xf4e7c8, INK = 0x1c120c, WINE = 0x8e2936, RED = 0xd9342b;
	/** how much of the way the strip trails over, and how long the horn takes to draw it in */
	const TRAIL = 0.62, REEL_IN = 190;
	const SPLASH_MS = 420, BLARE_MS = 460;

	onMount(() => {
		const { flights, splashes, blares } = props.plan;
		const holder = new Container({ label: 'collectFx', eventMode: 'none' });
		const strips = new Graphics();
		const sheet = app.stateApp.loadedAssets?.swingInk as Texture | undefined;
		const cut = (x: number, y: number, w: number, h: number) => new Texture({ source: sheet!.source, frame: new Rectangle(x, y, w, h) });
		const textures = sheet ? [cut(0, 0, 256, 256), cut(256, 0, 256, 256), cut(512, 0, 256, 256), cut(0, 256, 512, 64)] : [];
		const sprite = (texture: Texture, tint: number) => {
			const s = new Sprite(texture);
			s.anchor.set(0.5); s.tint = tint; s.visible = false;
			holder.addChild(s);
			return s;
		};
		const inks = sheet ? splashes.map((s) => ({ ...s, views: [sprite(textures[s.kind % 3], INK), sprite(textures[s.kind % 3], s.tint ?? (s.kind % 2 ? WINE : RED))] })) : [];
		const waves = sheet ? blares.flatMap((b) => [-1, 1].flatMap((side) => [0, 1].map((row) => ({ ...b, side, row, view: sprite(textures[3], row ? WINE : RED) })))) : [];
		holder.addChild(strips);
		parent.parent.addChild(holder);

		const drawStrip = (f: CollectFxPlan['flights'][number], now: number) => {
			const span = f.catchAt - f.leave;
			const head = Math.min(1, (now - f.leave) / span);
			const after = Math.max(0, (now - f.catchAt) / REEL_IN);
			const tail = after > 0 ? 1 - TRAIL * (1 - after) ** 1.5 : Math.max(0, head - TRAIL);
			if (now < f.leave || after >= 1 || head - tail < 0.04) return;
			const N = 16, mid: number[][] = [];
			for (let i = 0; i <= N; i++) {
				const u = tail + ((head - tail) * i) / N;
				const p = flightPoint(f, u), q = flightPoint(f, Math.min(1.02, u + 0.012));
				const len = Math.hypot(q.x - p.x, q.y - p.y) || 1, nx = -(q.y - p.y) / len, ny = (q.x - p.x) / len;
				// the loose end flutters, the end at the record is held
				const flutter = Math.sin(u * 17 - now / 62) * 11 * (1 - i / N);
				const half = 15 * Math.min(1, 0.55 + (i / N) * 1.4) * (i > N - 3 ? 1 - (i - N + 3) * 0.16 : 1);
				mid.push([p.x + nx * flutter, p.y + ny * flutter, nx, ny, half, u]);
			}
			const edge = (k: number) => mid.flatMap(([x, y, nx, ny, half]) => [x + nx * half * k, y + ny * half * k]);
			const back: number[] = [];
			const right = edge(1);
			for (let i = right.length - 2; i >= 0; i -= 2) back.push(right[i], right[i + 1]);
			strips.poly([...edge(-1), ...back]).fill(PAPER).stroke({ width: 3, color: INK, join: 'round' });
			for (const k of [-0.62, -0.31, 0, 0.31, 0.62]) {
				const line = edge(k);
				strips.moveTo(line[0], line[1]);
				for (let i = 2; i < line.length; i += 2) strips.lineTo(line[i], line[i + 1]);
			}
			strips.stroke({ width: 1.3, color: WINE });
			// the notes are printed at fixed places on the way
			for (let n = 1; n < 12; n++) {
				const u = n / 12;
				if (u < tail + 0.03 || u > head - 0.05) continue;
				const [x, y, nx, ny, half] = mid[Math.round(((u - tail) / (head - tail)) * N)];
				const k = [0.3, -0.05, 0.62, 0.12][n % 4], cx = x + nx * half * k, cy = y + ny * half * k;
				const up = ny > 0 ? -1 : 1;
				strips.ellipse(cx, cy, 5, 3.9).fill(INK);
				strips.moveTo(cx + 4, cy).lineTo(cx + 4 + nx * 17 * up, cy + ny * 17 * up).stroke({ width: 2, color: INK });
			}
		};

		const draw = () => {
			const now = performance.now();
			strips.clear();
			for (const f of flights) drawStrip(f, now);
			for (const s of inks) {
				const u = (now - s.at) / SPLASH_MS;
				for (const [i, view] of s.views.entries()) {
					view.visible = u > 0 && u < 1;
					if (!view.visible) continue;
					// out in 80 ms, then only a little further while it dries away
					const grow = u < 0.19 ? 0.35 + 0.65 * (1 - (1 - u / 0.19) ** 2) : 1 + 0.08 * ((u - 0.19) / 0.81);
					view.position.set(s.x + (i ? 0 : 3), s.y + (i ? 0 : 4) + 7 * u * u);
					view.rotation = s.kind * 2.1;
					view.width = view.height = s.size * grow;
					view.alpha = u < 0.55 ? 1 : 1 - ((u - 0.55) / 0.45) ** 2;
				}
			}
			for (const w of waves) {
				const u = (now - w.at - w.row * 60) / BLARE_MS;
				w.view.visible = u > 0 && u < 1;
				if (!w.view.visible) continue;
				const out = 1 - (1 - u) ** 2.4, long = 1 - Math.abs(2 * Math.min(1, u * 1.15) - 1) ** 2;
				w.view.width = 34 + 150 * long;
				w.view.height = (15 + 13 * Math.sin(u * 24 + w.row)) * (w.row ? 0.7 : 1);
				w.view.position.set(w.x + w.side * (62 + 120 * out), w.y + (w.row ? 26 : -20) + 5 * Math.sin(u * 15));
				w.view.rotation = w.side * (w.row ? 0.12 : -0.12);
				w.view.alpha = u < 0.6 ? 1 : 1 - (u - 0.6) / 0.4;
			}
		};
		draw();
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(draw);
		return () => {
			ticker.remove(draw);
			holder.destroy({ children: true });
			for (const t of textures) t.destroy(false);
		};
	});
</script>
