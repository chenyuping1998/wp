import { displayWide } from './displayText';
import { dotsWide } from './pixelText';

/** How the bar sets an amount: in the metal face or the plain 5x7 one, and the size of a dot. */
export type FigureSetting = { metal: boolean; dot: number };

/** an amount's width in the units of `dot`; the metal figures are all as wide, for one that counts */
export const figuresWide = (text: string, { metal, dot }: FigureSetting) => (metal ? displayWide(text, 1, true) : dotsWide(text)) * dot;

/**
 * The first setting that `fits`: the metal face from `dot` down in whole pixels of the screen (`step`), then the plain one.
 * Undefined when not even the plain one does at `least`: that amount is for the browser's narrow type.
 */
export const settingThatFits = (fits: (setting: FigureSetting) => boolean, dot: number, step: number, least: number): FigureSetting | undefined => {
	for (const metal of [true, false])
		for (let size = dot; size > least - step / 2; size -= step) if (fits({ metal, dot: size })) return { metal, dot: size };
	return undefined;
};
