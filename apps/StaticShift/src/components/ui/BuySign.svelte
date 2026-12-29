<script lang="ts">
	// THE BUY SIGN (2026-12-09, Stone 「照相撲猴重排」): on a wide screen the buy tile left the bar and is screwed to the
	// studio wall beside the board, as Sumo Monkey's BUY BONUS board hangs beside its ring (passed review 12-03) —
	// buying the feature is an occasional, deliberate act and no longer sits beside Spin. It takes the free-spin
	// ticket's slot left of the housing (game/stageLayout.ts keeps COUNTER_STRIP of that room), sized and placed by the
	// same rule as the ticket (FreeSpinCounter.svelte), under the ON AIR sign. No cables: they would cross that sign.
	// The plate is the 12-06 hand-drawn steel console in its screwed frame, with the reel-to-reel recorder (the
	// Scatter, which opens the bonus) and BUY BONUS (social: PLAY BONUS) on it; under the cursor its face warms amber
	// (never a grey box), pressed it sinks, while a round runs it dims. Hidden upright (the tile is in the controls
	// row there, ui/MummyBar.svelte), in a replay, in free spins and while the bar's menu is open (the menu rises in
	// the same column). The rules are ButtonBuyBonus's, as the bar's tile.
	import { MainContainer } from 'components-layout';
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { stateBet, stateBetDerived, stateConfig, stateModal, stateReplay, stateUi } from 'state-shared';
	import { i18nDerived, uiTheme } from 'components-ui-pixi';

	import { getContext } from '../../game/context';
	import { GAME_FONT, STACKED_ACCENTS } from '../../game/fonts';
	import { SYMBOL_SIZE } from '../../game/constants';
	import { FRAME } from '../../game/stageLayout';
	import { barGroup } from './mummyBarGeometry';
	import NineSlice from './NineSlice.svelte';

	const context = getContext();

	const INK = 0x15191f;
	const AMBER = 0xe7aa53;
	const PAPER = 0xe5e2d6;

	const portrait = $derived(barGroup(context.stateLayoutDerived.canvasSizes(), context.stateLayoutDerived.mainLayoutStandard()).portrait);
	const idle = $derived(context.stateXstateDerived.isIdle());
	const activation = $derived(stateBetDerived.activeBetMode()?.type === 'activate');
	const hideBuy = $derived(uiTheme.buyBonusHideInFreeSpins && stateUi.freeSpinCounterShow);
	const shown = $derived(!portrait && !stateReplay.enabled && !hideBuy && !stateUi.menuOpen);
	// a region that switches buying off dims this sign as it does the portrait tile (12-29 self-check)
	const disabled = $derived(!idle || stateConfig.jurisdiction.disabledBuyFeature);

	let hover = $state(false);
	let pressed = $state(false);

	// a panel opened from here takes the pointer, so this sign never hears its pointerout: drop the lit face whenever
	// a panel is up, and when the sign itself leaves (a feature started from the keyboard with the mouse resting on it)
	$effect(() => {
		if (stateModal.modal || !shown) {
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

	// the ticket's slot (FreeSpinCounter.svelte): left of the housing's drawn edge, under the ON AIR sign, shrinking
	// (not overlapping) where the margin is narrow
	const TICKET_W = SYMBOL_SIZE * 2.0;
	const spot = $derived.by(() => {
		const board = context.stateGameDerived.boardLayout();
		const frameLeft = board.x - FRAME.left * board.scale;
		const gap = SYMBOL_SIZE * 0.2;
		const margin = SYMBOL_SIZE * 0.15;
		const main = context.stateLayoutDerived.mainLayout();
		const signShown = main.width / main.height > 1.3;
		const top = signShown ? main.height * 0.19 + 38 + SYMBOL_SIZE * 0.12 : main.height * 0.03;
		const scale = Math.min(1, Math.max(0.5, (frameLeft - gap - margin) / (TICKET_W + 6)));
		const w = TICKET_W * scale;
		const h = w * 0.62;
		// at least half way down the side (on a short page the sign stood level with the STATIC sign's foot), never
		// lower than the board's middle
		const y = Math.max(top + h / 2 + SYMBOL_SIZE * 0.3, Math.min(main.height * 0.47, board.y));
		return { x: frameLeft - gap - w / 2, y, w, h };
	});

	// BUY BONUS on two lines; a name with no space stays one
	const label = $derived.by(() => {
		const t = i18nDerived.buyBonus().trim();
		const i = t.lastIndexOf(' ');
		return i > 0 ? `${t.slice(0, i)}\n${t.slice(i + 1)}` : t;
	});
	let labelSize = $state({ w: 150, h: 80 });
	const LABEL_SIZE = 40;
	const labelScale = $derived(Math.min(1, (spot.w * 0.52) / Math.max(1, labelSize.w), (spot.h * 0.62) / Math.max(1, labelSize.h)));
	const lit = $derived((hover && !disabled) || pressed);
</script>

{#if shown}
	<MainContainer>
		<Container x={spot.x} y={spot.y}>
			<Container
				eventMode="static"
				cursor={disabled ? 'default' : 'pointer'}
				alpha={disabled ? 0.55 : 1}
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
						// hard ink offset, as the console's
						g.roundRect(-spot.w / 2 + 7, -spot.h / 2 + 8, spot.w, spot.h, 14);
						g.fill({ color: INK, alpha: 0.5 });
					}}
				/>
				<Container y={pressed ? 3 : 0}>
					<NineSlice key="ssConsolePlate" x={-spot.w / 2} y={-spot.h / 2} width={spot.w} height={spot.h} slice={64} k={0.42} tint={lit ? (pressed ? 0xd8b070 : 0xffd98a) : 0xffffff} />
					<!-- the recorder is the Scatter: it opens the bonus -->
					<Sprite key="ssSymSIcon" anchor={0.5} x={-spot.w * 0.27} width={spot.h * 0.62} height={spot.h * 0.62} />
					<Container x={spot.w * 0.17} scale={labelScale}>
						{#if activation}
							<Text anchor={0.5} text="ON" style={{ fontFamily: GAME_FONT, fontWeight: '400', fontSize: LABEL_SIZE * 1.3, fill: lit ? PAPER : AMBER }} />
						{:else}
							<Text
								anchor={0.5}
								text={label}
								style={{ fontFamily: GAME_FONT, fontWeight: '400', fontSize: LABEL_SIZE, fill: lit ? PAPER : AMBER, align: 'center', lineHeight: LABEL_SIZE * (STACKED_ACCENTS ? 1.32 : 0.98) }}
								onresize={({ width, height }) => (labelSize = { w: width, h: height })}
							/>
						{/if}
					</Container>
				</Container>
			</Container>
		</Container>
	</MainContainer>
{/if}
