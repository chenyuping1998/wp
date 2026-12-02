<script lang="ts">
	import { stateGame } from '../game/stateGame.svelte';
	import { everyFrame } from '../game/frameLoop';
	import { Sprite } from 'pixi-svelte';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import type { Reel } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, BOARD_SIZES } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';

	type Props = {
		reel: Reel;
		oncomplete: () => void;
	};

	const props: Props = $props();
	const context = getContext();

	let pulse = $state(0);
	let finished = $state(false);

	// Drawn entirely here rather than through the old `anticipation` spine: that
	// asset is template art from a mining game (rocks, dust, sparks) whose
	// artwork sat off-centre — it was the bright block that showed up at the top
	// left — and it was only ~1.6 cells tall, so it never framed the reel.
	const x = $derived(getSymbolX(props.reel.reelIndex));
	const LEFT = $derived(x - SYMBOL_SIZE / 2);

	// 11-26: painted, not drawn. The teasing reel is roped off in the game's
	// painted rope with copper discs at the corners (design/build_rope_frames_1126.py
	// → sumoUi/rope_col_<rows>.png, one image per board height). Copper-washed menu
	// paper pulses inside, three shide papers hang from the top rope and sway,
	// and a copper disc bobs above and below the reel where the chevrons were. It
	// was a code-drawn wash, three nested strokes, cell ticks and chevrons; the
	// Engine docs call that "border effects" (design/qa/review_1126).
	// geometry mirrored from build_rope_frames_1126.py
	const ROPE = 14;
	const KNOT = 1.7;
	const INSET = 7;
	const K = ROPE * KNOT;
	const h = $derived(SYMBOL_SIZE * stateGame.rows);
	const ropeKey = $derived(`smRopeCol${Math.min(7, Math.max(4, stateGame.rows))}`);
	let clock = $state(0);
	const sway = (i: number) => 0.14 * Math.sin(clock / 260 + i * 1.7 + props.reel.reelIndex);
	const SHIDE = ['v9Shide1', 'v9Shide3', 'v9Shide5'];

	onMount(() => {
		// offset per reel: when several reels tease at once, a shared phase makes
		// them strobe as one block instead of shimmering along the board
		const phase = props.reel.reelIndex * 0.9;
		const rate = 145 + props.reel.reelIndex * 11;
		const id = everyFrame(() => {
			pulse = 0.5 + 0.5 * Math.sin(Date.now() / rate + phase);
			clock = Date.now();
		});

		return () => id();
	});

	$effect(() => {
		// Stop immediately when reel stops to avoid the heavy "falling/landing" outro feel.
		if (!finished && props.reel.reelState.motion === 'stopped') {
			finished = true;
			props.oncomplete();
		}
	});
</script>

<BoardContainer>
	<!-- copper-washed paper over the teasing reel, brightening with the pulse -->
	<Sprite key="smRopeWash" x={LEFT + INSET} y={INSET} width={SYMBOL_SIZE - 2 * INSET} height={h - 2 * INSET} alpha={0.2 + 0.18 * pulse} />
	<!-- the rope round the reel, corner discs on its corners -->
	<Sprite key={ropeKey} x={LEFT + INSET - K / 2} y={INSET - K / 2} width={SYMBOL_SIZE - 2 * INSET + K} height={h - 2 * INSET + K} alpha={0.85 + 0.15 * pulse} />
	<!-- shide papers hanging from the top rope -->
	{#each SHIDE as key, i (key)}
		<Sprite {key} anchor={{ x: 0.5, y: 0 }} x={LEFT + SYMBOL_SIZE * (0.28 + i * 0.22)} y={INSET + 2} width={SYMBOL_SIZE * 0.16} height={SYMBOL_SIZE * 0.41} rotation={sway(i)} />
	{/each}
	<!-- where the chevrons were: a copper disc above and below the reel, bobbing toward it -->
	<Sprite key="smFsPipOn" anchor={0.5} x={x} y={-SYMBOL_SIZE * 0.16 - 8 * pulse} width={SYMBOL_SIZE * 0.2} height={SYMBOL_SIZE * 0.2} />
	<Sprite key="smFsPipOn" anchor={0.5} x={x} y={h + SYMBOL_SIZE * 0.16 + 8 * pulse} width={SYMBOL_SIZE * 0.2} height={SYMBOL_SIZE * 0.2} />
</BoardContainer>
