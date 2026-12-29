<script lang="ts">
	// THE BUY SIGN (2026-12-09, Stone 「照相撲猴重排」): on a wide screen the buy tile left the bar and hangs beside
	// the board, as Sumo Monkey's BUY BONUS board does (passed review 12-03) — buying the feature is an occasional,
	// deliberate act and no longer sits beside Spin. It hangs in the free-spin counter's slot left of the housing
	// (game/stageLayout.ts keeps COUNTER_MIN of that room for both), sized and placed by the same rule as the counter
	// (FreeSpinCounter.svelte), on two chains from the top of the screen, swaying a little. The plate is the 12-06
	// hand-drawn slate in its bolted mustard frame with a mustard print on it (12-29: slate on slate it read as one more box
	// of the bar, house-rules D13; design/build_buy_sign_plates.py), the Pickle Jar and BUY BONUS (social: PLAY BONUS);
	// under the cursor its face lights red (never a grey box), pressed it darkens, while a round runs it dims.
	// Hidden upright (the tile is in the controls row there, ui/MummyBar.svelte), in a replay, in free spins and while
	// the bar's menu is open (the menu rises in the same column). The rules are ButtonBuyBonus's, as the bar's tile.
	import { MainContainer } from 'components-layout';
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { stateBet, stateBetDerived, stateModal, stateReplay, stateUi } from 'state-shared';
	import { i18nDerived, uiTheme } from 'components-ui-pixi';

	import { getContext } from '../../game/context';
	import { everyFrame } from '../../game/frameLoop';
	import { GAME_FONT } from '../../game/fonts';
	import { COUNTER, FRAME_INK } from '../../game/stageLayout';
	import { barGroup } from './mummyBarGeometry';

	const context = getContext();

	const INK = 0x171c1a;
	const PAPER = 0xf5e6be;
	// 12-29 (preflight A37): while a round runs the sign darkens, solid; at 0.55 alpha the kitchen wall showed through it
	const RESTING = 0x8f8a80;

	const portrait = $derived(barGroup(context.stateLayoutDerived.canvasSizes(), context.stateLayoutDerived.mainLayoutStandard()).portrait);
	const idle = $derived(context.stateXstateDerived.isIdle());
	const activation = $derived(stateBetDerived.activeBetMode()?.type === 'activate');
	const hideBuy = $derived(uiTheme.buyBonusHideInFreeSpins && stateUi.freeSpinCounterShow);
	const shown = $derived(!portrait && !stateReplay.enabled && !hideBuy && !stateUi.menuOpen);
	const disabled = $derived(!idle);

	let hover = $state(false);
	let pressed = $state(false);
	const lit = $derived((hover && !disabled) || pressed);

	// a panel opened from here takes the pointer, so this sign never hears its pointerout: drop the lit face whenever
	// a panel is up (it stayed red behind the buy menu and after it closed)
	$effect(() => {
		if (stateModal.modal) {
			hover = false;
			pressed = false;
		}
	});

	const press = () => {
		if (disabled) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		if (activation) stateBet.activeBetModeKey = 'BASE';
		else stateModal.modal = { name: 'buyBonus' };
	};

	const onOver = (e: { pointerType?: string }) => {
		if (e.pointerType !== 'touch') hover = true;
	};
	const onUp = (e: { pointerType?: string }) => {
		pressed = false;
		if (e.pointerType === 'touch') hover = false;
		press();
	};

	// the counter's slot: left of the housing's drawn edge, shrinking (not overlapping) where the margin is narrow
	const spot = $derived.by(() => {
		const board = context.stateGameDerived.boardLayout();
		const main = context.stateLayoutDerived.mainLayout();
		const canvas = context.stateLayoutDerived.canvasSizes();
		const screenLeft = (main.width * main.scale - canvas.width) / 2 / main.scale;
		const screenTop = (main.height * main.scale - canvas.height) / 2 / main.scale;
		const frameLeft = board.x + FRAME_INK.left * board.scale;
		const scale = Math.min(1, Math.max(0.5, (frameLeft - COUNTER.gap - COUNTER.margin - screenLeft) / COUNTER.width));
		const w = COUNTER.width * scale;
		return { x: frameLeft - COUNTER.gap - w / 2, y: board.y + board.height * board.scale * 0.12, w, h: w * 0.62, top: screenTop - 20 };
	});

	// BUY BONUS on two lines; a name with no space stays one
	const label = $derived.by(() => {
		const t = i18nDerived.buyBonus().trim();
		const i = t.lastIndexOf(' ');
		return i > 0 ? `${t.slice(0, i)}\n${t.slice(i + 1)}` : t;
	});
	let labelSize = $state({ w: 150, h: 80 });
	const LABEL_SIZE = 40;
	const labelScale = $derived(Math.min(1, (spot.w * 0.49) / Math.max(1, labelSize.w), (spot.h * 0.62) / Math.max(1, labelSize.h)));

	// a slow sway about the chains' anchor (±0.5°), still while pressed
	let sway = $state(0);
	$effect(() => {
		const t0 = performance.now();
		return everyFrame(() => {
			sway = pressed ? 0 : Math.sin((performance.now() - t0) / 1300) * 0.009;
		});
	});

	// a chain: alternating links from the plate's top edge up past the top of the screen
	const drawChain = (g: PixiGraphics, length: number, link: number) => {
		g.clear();
		const n = Math.ceil(length / (link * 0.78));
		for (let i = 0; i < n; i++) {
			const y = -i * link * 0.78;
			if (i % 2) g.roundRect(-link * 0.09, y - link * 0.5, link * 0.18, link, link * 0.09);
			else g.ellipse(0, y, link * 0.26, link * 0.5);
			g.stroke({ width: link * 0.2, color: INK });
			if (!(i % 2)) {
				g.ellipse(0, y, link * 0.26, link * 0.5);
				g.stroke({ width: link * 0.09, color: 0x8a8f7a });
			}
		}
	};
