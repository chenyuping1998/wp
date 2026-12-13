/**
 * The show's colours for code that tints painted pieces or letters on them (Fishnet Fatale 12-13, house-rules A21
 * follow-up). One name per colour so the FX and the lettering stop carrying the Delft machine's jade, gold-on-brown
 * and gaze green. Values come from the painted kit: BAR_KIT.colors (words on the kit) and game/uiTheme.ts (the bar's
 * navy enamel), and orbColor (game/multiplierPerformance.ts) for the chip tiers.
 */
import { BAR_KIT } from './barKit';

const C = BAR_KIT.colors;

export const SHOW = {
	/** the navy enamel face (uiTheme JADE) */
	navy: 0x24305e,
	/** midnight blue: the kit's field (uiTheme JADE_DEEP) */
	midnight: C.onSpin,
	/** the darkest navy: the stroke round light lettering (uiTheme JADE_INK) */
	ink: C.buyLabelLit,
	/** champagne: captions on the navy field */
	champagne: C.caption,
	/** stage white: figures on the navy field */
	cream: C.figure,
	/** the headline figure's gold (words on the dark turbo face) */
	gold: C.onDark,
	/** a paid amount (the WIN figure while a win shows) */
	winGold: C.winFigure,
	/** the turquoise of the sequins and the slider fill */
	turquoise: C.sliderFill,
	/** the lit turquoise (the turbo bolt) */
	neonTurquoise: C.turboBolt,
	/** a light turquoise (a menu row under the pointer) */
	paleTurquoise: C.tileSel,
	/** the coral of the chips and the buy tag (orbColor tier 3) */
	coral: 0xf2785c,
	/** the follow-spots' warm white (backgroundScene) */
	spotlight: 0xfff0c8,
} as const;
