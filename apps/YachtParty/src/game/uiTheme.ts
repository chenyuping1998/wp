import { GAME_FONT, GAME_FONT_WEIGHT, NUMBER_FONT } from './fonts';
import { setUiTheme as setSharedUiTheme } from 'components-ui-pixi';
import { uiTheme } from 'components-ui-pixi/src/theme.svelte';

/**
 * The shared UI's theme, grey interim (2026-11-27). Vector and text colours
 * live here, not in the sprite art: recolouring the placeholder PNGs would not
 * touch these (stake-submission-rules trap 6). The game's own bar is bar v3
 * (components/ui/MummyBar.svelte, house rule D2), which reads its own palette
 * (MummyBar's GREY constants); this theme dresses the shared pieces around it
 * (replay strip, modals' buttons, the bare replay UI).
 */
export const UI_GREY = {
	// the Riviera palette (SPEC §3 S2, 12-06), same roles as constants.ts GREY
	ink: 0x1d2f4f,
	dark: 0x2b4268,
	mid: 0x1f8a8c,
	light: 0xf2dcb0,
	paper: 0xfbf8f0,
	accent: 0xf4c04a,
};

const setUiTheme = (patch: Parameters<typeof setSharedUiTheme>[0]) => {
	setSharedUiTheme(patch);
	Object.assign(uiTheme, { barFrameBottom: 8 });
	Object.assign(uiTheme.sprites, {
		bet: 'ypUiSpin',
		betHover: 'ypUiSpinHover',
		betPress: 'ypUiSpinPress',
		betDisabled: 'ypUiSpinDisabled',
		button: 'ypUiButton',
		buttonActive: 'ypUiButtonOn',
		buttonHover: 'ypUiButtonHover',
		buttonPress: 'ypUiButtonPress',
	});
};

setUiTheme({
	fontFamily: GAME_FONT,
	valueFontFamily: NUMBER_FONT,
	fontWeight: GAME_FONT_WEIGHT,

	buttonFill: UI_GREY.dark,
	buttonFillLight: UI_GREY.paper,
	buttonFillDisabled: UI_GREY.ink,
	buttonFillActive: UI_GREY.mid,
	buttonBorder: UI_GREY.light,
	buttonIconFill: UI_GREY.paper,
	buttonIconStroke: UI_GREY.dark,

	betFill: UI_GREY.dark,
	betBorder: UI_GREY.paper,

	panelFill: UI_GREY.dark,
	panelBorder: UI_GREY.light,
	labelFill: UI_GREY.paper,
	balanceLabelFill: UI_GREY.paper,
	winAccent: { border: UI_GREY.dark, label: UI_GREY.paper },
	betAccent: { border: UI_GREY.light, label: UI_GREY.paper },
	valueFill: UI_GREY.paper,
	valueStroke: UI_GREY.dark,
	valueShadow: UI_GREY.ink,

	betBarLayout: 'compactBottom',
	buyBonusOnRail: false,
	buyBonusButtonScale: 0.8,
	buyBonusDisabledStyle: 'dim',
	buyBonusPlateInset: { width: 0.96, height: 0.96 },
	buyBonusHighlightPad: 0,
	buyBonusHighlightRadius: 0.107,
	buyBonusLabelFill: UI_GREY.paper,
	labelAffordance: true,
	// hover lights the control's own plate, never a white box (house rule)
	hoverHighlight: true,
	hoverPlateLight: UI_GREY.light,
	spinButtonGlow: true,
	portraitSideButtonX: 440,
	portraitStepButtonScale: 0.68,
	stepButtonScale: 0.46,
	stepButtonGap: 28,
	stepperLayout: 'flank',
	buyBonusHideInFreeSpins: true,
	valuePop: 0.18,
	winFlashTint: UI_GREY.paper,

	platformUx: {
		betRepeatMs: 150,
		betToSpinCooldownMs: 500,
		idleReminderMs: 30000,
		idlePulseMs: 2000,
		shortcuts: true,
		keybindThrottleMs: 100,
		closePanelsOnSpin: true,
	},

	sprites: {
		buyBonus: 'ypUiButton',
	},

	icons: {
		menu: 'ypIconMenu',
		menuExit: 'ypIconMenuExit',
		settings: 'ypIconSettings',
		info: 'ypIconInfo',
		payTable: 'ypIconPayTable',
		soundOn: 'ypIconSoundOn',
		soundOff: 'ypIconSoundOff',
		autoSpin: 'ypIconAutoSpin',
		increase: 'ypIconIncrease',
		decrease: 'ypIconDecrease',
		turbo: 'ypIconTurbo',
		replay: 'ypIconReplay',
	},
});

if (typeof document !== 'undefined') document.documentElement.dataset.uiSkin = 'platform';
