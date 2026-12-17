<script lang="ts">
	/**
	 * MG ↔ FG transition, Fjord Saga's own (2026-11-25, user: 過場動畫要做出各款的特色):
	 * a SHIELD WALL. The longhouse's round shields (fjShield1-3, the wall shields of the
	 * backdrop) close in from both sides in staggered rows, overlapping like a real
	 * shield wall, and slam together at the centre with a wooden thud (the screen is
	 * fully covered there → `onblack`, the caller swaps the scene); the wall holds,
	 * then parts again to the sides on the new scene. A dark backdrop fills the gaps
	 * between the round shields so nothing shows through at the swap.
	 * The jade-drop version (wildAlchemyScene/transition) is TransitionAnimation.alchemy.svelte.
	 */
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';

	type Props = { onblack?: () => void; oncomplete: () => void };
	const props: Props = $props();
	const context = getContext();

	const CLOSE_MS = 560;
	const HOLD_MS = 620;
	const OPEN_MS = 640;
	const TOTAL_MS = CLOSE_MS + HOLD_MS + OPEN_MS;
	const COVER_AT = CLOSE_MS;
	const INK = 0x1c130c;

	let elapsed = $state(0);
	let blackFired = false;
	let completed = false;
	const sizes = $derived(context.stateLayoutDerived.canvasSizes());
	const clamp = (n: number) => Math.max(0, Math.min(1, n));
	const easeOutBack = (t: number) => 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2;
	const easeIn = (t: number) => t * t * t;

	// the wall: rows of shields, brick-offset, each half filling its side past the centre
	const wall = $derived.by(() => {
		const S = Math.min(sizes.width, sizes.height) * 0.36;
		const pitchX = S * 0.78;
		const pitchY = S * 0.72;
		const rows = Math.ceil(sizes.height / pitchY) + 1;
		const out: { side: -1 | 1; x: number; y: number; row: number; k: number; key: string; rot: number }[] = [];
		for (let r = 0; r < rows; r++) {
			const y = r * pitchY - S * 0.15;
			const shift = (r % 2) * pitchX * 0.5;
			for (const side of [-1, 1] as const) {
				const n = Math.ceil((sizes.width / 2 + S * 0.4) / pitchX) + 1;
				for (let k = 0; k < n; k++) {
					// from the centre outward
					const x = sizes.width / 2 + side * (k * pitchX + shift - S * 0.18);
					const h = Math.sin(r * 12.9898 + k * 78.233 + (side > 0 ? 3 : 0)) * 43758.5453;
					const f = h - Math.floor(h);
					out.push({ side, x, y, row: r, k, key: `fjShield${1 + Math.floor(f * 3)}`, rot: (f - 0.5) * 0.5 });
				}
			}
		}
		return { S, items: out };
	});

	// each row closes a little after the one above it; the halves meet at COVER_AT
	const slide = (row: number) => {
		if (elapsed < COVER_AT) {
			const start = row * 28;
			const t = clamp((elapsed - start) / Math.max(1, COVER_AT - start));
			return 1 - easeOutBack(t);
		}
		if (elapsed < CLOSE_MS + HOLD_MS) return 0;
		const t = clamp((elapsed - CLOSE_MS - HOLD_MS - row * 22) / (OPEN_MS - 140));
		return easeIn(t);
	};
	// the slam: the whole wall gives a little as the halves meet
	const slam = $derived(elapsed >= COVER_AT && elapsed < COVER_AT + 260 ? Math.sin(((elapsed - COVER_AT) / 260) * Math.PI) * Math.exp(-(elapsed - COVER_AT) / 120) : 0);
	const backdrop = $derived(elapsed < COVER_AT ? clamp(elapsed / COVER_AT) ** 1.5 : 1 - clamp((elapsed - CLOSE_MS - HOLD_MS) / (OPEN_MS * 0.7)));

	const drawBackdrop = (g: PixiGraphics) => {
		g.clear();
		g.rect(0, 0, sizes.width, sizes.height);
		g.fill({ color: INK, alpha: backdrop });
	};

	onMount(() => {
		context.eventEmitter.broadcast({ type: 'soundNeonZap' });
		let raf = 0;
		let last = performance.now();
		let thud = false;
		const tick = (now: number) => {
			elapsed += now - last;
			last = now;
			if (!thud && elapsed >= COVER_AT - 20) {
				thud = true;
				// the wall slams shut: the heavy wood of the seal stamp
				context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_convert_seal' });
			}
			if (!blackFired && elapsed >= COVER_AT) {
				blackFired = true;
				props.onblack?.();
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

<Container>
	<Graphics draw={drawBackdrop} />
	<Container x={sizes.width / 2} y={sizes.height / 2} scale={1 - 0.025 * slam}>
		{#each wall.items as s (`${s.side}:${s.row}:${s.k}`)}
			{@const off = slide(s.row) * (sizes.width * 0.62 + s.k * wall.S * 0.3)}
			{#if off < sizes.width}
				<Sprite
					key={s.key}
					anchor={0.5}
					x={s.x - sizes.width / 2 + s.side * off}
					y={s.y - sizes.height / 2}
					rotation={s.rot + s.side * slide(s.row) * 0.8}
					width={wall.S / 0.86}
					height={wall.S / 0.86}
				/>
			{/if}
		{/each}
	</Container>
</Container>
