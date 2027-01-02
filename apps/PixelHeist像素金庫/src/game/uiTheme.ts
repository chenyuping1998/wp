import {
	BAR_LABEL_FONT,
	BAR_LABEL_FONT_WEIGHT,
	BAR_VALUE_FONT,
	BAR_VALUE_FONT_WEIGHT,
	GAME_FONT,
	GAME_FONT_WEIGHT,
} from './fonts';
import { stateConfig, stateUrlDerived } from 'state-shared';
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
import MummyBar from '../components/ui/MummyBar.svelte';
import { UI_BASE_FONT_SIZE } from 'components-ui-pixi/src/constants';
import barMessages from 'components-ui-pixi/src/i18n/messagesMap';
import { BET_MODE_META } from './betModeMeta';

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

	// The strip (shared layout only; the v3 bar draws hud/bar_plate.png itself with 150 px caps):
	// three-sliced so the round ends keep their shape and only the blue field stretches.
	// barStyle/barFill/barAlpha are the fallback if the sprite key is ever removed.
	barStyle: 'framed',
	barFill: INK_DEEP,
	barAlpha: 0.96,
	barSpriteSlice: 150,

	barHeight: 180,
	barFrameBottom: 46,
	spinScale: 1.14,
	betBarLayout: 'compactBottom',
	buyBonusOnRail: false,
	buyBonusRailScale: 1.35,
	buyBonusYFraction: 0.7,

	// ink caption on the cream Buy sign
	buyBonusLabelFill: INK,
	// White = no tint. NOT cosmetic: pixi-svelte's propsSyncEffect skips props
	// that are undefined, so the disabled tint (0x767670 / 0x8a8a8a) set while
	// the reels run was never taken off again and the plate stayed grey at
	// idle. Passing an explicit tint whenever the plate is enabled resets it.
	// (The round rail buttons have the same stuck tint and no theme hook — see
	// HANDOFF; the fix is one line in the shared UiSprite/UiButton.)
	buyBonusIdleTint: 0xffffff,

	labelAffordance: true,
	stepperLayout: 'flank',
	stepButtonScale: 0.44,

	portraitSideButtonX: 440,
	portraitMenuScale: 0.72,
	portraitStepScale: 0.55,
	portraitStepX: 170,
	portraitSideClusterX: 290,

	buyBonusHideInFreeSpins: true,

	hoverHighlight: true,
	hoverPlateLight: 0x5c4018,
	buyBonusHoverSprite: 'buyBonusGlyph',
	buyBonusHoverSpriteTint: 0x8c6630,

	spinButtonGlow: false,

	// The spin roundel's well (repainted sepia so the white spin mark reads)
	// is 0.57 of the plate; the mark's outer edge is radius × 1.18, so 0.22
	// puts it at ~0.52 — inside the well with a margin.
	betIconScale: 0.22,

	// The round plate (button_disc.png, the ochre pill's two ends joined) has
	// a thin ink rim and a vermilion lip at the bottom; the icons are padded
	// to 0.82 of their square, so 0.62 lands their ink at ~0.51 of the plate.
	buttonIconScale: 0.62,
	railButtonScale: 1.15,
	turboButtonScale: 1.15,
	// the disc is a soft squircle, not a circle: radius ≈ 0.42 of its width,
	// so the ON ring / press shadow / hover lift follow its outline
	buttonCornerRadius: 0.5,
	iconScales: {
		autoSpin: 0.62,
	},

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

	sprites: {
		buyBonus: 'phUiCrew',
		// the lit copy, drawn additive on hover — see buyBonusHoverSprite
		buyBonusGlyph: 'phUiCrewLit',
		button: 'phUiDisc',
		bet: 'phUiSpin',
		// the compact bottom bar passes its readouts `tiled={false}`, so this
		// only matters if a layout ever tiles them; same art as the strip
		base_ticker: 'phUiBar',
		bar: 'phUiBar',
	},

	// drawn icons (ink, for the cream discs; the dark menu panel uses the *_light copies) in place of text/emoji glyphs
	icons: {
		menu: 'phIconMenu',
		menuExit: 'phIconExit',
		settings: 'phIconSettings',
		info: 'phIconInfo',
		payTable: 'phIconPayTable',
		soundOn: 'phIconSound',
		soundOff: 'phIconMute',
		autoSpin: 'phIconAuto',
		increase: 'phIconPlus',
		decrease: 'phIconMinus',
		// turbo stays UiButton's vector bolt (hollow off / filled on) — a static
		// sprite cannot show the toggle; it takes buttonIconFill/Stroke above
	},
});


