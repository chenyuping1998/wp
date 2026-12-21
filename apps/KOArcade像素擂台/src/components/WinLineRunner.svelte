<script lang="ts">
	import { onMount } from 'svelte';
	import type { Texture } from 'pixi.js';
	import { BaseSprite, Container, Text, getContextApp } from 'pixi-svelte';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';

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
		/** 12-19 KO: this line counts its hits out loud, fighting-game style (the lead line of a volley only) */
		combo?: boolean;
	};

	const props: Props = $props();
	const app = getContextApp();
	const assets = $derived((app.stateApp.loadedAssets ?? {}) as Record<string, Texture | Texture[]>);
	const sheet = (key: string): Texture[] => {
		const list = assets[key];
		return Array.isArray(list) ? list : [];
	};

	const ART = SYMBOL_WIDTH / 64;
	// 12-19 KO: the fist is the line's star now — a third bigger, and every paying cell takes a full-size hit
	const SIZE: Record<HeroId, number> = { knight: 1.25, mage: 1.3, archer: 1.3 };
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

	// 12-19 the strike is the fighter's own drawn fist (第 3 批), the hit is KO's blunt hit (design/build_ko_fx.py)
	const FIST: Record<HeroId, string> = { knight: 'koMasterFist', archer: 'koWrestlerFist', mage: 'koRobotFist' };
	const projFrames = $derived(sheet(FIST[props.hero]));
	const hitFrames = $derived(sheet(`kofx_hit_${props.hero}`));
	const frameAt = (ms: number) => {
		const n = projFrames.length;
		if (!n) return null;
		const f = Math.floor((Math.max(0, ms) / 1000) * 15);
		// the crescent opens once and holds its widest drawing; the fireball and the arrow loop
		return projFrames[f % n];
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
	/**
	 * 12-19 KO combo counter (動畫需求單: fighting-game feel; Fang Frenzy's direction — the line is a little show):
	 * every paying cell the fist reaches counts — 1 HIT, 2 HITS … — popped over that cell in hard steps (1.7× →
	 * 1.25× → 1×), rising, warmer with every hit; the last one, three hits and up, reads "N HIT COMBO!" and holds.
	 */
	const COMBO_TINT = [0xffffff, 0xffffff, 0xffe068, 0xffb04a, 0xff7a3a, 0xff4a7a];
	const combo = $derived.by(() => {
		if (!props.combo || t < 0 || !props.hits.length) return null;
		let count = 0;
		for (const reel of props.hits) if (t >= reel * props.hopMs) count += 1;
		if (!count) return null;
		const reel = props.hits[count - 1];
		const age = t - reel * props.hopMs;
		const final = count === props.hits.length;
		const life = final ? 1000 : 480;
		if (age > life) return null;
		const p = props.points[reel];
		if (!p) return null;
		const text = final && count >= 3 ? `${count} HIT COMBO!` : `${count} HIT${count > 1 ? 'S' : ''}`;
		const pop = age < 50 ? 1.7 : age < 100 ? 1.25 : 1;
		const rise = Math.min(3, Math.floor(age / 60)) * SYMBOL_WIDTH * 0.03;
		const alpha = age < life - 160 ? 1 : age < life - 80 ? 0.6 : 0.3;
		return { text, x: p.x, y: p.y - SYMBOL_WIDTH * 0.42 - rise, scale: pop * (final && count >= 3 ? 1.25 : 1), alpha, tint: COMBO_TINT[Math.min(count, 5)] };
	});
	const comboStyle = {
		fontFamily: DISPLAY_FONT,
		fontWeight: DISPLAY_FONT_WEIGHT,
		fontSize: Math.round(SYMBOL_WIDTH * 0.2),
		fill: 0xffffff,
		stroke: { color: 0x14021b, width: Math.round(SYMBOL_WIDTH * 0.05), join: 'round' as const },
		letterSpacing: 1,
	};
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
		width={b.tex.orig.width * k * 0.9}
		height={b.tex.orig.height * k * 0.9}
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
{#if combo}
	<Container x={combo.x} y={combo.y} scale={combo.scale} alpha={combo.alpha}>
		<Text text={combo.text} anchor={0.5} style={{ ...comboStyle, fill: combo.tint }} />
	</Container>
{/if}
