import { GAME_FONT, GAME_FONT_WEIGHT, NUMBER_FONT } from './fonts';
import { setUiTheme as setSharedUiTheme } from 'components-ui-pixi';
import { uiTheme } from 'components-ui-pixi/src/theme.svelte';

/**
 * The shared UI's theme, Edo print inks (2026-12-05: indigo / ochre / cream / vermilion, matching MummyBar). Vector and text colours
 * live here, not in the sprite art: recolouring the placeholder PNGs would not
 * touch these (stake-submission-rules trap 6). The game's own bar is bar v3
 * (components/ui/MummyBar.svelte, house rule D2), which reads its own palette
 * (MummyBar's palette constants); this theme dresses the shared pieces around it
 * (replay strip, modals' buttons, the bare replay UI).
 */
export const UI_GREY = {
	ink: 0x1a1410,
	dark: 0x1b2a47,
	mid: 0xc9472c,
	light: 0xe8b64a,
	paper: 0xf4ead2,
	accent: 0xffd36b,
};

const setUiTheme = (patch: Parameters<typeof setSharedUiTheme>[0]) => {
	setSharedUiTheme(patch);
	Object.assign(uiTheme, { barFrameBottom: 8 });
	Object.assign(uiTheme.sprites, {
		bet: 'ttUiSpin',
		betHover: 'ttUiSpinHover',
		betPress: 'ttUiSpinPress',
		betDisabled: 'ttUiSpinDisabled',
		button: 'ttUiButton',
		buttonActive: 'ttUiButtonOn',
		buttonHover: 'ttUiButtonHover',
		buttonPress: 'ttUiButtonPress',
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
		buyBonus: 'ttUiButton',
	},

	icons: {
		menu: 'ttIconMenu',
		menuExit: 'ttIconMenuExit',
		settings: 'ttIconSettings',
		info: 'ttIconInfo',
		payTable: 'ttIconPayTable',
		soundOn: 'ttIconSoundOn',
		soundOff: 'ttIconSoundOff',
		autoSpin: 'ttIconAutoSpin',
		increase: 'ttIconIncrease',
		decrease: 'ttIconDecrease',
		turbo: 'ttIconTurbo',
		replay: 'ttIconReplay',
	},
});

if (typeof document !== 'undefined') document.documentElement.dataset.uiSkin = 'platform';
