import type { getContext } from './context';
import { castTopStd, cornerLogoScale, portraitLogoBox, type PortraitBand } from './cornerLogo';
import { stateGame } from './stateGame.svelte';
import { REM } from 'pixi-svelte';

// The corner logo yields to the housing and the prisoner's head in a small
// popout (game/cornerLogo.ts). hardTimeBrand/logo.png ink: 20%–80% across, down
// to 74%; the snippet nudges it REM*2.4 right. Cast.svelte: figure top at 0.11.
export const CORNER_LOGO = {
	width: REM * 15,
	height: REM * 15 * (520 / 1200),
	offsetX: REM * 2.4,
	inkLeft: 0.2,
	inkBottom: 0.744,
};
/** hardTimeBrand/logo.png ink, fractions of its 1200×520 canvas */
export const LOGO_INK = { left: 0.2, top: 0, right: 0.801, bottom: 0.744 };

type Context = ReturnType<typeof getContext>;

export const cornerLogoFit = (context: Context) =>
	cornerLogoScale(context, CORNER_LOGO, stateGame.featureSplashShow ? null : castTopStd(context, 0.11));

/** px under the logo's ink; it breathes 3.5% on a spin (Game.svelte) */
const CLEAR = 8;

/** Landscape: canvas y nothing the cast raises may go above (the logo stands in the same corner). */
export const cornerLogoFloor = (context: Context) =>
	CORNER_LOGO.height * CORNER_LOGO.inkBottom * cornerLogoFit(context) + CLEAR;

/** Portrait: canvas y under the strip's logo (left half; the cast stands in the right half). */
export const portraitLogoFloor = (band: PortraitBand) => {
	const box = portraitLogoBox(band, LOGO_INK);
	return box.y + box.height * (LOGO_INK.bottom - 0.5) + CLEAR;
};
