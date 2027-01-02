<script lang="ts">
	import { setContext, type Snippet } from 'svelte';
	import { Container, Sprite, getContextApp } from 'pixi-svelte';
	import { getContextBoard } from 'components-shared';
	import { createSprayReelBlur } from 'utils-slots';

	import { stateGame } from '../game/stateGame.svelte';
	import { BOARD_SIZES, SYMBOL_SIZE, SYMBOL_WIDTH } from '../game/constants';
	import { REEL_RUN, runLevel, type ReelRun, type RunLevel } from '../game/reelRun';
	import { fireDrawing } from '../game/teaseFire';

	/**
	 * One reel's strip. At speed its symbols are drawn falling (game/reelRun.ts) in front of one dark shaft instead of their
	 * own cells, and a fire burns in the shaft of a reel that is teased. Standing cells, and the layer over the board's
	 * mask, are drawn as they are.
	 */
	const props: { reelIndex: number; children: Snippet } = $props();
	const { animate } = getContextBoard();
	const app = getContextApp();
	const reel = $derived(stateGame.board[props.reelIndex]);
	const strip = createSprayReelBlur(SYMBOL_SIZE);

	let level = $state<RunLevel>(0);
	let wall = $state('shaft');
	setContext<ReelRun>(REEL_RUN, {
		get level() {
			return level;
		},
	});

	$effect(() => {
		if (animate) return;
		const ticker = app.stateApp.pixiApplication?.ticker;
		const update = () => {
			const now = performance.now();
			const { symbols, motion, fakeSpin, anticipating, spinOptions } = reel.reelState;
			const symbol = symbols[0];
			level = runLevel(strip.sample({
				now,
				key: symbol?.id,
				offset: symbol ? symbol.symbolY() - symbol.symbolIndex * SYMBOL_SIZE : 0,
				motion: fakeSpin ? 'fake' : motion,
				fullSpeed: spinOptions().reelSpinSpeed,
			}));
			wall = level && (anticipating || stateGame.teaseFrames[props.reelIndex]) ? fireDrawing(props.reelIndex, stateGame.anticipation[props.reelIndex], now) : 'shaft';
		};
		ticker?.add(update);
		return () => ticker?.remove(update);
	});
</script>

<Container label={`reel-${props.reelIndex}-${animate ? 'foreground' : reel.reelState.motion}`}>
	<!-- mounted in either layer: one that came later would lie on top -->
	<Sprite key={wall} zIndex={-1} x={props.reelIndex * SYMBOL_WIDTH} width={SYMBOL_WIDTH} height={BOARD_SIZES.height} visible={!animate && level > 0} />
	{@render props.children()}
</Container>