stateConfig.explainInsufficientBalance = true;

setUiTheme({
	customLayout: MummyBar,
	customLayoutOwnsReplay: true,
});

const BUY_LABEL_RATIO = 0.68; // the shared default, kept for English
const BUY_LABEL_WRAP = 116; // the shared default wrap width (base units)
const BUY_FIELD_H = (231 / 640) * 150 * 0.92;
/** ink height of one line, in em: caps ~0.72; scripts with tall marks (Hangul,
 *  Devanagari's headline + matras, Arabic, CJK, Vietnamese stacked accents) ~1 */
const inkEm = (lang: string) => (['ar', 'hi', 'ja', 'ko', 'vi', 'zh'].includes(lang) ? 1 : 0.72);

const buyCaptions = (): string[] => {
	const lang = stateUrlDerived.lang();
	const table = (barMessages as Record<string, Record<string, string>>)[lang] ?? {};
	const buy = stateUrlDerived.social() ? 'PLAY BONUS' : (table['BUY BONUS'] ?? 'BUY BONUS');
	// DISABLE only ever shows for an 'activate' mode (an ante); this game has none
	const hasActivate = Object.values(BET_MODE_META).some((m) => m.type === 'activate');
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
			const words = caption.split(/\s+/).filter(Boolean);
			const space = ctx.measureText(' ').width;
			let lines = 1;
			let line = 0;
			for (const word of words) {
				const w = ctx.measureText(word).width;
				if (w > BUY_LABEL_WRAP * 0.96) return false;
				if (line > 0 && line + space + w > BUY_LABEL_WRAP) {
					lines += 1;
					line = w;
				} else {
					line += (line > 0 ? space : 0) + w;
				}
			}
			// from the first line's cap top to the last line's baseline
			return (lines - 1) * lineHeight + ink <= BUY_FIELD_H;
		});
	};
	let ratio = BUY_LABEL_RATIO;
	while (ratio > 0.3 && !fits(ratio)) ratio -= 0.02;
	return ratio;
};

/**
 * Called from Game.svelte while it initialises, not at module load: the URL
 * (and so the language and social mode) is only readable through SvelteKit's
 * page state once a component is rendering — at module load lang() fell back
 * to 'en' and Japanese kept the English size.
 */
export const fitBuyBonusLabel = () => {
	setUiTheme({ buyBonusLabelSizeRatio: buyLabelRatio() });
	if (typeof document !== 'undefined' && document.fonts) {
		document.fonts.ready.then(() => setUiTheme({ buyBonusLabelSizeRatio: buyLabelRatio() }));
	}
};

const DEFAULT_SKIN: 'hacksaw' | 'squad' = 'squad';

const skin =
	(typeof localStorage !== 'undefined' && localStorage.getItem('uiSkin')) || DEFAULT_SKIN;

