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
	import { GAME_FONT, NUMBER_FONT } from '../game/fonts';
	import { gameText } from '../game/i18nText';
	import { copy } from '../game/copy';
	import {panelInY,panelOutScale,panelOutAlpha} from '../game/panelMotion';
	import BoardScrim from './BoardScrim.svelte';
	import { ink, fitInk } from '../game/inkCentre';

	const context = getContext();
	const now = $derived(clock.now);
	const panel = $derived(fx.panel);
	const main = $derived(context.stateLayoutDerived.mainLayout());
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const W = 1000;
	const H = 640;
	// the reference's panel takes most of the screen, not the board's width
	const portrait = $derived(canvas.height > canvas.width);
	const fit = $derived(Math.min(1.25, (main.width * (portrait ? 0.94 : 0.72)) / W, (main.height * 0.8) / H));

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

	const title = (size: number) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill: GREY.ink, letterSpacing: 2 });
	/**
	 * Ink-centred lines (2026-12-02): the plate's cream field runs y -150..+185 (the top beam carries
	 * CONGRATULATIONS, the bottom beam the button). The words were tuned on the line box and sat about
	 * 30 px above the field's middle, and the auto-start line ran over the bottom beam; it now sits in
	 * the field above the button. Long languages shrink to the field's width.
	 */
	type Style = Parameters<typeof ink>[1];
	const line = (text: string, style: Style, y: number, maxW = 820, maxH = Infinity) => {
		const i = ink(text || ' ', style);
		const k = fitInk(i, maxW, maxH);
		return { text, style, x: i.x * k, y: y + i.y * k, k };
	};
	const congrats = { ...title(64), fill: GREY.paper, stroke: { color: GREY.ink, width: 4, join: 'round' as const } };
	const amountStyle = { fontFamily: NUMBER_FONT, fontSize: 104, fill: GREY.ink };
	const LEVEL_WORD = ['', '', 'bigWin', 'superWin', 'megaWin', 'epicWin'] as const;
	const lines = $derived.by(() => {
		if (!panel) return [];
		const free = panel.feature === 'FREE';
		const out = [line(gameText('bonusCongrats'), congrats, -199, 640, 60), line(gameText('youHaveWon'), title(40), -96)];
		if (panel.kind === 'entry') {
			out.push(line(free ? copy('panelFreeGames', { n: panel.spins ?? 0 }) : copy('panelBonus'), title(92), 14, 820, 84));
			if (free && (panel.level ?? 1) > 1) out.push(line(copy('startLevel', { n: panel.level ?? 1 }), title(36), 104));
			if (!free) out.push(line(copy('respinsStart', { n: panel.spins ?? 0 }), title(36), 104));
		} else {
			out.push(line(bookEventAmountToCurrencyString(panel.amount ?? 0), amountStyle, 12, 820, 92));
			const word = LEVEL_WORD[panel.level ?? 0];
			out.push(line(`${word ? `${gameText(word)} · ` : ''}${copy(free ? 'inFreeGames' : 'inBonus')}`, title(40), 104));
		}
		return out;
	});
	const buttonWord = $derived(panel ? line(gameText(panel.kind === 'entry' ? 'start' : 'back'), { ...title(40), fill: GREY.paper }, 0, 220, 40) : null);
	const countdownLine = $derived(countdown ? line(gameText('autoStart', { n: countdown }), title(22), 148, 600) : null);
</script>

{#if panel}
	<Rectangle width={canvas.width} height={canvas.height} backgroundColor={GREY.ink} alpha={0.001} eventMode="static" />
	<BoardScrim alpha={0.5 * alpha} />
	<MainContainer>
		<Container x={main.width / 2} y={panelY} {scale} {alpha}>
			<Sprite key="ttPanel" anchor={0.5} width={W} height={H} />
			<Container alpha={wordsAlpha}>
				{#each lines as l, i (i)}
					<Text anchor={0.5} x={l.x} y={l.y} scale={l.k} text={l.text} style={l.style} />
				{/each}
			</Container>
			{#if panelButton.live && !panel.outAt}
				<Container
					y={196}
					eventMode="static"
					cursor="pointer"
					onpointerover={() => (hover = true)}
					onpointerout={() => (hover = false)}
					onpointerup={() => {
						hover = false;
						pressPanelButton();
					}}
				>
					<Sprite key={hover ? 'ttPanelButtonHover' : 'ttPanelButton'} anchor={0.5} width={300} height={100} />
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
