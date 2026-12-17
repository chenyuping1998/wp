<script lang="ts">
	/**
	 * MG ↔ FG transition (SPEC §2.6, ART_BRIEF waTrans*: a sand wave, the ball emblem, lights coming on), on art
	 * batch E (tanLinesScene/transition: sand wave b, ball emblem a, ray wheel a):
	 *
	 *   0.00–0.52  a wave of sand sweeps in from the left; its crest leaves the right edge as the screen is covered
	 *              → `onblack` (the caller swaps the scene in here, out of sight)
	 *   0.52–0.90  the ball emblem pops out at the centre, the ray wheel opening behind it
	 *   …–1.50     held: the rays turn, the emblem sways, twelve lamps round it light one by one
	 *   1.50       `onreveal`: the caller brings its next card in now, so it is uncovered rather than drawn over the emblem
 *   1.50–2.26  the sand runs on to the right — its trailing edge (the same crest, mirrored) sweeps across and
	 *              uncovers the new scene — while the emblem and the rays swell and fade
	 *
	 * The band is one piece: [mirrored crest][flat sand][crest]. The flat part is the wave body's own colour
	 * (median of its solid region), so the seam with the painted crests does not show at speed.
	 */
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';

	type Props = { onblack?: () => void; onreveal?: () => void; oncomplete: () => void };
	const props: Props = $props();
	const context = getContext();

	const SWEEP_MS = 520;
	const BURST_MS = 380;
	const HOLD_MS = 600;
	const REVEAL_MS = 760;
	const TOTAL_MS = SWEEP_MS + BURST_MS + HOLD_MS + REVEAL_MS;
	const COVER_AT = SWEEP_MS;
	const REVEAL_AT = SWEEP_MS + BURST_MS + HOLD_MS;

	/** sand_wave.webp: 679×1080, solid on every row from its faded back edge up to x 207, body median #f4be64 */
	const WAVE = { w: 679, h: 1080, solid: 207 };
	const SAND = 0xf4be64;
	const EMBLEM = { w: 698, h: 720 };
	const LAMPS = 12;

	let elapsed = $state(0);
	let blackFired = false;
	let revealFired = false;
	let completed = false;

	const sizes = $derived(context.stateLayoutDerived.canvasSizes());
	const unit = $derived(Math.min(sizes.width, sizes.height));
	const clamp = (n: number) => Math.max(0, Math.min(1, n));
	const easeInOut = (t: number) => (t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2);
	const easeIn = (t: number) => t * t;
	const easeOutBack = (t: number) => {
		const c = 1.6;
		return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2;
	};

	// ── the sand band ─────────────────────────────────────────────────────────────────────────────────────────────
	const s = $derived((sizes.height / WAVE.h) * 1.06);
	const waveW = $derived(WAVE.w * s);
	const solidW = $derived(WAVE.solid * s);
	const bandL = $derived(sizes.width + 2 * waveW);
	const sweepT = $derived(clamp(elapsed / SWEEP_MS));
	const revealT = $derived(clamp((elapsed - SWEEP_MS - BURST_MS - HOLD_MS) / REVEAL_MS));
	// x of the leading crest's outer edge: in from the left until its solid body reaches the right edge, then on
	// across until the trailing crest has left the screen too
	const coveredAt = $derived(sizes.width + waveW - solidW);
	const lead = $derived(revealT > 0 ? coveredAt + bandL * easeIn(revealT) : coveredAt * easeInOut(sweepT));
	const trail = $derived(lead - bandL); // the trailing crest's outer (left) edge

	const drawSand = (g: PixiGraphics) => {
		g.clear();
		// up to the crests' solid body, under their soft back edges (the first 20 % of the art fades in)
		const x0 = Math.max(-10, trail + waveW - solidW);
		const x1 = Math.min(sizes.width + 10, lead - waveW + solidW);
		if (x1 > x0) {
			g.rect(x0, 0, x1 - x0, sizes.height);
			g.fill({ color: SAND, alpha: 1 });
		}
	};

	// ── emblem, rays, lamps ──────────────────────────────────────────────────────────────────────────────────────
	const burstT = $derived(clamp((elapsed - SWEEP_MS) / BURST_MS));
	const emblem = $derived.by(() => {
		const size = unit * 0.5 * easeOutBack(burstT) * (1 + 0.3 * revealT);
		return {
			w: size,
			h: size * (EMBLEM.h / EMBLEM.w),
			rotation: 0.06 * Math.sin((elapsed / 1000) * 3.2) * burstT,
			// gone in the first half of the reveal, before the card coming in under the sand is readable
			alpha: burstT > 0 ? 1 - clamp(revealT / 0.45) : 0,
		};
	});
	const rays = $derived.by(() => ({
		size: unit * 1.05 * clamp(burstT * 1.3) * (1 + 0.7 * revealT),
		rotation: -(elapsed / 1000) * 0.6,
		alpha: burstT > 0 ? 0.85 * (1 - clamp(revealT / 0.55)) : 0,
	}));
	const lamp = (i: number) => {
		const on = clamp((elapsed - SWEEP_MS - 140 - i * ((BURST_MS + HOLD_MS - 260) / LAMPS)) / 90);
		const a = -Math.PI / 2 + (i / LAMPS) * Math.PI * 2;
		const r = unit * 0.34 * (1 + 0.3 * revealT);
		return {
			x: sizes.width / 2 + Math.cos(a) * r,
			y: sizes.height / 2 + Math.sin(a) * r,
			size: unit * 0.075 * (0.6 + 0.4 * on) * (1 + 0.15 * Math.sin(elapsed / 90 + i)),
			alpha: on * (1 - clamp(revealT / 0.4)),
		};
	};

	onMount(() => {
		context.eventEmitter.broadcast({ type: 'soundNeonZap' });
		let raf = 0;
		let last = performance.now();
		const tick = (now: number) => {
			elapsed += now - last;
			last = now;
			if (!blackFired && elapsed >= COVER_AT) {
				blackFired = true;
				props.onblack?.();
			}
			if (!revealFired && elapsed >= REVEAL_AT) {
				revealFired = true;
				props.onreveal?.();
			}
			if (elapsed >= TOTAL_MS) {
				if (!completed) {
					completed = true;
					props.oncomplete();
				}
				return;
			}
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
</script>

<!-- above everything the caller mounts under it in the black (the FG card mounts later, so by mount order it would
     land on top of the sand) -->
<Container zIndex={100}>
	<Graphics draw={drawSand} />
	<!-- the trailing crest, mirrored: its solid body on the right, the spray pointing back left -->
	<Container x={trail + waveW} scale={{ x: -1, y: 1 }}>
		<Sprite key="tlTransWave" anchor={{ x: 0, y: 0.5 }} y={sizes.height / 2} width={waveW} height={WAVE.h * s} />
	</Container>
	<Sprite key="tlTransWave" anchor={{ x: 0, y: 0.5 }} x={lead - waveW} y={sizes.height / 2} width={waveW} height={WAVE.h * s} />

	{#if rays.alpha > 0.01}
		<Sprite
			key="tlTransRays"
			anchor={0.5}
			x={sizes.width * 0.5}
			y={sizes.height * 0.5}
			width={rays.size}
			height={rays.size}
			rotation={rays.rotation}
			alpha={rays.alpha}
		/>
	{/if}
	{#each Array.from({ length: LAMPS }, (_, i) => i) as i (i)}
		{@const l = lamp(i)}
		{#if l.alpha > 0.01}
			<Sprite key="fxGlow" anchor={0.5} x={l.x} y={l.y} width={l.size} height={l.size} tint={0xffe08a} alpha={l.alpha} />
		{/if}
	{/each}
	{#if emblem.alpha > 0.01}
		<Sprite
			key="tlTransEmblem"
			anchor={0.5}
			x={sizes.width * 0.5}
			y={sizes.height * 0.5}
			width={emblem.w}
			height={emblem.h}
			rotation={emblem.rotation}
			alpha={emblem.alpha}
		/>
	{/if}
</Container>
