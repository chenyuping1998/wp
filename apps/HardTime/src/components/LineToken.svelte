<script lang="ts">
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	import type { Inmate } from '../game/stateGame.svelte';

	/**
	 * What an inmate sends along the win lines (SPEC #14): the bruiser's punch as
	 * a wind front drawn here, the digger's spoon and the boss's cigarette end as
	 * pictures. Bone and ember, never the searchlight's cold white (that colour
	 * means one thing in this game: ART_AUDIO_BRIEF §0).
	 */
	type Props = {
		who: Inmate;
		x: number;
		y: number;
		/** the way it is going, radians */
		heading: number;
		/** since it left the hand */
		ms: number;
		size: number;
		alpha: number;
		/** one of the pictures trailing behind it: no halo of its own */
		ghost: boolean;
		color: number;
	};
	const props: Props = $props();

	// tumbling end over end, one turn in 0.26 s (spoon) and 0.2 s (cigarette end)
	const spin = $derived(-(props.ms / (props.who === 'digger' ? 260 : 200)) * Math.PI * 2);
	const SPOON_RATIO = 54 / 224;
	const BUTT_RATIO = 0.29;
	// leaves the fingers as long as the one he held, at its board size 90 ms later
	const butt = $derived(props.size * Math.min(1, 0.5 + props.ms / 180));

	const INK = 0x16120d;
	const BONE = 0xf3e6c8;

	// a unit wind front going right: a full crescent and two thinner ones behind it
	const drawWind = (g: PixiGraphics) => {
		g.clear();
		const crescent = (x: number, r: number, thick: number, span: number, color: number, alpha: number) => {
			const n = 14;
			const points: number[] = [];
			for (let i = 0; i <= n; i++) {
				const a = -span + (2 * span * i) / n;
				points.push(x + Math.cos(a) * r, Math.sin(a) * r);
			}
			for (let i = n; i >= 0; i--) {
				const a = -span + (2 * span * i) / n;
				const inner = r - thick * Math.cos((a / span) * (Math.PI / 2));
				points.push(x + Math.cos(a) * inner, Math.sin(a) * inner);
			}
			g.poly(points);
			g.fill({ color, alpha });
		};
		crescent(0.015, 0.565, 0.27, 1.12, INK, 0.9);
		crescent(0, 0.53, 0.2, 1.05, BONE, 1);
		crescent(-0.3, 0.44, 0.15, 0.98, INK, 0.75);
		crescent(-0.31, 0.415, 0.1, 0.92, BONE, 0.85);
		crescent(-0.56, 0.32, 0.075, 0.85, BONE, 0.5);
		for (const [y, from, to] of [[-0.3, -0.75, -0.18], [0.02, -1.0, -0.3], [0.32, -0.7, -0.15]]) {
			g.moveTo(from, y);
			g.lineTo(to, y);
			g.stroke({ width: 0.05, color: BONE, alpha: 0.55, cap: 'round' });
		}
	};
</script>

{#if !props.ghost}
	<!-- keeps each one tied to the colour of the line it draws -->
	<Sprite key="fxGlow" anchor={0.5} x={props.x} y={props.y} tint={props.who === 'prisoner' ? 0xff8a3a : props.color}
		blendMode="add" width={props.size * 1.7} height={props.size * 1.7} alpha={props.alpha * 0.45} />
{/if}
{#if props.who === 'bruiser'}
	<Container x={props.x} y={props.y} alpha={props.alpha} rotation={props.heading} scale={props.size}>
		<Graphics draw={drawWind} />
	</Container>
{:else if props.who === 'digger'}
	<Sprite key="htThrowSpoon" anchor={0.5} x={props.x} y={props.y} alpha={props.alpha} rotation={spin}
		width={props.size * 1.5} height={props.size * 1.5 * SPOON_RATIO} />
{:else}
	<Sprite key="htThrowButt" anchor={0.5} x={props.x} y={props.y} alpha={props.alpha} rotation={spin}
		width={butt * 0.78} height={butt * 0.78 * BUTT_RATIO} />
	<!-- the ember end stays the brightest point of it while it tumbles -->
	<Sprite key="fxGlow" anchor={0.5} x={props.x - Math.cos(spin) * butt * 0.34} y={props.y - Math.sin(spin) * butt * 0.34}
		tint={0xff6a1e} blendMode="add" width={butt * 0.62} height={butt * 0.62} alpha={props.alpha * (props.ghost ? 0.7 : 0.95)} />
{/if}
