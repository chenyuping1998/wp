<script lang="ts">
	import type { Snippet } from 'svelte';
	import { onMount } from 'svelte';

	import { Container, Sprite, type Sizes } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { Tween } from 'svelte/motion';
	import { backOut, cubicOut } from 'svelte/easing';

	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';
	import v9Layout from '../game/sumoV9Layout.json';
	import PromptTag from './PromptTag.svelte';

	// Jungle-military plank sign (gbFsSign, 920×720) that drops in from the top
	// and settles with a swing. Children render at the sign's text area center.
	type Props = {
		children: Snippet<[{ sizes: Sizes }]>;
		settlement?: boolean;
		/** the DOSUKOI board instead of the free-spins ones */
		dosukoi?: boolean;
		/** hang the "press anywhere" tag under the card (2026-11-23) */
		prompt?: boolean;
	};

	const props: Props = $props();

	const context = getContext();
	// PAINTED CARDS (review 2026-11-19, "Low quality assets"): FREE SPINS, TOTAL
	// WIN and DOSUKOI! boards hanging from two ropes, title brushed into the art;
	// the count / amount goes in each board's blank ivory well, measured by
	// design/build_review1119_assets.py (game/sumoV9Layout.json). The board's
	// own body (below the ropes) is what centres on the reels.
	const CARD = props.dosukoi ? v9Layout.dosukoi : props.settlement ? v9Layout.fg_total : v9Layout.fg_intro;
	const CARD_KEY = props.dosukoi ? 'v9Dosukoi' : props.settlement ? 'v9FgTotal' : 'v9FgIntro';
	const [CW, CH] = CARD.size;
	const SIGN_WIDTH = SYMBOL_SIZE * BOARD_DIMENSIONS.x * 1.02;
	const K = SIGN_WIDTH / CW;
	const SIGN_SIZES = { width: SIGN_WIDTH, height: CH * K };
	const BODY_CY = (CARD.body[1] + CARD.body[3]) / 2;
	const ANCHOR = { x: 0.5, y: BODY_CY / CH };
	const TEXT_AREA = {
		width: (CARD.well[2] - CARD.well[0]) * K,
		height: (CARD.well[3] - CARD.well[1]) * K,
	};
	const AREA_CENTER = {
		x: ((CARD.well[0] + CARD.well[2]) / 2 - CW / 2) * K,
		y: ((CARD.well[1] + CARD.well[3]) / 2 - BODY_CY) * K,
	};
	// the ropes run up off the top of the screen: 90 px rope tiles stacked above the board's top edge
	const ROPE_TILE = 90 * K;
	const ROPE_TILES = 14;
	const TILE_YS = Array.from({ length: ROPE_TILES }, (_, k) => -BODY_CY * K + ROPE_TILE * (1 - k));
	const ROPES = CARD.ropes.map(([x0, x1]) => ({ x: ((x0 + x1) / 2 - CW / 2) * K, w: (x1 - x0 + 13) * K }));

	const dropY = new Tween(-SIGN_SIZES.height * 1.2);
	const swing = new Tween(0);

	// The sign's MESH (game/meshWin/fsSign.ts): it lands — the board squashes,
	// the planks rattle top to bottom — then breathes. Its clock starts with
	// the drop, which fsSign.SIGN_LAND_MS is timed against. Driven by rAF (the
	// review checker flags interval-stepped animation).
	let signEnv = $state({ t: 0 });
	const textOffset = { x: 0, y: 0 };

	onMount(() => {
		const started = performance.now();
		let clock = 0;
		const tick = (now: number) => {
			signEnv = { t: now - started };
			clock = requestAnimationFrame(tick);
		};
		clock = requestAnimationFrame(tick);
		dropY.set(0, { duration: 700, easing: backOut });
		(async () => {
			await swing.set(0.035, { duration: 380, easing: cubicOut, delay: 250 });
			await swing.set(-0.022, { duration: 420, easing: cubicOut });
			await swing.set(0.01, { duration: 420, easing: cubicOut });
			await swing.set(0, { duration: 380, easing: cubicOut });
		})();
		return () => cancelAnimationFrame(clock);
	});
</script>

<MainContainer>
	<Container
		x={context.stateGameDerived.boardLayout().x}
		y={context.stateGameDerived.boardLayout().y + dropY.current + (signEnv.t > 1850 ? SIGN_SIZES.height * 0.008 * Math.sin(((signEnv.t - 1850) / 1800) * Math.PI * 2) : 0)}
		rotation={swing.current + (signEnv.t > 1850 ? 0.014 * Math.sin(((signEnv.t - 1850) / 2600) * Math.PI * 2) : 0)}
	>
		{#each ROPES as rope, r (r)}
			{#each TILE_YS as ty (ty)}
				<Sprite key="v9CardRope" anchor={{ x: 0.5, y: 1 }} x={rope.x} y={ty} width={rope.w} height={ROPE_TILE + 1} />
			{/each}
		{/each}
		<Sprite key={CARD_KEY} anchor={ANCHOR} {...SIGN_SIZES} />
		<!-- children sit centered on the plank area (slightly below the emblem),
		     riding the middle plank as it rattles -->
		<Container x={AREA_CENTER.x + textOffset.x} y={AREA_CENTER.y + textOffset.y}>
			{@render props.children({ sizes: TEXT_AREA })}
		</Container>
		{#if props.prompt}
			<PromptTag y={(CH - BODY_CY) * K + SYMBOL_SIZE * 0.42} />
		{/if}
	</Container>
</MainContainer>
