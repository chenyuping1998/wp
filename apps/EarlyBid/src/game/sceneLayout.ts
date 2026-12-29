import type { SwanAssetKey } from './assets';

/**
 * What moves in the three halls, in the painting's own pixels: 1920 x 1080, upright 1080 x 1920. `side` keeps a piece on
 * the edge it belongs to when a narrower window crops the painting. The pivots are those of ASSET_SLOTS.md.
 * Every hall has more than three things on the move at any window shape: the clouds are in all of them, the audience in all but the
 * upright private salon, which has no rows of chairs.
 */
type Side = 'l' | 'r';
type Base = { side?: Side; s?: number };
export type Piece =
	/** hangs from (x, y) and swings; ax/ay = its pivot inside the picture, as shares */
	| (Base & { kind: 'swing'; key: SwanAssetKey; x: number; y: number; ax: number; ay: number; amp: number; period: number; phase?: number; glow?: number })
	/** turns flat under the ceiling */
	| (Base & { kind: 'fan'; key: SwanAssetKey; x: number; y: number; period: number })
	/** stands at (x, y), its light flickers */
	| (Base & { kind: 'lamp'; key: SwanAssetKey; x: number; y: number })
	/** one bird of the audience from behind */
	| (Base & { kind: 'crowd'; key: SwanAssetKey; x: number; y: number; phase: number })
	/** a part of the painting laid over it again, so that what is listed before it stands behind it */
	| (Base & { kind: 'front'; key: SwanAssetKey; x: number; y: number });
/** behind the windows */
export type SkyPiece =
	| { kind: 'cloud'; key: SwanAssetKey; y: number; s: number; speed: number; from: number }
	| { kind: 'flock'; keys: [SwanAssetKey, SwanAssetKey]; y: number; s: number; speed: number; every: number };

export type Hall = { sky: SwanAssetKey; base: SwanAssetKey; far: SkyPiece[]; near: Piece[]; motes: number };
export type SceneName = 'mg' | 'fg' | 'sale';

const DAY_SKY = (h: number, w: number): SkyPiece[] => [
	{ kind: 'cloud', key: 'swCloud1', y: h * 0.17, s: 1, speed: 13, from: 0.05 },
	{ kind: 'cloud', key: 'swCloud2', y: h * 0.3, s: 0.95, speed: 9, from: 0.35 },
	{ kind: 'cloud', key: 'swCloud3', y: h * 0.12, s: 1, speed: 17, from: 0.62 },
	{ kind: 'cloud', key: 'swCloud4', y: h * 0.38, s: 1.1, speed: 7, from: 0.85 },
	{ kind: 'flock', keys: ['swFlockUp', 'swFlockDown'], y: h * 0.24, s: 0.8, speed: 110 * (w / 1920 + 0.3), every: 13 },
];
const NIGHT_SKY = (h: number): SkyPiece[] => [
	{ kind: 'cloud', key: 'swNightCloud1', y: h * 0.18, s: 1, speed: 9, from: 0.1 },
	{ kind: 'cloud', key: 'swNightCloud2', y: h * 0.3, s: 1.1, speed: 6, from: 0.5 },
	{ kind: 'cloud', key: 'swNightCloud1', y: h * 0.1, s: 0.8, speed: 12, from: 0.8 },
	{ kind: 'flock', keys: ['swFlockUp', 'swFlockDown'], y: h * 0.27, s: 0.6, speed: 90, every: 17 },
];
/** x of the chair and which bird sits on it. Dark heads where the auctioneer stands: a red one showed between his legs */
type Row = readonly (readonly [number, 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8])[];
const crowd = (row: Row, y: number, s: number): Piece[] => row.map(([x, bird], i) => ({ kind: 'crowd', key: `swCrowd${bird}`, x, y, s, phase: i * 1.9 }));

/** one bird to a chair of the back row, its cut edge behind the chair's back */
const LAND_ROW: Row = [[-35, 1], [145, 6], [325, 2], [505, 3], [1422, 5], [1604, 4], [1776, 7], [1950, 8]];
const SALE_ROW: Row = [[80, 6], [402, 2], [1505, 4], [1840, 8]];
const TALL_ROW: Record<'mg' | 'fg', Row> = {
	mg: [[20, 1], [165, 2], [345, 3], [735, 4], [915, 5], [1070, 6]],
	fg: [[-10, 1], [125, 2], [338, 3], [745, 4], [950, 5], [1090, 6]],
};
const TALL_CROWD_Y = 1735;

