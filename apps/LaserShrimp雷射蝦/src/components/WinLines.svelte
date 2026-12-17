<script lang="ts" module>
	import type { LineWin } from '../game/typesBookEvent';

	export type EmitterEventWinLines =
		| { type: 'winLinesShow'; wins: LineWin[]; turbo: boolean }
		| { type: 'winLinesHide' };
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { clamp01, ease, lerp, playMotion, reducedMotion } from '../game/motion';
	import { getContext } from '../game/context';
	import { cellKey } from '../game/stateGame.svelte';
	import { cellCenter } from '../game/utils';
	import type { Position } from '../game/types';
	import config from '../game/config';
	import { animationTier } from '../game/animationTier';

	const context = getContext();
	const color = 0x62f4db;
	const core = 0xe5fff8;
	type Point = ReturnType<typeof cellCenter>;
	type Edge = { from: Point; to: Point; at: number };
	type Node = { position: Position; at: number; point: Point; end: boolean; charged: boolean };
	type Route = { scored: Edge[]; tails: Edge[]; nodes: Map<string, Node> };
	type Shown = Route & { age: number; trace: number; reelTime: number; still: boolean };
	let shown = $state.raw<Shown | null>(null);
	let token = 0;

	function paths(wins: LineWin[], reelTime: number, stagger: number): Route {
		const scored = new Map<string, Edge>();
		const tails = new Map<string, Edge>();
		const nodes = new Map<string, Node>();
		const point = (position: LineWin['positions'][number]) => {
			const { x, y } = cellCenter(position);
			return { x, y: y + 33 };
		};
		for (const [index, win] of wins.entries()) {
			const trail = [...win.positions];
			const delay = Math.min(index, 3) * stagger;
			for (const [i, position] of win.positions.entries()) {
				const key = cellKey(position);
				const end = i === win.positions.length - 1;
				const previous = nodes.get(key);
				if (previous) {
					previous.end ||= end;
				} else {
					nodes.set(key, { position, at: delay + position.reel * reelTime, point: point(position),
						end, charged: context.stateGame.cellFactors[key] > 1 });
				}
			}
			const rows = (config.paylines as Record<string, readonly number[]>)[String(win.meta.lineIndex + 1)];
			if (rows) for (let reel = trail.length; reel < rows.length; reel++) trail.push({ reel, row: rows[reel] + 1 });
			for (let i = 1; i < trail.length; i++) {
				const from = trail[i - 1];
				const to = trail[i];
				const key = cellKey(from) + '>' + cellKey(to);
				const edges = i < win.positions.length ? scored : tails;
				if (!edges.has(key)) edges.set(key, { from: point(from), to: point(to), at: delay + from.reel * reelTime });
			}
		}
		// Paths that share part of a route illuminate it once, even if they score separately.
		return { scored: [...scored.values()], tails: [...tails].filter(([key]) => !scored.has(key)).map(([, edge]) => edge), nodes };
	}

	function run(g: PixiGraphics, { from, to }: Edge, start: number, end: number) {
		g.moveTo(lerp(from.x, to.x, start), lerp(from.y, to.y, start))
			.lineTo(lerp(from.x, to.x, end), lerp(from.y, to.y, end));
	}

	function draw(g: PixiGraphics) {
		if (!shown) return;
		const { scored, tails, nodes, age, trace, reelTime, still } = shown;
		const tailLight = ease((age - trace) / 108);
		if (tailLight > 0 && tails.length) {
			for (const edge of tails) {
				run(g, edge, .18, .38);
				run(g, edge, .53, .73);
			}
			g.stroke({ color: 0x5694ac, width: 2, alpha: tailLight * .50, cap: 'round' });
		}
		const settle = ease((age - trace) / 128);
		const edges = scored.map((edge) => ({ edge, head: clamp01((age - edge.at) / reelTime) }))
			.filter(({ head }) => head > 0);
		if (!edges.length) return;
		for (const layer of [
			{ color, width: 17, alpha: lerp(.22, .11, settle) },
			{ color, width: 7, alpha: lerp(.68, .40, settle) },
			{ color: core, width: 2.6, alpha: lerp(.88, .69, settle) },
		]) {
			for (const { edge, head } of edges) run(g, edge, 0, head);
			g.stroke({ ...layer, cap: 'round' });
		}
		if (!still) for (const { edge, head } of edges) {
			if (head >= 1) continue;
			const x = lerp(edge.from.x, edge.to.x, head), y = lerp(edge.from.y, edge.to.y, head);
			run(g, edge, Math.max(0, head - .34), head);
			g.stroke({ color: core, width: 5.5, alpha: .86, cap: 'round' });
			g.circle(x, y, 7.8).fill({ color, alpha: .47 });
			g.circle(x, y, 3.1).fill(core);
		}
		for (const node of nodes.values()) {
			const since = age - node.at;
			if (since < 0) continue;
			const { x, y } = node.point;
			const tone = node.charged ? 0xffd27b : color;
			const flash = still ? 0 : 1 - ease(since / 155);
			const radius = node.end ? 4.6 : 3.4;
			g.circle(x, y, radius + 4 * flash).fill({ color: tone, alpha: .21 + flash * .46 });
			g.circle(x, y, radius * .55).fill({ color: node.charged ? tone : core, alpha: .91 });
			if (!flash) continue;
			const spread = radius + 14 * ease(since / 155);
			for (const side of [-1, 1]) {
				g.moveTo(x + side * spread, y - 4).quadraticCurveTo(x + side * (spread + 5), y, x + side * spread, y + 4)
					.stroke({ color: tone, width: 1.9, alpha: flash * .84, cap: 'round' });
			}
		}
	}

	const hide = () => {
		token++;
		shown = null;
		context.stateGame.winLitCells = null;
		context.stateGame.winClock = -1;
	};
	onDestroy(hide);

	context.eventEmitter.subscribeOnMount({
		winLinesHide: hide,
		winLinesShow: async ({ wins, turbo }) => {
			const lines = wins.filter((win) => win.positions.length > 1);
			if (!lines.length) return;
			const mine = ++token;
			const lastReel = Math.max(...lines.flatMap((win) => win.positions).map((position) => position.reel));
			const rapid = turbo && animationTier() === 2;
			const gap = rapid ? 105 : turbo ? 116 : 132;
			const trace = rapid ? 182 : turbo ? 195 : 220;
			const stagger = rapid ? 11 : turbo ? 14 : 20;
			const reelTime = (trace - Math.min(lines.length - 1, 3) * stagger) / lastReel;
			const routes = paths(lines, reelTime, stagger);
			context.stateGame.winLitCells = [...routes.nodes.keys()];
			if (reducedMotion()) {
				shown = { ...routes, age: trace + 160, trace, reelTime, still: true };
				context.stateGame.winClock = 128;
				await playMotion(240, () => {}, () => mine === token);
				return;
			}

			const lit = new Set<string>();
			const reactions: Promise<unknown>[] = [];
			const beats = Math.min(lines.length, turbo ? 2 : 3);
			let sounded = 0;
			context.stateGame.winClock = 0;
			await playMotion((beats - 1) * gap + trace + 160, (age) => {
				shown = { ...routes, age, trace, reelTime, still: false };
				context.stateGame.winClock = age;
				for (const [key, { position, at }] of routes.nodes) {
					if (age < at || lit.has(key)) continue;
					lit.add(key);
					reactions.push(context.eventEmitter.broadcastAsync({ type: 'boardWithAnimateSymbols', symbolPositions: [position] }));
				}
				while (sounded < beats && age >= trace + sounded * gap) {
					context.eventEmitter.broadcast({ type: 'soundCue', cue: 'line', variant: sounded++ });
				}
			}, () => mine === token);
			if (mine === token) await Promise.all(reactions);
		},
	});
</script>

<Graphics label="Winning paylines" blendMode="add" {draw} />