</script>

{#if shown}
	<MainContainer>
		<!-- the pivot is where the chains leave the screen, so the sway is a pendulum's -->
		<Container x={spot.x} y={spot.top} rotation={sway}>
			<Container y={spot.y - spot.top}>
				{#each [-1, 1] as side (side)}
					<Graphics x={side * spot.w * 0.32} y={-spot.h / 2 + 6} draw={(g: PixiGraphics) => drawChain(g, spot.y - spot.h / 2 - spot.top + 30, spot.w * 0.07)} />
				{/each}
				<Container
					eventMode="static"
					cursor={disabled ? 'default' : 'pointer'}
					tint={disabled ? RESTING : 0xffffff}
					onpointerover={onOver}
					onpointerout={() => {
						hover = false;
						pressed = false;
					}}
					onpointerdown={() => (pressed = true)}
					onpointerupoutside={() => (pressed = false)}
					onpointerup={onUp}
				>
					<Graphics
						draw={(g: PixiGraphics) => {
							g.clear();
							// hard ink offset, as every printed card in this game
							g.roundRect(-spot.w / 2 + 8, -spot.h / 2 + 8, spot.w, spot.h, 14);
							g.fill({ color: INK, alpha: 0.42 });
						}}
					/>
					<Sprite key={lit ? 'ppBuySignHover' : 'ppBuySignRest'} anchor={0.5} width={spot.w} height={spot.h} tint={pressed ? 0xc8bfb4 : 0xffffff} />
					<!-- p.webp: the jar, ~79% of its canvas -->
					<Sprite key="gbP" anchor={0.5} x={-spot.w * 0.275} width={spot.h * 0.6} height={spot.h * 0.6} />
					<Container x={spot.w * 0.155} scale={labelScale}>
						{#if activation}
							<Text anchor={0.5} text="ON" style={{ fontFamily: GAME_FONT, fontWeight: '400', fontSize: LABEL_SIZE * 1.3, fill: lit ? PAPER : INK }} />
						{:else}
							<Text
								anchor={0.5}
								text={label}
								style={{ fontFamily: GAME_FONT, fontWeight: '400', fontSize: LABEL_SIZE, fill: lit ? PAPER : INK, align: 'center', lineHeight: LABEL_SIZE * 0.98 }}
								onresize={({ width, height }) => (labelSize = { w: width, h: height })}
							/>
						{/if}
					</Container>
				</Container>
			</Container>
		</Container>
	</MainContainer>
{/if}
