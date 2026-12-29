import { fitLines } from './fitText';
import { sheetsOn, type SheetPlan } from './fullPage';
import type { Plate } from './artMetrics';

/**
 * Where the three rules of a feature's card go, each a scene and a line of text: side by side, the line under its scene, or, where
 * that would make the lines too small to read, one under the other, the line beside its scene. A scene without its line tells
 * nobody anything: whatever the window and the language, all three lines are there (design/qa_tools/card_text.mjs measures them).
 */
export type RulesPlan = {
	sheets: SheetPlan;
	way: 'columns' | 'rows';
	/** size of a scene and of the letters, the picture's px */
	scene: number;
	font: number;
	/** the box of one line of text */
	room: { width: number; height: number };
	/** the letters on the screen */
	px: number;
};
/** px. Letters side by side, and in rows; the largest they get, in the picture's px */
export const READABLE = { columns: 13, rows: 12 } as const;
/** px. A single sheet lower than this has no room to spare: the name and the numbers give some of theirs to the lines */
const LOW = 300;
export const isLow = (height: number, k: number) => height * k < LOW;
/** the share of a single sheet that is the rules' own */
export const rulesHeight = (height: number, k: number) => height * (isLow(height, k) ? 0.61 : 0.5);
/** the share of a single sheet's width that is the rules': the rest is air on either side, or a long line ends on the painted frame */
export const RULES_WIDE = 0.92;
/** how wide a scene ever is, in its own sizes, and how large a number in it: nothing else in it is there to be read */
export const SCENE_WIDE = 1.7;
export const SCENE_NUMBER = 0.46;

type Area = { width: number; height: number; k: number };
type Found = Omit<RulesPlan, 'sheets'>;
/** one size for the three: the longest decides */
const letters = (lines: readonly string[], room: RulesPlan['room'], size: number) => Math.min(...lines.map((line) => fitLines(line, { ...room, size }).style.fontSize));
const columns = (lines: readonly string[], { width, height, k }: Area): Found => {
	const col = width / 3;
	const scene = Math.min(col * 0.58, height * (height * k < 150 ? 0.4 : 0.55));
	const room = { width: col * 0.92, height: height - scene * 1.12 };
	const font = letters(lines, room, Math.max((READABLE.columns + 1) / k, Math.min(30, height * 0.092)));
	return { way: 'columns', scene, font, room, px: font * k };
};
const rows = (lines: readonly string[], { width, height, k }: Area): Found => {
	const row = height / 3;
	const tries = [0.94, 0.78, 0.62, 0.48, 0.38].map((share): Found => {
		const scene = Math.min(row * share, width * 0.16);
		const room = { width: width - scene * (SCENE_WIDE + 0.3), height: row * 0.96 };
		const font = letters(lines, room, Math.max((READABLE.rows + 1) / k, Math.min(30, row * 0.34)));
		return { way: 'rows', scene, font, room, px: font * k };
	});
	return tries.find(({ px }) => px >= READABLE.rows) ?? tries.reduce((best, one) => (one.px > best.px ? one : best));
};

export const planRules = (canvas: { width: number; height: number }, art: Plate, lines: readonly string[]): RulesPlan => {
	const area = (plan: SheetPlan): Area => {
		const { k, field, paper } = sheetsOn(canvas, art, true, plan);
		return paper ? { ...paper, k } : { width: field.width * RULES_WIDE, height: rulesHeight(field.height, k), k };
	};
	const usual = area({});
	const beside = columns(lines, usual);
	if (beside.px >= READABLE.columns) return { sheets: {}, ...beside };
	const under = rows(lines, usual);
	// the numbers in the scenes are read too: rather a second sheet than scenes made smaller than that
	if (under.px >= READABLE.rows && under.scene * SCENE_NUMBER * usual.k >= READABLE.rows) return { sheets: {}, ...under };
	const sheets: SheetPlan = canvas.height > canvas.width ? { split: 0.44 } : { beside: true };
	return { sheets, ...rows(lines, area(sheets)) };
};
