import {
	BAR_LABEL_FONT,
	BAR_LABEL_FONT_WEIGHT,
	BAR_VALUE_FONT,
	BAR_VALUE_FONT_WEIGHT,
} from './fonts';
import { stateConfig } from 'state-shared';
import {
	BONE,
	GOLD,
	GOLD_LIGHT,
	GUNMETAL,
	INK,
	INK_DEEP,
	WINE,
	WARM_GREY,
} from './palette';
import { setUiTheme } from 'components-ui-pixi';
import GlassBar from '../components/ui/GlassBar.svelte';

setUiTheme({
	// Words on the bar in the title face, numbers in the display face — fonts.ts.
	fontFamily: BAR_LABEL_FONT,
	fontWeight: BAR_LABEL_FONT_WEIGHT,
	valueFontFamily: BAR_VALUE_FONT,
	valueFontWeight: BAR_VALUE_FONT_WEIGHT,
	labelFontWeight: BAR_LABEL_FONT_WEIGHT,

	// Vector fallbacks under the plate art (and the disabled / ON states, which
	// the shared button draws over a plate as tint and ring). The disc art is
	// cream (hud/button_disc.png), so the icon is ink on it.
	buttonFill: BONE,
	buttonFillLight: GOLD_LIGHT,
	// warm grey, not a cold one: a dead control reads as unavailable, not broken
	buttonFillDisabled: WARM_GREY,
	buttonFillActive: WINE,
	buttonBorder: INK,
	buttonIconFill: INK,
	buttonIconStroke: BONE,

	betFill: WINE,
	betBorder: GOLD,

	panelFill: INK,
	panelBorder: WINE,
	labelFill: GOLD,
	balanceLabelFill: BONE,
	winAccent: { border: GOLD, label: GOLD_LIGHT },
	betAccent: { border: GUNMETAL, label: GOLD },
	valueFill: BONE,
	valueStroke: INK_DEEP,
	valueShadow: INK_DEEP,

	// Bar v5 (ui/GlassBar.svelte, wp/tools/ui-bar-v5) draws everything itself: the shared bar keeps only what it is
	// asked for by layout maths.
	barHeight: 190,
	betBarLayout: 'compactBottom',
	buyBonusHideInFreeSpins: true,
	buyBonusIdleTint: 0xffffff,
	hoverHighlight: true,
	spinButtonGlow: false,

	// Platform UX conventions (Hacksaw's shared UI bundle constants) — behaviour
	// only, nothing styled from it. localStorage 'platformUx' = 'off' reverts.
	platformUx: {
		betRepeatMs: 150,
		betToSpinCooldownMs: 500,
		idleReminderMs: 50_000,
		idlePulseMs: 2_000,
		shortcuts: true,
		keybindThrottleMs: 100,
		closePanelsOnSpin: true,
	},

	pressFeedback: true,
});

stateConfig.explainInsufficientBalance = true;

setUiTheme({
	customLayout: GlassBar,
	customLayoutOwnsReplay: true,
});
