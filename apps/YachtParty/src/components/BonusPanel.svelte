<script lang="ts">
	/**
	 * The two BONUS panels (one plate, as the reference builds both from one rig):
	 *   entry       CONGRATULATIONS / YOU HAVE WON / BONUS GAME, a START button,
	 *               starts by itself 3 s into its loop
	 *   settlement  CONGRATULATIONS / YOU HAVE WON / the amount / IN BONUS GAME,
	 *               a BACK button
	 * In 1.67 s -> loop -> out 1.67 s; the handler (showPanel) owns the timing.
	 */
	import { Container, Sprite, Text, Rectangle } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import { getContext } from '../game/context';
	import { fx, panelButton, pressPanelButton } from '../game/stateFx.svelte';
	import { clock, progress, easeOutCubic } from '../game/clock.svelte';
	import { TIMING } from '../game/refTiming';
	import { GREY } from '../game/constants';
	import { stateUrlDerived } from 'state-shared';
	import { GAME_FONT, NUMBER_FONT, spacingFor } from '../game/fonts';
	import { gameText } from '../game/i18nText';
	import { copy } from '../game/copy';
	import {panelInY,panelOutScale,panelOutAlpha} from '../game/panelMotion';
	import BoardScrim from './BoardScrim.svelte';
	import { ink, fitInk } from '../game/inkCentre';
	import { featureArt } from '../game/featureArt.svelte';
	import PaintedPlate from './PaintedPlate.svelte';

	const context = getContext();
	const now = $derived(clock.now);
	const panel = $derived(fx.panel);
	const main = $derived(context.stateLayoutDerived.mainLayout());
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	/**
	 * 12-13 (review: Low quality assets): each feature has its own painted card (art 2026-12-13-cards-transitions):
	 * the FREE GAME a love letter on its envelope, the BONUS a VIP invitation between curtains. Both used to be one
	 * empty template plate. The plate is W wide; `field` is its empty cream field, measured on the art (plate px from
	 * the centre), and every line is laid out inside it. They load with the feature's own parts (featureArt); until
	 * then (a slow link) the painted UI frame stands in at the same size.
	 */
	const W = 1000;
	const PLATES = {
		FREE: { key: 'ypPanelFg', h: 676, field: { x: 420, top: -53, bottom: 274 } },
		BONUS: { key: 'ypPanelBonus', h: 666, field: { x: 338, top: -129, bottom: 153 } },
	} as const;
	const plate = $derived(PLATES[panel?.feature === 'FREE' ? 'FREE' : 'BONUS']);
	const H = $derived(plate.h);
	/** a point `k` (0 top .. 1 bottom) down the field, and the field's size */
	const fy = (k: number) => plate.field.top + (plate.field.bottom - plate.field.top) * k;
	const fh = $derived(plate.field.bottom - plate.field.top);
	const fw = $derived(plate.field.x * 2 * 0.92);
	// the reference's panel takes most of the screen, not the board's width
	const portrait = $derived(canvas.height > canvas.width);
	const fit = $derived(Math.min(1.25, (main.width * (portrait ? 0.94 : 0.72)) / W, (main.height * 0.8) / (H + 90)));

	const inP = $derived(panel ? progress(now, panel.start, panel.start + TIMING.panel.in * 1000) : 0);
	const outP = $derived(panel?.outAt ? progress(now, panel.outAt, panel.outAt + TIMING.panel.out * 1000) : 0);
    const inAge=$derived(panel?(now-panel.start)/1000:0);
    const outAge=$derived(panel?.outAt?(now-panel.outAt)/1000:0);
    const scale=$derived(fit*panelOutScale(outAge));
    const alpha=$derived(panelOutAlpha(outAge));
    const wordsAlpha=$derived(Math.min(1,Math.max(0,inAge/0.2)));
    const panelY=$derived(main.height/2+panelInY(inAge));
    const countdown=$derived(panel?.kind==='entry'&&!panel.outAt?Math.max(1,Math.min(3,Math.ceil(TIMING.panel.autoStart-inAge))):0);
	let hover = $state(false);

	const title = (size: number) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill: GREY.ink, letterSpacing: spacingFor(stateUrlDerived.lang(), 2) });
	/**
	 * Ink-centred lines (2026-12-02): the plate's cream field runs y -150..+185 (the top beam carries
	 * CONGRATULATIONS, the bottom beam the button). The words were tuned on the line box and sat about
	 * 30 px above the field's middle, and the auto-start line ran over the bottom beam; it now sits in
	 * the field above the button. Long languages shrink to the field's width. (this game's ypPanel, 12-06:
	 * the cream field ends about +139, the button's top is +146; the entry lines move up for the countdown.)
	 */
	type Style = Parameters<typeof ink>[1];
	const line = (text: string, style: Style, y: number, maxW = 820, maxH = Infinity) => {
		const i = ink(text || ' ', style);
		const k = fitInk(i, maxW, maxH);
		return { text, style, x: i.x * k, y: y + i.y * k, k };
	};
	/** CONGRATULATIONS in the poster's coral on the cream field (it was paper white on the old plate's navy beam) */
	const congrats = { ...title(64), fill: 0xd2483c };
	const amountStyle = { fontFamily: NUMBER_FONT, fontSize: 104, fill: GREY.ink };
	const LEVEL_WORD = ['', '', 'bigWin', 'superWin', 'megaWin', 'epicWin'] as const;
	const lines = $derived.by(() => {
		if (!panel) return [];
		const free = panel.feature === 'FREE';
		// the field from the top: CONGRATULATIONS, YOU HAVE WON, the big line, the small line, (entry) the auto-start
		const out = [line(gameText('bonusCongrats'), congrats, fy(0.13), fw, fh * 0.17), line(gameText('youHaveWon'), title(36), fy(0.31), fw, fh * 0.11)];
		if (panel.kind === 'entry') {
			out.push(line(free ? copy('panelFreeGames', { n: panel.spins ?? 0 }) : copy('panelBonus'), title(92), fy(0.53), fw, fh * 0.25));
			if (free && (panel.level ?? 1) > 1) out.push(line(copy('startLevel', { n: panel.level ?? 1 }), title(34), fy(0.74), fw, fh * 0.1));
			if (!free) out.push(line(copy('respinsStart', { n: panel.spins ?? 0 }), title(34), fy(0.74), fw, fh * 0.1));
		} else {
			out.push(line(bookEventAmountToCurrencyString(panel.amount ?? 0), amountStyle, fy(0.57), fw, fh * 0.28));
			const word = LEVEL_WORD[panel.level ?? 0];
			out.push(line(`${word ? `${gameText(word)} · ` : ''}${copy(free ? 'inFreeGames' : 'inBonus')}`, title(36), fy(0.84), fw, fh * 0.11));
		}
		return out;
	});
	const buttonWord = $derived(panel ? line(gameText(panel.kind === 'entry' ? 'start' : 'back'), { ...title(40), fill: GREY.paper }, 0, 220, 40) : null);
	const countdownLine = $derived(countdown ? line(gameText('autoStart', { n: countdown }), { ...title(24), fill: GREY.mid }, fy(0.91), fw * 0.8, fh * 0.07) : null);
	/** the button hangs on the plate's bottom edge, under the field */
	const buttonY = $derived(H / 2 - 6);
