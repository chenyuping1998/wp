<script lang="ts">
	/**
	 * The tease on a reel that could still bring the feature (anticipation).
	 *
	 * 2026-11-27 (user: keep improving the motion; no two games the same effect): this was one neon-tube
	 * column — wash, double rail, a beam running down, glows on the rails — in all three games, only the
	 * colours changed. Each game now teases in its own matter:
	 *   spray    paint running: drips keep sliding down both edges of the column, and comic tension marks
	 *            (three short strokes) jump above and below it on the pulse; the full tier runs thicker drips
	 *            in all three paints
	 *   gallery  the exhibit spotlight: a warm cone of light falls from above the board onto the column, dust
	 *            drifting in it, a thin gilt frame round the column; the full tier crosses a second cone
	 *   fjord    runes carved up both edges light one after another, climbing the column and starting again,
	 *            in the rune stone's cold light; on the full tier every rune is lit and the climb flares
	 * Soft or drawn light only: no stars, no hard rings (the user's rules). Ends when the reel stops.
	 */
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import { onMount } from 'svelte';
	import symbolManifest from '../game/artBriefSymbols.json';
	import type { Reel } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, BOARD_SIZES } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';
	import { isFullTier, tierIntensity, pulseRateMs } from '../game/anticipationFocus';

	type Props = {
		reel: Reel;
		magnitude?: number;
		oncomplete: () => void;
	};

	const props: Props = $props();
	const THEME = (symbolManifest as { theme?: string }).theme ?? 'spray';
	const ANT = ({
		spray: { main: 0xff4f8b, light: 0x7ff0ff, soft: 0xffb0d0 },
		gallery: { main: 0xc9a227, light: 0xe8d48b, soft: 0xffdf9e },
		fjord: { main: 0x4aa8e0, light: 0xbfeaff, soft: 0xd6f2ff },
	} as Record<string, { main: number; light: number; soft: number }>)[THEME] ?? { main: 0xc9a227, light: 0xe8d48b, soft: 0xffdf9e };
	const PAINT = [0xff4f8b, 0x2ec4e6, 0xffd23f];

	const fullTier = $derived(isFullTier(props.magnitude));
	const intensity = $derived(tierIntensity(props.magnitude));

	let pulse = $state(0);
	let elapsed = $state(0);
	let finished = $state(false);

	const x = $derived(getSymbolX(props.reel.reelIndex));
	const LEFT = $derived(x - SYMBOL_SIZE / 2);
	const H = BOARD_SIZES.height;
	const S = SYMBOL_SIZE;

	onMount(() => {
		const phase = props.reel.reelIndex * 0.9;
		const rate = pulseRateMs(props.reel.reelIndex, props.magnitude);
		const started = performance.now();
		let raf = 0;
		const tick = (now: number) => {
			elapsed = now - started;
			pulse = 0.5 + 0.5 * Math.sin(now / rate + phase);
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	$effect(() => {
		if (!finished && props.reel.reelState.motion === 'stopped') {
			finished = true;
			props.oncomplete();
		}
	});

	// ── spray: the drips (per rail, each its own phase, length and pace) ──
	const DRIPS = Array.from({ length: 8 }, (_, i) => ({ rail: i % 2, ph: (i * 0.37) % 1, len: 18 + ((i * 7) % 5) * 5, pace: 1300 + ((i * 3) % 4) * 220, c: i % 3 }));
	// ── gallery: dust in the cone ──
	const DUST = Array.from({ length: 10 }, (_, i) => ({ a: (i * 0.137) % 1, l: ((i * 0.61) % 1) * 2 - 1, sp: 0.05 + ((i * 3) % 5) * 0.012, ph: i * 1.7 }));
	// ── fjord: rune glyphs (unit box, y down) ──
	const GLYPHS = [
		[[0.35, 1, 0.35, 0], [0.35, 0.15, 0.75, 0], [0.35, 0.45, 0.75, 0.3]],
		[[0.5, 1, 0.5, 0], [0.2, 0.3, 0.5, 0], [0.5, 0, 0.8, 0.3]],
		[[0.5, 1, 0.5, 0], [0.5, 0.45, 0.2, 0.1], [0.5, 0.45, 0.8, 0.1]],
		[[0.3, 1, 0.3, 0], [0.3, 0, 0.7, 0.25], [0.7, 0.25, 0.3, 0.5], [0.3, 0.5, 0.75, 1]],
		[[0.3, 1, 0.3, 0], [0.3, 0, 0.7, 0.25], [0.7, 0.25, 0.3, 0.5], [0.3, 0.5, 0.7, 0.75], [0.7, 0.75, 0.3, 1]],
	];
	const RUNE_STEP = S * 0.5;
	const RUNES = Math.floor((H - S * 0.3) / RUNE_STEP);
</script>

<BoardContainer>
	<!-- the column itself, lit a little in the game's colour -->
	<Graphics
		draw={(g) => {
			g.clear();
			g.roundRect(LEFT + 3, 3, S - 6, H - 6, 10);
			g.fill({ color: ANT.main, alpha: (0.07 + 0.08 * pulse) * intensity });
		}}
	/>

	{#if THEME === 'spray'}
		<Graphics
			draw={(g) => {
				g.clear();
				// thin painted rails
				g.moveTo(LEFT + 4, 4).lineTo(LEFT + 4, H - 4).moveTo(LEFT + S - 4, 4).lineTo(LEFT + S - 4, H - 4);
				g.stroke({ width: 3, color: ANT.main, alpha: (0.55 + 0.3 * pulse) * intensity, cap: 'round' });
				// drips sliding down both edges
				const w = fullTier ? 5 : 3.5;
				for (const d of DRIPS) {
					const u = ((elapsed / d.pace + d.ph) % 1 + 1) % 1;
					const y = -d.len + u * (H + d.len * 2);
					const rx = d.rail ? LEFT + S - 4 : LEFT + 4;
					const c = fullTier ? PAINT[d.c] : ANT.main;
					const a = Math.min(1, Math.min(u, 1 - u) * 8) * intensity;
					g.moveTo(rx, Math.max(0, y - d.len)).lineTo(rx, Math.min(H, y));
					g.stroke({ width: w, color: c, alpha: a, cap: 'round' });
					if (y > 0 && y < H) g.circle(rx, y, w * 0.85).fill({ color: c, alpha: a });
				}
				// comic tension marks above and below the column, jumping on the pulse
				const len = (fullTier ? 12 : 8) + 6 * pulse;
				for (const [cy, dir] of [[-6, -1], [H + 6, 1]]) {
					for (const ang of [-0.5, 0, 0.5]) {
						const dx = Math.sin(ang) * len;
						const dy = Math.cos(ang) * len * dir;
						const ox = Math.sin(ang) * 6;
						const oy = Math.cos(ang) * 6 * dir;
						g.moveTo(x + ox, cy + oy).lineTo(x + ox + dx, cy + oy + dy);
					}
				}
				g.stroke({ width: 3.5, color: 0x1b1033, alpha: 0.8 * intensity, cap: 'round' });
				for (const [cy, dir] of [[-6, -1], [H + 6, 1]]) {
					for (const ang of [-0.5, 0, 0.5]) {
						const dx = Math.sin(ang) * len;
						const dy = Math.cos(ang) * len * dir;
						const ox = Math.sin(ang) * 6;
						const oy = Math.cos(ang) * 6 * dir;
						g.moveTo(x + ox, cy + oy).lineTo(x + ox + dx, cy + oy + dy);
					}
				}
				g.stroke({ width: 2, color: ANT.light, alpha: (0.6 + 0.4 * pulse) * intensity, cap: 'round' });
			}}
		/>
	{:else if THEME === 'gallery'}
		<!-- the spotlight cone: stretched soft light, widening as it falls; the full tier crosses a second -->
		{#each fullTier ? [0, -1, 1] : [0] as side (side)}
			<Container x={x + side * S * 1.6} y={-S * 1.1} rotation={-side * 0.42}>
				{#each [0, 1, 2, 3, 4, 5] as k (k)}
					{@const f = (k + 0.5) / 6}
					<Sprite key="fxGlow" anchor={0.5} x={0} y={f * (H + S * 1.1) * (side ? 1.05 : 1)} width={S * (0.35 + 0.95 * f)} height={(H + S * 1.1) / 3} tint={side ? 0xfff0c8 : ANT.soft} blendMode="add" alpha={(side ? 0.08 : 0.12) * (0.75 + 0.25 * pulse) * (0.6 + 0.4 * f) * intensity} />
				{/each}
			</Container>
		{/each}
		{#each DUST as d, i (i)}
			{@const a = ((d.a + (elapsed / 1000) * d.sp) % 1)}
			<Sprite key="fxGlow" anchor={0.5} x={x + d.l * S * (0.18 + 0.32 * a) + Math.sin(elapsed / 900 + d.ph) * 4} y={a * H} width={S * 0.07} height={S * 0.07} tint={0xfff6dc} blendMode="add" alpha={0.5 * Math.sin(Math.PI * a) * intensity} />
		{/each}
		<!-- the pool where it lands, and a thin gilt frame -->
		<Sprite key="fxGlow" anchor={0.5} {x} y={H - S * 0.2} width={S * 1.5} height={S * 0.45} tint={ANT.soft} blendMode="add" alpha={(0.25 + 0.15 * pulse) * intensity} />
		<Graphics
			draw={(g) => {
				g.clear();
				g.rect(LEFT + 3, 3, S - 6, H - 6).stroke({ width: 2, color: ANT.main, alpha: (0.5 + 0.3 * pulse) * intensity });
				g.rect(LEFT + 7, 7, S - 14, H - 14).stroke({ width: 1, color: ANT.light, alpha: (0.35 + 0.35 * pulse) * intensity });
			}}
		/>
	{:else}
		<!-- runes climbing both edges -->
		<Graphics
			draw={(g) => {
				g.clear();
				const climb = (elapsed / (fullTier ? 900 : 1300)) % 1;
				for (const rail of [0, 1]) {
					const cx = rail ? LEFT + S - 11 : LEFT + 11;
					for (let i = 0; i < RUNES; i++) {
						const cy = H - S * 0.3 - i * RUNE_STEP;
						// the light climbs: this rune is lit as the wave passes it, then fades back to a glimmer
						const d = (climb - i / RUNES + 1) % 1;
						const lit = Math.max(fullTier ? 0.55 : 0.12, Math.exp(-d * 9));
						const glyph = GLYPHS[(i + rail * 2) % GLYPHS.length];
						const gw = 10;
						const gh = 16;
						const path = () => {
							for (const [x0, y0, x1, y1] of glyph) g.moveTo(cx - gw / 2 + x0 * gw, cy - gh / 2 + y0 * gh).lineTo(cx - gw / 2 + x1 * gw, cy - gh / 2 + y1 * gh);
						};
						path();
						g.stroke({ width: 5, color: ANT.main, alpha: 0.35 * lit * intensity, cap: 'round' });
						path();
						g.stroke({ width: 2, color: lit > 0.6 ? 0xffffff : ANT.light, alpha: lit * intensity, cap: 'round' });
					}
				}
			}}
		/>
		<!-- the flare where the climb is -->
		{#each [0, 1] as rail (rail)}
			{@const climb = (elapsed / (fullTier ? 900 : 1300)) % 1}
			<Sprite key="fxGlow" anchor={0.5} x={rail ? LEFT + S - 11 : LEFT + 11} y={H - S * 0.3 - climb * RUNES * RUNE_STEP} width={S * 0.5} height={S * 0.5} tint={ANT.light} blendMode="add" alpha={(fullTier ? 0.55 : 0.35) * intensity} />
		{/each}
	{/if}
</BoardContainer>
