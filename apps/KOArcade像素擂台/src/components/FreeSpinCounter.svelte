<script lang="ts" module>
	export type EmitterEventFreeSpinCounter =
		| { type: 'freeSpinCounterShow' }
		| { type: 'freeSpinCounterHide' }
		| { type: 'freeSpinCounterUpdate'; current?: number; total?: number; added?: number };
</script>

<script lang="ts">
	import { MainContainer } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT, TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';
	import { canvasLine, gameText } from '../game/i18nText';
	import { hudLayout } from '../game/hudLayout';
	import { UI_COLORS } from '../game/palette';
	import { stateGame } from '../game/stateGame.svelte';
	import { FEATURE_NAMES } from '../game/featureRules';
	import GoldText from './GoldText.svelte';

	// FREE SPINS n / N, top left (hudLayout), in ink on the paper of the tag
	// hud/fs_counter.png (595x183; paper = 14-96 % of its width, the ring on
	// the left). A retrigger lands as "+N" popping off the number (+2 / +4 from
	// scatters, +3 per EXTRA LAP).
	const context = getContext();
	const hud = $derived(hudLayout(context));
	const box = $derived(hud.counter);
	// pop-out S (hudLayout compact): no room for the feature name on a ~72 px tag,
	// so the count alone fills the paper (self-check 2026-11-17 [195]: name 5 px,
	// count 9 px). The feature is still named by the meter / the intro card.
	const compact = $derived(hud.compact);
	// a tag under 200 canvas px (beside the bar at 800x450) sets the name a size
	// up and untracked across the paper: at 0.23 it was a 7.6 px capital there
	const narrow = $derived.by(() => tag.w * context.stateLayoutDerived.mainLayout().scale < 200);
	/** the tag fitted into the box, and the centre of its paper */
	const tag = $derived.by(() => {
		// 12-11 batch 4: the quest notice board (hud/notice_board.png 124x121 art px; its paper x 0.185-0.815,
		// y 0.43-0.785, under the crossed swords and the shield)
		const w = Math.min(box.width, (box.height * 124) / 121);
		const h = (w * 121) / 124;
		// 12-19: the arcade counter plate (design/cels/build_ko_fs_counter.py): marquee header 0.04-0.28, screen
		// x 0.08-0.92, y 0.33-0.92
		return { x: (box.width - w) / 2, y: (box.height - h) / 2, w, h, cx: (box.width - w) / 2 + w * 0.5, pw: w * 0.8 };
	});

	let show = $state(false);
	let current = $state(1);
	let total = $state(0);
	let added = $state(0);
	let bump = $state(0);
	let bumpRaf = 0;
	const startBump = () => {
		cancelAnimationFrame(bumpRaf);
		const start = performance.now();
		const frame = (now: number) => {
			const p = Math.min(1, (now - start) / 900);
			bump = p;
			if (p < 1) bumpRaf = requestAnimationFrame(frame);
		};
		bumpRaf = requestAnimationFrame(frame);
	};

	const title = $derived(
		stateGame.ultra ? FEATURE_NAMES.ufg : stateGame.bonusType === 'SFG' ? FEATURE_NAMES.sfg : stateGame.bonusType === 'FG' ? FEATURE_NAMES.fg : canvasLine(gameText('freeSpins')),
	);

	context.eventEmitter.subscribeOnMount({
		freeSpinCounterShow: () => (show = true),
		freeSpinCounterHide: () => (show = false),
		freeSpinCounterUpdate: (emitterEvent) => {
			if (emitterEvent.current !== undefined) current = emitterEvent.current;
			if (emitterEvent.total !== undefined) {
				if (show && total > 0 && emitterEvent.total > total) {
					added = emitterEvent.added ?? emitterEvent.total - total;
					startBump();
				}
				total = emitterEvent.total;
			}
		},
	});

	// 12-19: the marquee's bulbs chase (every third one lit white, a step every 0.14 s, pixel-hard)
	let chase = $state(0);
	onMount(() => {
		const id = setInterval(() => {
			if (show) chase = (chase + 1) % 3;
		}, 140);
		return () => clearInterval(id);
	});
	const drawBulbs = (g: PixiGraphics) => {
		g.clear();
		const u = tag.w / 124;
		for (let i = 0, x = 10; x < 124 - 11; i++, x += 6) {
			if (i % 3 !== chase) continue;
			g.rect(x * u, 6 * u, 2 * u, 2 * u).fill(0xfff6e8);
		}
	};

	const pop = $derived(bump > 0 && bump < 1 ? Math.sin(Math.PI * Math.min(1, bump * 2.2)) : 0);
</script>

<MainContainer>
	<FadeContainer {show} x={box.x} y={box.y}>
		<Sprite key="bbFsCounter" x={tag.x} y={tag.y} width={tag.w} height={tag.h} roundPixels />
		<Graphics x={tag.x} y={tag.y} draw={drawBulbs} />
		<GoldText
			x={tag.cx}
			y={tag.y + tag.h * 0.16}
			alpha={compact ? 0 : 1}
			text={title}
			fontSize={tag.h * (narrow ? 0.12 : 0.1)}
			maxWidth={tag.pw * (narrow ? 0.99 : 0.94)}
			letterSpacing={narrow ? 0 : 1}
			variant="gold"
			fontFamily={TITLE_FONT}
			fontWeight={TITLE_FONT_WEIGHT}
		/>
		<Container x={tag.cx} y={tag.y + tag.h * 0.625} scale={1 + 0.2 * pop}>
			<GoldText
				text={compact ? `${Math.min(Math.max(current, 0), total)}/${total}` : `${Math.min(Math.max(current, 0), total)} / ${total}`}
				fontSize={tag.h * (compact ? 0.3 : 0.26)}
				maxWidth={tag.pw * (compact ? 0.96 : 0.92)}
				variant="gold"
				fontFamily={DISPLAY_FONT}
				fontWeight={DISPLAY_FONT_WEIGHT}
			/>
		</Container>
		{#if bump > 0 && bump < 1}
			<GoldText
				x={box.width * 0.86}
				y={box.height * 0.5 - bump * box.height * 0.6}
				alpha={1 - Math.max(0, bump - 0.6) / 0.4}
				text={`+${added}`}
				fontSize={box.height * 0.34}
				fill={UI_COLORS.indigo}
				stroke={UI_COLORS.paper}
				fontFamily={DISPLAY_FONT}
				fontWeight={DISPLAY_FONT_WEIGHT}
			/>
		{/if}
	</FadeContainer>
</MainContainer>
