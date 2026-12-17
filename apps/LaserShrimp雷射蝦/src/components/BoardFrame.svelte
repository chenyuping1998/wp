<script lang="ts" module>
	export type EmitterEventBoardFrame = { type: 'boardFrameImpact'; strength: number };
</script>

<script lang="ts">
	// The salvage bezel round the reels, nine-sliced so its brass corners keep
	// their painted size on the 6×4 window, plus the dark glass the symbols sit on.
	import { Tween } from 'svelte/motion';
	import { cubicOut } from 'svelte/easing';
	import { Container, Graphics } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { BOARD_BEZEL, BOARD_SIZES } from '../game/constants';
	import NineSlice from './NineSlice.svelte';
	import ActivationSignal from './ActivationSignal.svelte';

	type Props = { layer: 'back' | 'front' };
	const props: Props = $props();
	const context = getContext();

	// Measured on salvage-bezel.webp (1581×928): the transparent window starts
	// 95px in from the left, 112 from the top, and ends 91 / 102 short of the
	// right and bottom edges. The brass corner caps run ~205 × 175.
	const SLICE = { left: 205, top: 175, right: 205, bottom: 175 };
	const { margin, pad, scale: k } = BOARD_BEZEL;
	const inner = { x: -pad.x, y: -pad.y, width: BOARD_SIZES.width + pad.x * 2, height: BOARD_SIZES.height + pad.y * 2 };

	const kick = new Tween(0, { duration: 160, easing: cubicOut });
	context.eventEmitter.subscribeOnMount({
		boardFrameImpact: ({ strength }) => {
			kick.set(strength * 7, { duration: 0 });
			kick.target = 0;
		},
	});
</script>

{#if props.layer === 'back'}
	<Graphics
		draw={(g) => {
			g.roundRect(inner.x, inner.y, inner.width, inner.height, 10).fill({ color: 0x06222c, alpha: 0.86 });
			// faint column seams so the six reels read as six
			for (let reel = 1; reel < 6; reel++) {
				const x = (BOARD_SIZES.width / 6) * reel;
				g.moveTo(x, 6).lineTo(x, BOARD_SIZES.height - 6).stroke({ color: 0x2fd6d0, alpha: 0.08, width: 2 });
			}
		}}
	/>
	<ActivationSignal />
{:else}
	<Container y={kick.current}>
		<NineSlice key="bezel" {...inner} slice={SLICE} {margin} {k} />
	</Container>
{/if}
