<script lang="ts">
	import { onMount } from 'svelte';
	import type { Texture } from 'pixi.js';
	import { BaseSprite, getContextApp } from 'pixi-svelte';

	import { SYMBOL_WIDTH } from '../game/constants';

	/**
	 * Hero Squad 12-12: the picked hero's own strike runs each winning line (it used to be a soft glow ball).
	 *
	 *   knight  the sword crescent (fx/proj_knight) flies flat along the line, three afterimages behind it
	 *   mage    the fireball (fx/proj_mage) with a trail of embers stepping down in three hard alpha steps
	 *   archer  the arrow (fx/proj_archer), quick and thin, one afterimage (it reads as speed, not as smoke)
	 *
	 * Travel is hop-timed: the strike crosses one reel every `hopMs` (WinLines sets it to a 16th note of the
	 * playing BGM, game/musicClock.ts), so each winning cell is hit — burst + sound — on the music's grid.
	 * Each winning cell bursts with the hero's hit sheet (fx/hit_*) at a third of its HERO size.
	 */
	type Point = { x: number; y: number };
	type HeroId = 'knight' | 'mage' | 'archer';

	type Props = {
		points: Point[];
		color: number;
		hero: HeroId;
		/** ms before this runner starts (volley stagger) */
		delay?: number;
		/** shrinks when many lines run at once so the board stays readable */
		scale?: number;
		/** ms per reel crossed */
		hopMs: number;
		settleMs?: number;
		/** reels whose cell on this line paid: they burst as the strike reaches them */
		hits: number[];
		/** fired as the strike reaches each reel (0 at the start), so symbols light up in its wake */
		onreel?: (reelIndex: number) => void;
		oncomplete?: () => void;
	};

	const props: Props = $props();
	const app = getContextApp();
	const assets = $derived((app.stateApp.loadedAssets ?? {}) as Record<string, Texture | Texture[]>);
	const sheet = (key: string): Texture[] => {
		const list = assets[key];
		return Array.isArray(list) ? list : [];
	};

	const ART = SYMBOL_WIDTH / 64;
	const SIZE: Record<HeroId, number> = { knight: 0.95, mage: 1.05, archer: 1.35 };
	const GHOSTS: Record<HeroId, number> = { knight: 3, mage: 4, archer: 1 };
	/** ms between afterimages */
	const GHOST_STEP = 34;
	const HIT_FPS = 24;

	const settleMs = $derived(props.settleMs ?? 120);
	const hops = $derived(Math.max(1, props.points.length - 1));
	const travelMs = $derived(props.hopMs * hops);
	const k = $derived(ART * (props.scale ?? 1));

	let t = $state(-1); // ms since this runner's own start; < 0 while delayed
	let reported = -1;
	const report = (reel: number) => {
		for (let r = reported + 1; r <= reel; r++) props.onreel?.(r);
		if (reel > reported) reported = reel;
	};

	onMount(() => {
		let raf = 0;
		let start = 0;
		let arrived = false;
		const tickFn = (now: number) => {
			if (!start) start = now + (props.delay ?? 0);
			t = now - start;
			if (t >= 0) report(Math.min(hops, Math.floor(t / props.hopMs)));
			// arrival is the payoff (the value plate pops); the last bursts and the fade play on after it
			if (!arrived && t >= travelMs) {
				arrived = true;
				report(hops);
				props.oncomplete?.();
			}
			if (t >= travelMs + settleMs + 600) return;
			raf = requestAnimationFrame(tickFn);
		};
		raf = requestAnimationFrame(tickFn);
		return () => cancelAnimationFrame(raf);
	});

	/** position and heading `ms` into the run: each hop eases in (a strike lands, it does not glide) */
	const poseAt = (ms: number) => {
		const u = Math.min(hops, Math.max(0, ms / props.hopMs));
		const i = Math.min(hops - 1, Math.floor(u));
		const f = u - i;
		const e = props.hero === 'archer' ? f : 1 - (1 - f) ** 2;
		const a = props.points[i];
		const b = props.points[i + 1] ?? a;
		return { x: a.x + (b.x - a.x) * e, y: a.y + (b.y - a.y) * e, rot: Math.atan2(b.y - a.y, b.x - a.x) };
	};

	const projFrames = $derived(sheet(`hsfx_proj_${props.hero}`));
	const hitFrames = $derived(sheet(`hsfx_hit_${props.hero}`));
	const frameAt = (ms: number) => {
		const n = projFrames.length;
		if (!n) return null;
		const f = Math.floor((Math.max(0, ms) / 1000) * 15);
		// the crescent opens once and holds its widest drawing; the fireball and the arrow loop
		return projFrames[props.hero === 'knight' ? Math.min(n - 1, Math.min(2, f)) : f % n];
	};

	const flying = $derived(t >= 0 && t < travelMs + settleMs);
	const alpha = $derived(t < travelMs ? 1 : Math.max(0, 1 - (t - travelMs) / settleMs));
	const head = $derived(poseAt(t));
	const headTex = $derived(frameAt(t));
	/** afterimages: the strike's own drawing a few steps back, tinted to the line, three hard alpha steps */
	const ghosts = $derived.by(() => {
		if (!flying) return [];
		const out: { x: number; y: number; rot: number; tex: Texture; a: number; s: number }[] = [];
		for (let g = 1; g <= GHOSTS[props.hero]; g++) {
			const ms = t - g * GHOST_STEP;
			if (ms < 0 || ms > travelMs) continue;
			const tex = frameAt(ms);
			if (!tex) continue;
			const p = poseAt(ms);
			out.push({ ...p, tex, a: [0.55, 0.35, 0.2, 0.12][g - 1] * alpha, s: 1 - g * 0.08 });
		}
		return out;
	});
	/** the winning cells' bursts: each starts when the strike reaches its reel */
	const bursts = $derived.by(() => {
		if (t < 0 || !hitFrames.length) return [];
		return props.hits
			.map((reel) => {
				const age = t - reel * props.hopMs;
				const f = Math.floor((age / 1000) * HIT_FPS);
				if (age < 0 || f >= hitFrames.length) return null;
				const p = props.points[reel];
				return p ? { x: p.x, y: p.y, tex: hitFrames[f] } : null;
			})
			.filter((b): b is { x: number; y: number; tex: Texture } => !!b);
	});
</script>

{#each bursts as b, i (i)}
	<BaseSprite
		texture={b.tex}
		x={b.x}
		y={b.y + SYMBOL_WIDTH * 0.12}
		anchor={b.tex.defaultAnchor ?? { x: 0.5, y: 0.5 }}
		width={b.tex.orig.width * k * 0.5}
		height={b.tex.orig.height * k * 0.5}
		roundPixels
	/>
{/each}
{#if flying}
	{#each ghosts as g, i (i)}
		<BaseSprite
			texture={g.tex}
			x={g.x}
			y={g.y}
			rotation={g.rot}
			anchor={g.tex.defaultAnchor ?? { x: 0.5, y: 0.5 }}
			width={g.tex.orig.width * k * SIZE[props.hero] * g.s}
			height={g.tex.orig.height * k * SIZE[props.hero] * g.s}
			tint={props.color}
			alpha={g.a}
			roundPixels
		/>
	{/each}
	{#if headTex}
		<BaseSprite
			texture={headTex}
			x={head.x}
			y={head.y}
			rotation={head.rot}
			anchor={headTex.defaultAnchor ?? { x: 0.5, y: 0.5 }}
			width={headTex.orig.width * k * SIZE[props.hero]}
			height={headTex.orig.height * k * SIZE[props.hero]}
			{alpha}
			roundPixels
		/>
	{/if}
{/if}
