<script lang="ts" module>
	export type BeamPoint = { x: number; y: number };
	export type BeamNode = { key: string; x: number; y: number };
	/** A library line style (wp/library/wins/lines/styles, render_line_styles.py): asset keys of its atlases.
	 *  beam = 4x4 of 512x128 (tiles, loops); node = 6x3 of 192x192 (once). Glow atlases are optional; only a
	 *  style with tintGlow (neon) takes the theme colour, the others keep their own colours. */
	export type BeamStyle = { beam: string; node: string; beamGlow?: string; nodeGlow?: string; tintGlow?: boolean;
		/** v2 styles (render_line_styles_v2.py): the growing front of the line, 4x3 of 128x128, loops */
		head?: string; headGlow?: string };
</script>

<script lang="ts">
	// THE WIN LINE, AS LIGHT (2026-11-14). Source of truth: wp/tools/winline-fx/ (copied into each game).
	//
	// The line used to be vector strokes drawn every frame. It is now three
	// sequences rendered in Blender (tools/winline-fx/render_fx.py) and played
	// along the paying path:
	//   beam    a tileable strip, 16 frames: a hot core with four filaments that
	//           really wind round it; laid along the polyline as a textured ribbon
	//   strike  18 frames, once, on every winning cell as the line reaches it
	//   orb     16 frames, looping, the live contact left on the cell afterwards
	// Each sequence is two atlases: `core` (white-hot, drawn as is) over `glow`
	// (its bloom, tinted with the theme colour and added to the scene). One render,
	// any theme.
	//
	// The parent owns WHAT is shown: `lines` are the polylines as far as they
	// have grown, `nodes` the cells reached so far. This component owns how it
	// looks; it times each node from the frame it first appears.
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Container as PixiContainer, Mesh, MeshGeometry, Sprite as PixiSprite, Texture, Rectangle } from 'pixi.js';

	const props: {
		lines: BeamPoint[][];
		nodes: BeamNode[];
		/** theme colour of the glow */
		tint: number;
		/** one board cell, px */
		cell: number;
		/** ribbon width as a fraction of a cell (the glow fills it; the core is its middle fifth) */
		width?: number;
		zIndex?: number;
		/** a library style instead of the energy beam (omit for the energy beam) */
		style?: BeamStyle;
	} = $props();

	const app = getContextApp(), parent = getContextParent();
	const BEAM = { frames: 16, cols: 4, rows: 4, w: 512, h: 128, fps: 24 };
	// v2 styles have a head and a 24-frame node (0.8 s); v1 styles an 18-frame node
	const STRIKE = props.style ? { frames: props.style.head ? 24 : 18, cols: 6, w: 192, h: 192, fps: 30 } : { frames: 18, cols: 6, w: 256, h: 256, fps: 30 };
	const HEAD = { frames: 12, cols: 4, w: 128, h: 128, fps: 24 };
	const ORB = { frames: 16, cols: 4, w: 128, h: 128, fps: 20 };
	const MAX_LINES = 12, MAX_QUADS = 40;

	onMount(() => {
		const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, Texture>;
		const S = props.style;
		const beamCore = S ? assets[S.beam] : assets.winFxBeamCore, beamGlow = S ? (S.beamGlow ? assets[S.beamGlow] : undefined) : assets.winFxBeamGlow;
		if (!beamCore || (!S && !beamGlow)) return;
		const tintGlow = !S || !!S.tintGlow;
		const root = new PixiContainer();
		root.label = 'win beams';
		root.zIndex = props.zIndex ?? 0;
		parent.addToParent(root);

		// ---- ribbons: a fixed pool, so a win allocates nothing
		type Ribbon = { glow: Mesh; core: Mesh; geometry: MeshGeometry; positions: Float32Array; uvs: Float32Array };
		const ribbons: Ribbon[] = [];
		const indices = new Uint32Array(MAX_QUADS * 6);
		for (let q = 0; q < MAX_QUADS; q++) indices.set([q * 4, q * 4 + 1, q * 4 + 2, q * 4 + 1, q * 4 + 3, q * 4 + 2], q * 6);
		const glowLayer = new PixiContainer(), coreLayer = new PixiContainer();
		root.addChild(glowLayer, coreLayer);
		for (let i = 0; i < MAX_LINES; i++) {
			const positions = new Float32Array(MAX_QUADS * 8), uvs = new Float32Array(MAX_QUADS * 8);
			const geometry = new MeshGeometry({ positions, uvs, indices });
			const glow = new Mesh({ geometry, texture: beamGlow ?? beamCore }), core = new Mesh({ geometry, texture: beamCore });
			glow.renderable = !!beamGlow;
			glow.blendMode = 'add';
			glow.visible = core.visible = false;
			glowLayer.addChild(glow);
			coreLayer.addChild(core);
			ribbons.push({ glow, core, geometry, positions, uvs });
		}

		// ---- contacts: strike once, then the orb
		const cut = (texture: Texture | undefined, spec: { cols: number; w: number; h: number; frames: number }) =>
			texture ? Array.from({ length: spec.frames }, (_, i) => new Texture({ source: texture.source, frame: new Rectangle((i % spec.cols) * spec.w, Math.floor(i / spec.cols) * spec.h, spec.w, spec.h) })) : [];
		const strikeCore = cut(S ? assets[S.node] : assets.winFxStrikeCore, STRIKE), strikeGlow = cut(S ? (S.nodeGlow ? assets[S.nodeGlow] : undefined) : assets.winFxStrikeGlow, STRIKE);
		const orbCore = S ? [] : cut(assets.winFxOrbCore, ORB), orbGlow = S ? [] : cut(assets.winFxOrbGlow, ORB);
		// the growing front of each line (v2 styles): shown while the line's end keeps moving, faded 250 ms after
		const headCore = S?.head ? cut(assets[S.head], HEAD) : [], headGlow = S?.headGlow ? cut(assets[S.headGlow], HEAD) : [];
		const heads = Array.from({ length: headCore.length ? MAX_LINES : 0 }, () => {
			const glow = new PixiSprite(), core = new PixiSprite(); glow.anchor.set(0.75, 0.5); core.anchor.set(0.75, 0.5); glow.blendMode = 'add';
			glow.visible = core.visible = false; return { glow, core, last: '', movedAt: 0 };
		});
		type Contact = { glow: PixiSprite; core: PixiSprite; at: number; seen: boolean };
		const contacts = new Map<string, Contact>();
		const nodeLayer = new PixiContainer();
		root.addChild(nodeLayer);
		for (const h of heads) nodeLayer.addChild(h.glow, h.core);
		const contact = (key: string, now: number) => {
			let c = contacts.get(key);
			if (!c) {
				const glow = new PixiSprite(), core = new PixiSprite();
				glow.anchor.set(0.5); core.anchor.set(0.5); glow.blendMode = 'add';
				nodeLayer.addChild(glow, core);
				c = { glow, core, at: now, seen: true };
				contacts.set(key, c);
			}
			return c;
		};

		const start = performance.now();
		let lastCount = 0, appearedAt = start;
		const update = () => {
			const now = performance.now(), t = (now - start) / 1000;
			const lines = props.lines, cell = props.cell, half = (cell * (props.width ?? 0.36)) / 2;
			const tile = half * 2 * (BEAM.w / BEAM.h);
			if (lines.length && !lastCount) appearedAt = now;
			lastCount = lines.length;
			const fadeIn = Math.min(1, (now - appearedAt) / 120);
			// the whole board pulses very slightly on the win gesture's three beats
			const beatAge = (now - appearedAt) % 520, beat = Math.exp(-beatAge / 170);
			// a crowded board gets thinner ribbons
			const thin = lines.length > 6 ? 0.72 : 1;
			const frame = Math.floor(t * BEAM.fps) % BEAM.frames, fc = frame % BEAM.cols, fr = Math.floor(frame / BEAM.cols);
			const u0 = (fc * BEAM.w + 0.5) / (BEAM.cols * BEAM.w), uSpan = (BEAM.w - 1) / (BEAM.cols * BEAM.w);
			const v0 = (fr * BEAM.h + 0.5) / (BEAM.rows * BEAM.h), v1 = ((fr + 1) * BEAM.h - 0.5) / (BEAM.rows * BEAM.h);

			ribbons.forEach((ribbon, index) => {
				const pts = lines[index];
				if (!pts || pts.length < 2) { ribbon.glow.visible = ribbon.core.visible = false; return; }
				const { positions, uvs } = ribbon;
				let q = 0, walked = (index * 0.37) * tile;        // each line starts at a different place in the strip
				const hw = half * thin;
				// a normal per vertex (mitred at the bends), interpolated along each segment
				const normals = pts.map((p, i) => {
					const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)];
					const prev = i > 0 ? Math.atan2(p.y - a.y, p.x - a.x) : Math.atan2(b.y - p.y, b.x - p.x);
					const next = i < pts.length - 1 ? Math.atan2(b.y - p.y, b.x - p.x) : prev;
					const mid = (prev + next) / 2, stretch = Math.min(1.5, 1 / Math.max(0.3, Math.cos((next - prev) / 2)));
					return { x: -Math.sin(mid) * stretch, y: Math.cos(mid) * stretch };
				});
				for (let i = 1; i < pts.length && q < MAX_QUADS; i++) {
					const a = pts[i - 1], b = pts[i], na = normals[i - 1], nb = normals[i];
					const length = Math.hypot(b.x - a.x, b.y - a.y);
					if (length < 0.01) continue;
					let done = 0;
					while (done < length - 0.01 && q < MAX_QUADS) {
						const phase = (walked % tile) / tile, step = Math.min(length - done, (1 - phase) * tile);
						const f0 = done / length, f1 = (done + step) / length;
						const x0 = a.x + (b.x - a.x) * f0, y0 = a.y + (b.y - a.y) * f0, x1 = a.x + (b.x - a.x) * f1, y1 = a.y + (b.y - a.y) * f1;
						const n0x = na.x + (nb.x - na.x) * f0, n0y = na.y + (nb.y - na.y) * f0, n1x = na.x + (nb.x - na.x) * f1, n1y = na.y + (nb.y - na.y) * f1;
						const o = q * 8;
						positions[o] = x0 - n0x * hw; positions[o + 1] = y0 - n0y * hw;
						positions[o + 2] = x0 + n0x * hw; positions[o + 3] = y0 + n0y * hw;
						positions[o + 4] = x1 - n1x * hw; positions[o + 5] = y1 - n1y * hw;
						positions[o + 6] = x1 + n1x * hw; positions[o + 7] = y1 + n1y * hw;
						const ua = u0 + phase * uSpan, ub = u0 + (phase + step / tile) * uSpan;
						uvs[o] = ua; uvs[o + 1] = v0; uvs[o + 2] = ua; uvs[o + 3] = v1;
						uvs[o + 4] = ub; uvs[o + 5] = v0; uvs[o + 6] = ub; uvs[o + 7] = v1;
						walked += step; done += step; q++;
					}
				}
				positions.fill(0, q * 8);
				ribbon.geometry.getBuffer('aPosition').update();
				ribbon.geometry.getBuffer('aUV').update();
				ribbon.glow.visible = ribbon.core.visible = q > 0;
				ribbon.glow.tint = tintGlow ? props.tint : 0xffffff;
				ribbon.glow.alpha = fadeIn * (0.72 + 0.28 * beat);
				ribbon.core.alpha = fadeIn * (0.82 + 0.18 * beat);
			});

			heads.forEach((h, index) => {
				const pts = lines[index];
				if (!pts || pts.length < 2) { h.glow.visible = h.core.visible = false; h.last = ''; return; }
				const end = pts[pts.length - 1], prev = pts[pts.length - 2], sig = `${end.x.toFixed(1)},${end.y.toFixed(1)}`;
				if (sig !== h.last) { h.last = sig; h.movedAt = now; }
				const live = 1 - Math.min(1, Math.max(0, (now - h.movedAt - 60) / 250));
				h.glow.visible = h.core.visible = live > 0.01;
				if (!h.core.visible) return;
				const frame = Math.floor(t * HEAD.fps) % HEAD.frames, ang = Math.atan2(end.y - prev.y, end.x - prev.x);
				h.core.texture = headCore[frame]; h.glow.texture = headGlow[frame] ?? headCore[frame]; h.glow.renderable = headGlow.length > 0;
				for (const sp of [h.core, h.glow]) { sp.position.set(end.x, end.y); sp.rotation = ang; sp.setSize(cell * 0.9); sp.alpha = live; }
				h.glow.tint = tintGlow ? props.tint : 0xffffff;
			});
			for (const c of contacts.values()) c.seen = false;
			for (const node of props.nodes) {
				const c = contact(node.key, now);
				c.seen = true;
				const age = now - c.at, strikeFrame = Math.floor((age / 1000) * STRIKE.fps);
				c.glow.position.set(node.x, node.y); c.core.position.set(node.x, node.y);
				c.glow.tint = tintGlow ? props.tint : 0xffffff;
				if (strikeFrame < STRIKE.frames && strikeCore.length) {
					c.glow.texture = strikeGlow[strikeFrame] ?? strikeCore[strikeFrame]; c.core.texture = strikeCore[strikeFrame];
					c.glow.renderable = strikeGlow.length > 0;
					c.glow.setSize(cell * 1.05); c.core.setSize(cell * 1.05);
					c.glow.alpha = 1; c.core.alpha = 1;
				} else if (orbCore.length) {
					const orbFrame = Math.floor(t * ORB.fps) % ORB.frames, settle = Math.min(1, (age - (STRIKE.frames / STRIKE.fps) * 1000 + 160) / 160);
					c.glow.texture = orbGlow[orbFrame]; c.core.texture = orbCore[orbFrame];
					const size = cell * (0.3 + 0.04 * beat) * thin;
					c.glow.setSize(size); c.core.setSize(size);
					c.glow.alpha = settle * 0.9; c.core.alpha = settle;
				}
				else { c.glow.visible = c.core.visible = false; continue; }      // a style's node plays once and is gone
				c.glow.visible = c.core.visible = true;
			}
			for (const [key, c] of contacts) if (!c.seen) { c.glow.destroy(); c.core.destroy(); contacts.delete(key); }
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => {
			ticker.remove(update);
			for (const texture of [...strikeCore, ...strikeGlow, ...orbCore, ...orbGlow, ...headCore, ...headGlow]) texture.destroy(false);
			root.destroy({ children: true });
			for (const ribbon of ribbons) ribbon.geometry.destroy();
		};
	});
</script>
