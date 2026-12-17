<script lang="ts" module>
	// How long the card takes to drop in (FreeSpinIntro holds its number back until then).
	export const SIGN_DROP_MS = 700;
	export const CART_BRAKE_MS = 980;
	/** 12-02 themed card art: the pit board (entry / retrigger) or the loaded ore cart (end); `panel` = the old board */
	export type CardArt = 'panel' | 'pitboard' | 'cart';
</script>

<script lang="ts">
	import { UI_COLORS } from '../game/palette';
	import type { Snippet } from 'svelte';
	import { onMount } from 'svelte';

	import { Container, Graphics, Sprite, type Sizes } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { featureTimeScale } from '../game/timeScale';

	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import MineFx from './MineFx.svelte';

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
		children: Snippet<[{ sizes: Sizes; art: Sizes & { top: number; bottom: number }; t: number }]>;
		offsetY?: number;
		scale?: number;
		/** start without waiting for the cover (retrigger: there is no transition) */
		immediate?: boolean;
		/** 12-02 themed card art (audit qa/1202-vs-bounty item 5): the pit board (entry / retrigger) or the
		 *  loaded ore cart (end); `panel` is the old plain board */
		art?: CardArt;
	};
	const props: Props = $props();
	const context = getContext();

	/**
	 * 12-02: the card art and its writing area (fractions of the art, measured on the files: the pit board's
	 * slate and the cart's cream plaque, art/2026-12-02-fg-cards). `scale` sizes the art against the old
	 * panel's width; the children are laid out on a virtual card whose paper (0.88 x 0.8 of it, as on the old
	 * panel) is exactly the writing area, so their own proportions carry over.
	 */
	const ART = {
		panel: { key: 'bbPanel', aspect: 607 / 1318, area: { x0: 0.06, y0: 0.1, x1: 0.94, y1: 0.9 }, ropes: true, scale: 1 },
		pitboard: { key: 'hhFsPitBoard', aspect: 153 / 146, area: { x0: 0.321, y0: 0.702, x1: 0.716, y1: 0.838 }, ropes: false, scale: 1 },
		cart: { key: 'mrJourneyReturn', aspect: 171 / 146, area: { x0: 0.237, y0: 0.556, x1: 0.764, y1: 0.719 }, ropes: false, scale: 1 },
	} as const;
	const cart = $derived(props.art === 'cart');
	const A = $derived(ART[props.art ?? 'panel']);
	const board = $derived(context.stateGameDerived.boardLayout());
	const size = $derived.by(() => {
		const w0 = Math.min(board.width * board.scale * 0.8, context.stateLayoutDerived.mainLayout().width * 0.94);
		const main = context.stateLayoutDerived.mainLayout();
		const w = Math.min(w0 * A.scale, main.width * 0.9, main.height * 0.59 / A.aspect);
		return { width: w, height: w * A.aspect };
	});
	const area = $derived({
		x: ((A.area.x0 + A.area.x1) / 2 - 0.5) * size.width,
		y: ((A.area.y0 + A.area.y1) / 2 - 0.5) * size.height,
		width: (A.area.x1 - A.area.x0) * size.width,
		height: (A.area.y1 - A.area.y0) * size.height,
	});
	const field = $derived({ width: area.width, height: area.height });
	const artwork = $derived({ ...size, top: -size.height / 2 - area.y, bottom: size.height / 2 - area.y });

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
		if (t < 0) return { x: 0, y: -900, rot: 0, alpha: 0 };
		if (cart) {
			const p = Math.min(1, t / (CART_BRAKE_MS / 1000));
			const reach = context.stateLayoutDerived.mainLayout().width * 0.65 + size.width / 2;
			const brake = Math.max(0, t - CART_BRAKE_MS / 1000);
			const rebound = Math.sin(brake * 24) * Math.exp(-brake * 9);
			return {
				x: -reach * (1 - p) ** 1.65 + size.width * 0.026 * rebound,
				y: p < 1 ? -Math.abs(Math.sin(t * 34)) * size.height * 0.009 : 0,
				rot: brake > 0 ? 0.035 * rebound : -0.012 * Math.sin(t * 14) * (1 - p),
				alpha: 1,
			};
		}
		const p = Math.min(1, t / DROP_S);
		const y = -700 * (1 - easeOutBack(p));
		const after = Math.max(0, t - DROP_S * 0.55);
		const swing = 0.07 * Math.exp(-2.4 * after) * Math.sin(after * 7.2);
		const hang = 0.011 * Math.sin(t * 1.25) + 0.005 * Math.sin(t * 2.9 + 1.1);
		return { x: 0, y, rot: (p < 0.55 ? -0.05 * (1 - p / 0.55) : swing) + hang, alpha: Math.min(1, t / 0.12) };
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
	const pivotY = $derived(cart ? size.height * 0.41 : -size.height * 0.62);
	const roll = $derived(Math.round(-pose.x / (size.width * 0.035)) * (Math.PI / 3));
