<script lang="ts">
	/**
	 * MG ↔ FG transition, Gallery Night's own (2026-11-25, user: 過場動畫要做出各款的特色):
	 * the museum's VELVET CURTAINS. A gilded valance drops in along the top, then the two
	 * red velvet panels draw closed from the sides, their folds bunched while they
	 * travel and spreading as they meet, a gold fringe swinging at the hem; at the
	 * centre the screen is covered (→ `onblack`, the caller swaps the scene behind
	 * them). After a beat they draw open again on the new room and the valance lifts.
	 * The jade-drop version (wildAlchemyScene/transition) is TransitionAnimation.alchemy.svelte.
	 */
	import { onMount } from 'svelte';
	import { Container, Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';

	type Props = { onblack?: () => void; oncomplete: () => void };
	const props: Props = $props();
	const context = getContext();

	const VALANCE_MS = 200;
	const CLOSE_MS = 620;
	const COVER_AT = VALANCE_MS + CLOSE_MS;
	const HOLD_MS = 480;
	const OPEN_MS = 720;
	const TOTAL_MS = COVER_AT + HOLD_MS + OPEN_MS;
	const VELVET = [0x5c0f1c, 0x7d1626, 0x9a2032, 0xb02a3b];
	const GOLD = 0xd9a441;
	const GOLD_DARK = 0x9c6d22;

	let elapsed = $state(0);
	let blackFired = false;
	let completed = false;
	const sizes = $derived(context.stateLayoutDerived.canvasSizes());
	const clamp = (n: number) => Math.max(0, Math.min(1, n));
	const easeInOut = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
	const easeOut = (t: number) => 1 - (1 - t) ** 3;

	// how far each panel is drawn across (0 open .. 1 meeting at the centre)
	const drawn = $derived.by(() => {
		if (elapsed < VALANCE_MS) return 0;
		if (elapsed < COVER_AT) return easeInOut(clamp((elapsed - VALANCE_MS) / CLOSE_MS));
		if (elapsed < COVER_AT + HOLD_MS) return 1;
		return 1 - easeInOut(clamp((elapsed - COVER_AT - HOLD_MS) / OPEN_MS));
	});
	// the hem swings after the panels stop
	const swing = $derived(elapsed > COVER_AT ? Math.sin((elapsed - COVER_AT) / 90) * Math.exp(-(elapsed - COVER_AT) / 260) : 0);
	const valance = $derived(
		elapsed < VALANCE_MS ? easeOut(clamp(elapsed / VALANCE_MS)) : elapsed < TOTAL_MS - 260 ? 1 : 1 - clamp((elapsed - (TOTAL_MS - 260)) / 260),
	);

	const panel = (g: PixiGraphics, side: -1 | 1) => {
		const W = sizes.width;
		const H = sizes.height;
		const full = W / 2 + 24;
		const width = full * drawn;
		if (width < 1) return;
		// folds: more of them, narrower, while the panel is bunched
		const folds = 9;
		const edgeX = side < 0 ? width : W - width;
		for (let k = 0; k < folds; k++) {
			const a = k / folds;
			const b = (k + 1) / folds;
			const xa = side < 0 ? a * width : W - a * width;
			const xb = side < 0 ? b * width : W - b * width;
			const sway = swing * 14 * (k / folds);
			const shade = VELVET[(k % 2 === 0 ? 2 : 1) + (k === folds - 1 ? 1 : 0)];
			g.poly([xa, 0, xb, 0, xb + sway * side, H, xa + sway * side * 0.8, H]);
			g.fill({ color: shade });
			// a soft dark crease between folds
			const cx = (xa + xb) / 2;
			g.rect(Math.min(xb, xb + 0) - (side < 0 ? 3 : 0), 0, 3, H);
			g.fill({ color: VELVET[0], alpha: 0.55 });
			void cx;
		}
		// the leading edge: a highlight on the last fold, and the gold fringe along the hem
		g.rect(side < 0 ? edgeX - 6 : edgeX, 0, 6, H);
		g.fill({ color: VELVET[3] });
		const hemY = H - H * 0.035;
		g.rect(side < 0 ? 0 : W - width, hemY, width, H * 0.035);
		g.fill({ color: GOLD });
		g.rect(side < 0 ? 0 : W - width, hemY, width, 3);
		g.fill({ color: GOLD_DARK });
	};

	const draw = (g: PixiGraphics) => {
		g.clear();
		const W = sizes.width;
		const H = sizes.height;
		panel(g, -1);
		panel(g, 1);
		// the valance: a gilded pelmet with scallops, dropping in and lifting out
		const vh = H * 0.12;
		const top = -vh + vh * valance;
		if (valance > 0) {
			g.rect(0, top, W, vh * 0.7);
			g.fill({ color: VELVET[1] });
			const n = Math.max(6, Math.round(W / (vh * 1.4)));
			for (let k = 0; k < n; k++) {
				const cx = ((k + 0.5) / n) * W;
				g.ellipse(cx, top + vh * 0.7, W / n / 2, vh * 0.3);
				g.fill({ color: VELVET[1] });
			}
			g.rect(0, top + vh * 0.62, W, vh * 0.08);
			g.fill({ color: GOLD });
			g.rect(0, top, W, vh * 0.06);
			g.fill({ color: GOLD_DARK });
		}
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
	<Graphics {draw} />
</Container>