export const HALLS: Record<'land' | 'tall', Record<SceneName, Hall>> = {
	land: {
		mg: {
			sky: 'swSkyDay', base: 'swScene_mg', far: DAY_SKY(1080, 1920), motes: 12,
			near: [
				{ kind: 'fan', key: 'swFan', x: 300, y: 70, s: 0.95, period: 5, side: 'l' },
				{ kind: 'fan', key: 'swFan', x: 1620, y: 70, s: 0.95, period: 5.6, side: 'r' },
				{ kind: 'swing', key: 'swCurtain', x: 30, y: 60, ax: 0.5, ay: 0, amp: 2.4, period: 5.2, side: 'l' },
				{ kind: 'swing', key: 'swCurtain', x: 1890, y: 60, ax: 0.5, ay: 0, amp: 2.4, period: 5.9, phase: 0.4, side: 'r' },
				{ kind: 'swing', key: 'swPerch', x: 455, y: 0, ax: 0.5, ay: 0, amp: 5, period: 3.7, s: 0.8, side: 'l' },
				{ kind: 'swing', key: 'swPendulum', x: 1405, y: 330, ax: 0.5, ay: 0, amp: 9, period: 2, s: 0.8, side: 'r' },
				...crowd(LAND_ROW, 998, 0.86),
				{ kind: 'front', key: 'swSeats_mg', x: 0, y: 890 },
			],
		},
		fg: {
			sky: 'swSkyNight', base: 'swScene_fg', far: NIGHT_SKY(1080), motes: 14,
			near: [
				{ kind: 'swing', key: 'swLantern1', x: 120, y: 0, ax: 0.5, ay: 0, amp: 4, period: 4.1, glow: 0.7, side: 'l' },
				{ kind: 'swing', key: 'swLantern2', x: 300, y: 0, ax: 0.5, ay: 0, amp: 4.6, period: 3.6, phase: 0.3, glow: 0.7, s: 0.85, side: 'l' },
				{ kind: 'swing', key: 'swLantern3', x: 465, y: 0, ax: 0.5, ay: 0, amp: 4, period: 4.4, phase: 0.6, glow: 0.7, s: 0.7, side: 'l' },
				{ kind: 'swing', key: 'swLantern2', x: 1470, y: 0, ax: 0.5, ay: 0, amp: 4.3, period: 3.9, glow: 0.7, s: 0.75, side: 'r' },
				{ kind: 'swing', key: 'swLantern1', x: 1640, y: 0, ax: 0.5, ay: 0, amp: 4, period: 4.3, phase: 0.5, glow: 0.7, s: 0.9, side: 'r' },
				{ kind: 'swing', key: 'swLantern3', x: 1820, y: 0, ax: 0.5, ay: 0, amp: 4.4, period: 3.7, phase: 0.2, glow: 0.7, side: 'r' },
				...crowd(LAND_ROW, 998, 0.86),
				{ kind: 'front', key: 'swSeats_fg', x: 0, y: 890 },
			],
		},
		sale: {
			sky: 'swSkyDay', base: 'swScene_sale', far: DAY_SKY(1080, 1920).slice(0, 4), motes: 18,
			near: [
				{ kind: 'swing', key: 'swPennants', x: 280, y: 60, ax: 0.5, ay: 0, amp: 2.2, period: 4.6, s: 0.85, side: 'l' },
				{ kind: 'swing', key: 'swPennants', x: 1640, y: 60, ax: 0.5, ay: 0, amp: 2.2, period: 4.1, phase: 0.4, s: 0.85, side: 'r' },
				{ kind: 'swing', key: 'swLamp', x: 110, y: 0, ax: 0.5, ay: 0, amp: 2.6, period: 4.8, glow: 0.92, s: 0.8, side: 'l' },
				{ kind: 'swing', key: 'swLamp', x: 1820, y: 0, ax: 0.5, ay: 0, amp: 2.6, period: 5.3, glow: 0.92, s: 0.8, side: 'r' },
				{ kind: 'lamp', key: 'swTableLamp', x: 60, y: 760, s: 0.8, side: 'l' },
				{ kind: 'lamp', key: 'swTableLamp', x: 1870, y: 760, s: 0.8, side: 'r' },
				...crowd(SALE_ROW, 1032, 1.06),
				{ kind: 'front', key: 'swSeats_sale', x: 0, y: 890 },
			],
		},
	},
	tall: {
		mg: {
			sky: 'swSkyDay', base: 'swScene_mg_tall', far: DAY_SKY(1920, 1080).map((piece) => ({ ...piece, y: piece.y * 0.62 })), motes: 8,
			near: [
				{ kind: 'fan', key: 'swFan', x: 540, y: 60, s: 1, period: 5 },
				{ kind: 'swing', key: 'swPerch', x: 90, y: 0, ax: 0.5, ay: 0, amp: 5, period: 3.7, s: 0.6 },
				...crowd(TALL_ROW.mg, TALL_CROWD_Y, 1.08),
				{ kind: 'front', key: 'swSeats_mg_tall', x: 0, y: 1620 },
			],
		},
		fg: {
			sky: 'swSkyNight', base: 'swScene_fg_tall', far: NIGHT_SKY(1920).map((piece) => ({ ...piece, y: piece.y * 0.62 })), motes: 8,
			near: [
				{ kind: 'swing', key: 'swLantern1', x: 70, y: 0, ax: 0.5, ay: 0, amp: 4, period: 4.1, glow: 0.7, s: 0.7 },
				{ kind: 'swing', key: 'swLantern2', x: 540, y: 0, ax: 0.5, ay: 0, amp: 4, period: 3.6, phase: 0.4, glow: 0.7, s: 0.7 },
				{ kind: 'swing', key: 'swLantern3', x: 1010, y: 0, ax: 0.5, ay: 0, amp: 4, period: 4.4, phase: 0.7, glow: 0.7, s: 0.7 },
				...crowd(TALL_ROW.fg, TALL_CROWD_Y, 1.08),
				{ kind: 'front', key: 'swSeats_fg_tall', x: 0, y: 1620 },
			],
		},
		sale: {
			sky: 'swSkyDay', base: 'swScene_sale_tall', far: DAY_SKY(1920, 1080).slice(0, 4).map((piece) => ({ ...piece, y: piece.y * 0.62 })), motes: 10,
			near: [
				{ kind: 'swing', key: 'swPennants', x: 540, y: 20, ax: 0.5, ay: 0, amp: 2, period: 4.6, s: 1.1 },
				{ kind: 'swing', key: 'swLamp', x: 60, y: 0, ax: 0.5, ay: 0, amp: 2.6, period: 4.8, glow: 0.92, s: 0.6 },
				{ kind: 'swing', key: 'swLamp', x: 1020, y: 0, ax: 0.5, ay: 0, amp: 2.6, period: 5.3, phase: 0.4, glow: 0.92, s: 0.6 },
			],
		},
	},
};
