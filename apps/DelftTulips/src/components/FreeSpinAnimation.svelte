<script lang="ts">
	import type { Snippet } from 'svelte';
	import { onMount } from 'svelte';

	import { Container, Sprite, type Sizes } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { keyframes } from '../game/keyframes';

	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';
	import geometry from '../game/artGeometry.json';

	// The plaque (mgFsSign) swings in like 天使奧丁's FG_Board_Start In
	// (research/xinstar-angelodin docs/anim_keys.md): from -35° it overshoots to
	// +2° at 0.38 s, back to -0.3° and rests at 0.75 s, while it grows in.
	// Children render centred on its interior and get the panel clock `ms`, so
	// the title and the count can run their own bounces on the same clock.
	type Props = {
		children: Snippet<[{ sizes: Sizes; ms: number }]>;
		/** intro: the four palace doors round the plaque; outro: the gold water gate */
		sign?: 'intro' | 'outro';
	};

	const props: Props = $props();

	const context = getContext();
	// Both panels share a 1706x922 canvas; the cream plaque inside each is measured on the
	// art (build_final_art.py) and the text block is fitted to it.
	const SIGN_SOURCE = { width: 1706, height: 922 };
	const SIGN_RATIO = SIGN_SOURCE.width / SIGN_SOURCE.height;
	const SIGN_WIDTH = SYMBOL_SIZE * BOARD_DIMENSIONS.x * 1.06;
	const SIGN_SIZES = { width: SIGN_WIDTH, height: SIGN_WIDTH / SIGN_RATIO };
	const well = $derived(props.sign === 'outro' ? geometry.fsOutro : geometry.fsIntro);
	const TEXT_AREA = $derived({ width: SIGN_SIZES.width * well.w * 0.94, height: SIGN_SIZES.height * well.h * 0.94 });
	// how far the plaque's centre sits from the sprite's centre
	const TEXT_OFFSET_Y = $derived(SIGN_SIZES.height * (well.y - 0.5));
	const DEG = Math.PI / 180;
	let ms = $state(0);
	// Review 2026-11-12 "Poor animations": the clock used to stop at 2 s and the plaque then sat
	// dead still until the player pressed (4.3 s). 天使奧丁's plaque keeps looping, so after the
	// swing-in this one breathes, sways a little, glows from behind, has a band of light cross
	// it every 1.7 s and sends motes of light up past its edges.
	const loop = $derived(Math.max(0, ms - 750));
	const breathe = $derived(Math.sin((loop / 1700) * Math.PI * 2) * Math.min(1, loop / 400));
	const rotation = $derived(keyframes(ms, [[0, -35 * DEG], [380, 2 * DEG], [560, -0.3 * DEG], [750, 0]]) + 1.4 * DEG * Math.sin((loop / 2300) * Math.PI * 2) * Math.min(1, loop / 600));
	const scale = $derived(keyframes(ms, [[0, 0.55], [380, 1.03], [560, 0.995], [750, 1]]) * (1 + 0.026 * breathe));
	// review 2026-11-19 ("Poor animations" x3; the 6.0 s and 9.1 s frames of the waiting card looked the same): a slow
	// sunburst turns behind the plaque the whole time it waits, and the sway and breathe above are about twice as wide
	const RAYS = 8;
	const rayTurn = $derived((ms / 1000) * 0.16);
	const rayAlpha = $derived(Math.min(1, ms / 600) * (0.46 + 0.1 * breathe));
	const alpha = $derived(keyframes(ms, [[0, 0], [170, 1]]));
	const SHEEN_PERIOD = 1700;
	const sheen = $derived(loop > 0 ? (loop % SHEEN_PERIOD) / 900 : 2);
	const MOTES = Array.from({ length: 22 }, (_, i) => ({ x: ((i * 0.6180339) % 1) - 0.5, speed: 0.6 + ((i * 0.37) % 1) * 0.6, phase: (i * 0.29) % 1, size: 0.12 + ((i * 0.53) % 1) * 0.1 }));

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
		<!-- the sunburst: long soft rays crossing at the plaque's centre, turning slowly -->
		{#each Array.from({ length: RAYS }, (_, i) => i) as i (i)}
			<Sprite key="fxGlow" anchor={0.5} y={TEXT_OFFSET_Y} rotation={rayTurn + (i * Math.PI) / RAYS}
				width={SIGN_SIZES.height * (i % 2 ? 0.12 : 0.18)} height={SIGN_SIZES.width * (i % 2 ? 1.3 : 1.65)}
				tint={props.sign === 'outro' ? 0xffd77a : 0xfff0b8} blendMode="add" alpha={rayAlpha * (i % 2 ? 0.7 : 1)} />
		{/each}
		<!-- a soft glow behind the plaque that breathes with it -->
		<Sprite key="fxGlow" anchor={0.5} y={TEXT_OFFSET_Y} width={SIGN_SIZES.width * 1.15} height={SIGN_SIZES.height * 1.25}
			tint={props.sign === 'outro' ? 0xffd77a : 0x7ca4e9} blendMode="add" alpha={Math.min(1, ms / 500) * (0.38 + 0.14 * breathe)} />
		<!-- motes of light rising past the plaque's edges -->
		{#each MOTES as mote, i (i)}
			{@const k = ((loop / 1000) * mote.speed * 0.45 + mote.phase) % 1}
			<Sprite key="fxGlow" anchor={0.5} x={mote.x * SIGN_SIZES.width * 1.05} y={SIGN_SIZES.height * (0.55 - 1.15 * k)}
				width={SYMBOL_SIZE * mote.size} height={SYMBOL_SIZE * mote.size} tint={props.sign === 'outro' ? 0xffe9a8 : 0xd8fff6}
				blendMode="add" alpha={loop > 0 ? Math.sin(Math.PI * k) * 0.85 : 0} />
		{/each}
		<Sprite key={props.sign === 'outro' ? 'mgFsSignOut' : 'mgFsSign'} anchor={0.5} {...SIGN_SIZES} />
		{#if sheen < 1}
			<!-- a band of light crossing the cream plaque -->
			<Sprite key="fxGlow" anchor={0.5} x={TEXT_AREA.width * (-0.6 + 1.2 * sheen)} y={TEXT_OFFSET_Y} width={TEXT_AREA.width * 0.16} height={TEXT_AREA.height * 1.15}
				rotation={0.3} tint={0xfff6dc} blendMode="add" alpha={0.5 * Math.sin(Math.PI * sheen)} />
		{/if}
		<!-- children sit centred on the measured interior -->
		<Container y={TEXT_OFFSET_Y}>
			{@render props.children({ sizes: TEXT_AREA, ms })}
		</Container>
	</Container>
</MainContainer>
