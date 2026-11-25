<script lang="ts" module>
	// How long the card takes to drop in (FreeSpinIntro holds its number back until then).
	export const SIGN_DROP_MS = 700;
</script>

<script lang="ts">
	import type { Snippet } from 'svelte';
	import { onMount } from 'svelte';

	import { Container, Graphics, Sprite, type Sizes } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { featureTimeScale } from '../game/timeScale';

	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';

	/**
	 * The free-game card (intro, retrigger, outro): hud/panel.png (1318x607,
	 * rice paper in an indigo-and-gold frame). Children render centred on its
	 * paper, in ink.
	 *
	 * Review 2026-11-18 (5.7, "Poor animations"): the card used to drop while the
	 * poster transition still covered the screen and then sat dead still for six
	 * seconds. Now its clock starts only when the cover has cleared
	 * (stateGame.sceneCovered), it drops on a rope and swings to rest from its top
	 * edge, keeps a slow hanging sway, and a light sweep crosses the paper every
	 * few seconds. Children get the same clock (`t`, seconds since the drop began,
	 * -1 while waiting) so their beats land on the card, not under the cover.
	 */
	type Props = {
		children: Snippet<[{ sizes: Sizes; t: number }]>;
		offsetY?: number;
		scale?: number;
		/** start without waiting for the cover (retrigger: there is no transition) */
		immediate?: boolean;
	};
	const props: Props = $props();
	const context = getContext();

	const board = $derived(context.stateGameDerived.boardLayout());
	const size = $derived.by(() => {
		const w = Math.min(board.width * board.scale * 0.8, context.stateLayoutDerived.mainLayout().width * 0.94);
		return { width: w, height: (w * 607) / 1318 };
	});
	const field = $derived({ width: size.width * 0.84, height: size.height * 0.84 });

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
	/** card pose: drop on its rope, swing to rest about the top edge, then a slow hang */
	const pose = $derived.by(() => {
		if (t < 0) return { y: -900, rot: 0, alpha: 0 };
		const p = Math.min(1, t / DROP_S);
		const y = -700 * (1 - easeOutBack(p));
		const after = Math.max(0, t - DROP_S * 0.55);
		const swing = 0.07 * Math.exp(-2.4 * after) * Math.sin(after * 7.2);
		const hang = 0.011 * Math.sin(t * 1.25) + 0.005 * Math.sin(t * 2.9 + 1.1);
		return { y, rot: (p < 0.55 ? -0.05 * (1 - p / 0.55) : swing) + hang, alpha: Math.min(1, t / 0.12) };
	});

	/** light sweep across the paper: every 2.8 s after the card has landed */
	const SWEEP_EVERY = 2.8;
	const SWEEP_S = 0.75;
	const sweep = $derived.by(() => {
		if (t < DROP_S + 0.4) return -1;
		const k = (t - DROP_S - 0.4) % SWEEP_EVERY;
		return k < SWEEP_S ? k / SWEEP_S : -1;
	});
	/** the rope the card hangs from: a little above the card's top edge */
	const pivotY = $derived(-size.height * 0.62);
</script>

<MainContainer>
	<Container
		x={board.x}
		y={board.y + pivotY + pose.y + size.height * (props.scale ?? 1) * (props.offsetY ?? 0)}
		scale={props.scale ?? 1}
		rotation={pose.rot}
		alpha={pose.alpha}
	>
		<Container y={-pivotY}>
			<!-- two ropes up to the top of the screen: the card hangs, so it swings -->
			<Graphics
				draw={(g) => {
					g.clear();
					for (const sx of [-0.36, 0.36]) {
						g.moveTo(size.width * sx, -size.height * 0.46);
						g.lineTo(size.width * sx * 0.92, -size.height * 0.46 - 1400);
					}
					g.stroke({ width: Math.max(4, size.width * 0.012), color: 0x1b1a1f, alpha: 0.95 });
					for (const sx of [-0.36, 0.36]) {
						g.moveTo(size.width * sx, -size.height * 0.46);
						g.lineTo(size.width * sx * 0.92, -size.height * 0.46 - 1400);
					}
					g.stroke({ width: Math.max(2, size.width * 0.006), color: 0xd9a441, alpha: 1 });
				}}
			/>
			<Sprite key="bbPanel" anchor={0.5} width={size.width} height={size.height} />
			{#if sweep >= 0}
				<!-- the sweep is clipped to the paper so it reads as light on the card -->
				<Container>
					<Graphics
						isMask
						draw={(g) => {
							g.clear();
							g.rect(-size.width * 0.44, -size.height * 0.4, size.width * 0.88, size.height * 0.8).fill(0xffffff);
						}}
					/>
					<Sprite
						key="fxStreak"
						anchor={0.5}
						x={-size.width * 0.75 + size.width * 1.5 * sweep}
						y={0}
						width={size.width * 0.28}
						height={size.height * 2.2}
						rotation={0.42}
						tint={0xfff4d6}
						alpha={0.55 * Math.sin(Math.PI * sweep)}
						blendMode="add"
					/>
				</Container>
			{/if}
			<Container>
				{@render props.children({ sizes: field, t })}
			</Container>
		</Container>
	</Container>
</MainContainer>