</script>

<MainContainer>
	{#if cart && t >= 0}
		{#each [-3, -2, -1, 0, 1, 2, 3] as rail (rail)}
			<Sprite key="mrJourneyRail" anchor={0.5}
				x={board.x + rail * size.width * 0.37} y={board.y + size.height * 0.417}
				width={size.width * 0.37 + 1} height={size.width * 0.067} alpha={0.9} roundPixels />
		{/each}
	{/if}
	<Container
		label={cart ? 'mine-loaded-cart' : 'mine-fs-sign'}
		x={board.x + pose.x}
		y={board.y + pivotY + pose.y + size.height * (props.scale ?? 1) * (props.offsetY ?? 0)}
		scale={props.scale ?? 1}
		rotation={pose.rot}
		alpha={pose.alpha}
	>
		<Container y={-pivotY}>
			<!-- two ropes up to the top of the screen: the card hangs, so it swings (the pit board is held out: none) -->
			{#if A.ropes}
			<Graphics
				draw={(g) => {
					g.clear();
					for (const sx of [-0.36, 0.36]) {
						g.moveTo(size.width * sx, -size.height * 0.46);
						g.lineTo(size.width * sx * 0.92, -size.height * 0.46 - 1400);
					}
					g.stroke({ width: Math.max(4, size.width * 0.012), color: UI_COLORS.ink, alpha: 0.95 });
					for (const sx of [-0.36, 0.36]) {
						g.moveTo(size.width * sx, -size.height * 0.46);
						g.lineTo(size.width * sx * 0.92, -size.height * 0.46 - 1400);
					}
					g.stroke({ width: Math.max(2, size.width * 0.006), color: UI_COLORS.gold, alpha: 1 });
				}}
			/>
			{/if}
			<Sprite key={A.key} label={A.key} anchor={0.5} width={size.width} height={size.height} />
			{#if cart && t < CART_BRAKE_MS / 1000}
				{#each [-0.205, 0.213] as wheel (wheel)}
					<Sprite key="mrJourneyWheel" label="mine-cart-wheel" anchor={0.5}
						x={wheel * size.width} y={size.height * 0.345}
						width={size.width * 22 / 146} height={size.width * 22 / 146} rotation={roll} roundPixels />
				{/each}
			{/if}
			{#if cart}
				<MineFx effect="mrOreDust" progress={(t - 0.88) / 0.58}
					x={size.width * 0.29} y={size.height * 0.40} width={size.width * 0.87} alpha={0.8} />
			{/if}
			{#if sweep >= 0}
				<!-- the sweep is clipped to the paper so it reads as light on the card -->
				<Container>
					<Graphics
						isMask
						draw={(g) => {
							g.clear();
							g.rect(area.x - area.width / 2, area.y - area.height / 2, area.width, area.height).fill(0xffffff);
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
			<Container x={props.art && props.art !== 'panel' ? area.x : 0} y={props.art && props.art !== 'panel' ? area.y : 0}>
				{@render props.children({ sizes: field, art: artwork, t })}
			</Container>
		</Container>
	</Container>
</MainContainer>
