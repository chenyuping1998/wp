<script lang="ts" module>
	// How long the card takes to drop in (FreeSpinIntro holds its number back until then).
	export const SIGN_DROP_MS = 700;
</script>

<script lang="ts">
	import { BOARD_ART_DOT } from '../game/constants';
	import type { Snippet } from 'svelte';
	import { onMount } from 'svelte';

	import { Container, Sprite } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { featureTimeScale } from '../game/timeScale';

	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import Plate from './Plate.svelte';

	/**
	 * The free-game card (intro, retrigger, outro): a plate of the interface's own on two chains. It drops once the cover has
	 * cleared (stateGame.sceneCovered), swings to rest from its top edge and then hangs still. The words come from the
	 * caller, laid out in dots of the board round the card's middle: `dot` one of them in the card's units, `t` the card's
	 * clock in seconds (-1 while it waits).
	 */
	type Props = {
		children: Snippet<[{ dot: number; t: number }]>;
		/** the card, in dots of the board */
		width: number;
		height: number;
		/** how far off the board's middle it hangs, main units */
		dx?: number;
		dy?: number;
		/** start without waiting for the cover (retrigger: there is no transition) */
		immediate?: boolean;
	};
	const props: Props = $props();
	const context = getContext();

	const board = $derived(context.stateGameDerived.boardLayout());
	const dot = $derived(BOARD_ART_DOT * board.scale);
	const size = $derived({ width: props.width * dot, height: props.height * dot });

	let t = $state(-1);
	onMount(() => {
		let raf = 0;
		let last = performance.now();
		const frame = (now: number) => {
			raf = requestAnimationFrame(frame);
			const dt = Math.min(0.05, (now - last) / 1000) * featureTimeScale();
			last = now;
			if (t < 0) {
				if (props.immediate || !stateGame.sceneCovered) t = 0;
				return;
			}
			t += dt;
		};
		raf = requestAnimationFrame(frame);
		return () => cancelAnimationFrame(raf);
	});

	const DROP_S = SIGN_DROP_MS / 1000;
	const easeOutBack = (p: number) => {
		const c = 1.9;
		return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2;
	};
	/** card pose: drop on its chains, swing to rest about a point above them */
	const pose = $derived.by(() => {
		if (t < 0) return { y: -900, rot: 0, alpha: 0 };
		const p = Math.min(1, t / DROP_S);
		const y = -900 * (1 - easeOutBack(p));
		const after = Math.max(0, t - DROP_S * 0.55);
		const swing = 0.05 * Math.exp(-2.6 * after) * Math.sin(after * 7.2);
		return { y: Math.round(y / dot) * dot, rot: p < 0.55 ? -0.04 * (1 - p / 0.55) : Math.abs(swing) < 0.0012 && after > 1 ? 0 : swing, alpha: 1 };
	});

	/** what it swings about: a little above its top edge */
	const pivotY = $derived(-size.height * 0.62);
	const LINKS = Array.from({ length: 26 }, (_, i) => i);
</script>

<MainContainer>
	<Container x={Math.round((board.x + (props.dx ?? 0)) / dot) * dot} y={Math.round((board.y + (props.dy ?? 0)) / dot) * dot + pivotY + pose.y} rotation={pose.rot} alpha={pose.alpha}>
		<Container y={-pivotY}>
			<Container>
				{#each [-0.36, 0.36] as side (side)}
					{#each LINKS as i (i)}
						<Sprite key="lkChain" anchor={{ x: 0.5, y: 1 }} x={Math.round(props.width * side) * dot} y={-size.height / 2 + (4 - i * 16) * dot} scale={dot} />
					{/each}
				{/each}
			</Container>
			<Plate name="pl_panel" x={-size.width / 2} y={-size.height / 2} width={size.width} height={size.height} {dot} />
			<!-- (the container keeps the words over the plate) -->
			<Container>
				{@render props.children({ dot, t })}
			</Container>
		</Container>
	</Container>
</MainContainer>
