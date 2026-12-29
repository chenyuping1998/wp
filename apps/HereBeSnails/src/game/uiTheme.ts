import { stateConfig, stateUrlDerived } from 'state-shared';
import { setUiTheme } from 'components-ui-pixi';
import { UI_BASE_FONT_SIZE } from 'components-ui-pixi/src/constants';
import barMessages from 'components-ui-pixi/src/i18n/messagesMap';

import { BAR_LABEL_FONT, BAR_LABEL_FONT_WEIGHT, BAR_VALUE_FONT, BAR_VALUE_FONT_WEIGHT } from './fonts';
import MummyBar from '../components/ui/MummyBar.svelte';
import { BET_MODE_META } from './betModeMeta';
import { VELLUM, CONTOUR, GOLD, GOLD_LIGHT, AZURE, INK, INK_DEEP, VERMILION } from './palette';

/**
 * The shared bar package's theme. This game draws its own bar (`customLayout`: components/ui/MummyBar.svelte with the
 * painted kit of game/barKit.ts); the keys below are what the shared parts behind it still read (heights, shortcuts,
 * platform behaviour, the few shared buttons).
 */
setUiTheme({
	fontFamily: BAR_LABEL_FONT,
	fontWeight: BAR_LABEL_FONT_WEIGHT,
	valueFontFamily: BAR_VALUE_FONT,
	valueFontWeight: BAR_VALUE_FONT_WEIGHT,
	labelFontWeight: BAR_LABEL_FONT_WEIGHT,

	buttonFill: INK,
	buttonFillLight: AZURE,
	buttonFillDisabled: INK_DEEP,
	buttonFillActive: VERMILION,
	buttonBorder: GOLD,
	buttonIconFill: VELLUM,
	buttonIconStroke: CONTOUR,
	betFill: VERMILION,
	betBorder: GOLD,
	panelFill: INK,
	panelBorder: GOLD,
	labelFill: VELLUM,
	balanceLabelFill: VELLUM,
	winAccent: { border: GOLD, label: GOLD_LIGHT },
	betAccent: { border: GOLD, label: VELLUM },
	valueFill: VELLUM,
	valueStroke: INK_DEEP,
	valueShadow: INK_DEEP,

	barStyle: 'framed',
	barFill: INK,
	barAlpha: 1,
	barSpriteSlice: 78,
	barHeight: 180,
	barFrameBottom: 46,
	spinScale: 1.14,
	betBarLayout: 'compactBottom',
	buyBonusOnRail: false,
	buyBonusRailScale: 1.35,
	buyBonusYFraction: 0.7,
	buyBonusLabelFill: CONTOUR,
	buyBonusIdleTint: 0xffffff,
	labelAffordance: true,
	stepperLayout: 'flank',
	stepButtonScale: 0.44,
	portraitSideButtonX: 440,
	portraitMenuScale: 0.72,
	portraitStepButtonScale: 0.55,
	portraitStepX: 170,
	portraitSideClusterX: 290,
	buyBonusHideInFreeSpins: true,

	hoverHighlight: true,
	hoverPlateLight: AZURE,
	buyBonusHoverSprite: 'buyBonusGlyph',
	buyBonusHoverSpriteTint: 0xffffff,
	buyBonusHoverSpriteBlend: 'normal',
	spinButtonGlow: false,
	betIconScale: 0.22,
	buttonIconScale: 0.62,
	railButtonScale: 1.15,
	turboButtonScale: 1.15,
	buttonCornerRadius: 0.5,
	iconScales: { autoSpin: 0.62 },
	pressFeedback: true,

	// off -> turbo -> super turbo -> off (game/showTiming.ts has the three columns)
	turboTiers: 2,
	platformUx: {
		betRepeatMs: 150,
		betToSpinCooldownMs: 500,
		idleReminderMs: 50_000,
		idlePulseMs: 2_000,
		shortcuts: true,
		keybindThrottleMs: 100,
		closePanelsOnSpin: true,
	},

	sprites: {
		buyBonus: 'maBarBuy',
		buyBonusGlyph: 'maBarBuyLit',
		button: 'maBarRound',
		buttonActive: 'maBarRoundOn',
		bet: 'maBarSpin',
		base_ticker: 'maBarConsole',
		bar: 'maBarConsole',
	},
	icons: {
		menu: 'maBarIcon_menu',
		menuExit: 'maBarIcon_close',
		settings: 'maBarIcon_settings',
		info: 'maBarIcon_info',
		payTable: 'maBarIcon_paytable',
		soundOn: 'maBarIcon_sound',
		autoSpin: 'maBarIcon_auto',
		increase: 'maBarIcon_plus',
		decrease: 'maBarIcon_minus',
	},

	customLayout: MummyBar,
	customLayoutOwnsReplay: true,
});