</script>

{#if panel}
	<Rectangle width={canvas.width} height={canvas.height} backgroundColor={GREY.ink} alpha={0.001} eventMode="static" />
	<BoardScrim alpha={0.5 * alpha} />
	<MainContainer>
		<Container x={main.width / 2} y={panelY} {scale} {alpha}>
			{#if featureArt.ready}
				<Sprite key={plate.key} anchor={0.5} width={W} height={H} />
			{:else}
				<PaintedPlate key="ypUiFrame" x={-W / 2 + 40} y={-H / 2 + 40} width={W - 80} height={H - 80} border={0.5} />
			{/if}
			<Container alpha={wordsAlpha}>
				{#each lines as l, i (i)}
					<Text anchor={0.5} x={l.x} y={l.y} scale={l.k} text={l.text} style={l.style} />
				{/each}
			</Container>
			{#if panelButton.live && !panel.outAt}
				<Container
					y={buttonY}
					eventMode="static"
					cursor="pointer"
					onpointerover={() => (hover = true)}
					onpointerout={() => (hover = false)}
					onpointerup={() => {
						hover = false;
						pressPanelButton();
					}}
				>
					<Sprite key={hover ? 'ypPanelButtonHover' : 'ypPanelButton'} anchor={0.5} width={300} height={100} />
					{#if buttonWord}
						<Text anchor={0.5} x={buttonWord.x} y={buttonWord.y} scale={buttonWord.k} text={buttonWord.text} style={buttonWord.style} />
					{/if}
				</Container>
				{#if countdownLine}
					<Text anchor={0.5} x={countdownLine.x} y={countdownLine.y} scale={countdownLine.k} text={countdownLine.text} style={countdownLine.style} />
				{/if}
			{/if}
		</Container>
	</MainContainer>
{/if}

<!-- keyboard: Space / Enter press the panel's button -->
{#if panel && panelButton.live}
	<OnHotkey hotkey="Enter" onpress={pressPanelButton} />
	<OnHotkey hotkey="Space" onpress={pressPanelButton} />
{/if}
