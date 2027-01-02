<script lang="ts">
	/** The loader as a spear being forged (VALKISS, 2026-12-22): molten gold runs from the butt to the point. */
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { BODY_FONT, GAME_FONT } from '../game/fonts';

	const props: { progress: number; label: string; reducedMotion?: boolean; x: number; y: number; scale?: number } = $props();
	const p = $derived(Math.max(0, Math.min(1, props.progress / 100)));
	const L = 330, X0 = -L / 2, HEAD = 74;
	const SPEAR = [X0, -4, L / 2 - HEAD - 8, -4, L / 2 - HEAD - 8, -9, L / 2 - HEAD, -9, L / 2 - HEAD + 12, -17, L / 2, 0, L / 2 - HEAD + 12, 17, L / 2 - HEAD, 9, L / 2 - HEAD - 8, 9, L / 2 - HEAD - 8, 4, X0, 4];
	/** half the spear's thickness at x, so the fill keeps its outline */
	const half = (x: number) => {
		const h = x - (L / 2 - HEAD);
		return h < -8 ? 4 : h < 0 ? 9 : h < 12 ? 9 + (h / 12) * 8 : 17 * (1 - (h - 12) / (HEAD - 12));
	};
	function draw(g: PixiGraphics) {
		g.clear();
		g.poly(SPEAR).fill({ color: 0x120d0c }).stroke({ color: 0x120d0c, width: 9, join: 'round' });
		g.poly(SPEAR).fill({ color: 0x33251f }).stroke({ color: 0x9c7a3e, width: 2, join: 'miter' });
		const end = X0 + L * p, N = 60;
		for (let i = 0; i < N; i++) {
			const x = X0 + (L * i) / N;
			if (x >= end) break;
			const w = Math.min(L / N + .6, end - x), h = half(x + w / 2) - 1, near = 1 - Math.min(1, (end - x) / 70);
			g.rect(x, -h, w, h * 2).fill({ color: near > .66 ? 0xfff0c8 : near > .3 ? 0xffd070 : 0xf2a03c });
		}
		// leather grip
		for (let i = 0; i < 5; i++) g.moveTo(X0 + 74 + i * 9, 6).lineTo(X0 + 80 + i * 9, -6).stroke({ color: 0x6b2a18, width: 4 });
	}
</script>

<Container x={props.x} y={props.y} scale={props.scale ?? 1}>
	<Graphics {draw} />
	<Sprite key="bloomGlow" anchor={0.5} x={X0 + L * p} width={110} height={70} tint={0xffa040} alpha={0.75} blendMode="add" />
	<Text anchor={0.5} y={-44} text={`${Math.round(props.progress)}%`} style={{ fontFamily: GAME_FONT, fontWeight: '700', fontSize: 32, fill: 0xfff0d4, dropShadow: { color: 0x000000, alpha: 0.8, blur: 4, angle: Math.PI / 2, distance: 2 } }} />
	<Text anchor={0.5} y={44} text={props.label}
		style={{ fontFamily: BODY_FONT, fontSize: 15, fontWeight: '800', letterSpacing: 2.5, fill: 0xf2c56b, dropShadow: { color: 0x000000, alpha: 0.8, blur: 4, angle: Math.PI / 2, distance: 2 } }} />
</Container>