// Engine 2026-10-04: a stake the balance cannot cover is refused with a sentence, not a dead button.
stateConfig.explainInsufficientBalance = true;

// ── BUY BONUS on the shared button: the largest size at which every caption fits its field in this language ───────
const BUY_LABEL_RATIO = 0.68; // the shared default, kept for English
const BUY_LABEL_WRAP = 116; // the shared default wrap width (base units)
const BUY_FIELD_H = (204 / 640) * 150 * 0.92;
const inkEm = (lang: string) => (['ar', 'hi', 'ja', 'ko', 'vi', 'zh'].includes(lang) ? 1 : 0.72);

const buyCaptions = (): string[] => {
	const lang = stateUrlDerived.lang();
	const table = (barMessages as Record<string, Record<string, string>>)[lang] ?? {};
	const buy = stateUrlDerived.social() ? 'PLAY BONUS' : (table['BUY BONUS'] ?? 'BUY BONUS');
	const hasActivate = Object.values(BET_MODE_META).some((mode) => mode.type === 'activate');
	return hasActivate ? [buy, table['DISABLE'] ?? 'DISABLE'] : [buy];
};

const buyLabelRatio = (): number => {
	if (typeof document === 'undefined') return BUY_LABEL_RATIO;
	const ctx = document.createElement('canvas').getContext('2d');
	if (!ctx) return BUY_LABEL_RATIO;
	const fits = (ratio: number) => {
		const size = UI_BASE_FONT_SIZE * ratio;
		ctx.font = `${BAR_LABEL_FONT_WEIGHT} ${size}px ${BAR_LABEL_FONT}`;
		const lineHeight = UI_BASE_FONT_SIZE * (ratio + 0.04);
		const ink = size * inkEm(stateUrlDerived.lang());
		return buyCaptions().every((caption) => {
			const space = ctx.measureText(' ').width;
			let lines = 1;
			let line = 0;
			for (const word of caption.split(/\s+/).filter(Boolean)) {
				const width = ctx.measureText(word).width;
				if (width > BUY_LABEL_WRAP * 0.96) return false;
				if (line > 0 && line + space + width > BUY_LABEL_WRAP) {
					lines += 1;
					line = width;
				} else {
					line += (line > 0 ? space : 0) + width;
				}
			}
			return (lines - 1) * lineHeight + ink <= BUY_FIELD_H;
		});
	};
	let ratio = BUY_LABEL_RATIO;
	while (ratio > 0.3 && !fits(ratio)) ratio -= 0.02;
	return ratio;
};

/**
 * Called from Game.svelte while it initialises, not at module load: the URL (and so the language and social mode) can only
 * be read through SvelteKit's page state once a component is rendering.
 */
export const fitBuyBonusLabel = () => {
	setUiTheme({ buyBonusLabelSizeRatio: buyLabelRatio() });
	if (typeof document !== 'undefined' && document.fonts) {
		document.fonts.ready.then(() => setUiTheme({ buyBonusLabelSizeRatio: buyLabelRatio() }));
	}
};
