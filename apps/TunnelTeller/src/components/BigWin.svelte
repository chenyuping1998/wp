<script lang="ts">
	/**
	 * The big-win screen (BIG / SUPER / MEGA / EPIC), as the reference stages it:
	 * it opens on a screen-wide flash, the tier's plate punches in at the middle of
	 * the screen (not the board's width), and the figure counts up from zero, easing
	 * out through each tier (presentationTiers: the same schedule the handler and the
	 * sound use). Passing a threshold flashes again and swaps in the next plate. It
	 * holds on the final figure, then shrinks away (TIMING.bigWin.end).
	 * A BONUS that ends on a big win leads in with the end flash (fx.flash): its white
	 * hands straight over to this one.
	 */
	import { Container, Sprite, Text, Rectangle, Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { MainContainer } from 'components-layout';
	import { bookEventAmountToCountUpString } from 'utils-shared/amount';
	import { getContext } from '../game/context';
	import { fx } from '../game/stateFx.svelte';
	import { clock, keyed, progress } from '../game/clock.svelte';
	import { presentationTiers } from '../game/winLevelMap';
	import { TIMING } from '../game/refTiming';
	import { GREY } from '../game/constants';
	import { NUMBER_FONT, GAME_FONT } from '../game/fonts';
	import { gameText } from '../game/i18nText';
	import BoardScrim from './BoardScrim.svelte';
	import { ink, fitInk } from '../game/inkCentre';

	const context = getContext();
	const win = $derived(fx.bigWin);
	const now = $derived(clock.now);
	const t = $derived(win ? Math.max(0, (now - win.start) / 1000) : 0);
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const main = $derived(context.stateLayoutDerived.mainLayout());

	const PLATE_W = 1000;
	const PLATE_H = 360;
	const fit = $derived(Math.min(1.2, (main.width * 0.8) / PLATE_W, (main.height * 0.62) / (PLATE_H + 80)));

	/** which tier is counting, how far, and the figure shown */
	const presentation = $derived.by(() => {
		if (!win) return null;
		const tiers = presentationTiers(win.level);
		let at = 0;
		for (let i = 0; i < tiers.length; i++) {
			const tier = tiers[i];
			const age = t - at;
			const from = i === 0 ? 0 : tier.from * 100;
			const to = i === tiers.length - 1 ? win.amount : Math.min(win.amount, tiers[i + 1].from * 100);
			if (age < tier.run) {
				const p = Math.min(1, Math.max(0, age / tier.run));
				return { tier, index: i, value: from + (to - from) * (1 - (1 - p) ** 2), age, leaving: 0 };
			}
			at += tier.run;
		}
		const last = tiers[tiers.length - 1];
		const held = t - at;
		return { tier: last, index: tiers.length - 1, value: win.amount, age: held + last.run, leaving: progress(held, last.hold, last.hold + TIMING.bigWin.end) };
	});
	const age = $derived(presentation?.age ?? 0);
	/** the plate punching in at each tier's start */
	const punch = $derived(keyed([[0, 0.35], [0.16, 1.14], [0.3, 0.96], [0.42, 1.02], [0.52, 1]], age));
	/** the white at each tier's start (the first one carries on from the BONUS end flash) */
	const flash = $derived.by(() => {
		if (!presentation) return 0;
		if (presentation.index === 0 && win?.fromFlash) return keyed([[0, 0.95], [0.35, 0]], age);
		return keyed([[0, 0], [0.06, 0.85], [0.36, 0]], age);
	});
	const leaving = $derived(presentation?.leaving ?? 0);
	const title = $derived(
		presentation
			? gameText(presentation.tier.level === 2 ? 'bigWin' : presentation.tier.level === 3 ? 'superWin' : presentation.tier.level === 4 ? 'megaWin' : 'epicWin')
			: '',
	);
	/**
	 * Where the words go on each tier's plate (plate px, 1000 x 360, from the centre), measured on the art
	 * (2026-12-02, Stone: 「全面檢查各種框」): BIG and SUPER are a cream board, so the title and the figure stack
	 * inside it; MEGA and EPIC are a gold band / sunburst with a red ribbon below, so the figure takes the gold
	 * and the title the ribbon. Before, every tier used title -62 / figure +52: the figure ran into BIG's lower
	 * rope and onto MEGA's ribbon. Every box is centred on its INK (anchor 0.5 centres the font's line box).
	 */
	type Box = { y: number; w: number; h: number };
	const TIER_LAYOUT: Record<number, { title: Box; amount: Box; titleOnRibbon: boolean; amountPlate?: boolean }> = {
		2: { title: { y: -50, w: 660, h: 60 }, amount: { y: 36, w: 660, h: 80 }, titleOnRibbon: false },
		3: { title: { y: -42, w: 540, h: 60 }, amount: { y: 46, w: 540, h: 84 }, titleOnRibbon: false },
		4: { title: { y: 96, w: 520, h: 44 }, amount: { y: -3, w: 600, h: 84 }, titleOnRibbon: true },
		// EPIC's middle is a sunburst (art): the figure sits on its own paper plate (numbers never on art)
		5: { title: { y: 112, w: 520, h: 44 }, amount: { y: -44, w: 440, h: 88 }, titleOnRibbon: true, amountPlate: true },
	};
	const titleStyle = { fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: 92, fill: GREY.paper, stroke: { color: GREY.ink, width: 9, join: 'round' as const }, letterSpacing: 4 };
	const amountStyle = { fontFamily: NUMBER_FONT, fontSize: 118, fill: GREY.ink, stroke: { color: GREY.paper, width: 7, join: 'round' as const } };
	const lay = $derived(TIER_LAYOUT[presentation?.tier.level ?? 2] ?? TIER_LAYOUT[2]);
	const titleInk = $derived.by(() => {
		const i = ink(title || ' ', titleStyle);
		const k = fitInk(i, lay.title.w, lay.title.h);
		return { x: i.x * k, y: lay.title.y + i.y * k, k };
	});
	/** sized and centred on the FINAL figure, so the count-up does not breathe as digits are added */
	const amountInk = $derived.by(() => {
		const final = win ? bookEventAmountToCountUpString(win.amount, win.amount) : '0';
		const i = ink(final, amountStyle);
		const k = fitInk(i, lay.amount.w, lay.amount.h);
		return { x: i.x * k, y: i.y * k, k, w: i.w * k, h: i.h * k };
	});
</script>

{#if win && presentation}
	<Rectangle width={canvas.width} height={canvas.height} backgroundColor={GREY.ink} alpha={0.001} eventMode="static" />
	<BoardScrim alpha={0.6 * (1 - leaving)} />
	<MainContainer>
		<Container x={main.width / 2} y={main.height * 0.47} scale={fit * (1 - 0.35 * leaving)} alpha={1 - leaving}>
			<!-- rays and the wheel turning behind the plate -->
			<Sprite key="ttFxSparkle" anchor={0.5} width={900} height={900} alpha={0.35 + 0.25 * Math.sin(t * 2.4)} rotation={t * 0.3} />
			<Sprite key="ttObjWheel" anchor={0.5} y={-40} width={560} height={560} alpha={0.9} rotation={t * 1.6 + Math.max(0, 0.6 - age) * 6} />
			<Container scale={punch}>
				<Sprite key={presentation.tier.art} anchor={0.5} width={PLATE_W} height={PLATE_H} />
				<Text anchor={0.5} x={titleInk.x} y={titleInk.y} scale={titleInk.k} text={title} style={titleStyle} />
			</Container>
			<!-- the figure pops around its own ink centre -->
			<Container y={lay.amount.y} scale={keyed([[0, 1.25], [0.2, 1]], age)}>
				<!-- always mounted (a conditional child would be appended over the figure); empty off EPIC -->
				<Graphics
					draw={(g: PixiGraphics) => {
						g.clear();
						if (!lay.amountPlate) return;
						const w = amountInk.w + 64, h = amountInk.h + 34;
						g.roundRect(-w / 2, -h / 2, w, h, 18);
						g.fill({ color: GREY.paper });
						g.stroke({ width: 6, color: GREY.ink });
					}}
				/>
				<Text
					anchor={0.5}
					x={amountInk.x}
					y={amountInk.y}
					scale={amountInk.k}
					text={bookEventAmountToCountUpString(Math.round(presentation.value), win.amount)}
					style={amountStyle}
				/>
			</Container>
		</Container>
	</MainContainer>
	{#if flash > 0}
		<Rectangle width={canvas.width} height={canvas.height} backgroundColor={GREY.paper} alpha={flash} />
	{/if}
{/if}

<!-- the BONUS end flash on its own (no big win after it, or before the big win starts) -->
{#if fx.flash && !win}
	<Rectangle width={canvas.width} height={canvas.height} backgroundColor={GREY.paper} alpha={keyed([[0, 0], [0.55, 0.95], [1, 0.95]], progress(now, fx.flash.start, fx.flash.end)) * (fx.flash.fadeOut ? 1 - progress(now, fx.flash.end, fx.flash.end + 350) : 1)} />
{/if}
