<script lang="ts">
	import type { Snippet } from 'svelte';
	import { onMount } from 'svelte';

	import { Container, Sprite, type Sizes } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { keyframes } from '../game/keyframes';

	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';

	// The plaque (mgFsSign) swings in like 天使奧丁's FG_Board_Start In
	// (research/xinstar-angelodin docs/anim_keys.md): from -35° it overshoots to
	// +2° at 0.38 s, back to -0.3° and rests at 0.75 s, while it grows in.
	// Children render centred on its interior and get the panel clock `ms`, so
	// the title and the count can run their own bounces on the same clock.
	type Props = {
		children: Snippet<[{ sizes: Sizes; ms: number }]>;
		/** intro: the violet plaque light; outro: the gold one */
		sign?: 'intro' | 'outro';
	};

	const props: Props = $props();

	const context = getContext();
	// 12-09: the painted marquee sign (hypnoUi/fs_sign.png 1200x811): its cream field is 0.84 x 0.51 of it, centred
	// 0.021 above the middle (design/art-1209/install/build_plates.py)
	const SIGN_SOURCE = { width: 1200, height: 811 };
	const SIGN_RATIO = SIGN_SOURCE.width / SIGN_SOURCE.height;
	const SIGN_WIDTH = SYMBOL_SIZE * BOARD_DIMENSIONS.x * 1.06;
	const SIGN_SIZES = { width: SIGN_WIDTH, height: SIGN_WIDTH / SIGN_RATIO };
	const TEXT_AREA = {
		width: SIGN_SIZES.width * 0.8,
		height: SIGN_SIZES.height * 0.5,
	};
	// how far the interior's centre sits below the sprite's centre
	const TEXT_OFFSET_Y = -SIGN_SIZES.height * 0.021;

	const DEG = Math.PI / 180;
	let ms = $state(0);
	// Dragon Tide review 2026-11-12 "Poor animations": the clock used to stop at 2 s and the plaque
	// then sat dead still until the player pressed. 天使奧丁's plaque keeps looping, so after the
	// swing-in this one breathes, sways a little, glows from behind, has a band of light cross it
	// every 1.7 s and sends motes of light up past its edges.
	const loop = $derived(Math.max(0, ms - 750));
	const breathe = $derived(Math.sin((loop / 1700) * Math.PI * 2) * Math.min(1, loop / 400));
	const rotation = $derived(keyframes(ms, [[0, -35 * DEG], [380, 2 * DEG], [560, -0.3 * DEG], [750, 0]]) + 0.6 * DEG * Math.sin((loop / 2300) * Math.PI * 2) * Math.min(1, loop / 600));
	const scale = $derived(keyframes(ms, [[0, 0.55], [380, 1.03], [560, 0.995], [750, 1]]) * (1 + 0.014 * breathe));
	const SHEEN_PERIOD = 1700;
	const sheen = $derived(loop > 0 ? (loop % SHEEN_PERIOD) / 900 : 2);
	const MOTES = Array.from({ length: 14 }, (_, i) => ({ x: ((i * 0.6180339) % 1) - 0.5, speed: 0.6 + ((i * 0.37) % 1) * 0.6, phase: (i * 0.29) % 1, size: 0.12 + ((i * 0.53) % 1) * 0.1 }));
	const alpha = $derived(keyframes(ms, [[0, 0], [170, 1]]));

	onMount(() => {
		let raf = 0;
		let last = performance.now();
		const tick = (now: number) => {
			ms += Math.min(100, Math.max(0, now - last));
			last = now;
			if (ms < 60000) raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
</script>

<MainContainer>
	<Container
		x={context.stateGameDerived.boardLayout().x}
		y={context.stateGameDerived.boardLayout().y}
		{rotation}
		{scale}
		{alpha}
	>
		<!-- a soft glow behind the plaque that breathes with it -->
		<Sprite key="fxGlow" anchor={0.5} y={TEXT_OFFSET_Y} width={SIGN_SIZES.width * 1.15} height={SIGN_SIZES.height * 1.25}
			tint={props.sign === 'outro' ? 0xffc65a : 0xb877ef} blendMode="add" alpha={Math.min(1, ms / 500) * (0.38 + 0.14 * breathe)} />
		<!-- motes of light rising past the plaque's edges -->
		{#each MOTES as mote, i (i)}
			{@const k = ((loop / 1000) * mote.speed * 0.45 + mote.phase) % 1}
			<Sprite key="fxGlow" anchor={0.5} x={mote.x * SIGN_SIZES.width * 1.05} y={SIGN_SIZES.height * (0.55 - 1.15 * k)}
				width={SYMBOL_SIZE * mote.size} height={SYMBOL_SIZE * mote.size} tint={props.sign === 'outro' ? 0xffe9a8 : 0xeedcff}
				blendMode="add" alpha={loop > 0 ? Math.sin(Math.PI * k) * 0.85 : 0} />
		{/each}
		<Sprite key="mgFsSign" anchor={0.5} {...SIGN_SIZES} />
		{#if sheen < 1}
			<!-- a band of light crossing the plaque -->
			<Sprite key="fxGlow" anchor={0.5} x={TEXT_AREA.width * (-0.6 + 1.2 * sheen)} y={TEXT_OFFSET_Y} width={TEXT_AREA.width * 0.16} height={TEXT_AREA.height * 1.15}
				rotation={0.3} tint={0xfff6dc} blendMode="add" alpha={0.5 * Math.sin(Math.PI * sheen)} />
		{/if}
		<!-- children sit centred on the measured interior -->
		<Container y={TEXT_OFFSET_Y}>
			{@render props.children({ sizes: TEXT_AREA, ms })}
		</Container>
	</Container>
</MainContainer>
