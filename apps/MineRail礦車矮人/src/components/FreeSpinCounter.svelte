<script lang="ts" module>
	export type EmitterEventFreeSpinCounter =
		| { type: 'freeSpinCounterShow' }
		| { type: 'freeSpinCounterHide' }
		| { type: 'freeSpinCounterUpdate'; current?: number; total?: number; added?: number };
</script>

<script lang="ts">
	import { MainContainer } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { Container, Sprite } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT, TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';
	import { canvasLine, gameText } from '../game/i18nText';
	import { hudLayout } from '../game/hudLayout';
	import { UI_COLORS } from '../game/palette';
	import { stateGame } from '../game/stateGame.svelte';
	import { FEATURE_NAMES } from '../game/featureRules';
	import GoldText from './GoldText.svelte';
	import MineWordmark from './MineWordmark.svelte';
	import { WORDMARKS } from '../game/wordmarks';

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
		const w = Math.min(box.width, (box.height * 595) / 183);
		const h = (w * 183) / 595;
		return { x: (box.width - w) / 2, y: (box.height - h) / 2, w, h, cx: (box.width - w) / 2 + w * 0.5, pw: w * 0.78 };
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
		stateGame.bonusType === 'SFG' ? FEATURE_NAMES.sfg : stateGame.bonusType === 'FG' ? FEATURE_NAMES.fg : canvasLine(gameText('freeSpins')),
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

	const pop = $derived(bump > 0 && bump < 1 ? Math.sin(Math.PI * Math.min(1, bump * 2.2)) : 0);
</script>

<MainContainer>
	<FadeContainer {show} x={box.x} y={box.y}>
		<Sprite key="bbFsCounter" x={tag.x} y={tag.y} width={tag.w} height={tag.h} />
		{#if !compact}
			{#if WORDMARKS[title]}
				<MineWordmark text={title} x={tag.cx} y={tag.y + tag.h * 0.31} width={tag.pw} height={tag.h * 0.28} />
			{:else}
				<GoldText x={tag.cx} y={tag.y + tag.h * 0.32} text={title}
					fontSize={tag.h * (narrow ? 0.27 : 0.23)} maxWidth={tag.pw}
					variant="ink" fontFamily={TITLE_FONT} fontWeight={TITLE_FONT_WEIGHT} />
			{/if}
		{/if}
		<Container x={tag.cx} y={tag.y + tag.h * (compact ? 0.5 : 0.62)} scale={1 + 0.2 * pop}>
			<GoldText
				text={compact ? `${Math.min(Math.max(current, 0), total)}/${total}` : `${Math.min(Math.max(current, 0), total)} / ${total}`}
				fontSize={tag.h * (compact ? 0.66 : 0.34)}
				maxWidth={tag.pw * (compact ? 0.96 : 0.9)}
				variant="ink"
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