if (skin === 'hacksaw') {
	setUiTheme({
		// ── type ────────────────────────────────────────────────────────────────
		//
		// Back to the neutral single face for the whole strip. The skin above sets
		// three type keys the platform chrome must undo, or reverting leaves the
		// grey bar lettered in Roman inscriptional capitals — half-applied, which
		// is the one outcome a revert path exists to prevent.
		//
		// null on the two value keys is the shared package's own default and means
		// "use fontFamily", i.e. exactly what this block rendered before the keys
		// existed.
		fontFamily: GAME_FONT,
		fontWeight: GAME_FONT_WEIGHT,
		valueFontFamily: null,
		valueFontWeight: null,
		labelFontWeight: null,

		// ── geometry, from ui-appearance.html §1 (measured at 1280x720) ─────────
		//
		// Their bar is not a band along the bottom edge; it is a slim panel LAID
		// ON the screen with clear space under it, and one control that breaks
		// out of it. As fractions of screen height, on our 1080 standard box:
		//
		//   wrapper      110.4/720 = 15.3%  ->  barHeight 166
		//   clear below   30.4/720 =  4.2%  ->  barFrameBottom 46
		//     (leaves the panel itself 120 tall = 11.1%, against their 9.7%)
		//   spin button  112/720   = 15.6%  ->  168 across = spinScale 1.12
		//
		// The spin button is the point. Theirs is 1.60x the panel's height and
		// stands 21px proud of its top edge — their own report calls it the only
		// element that breaks the strip and says the visual centre of gravity
		// rests on it. Ours was 0.91x the frame: the same size as everything else
		// and therefore not the primary action at all.
		//
		// Ours is CENTRED on the frame, so it overhangs equally top and bottom
		// (24 each way) rather than their asymmetric 21 up / flush down. Doing it
		// their way would need the button to hang below the canvas floor.
		barHeight: 180,
		barFrameBottom: 46,
		// Kept in sync with the base skin above (1.14) — these two blocks must
		// share identical geometry so switching skins changes the LOOK only.
		spinScale: 1.14,

		// the strip: flat casing, their panel grey on their near-black edge
		barStyle: 'flat',
		barFill: 0x2a2a2a,
		barAlpha: 1,
		panelBorder: 0x0f0f0f,
		panelFill: 0x2a2a2a,

		// round controls: a dark translucent disc with no ring at all, which is
		// what `--hg-btn-border-width: 0` gives their mobile CircleButtons. The ring
		// comes back only to mark a toggle that is ON.
		// Their mobile CircleButtons float on the game art, where a flat dark disc
		// separates itself. On a grey strip it does not: 0x212529 against a
		// 0x2a2a2a bar is a 9-level difference and the control disappears. Darker
		// disc, and the 1px `.Button` border comes back (at 2, since one unit here
		// is about a third of a CSS pixel at this bar's scale).
		buttonFill: 0x14171a,
		// Hacksaw's primary green (0x4ace4a) is gone from every control below.
		//
		// The teardown notes above are still right that their bar colours exactly
		// one thing — but a green CTA sitting under a board that is entirely warm
		// brown and gold reads as another product's widget parked on this game.
		// The hierarchy it was carrying is kept, moved from hue to VALUE: the spin
		// button is the brightest object on the strip, the toggles go one step
		// down when ON, and everything else stays dark. That survives a
		// colour-blind player and a washed-out phone screen, which a green/grey
		// distinction does not.
		buttonFillLight: 0x8e9499,
		buttonFillDisabled: 0x3a3a3a,
		buttonFillActive: 0x6b7278,
		buttonBorder: 0x565e66,
		buttonBorderWidth: 2,
		buttonBorderWidthActive: 5,
		buttonIconFill: 0xffffff,
		buttonIconStroke: 0x0f0f0f,

		// The spin button: a mid grey, not the near-white this first became.
		// #E6E6E6 on a #2a2a2a strip is a 12:1 jump and the button glared — it
		// stopped reading as a control and started reading as a light source.
		// #8E9499 is still the brightest object on the bar (the icons on it are
		// pure white) with about half that contrast against the strip.
		betFill: 0x8e9499,
		betBorder: 0x343a40,

		// readouts: their disabled grey for labels, plain white for values. No
		// per-metric accent colours; the platform bar does not tint its readouts.
		labelFill: 0xbfbfbf,
		balanceLabelFill: 0xbfbfbf,
		winAccent: { border: 0x343a40, label: 0xbfbfbf },
		betAccent: { border: 0x343a40, label: 0xbfbfbf },
		valueFill: 0xffffff,
		valueStroke: 0x0f0f0f,
		valueShadow: 0x000000,
		buyBonusLabelFill: 0xffffff,

		// The neutral casing keeps the game's own Buy plate (phUiCrew, hud/buy_plate.png)
		// and its lit hover copy; base_ticker is left out — a framed plate
		// behind a flat grey strip reads as two different bars stacked.
		sprites: {
			buyBonus: 'phUiCrew',
			buyBonusGlyph: 'phUiCrewLit',
		},

		// with the plate art gone the CTA falls back to its rounded rect. A light
		// border marks it as a call to action the same way the spin button does —
		// by being brighter than the strip, not by being a different colour.
		buyBonusFill: 0x14171a,
		buyBonusBorder: 0x7d848a,
		buyBonusBorderWidth: 4,
		buyBonusCornerRadius: 8,

		// their .CircleButton has :hover and :active states and a 125ms transition;
		// it does not have a halo
		spinButtonGlow: false,
		hoverHighlight: true,
		pressFeedback: true,
	});
}
