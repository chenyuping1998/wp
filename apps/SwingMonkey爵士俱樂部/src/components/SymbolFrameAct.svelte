<script lang="ts">
	/**
	 * One drawn symbol act (game/symbolFrameAct.ts). The act says where it stands between which two drawings and what the
	 * symbol does on its card; this pushes the drawing's mesh there and shows it, one mesh, one drawing at a time.
	 *
	 * ON THE BAND (game/jazzBand.ts): a win plans the symbol's phrase on the running music. The first copy of an
	 * instrument plays its notes, and every copy HITS on every one of them.
	 *
	 * Its shadow is the same mesh in ink, left on the card while the drawing stands off it.
	 */
	import { onMount } from 'svelte';
	import { Graphics, getContextApp, getContextParent } from 'pixi-svelte';
	import { Container, Mesh, MeshGeometry, Texture, type Graphics as PixiGraphics } from 'pixi.js';
	import { stateBetDerived } from 'state-shared';
	import { SYMBOL_SIZE } from '../game/constants';
	import type { getSymbolInfo } from '../game/utils';
	import { getContext } from '../game/context';
	import { MESH_WINS } from '../game/meshWin';
	import { INSTRUMENTS, claimActEnd, claimPhrase, planPhrase } from '../game/jazzBand';
	import { SYMBOL_FRAMES, badgeAt, frameAct, frameActKey, type PointFrame } from '../game/symbolFrameAct';
	import { createInkNotes } from '../game/inkNote';

	type Props = {
		symbolName: string;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		mode: 'land' | 'idle' | 'win' | 'catch';
		showWinFrame?: boolean;
		/** catch: performance.now() at which each record reaches the hat */
		catches?: readonly number[];
		oncomplete?: () => void;
		/** the record's label as the act moves it (SackBadge) */
		onbadge?: (frame: PointFrame) => void;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();
	const context = getContext();

	// SymbolMeshWin's pay frame: an ink-red keyline under a paper one
	const FRAME = 0xf3e9d2, KEYLINE = 0xd9342b;
	const drawFrame = (g: PixiGraphics) => {
		g.clear();
		if (!props.showWinFrame) return;
		const w = SYMBOL_SIZE * props.symbolInfo.sizeRatios.width;
		const h = SYMBOL_SIZE * props.symbolInfo.sizeRatios.height;
		const inset = SYMBOL_SIZE * 0.02;
		g.roundRect(-w / 2 + inset + 2, -h / 2 + inset + 2, w - inset * 2, h - inset * 2, SYMBOL_SIZE * 0.05).stroke({ width: 2, color: KEYLINE });
		g.roundRect(-w / 2 + inset, -h / 2 + inset, w - inset * 2, h - inset * 2, SYMBOL_SIZE * 0.05).stroke({ width: 2, color: FRAME });
	};

	onMount(() => {
		const name = props.symbolName;
		const start = performance.now();
		let speed = props.mode === 'win' ? stateBetDerived.timeScale() : 1;
		let hits: number[] = [];
		if (props.mode === 'win') {
			const plan = planPhrase(name, MESH_WINS[name]?.durationMs ?? 1440, speed, start);
			if (plan.notes.length && claimPhrase(name)) context.eventEmitter.broadcast({ type: 'soundJazzNotes', notes: plan.notes });
			if (plan.onBand) speed = 1;
			hits = plan.hits.map((ms) => ms * speed);
		} else if (props.mode === 'catch') hits = (props.catches ?? []).map((ms) => ms - start);
		const act = frameAct(name, props.mode, hits);
		if (props.mode === 'win') claimActEnd(start + act.ms / speed);

		let finished = false;
		const finish = () => {
			if (finished) return;
			finished = true;
			props.onbadge?.(badgeAt(name, 0));
			props.oncomplete?.();
		};
		// the end is promised even if the ticker stops (a hidden tab)
		const safety = setTimeout(finish, act.ms / speed + 400);

		const entry = SYMBOL_FRAMES.symbols[name];
		const atlas = app.stateApp.loadedAssets?.[frameActKey(name)] as Texture | undefined;
		const still = app.stateApp.loadedAssets?.[props.symbolInfo.assetKey] as Texture | undefined;
		if (!atlas || !entry || !still) {
			finish();
			return () => clearTimeout(safety);
		}

		// ── the mesh: GRID x GRID cells over the drawing, points about the symbol's foot ──
		const { grid, cols, space } = SYMBOL_FRAMES;
		const side = grid + 1, count = side * side;
		/** one px of the drawings = this many display px */
		const k = (SYMBOL_SIZE * props.symbolInfo.sizeRatios.width) / space;
		const foot = entry.foot * k;
		const stillGrid = new Float32Array(count * 2), celGrid = new Float32Array(count * 2);
		const positions = new Float32Array(count * 2), uvs = new Float32Array(count * 2);
		const indices = new Uint32Array(grid * grid * 6);
		for (let j = 0, n = 0; j < side; j++)
			for (let i = 0; i < side; i++, n += 2) {
				stillGrid[n] = (i / grid - 0.5) * space * k;
				stillGrid[n + 1] = (j / grid - 0.5) * space * k - foot;
				celGrid[n] = (entry.x + (i / grid) * entry.w) * k;
				celGrid[n + 1] = (entry.y + (j / grid) * entry.h) * k - foot;
			}
		for (let j = 0, n = 0; j < grid; j++)
			for (let i = 0; i < grid; i++, n += 6) {
				const a = j * side + i;
				indices.set([a, a + 1, a + side, a + 1, a + side + 1, a + side], n);
			}
		positions.set(stillGrid);
		const geometry = new MeshGeometry({ positions, uvs, indices });
		const body = new Mesh({ geometry, texture: still });
		const shadow = new Mesh({ geometry, texture: still });
		shadow.tint = 0x000000;
		shadow.alpha = 0;
		const root = new Container({ label: `${props.mode} ${name}`, eventMode: 'none' });
		root.addChild(shadow, body);
		parent.parent.addChild(root);
		const notes = props.mode === 'win' && INSTRUMENTS.includes(name) ? createInkNotes(root) : null;

		/** 0 and 7: the still; 1..6: the cels */
		let shown = -1;
		const show = (drawing: number) => {
			if (drawing === shown) return;
			shown = drawing;
			const cel = drawing >= 1 && drawing <= 6 ? drawing - 1 : -1;
			const texture = cel < 0 ? still : atlas;
			const [u0, v0, u1, v1] = cel < 0 ? [0, 0, 1, 1] : [
				((cel % cols) * entry.w) / atlas.width, (Math.floor(cel / cols) * entry.h) / atlas.height,
				((cel % cols + 1) * entry.w) / atlas.width, ((Math.floor(cel / cols) + 1) * entry.h) / atlas.height,
			];
			for (let j = 0, n = 0; j < side; j++)
				for (let i = 0; i < side; i++, n += 2) {
					uvs[n] = u0 + ((u1 - u0) * i) / grid;
					uvs[n + 1] = v0 + ((v1 - v0) * j) / grid;
				}
			geometry.getBuffer('aUV').update();
			if (body.texture !== texture) body.texture = shadow.texture = texture;
		};

		const draw = (ms: number) => {
			const pose = act.pose(ms);
			const from = Math.max(0, Math.min(6, Math.floor(pose.at)));
			const u = Math.max(0, Math.min(1, pose.at - from));
			// the first half pushes the drawing we leave, the second pulls back the one we reach
			const second = u >= 0.5;
			const drawing = second ? from + 1 : from;
			const push = (second ? 1 - u : u) * k;
			const move = second ? entry.moves[from].b : entry.moves[from].f;
			const base = drawing >= 1 && drawing <= 6 ? celGrid : stillGrid;
			show(drawing);
			for (let n = 0; n < positions.length; n++) positions[n] = base[n] + move[n] * push;
			geometry.getBuffer('aPosition').update();
			const turn = (pose.rock * Math.PI) / 180;
			body.position.set(pose.x, foot - pose.lift);
			body.scale.set(pose.sx, pose.sy);
			body.rotation = turn;
			shadow.position.set(pose.x + 3 + 5 * pose.air, foot + 2 + 4 * pose.air);
			shadow.scale.copyFrom(body.scale);
			shadow.rotation = turn;
			shadow.alpha = 0.3 * pose.air;
			notes?.draw(ms);
			if (props.onbadge) {
				// the label goes with the squash as well: about the foot, in SackBadge's 256 canvas
				const badge = badgeAt(name, pose.at);
				const y = 128 + (entry.foot * 256) / space;
				props.onbadge({ x: 128 + (badge.x - 128) * pose.sx, y: y + (badge.y - y) * pose.sy, rot: 0, sx: badge.sx * pose.sx, sy: badge.sy * pose.sy });
			}
		};
		if (notes) {
			// a printed note leaves the instrument on the beats: the sax's from its bell, the others' over the body
			const [ox, oy] = name === 'H1' ? [0.34, -0.2] : name === 'H2' ? [0.12, -0.3] : [0.2, -0.22];
			const size = SYMBOL_SIZE * props.symbolInfo.sizeRatios.width;
			hits.forEach((hit, i) => {
				if (name !== 'H3' || i % 3 === 0) notes.add(hit, ox * size * (i % 2 ? 0.55 : 1), oy * size, i);
			});
		}

		draw(0);
		const update = () => {
			if (finished) return;
			const ms = (performance.now() - start) * speed;
			draw(Math.min(ms, act.ms));
			if (ms >= act.ms) finish();
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => {
			clearTimeout(safety);
			ticker.remove(update);
			root.destroy({ children: true });
			geometry.destroy();
		};
	});
</script>

<Graphics draw={drawFrame} />
