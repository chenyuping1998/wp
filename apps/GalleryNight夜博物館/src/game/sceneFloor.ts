// Plate coordinates are shared by the background painting and its animated tracks.
const PLATE_WIDTH = 1920;
const PLATE_HEIGHT = 1080;
export const SCENE_FLOOR = 960;

export const scenePlateLayout = (width: number, height: number) => {
	// Keep the full height of the gallery and its floor vertically. Portrait crops
	// the sides at the same scale, while wider stages expand the scene horizontally.
	const scaleY = height / PLATE_HEIGHT;
	const scaleX = Math.max(scaleY, width / PLATE_WIDTH * 1.02);
	const slack = PLATE_WIDTH * scaleX - width;
	return { scaleX, scaleY, x: -slack / 2, drift: Math.min(slack * 0.3, width * 0.007) };
};

export type CeilingPlacement = { x: number; y: number; scale: number };

// Animated mesh bounds across the full loop, in source plate pixels.
const CEILING_ART = {
	mg: { centerX: 1280, top: 14, width: 308, height: 308 },
	fg: { centerX: 1161.5, top: 11, width: 99, height: 98 },
};

export const ceilingPlacement = (
	width: number,
	height: number,
	board: { left: number; right: number; top: number },
	scene: 'mg' | 'fg',
): CeilingPlacement => {
	const plate = scenePlateLayout(width, height);
	const art = CEILING_ART[scene];
	const left = scene === 'mg' ? board.right : 0;
	const right = scene === 'mg' ? width : board.left;
	const bay = right - left;
	// Tall layouts put the chandelier left of the figure; the feature's
	// multiplier ladder takes that space, so the moon goes above the figure.
	const inHeader = bay < width * 0.2 && board.top > height * 0.17;
	const center = inHeader ? width * (scene === 'mg' ? 0.25 : 0.87) : (left + right) / 2;
	const top = inHeader
		? scene === 'mg' ? Math.min(105, board.top * 0.45) : Math.min(height * 0.07, board.top * 0.27)
		: height * (scene === 'mg' ? 0.023 : 0.045);
	const roomX = Math.max(1, (inHeader ? width * (scene === 'mg' ? 0.39 : 0.23) : bay) - 24);
	// The glass ends above the atrium's cornice, well above the board's top.
	const bottom = inHeader && scene === 'fg' ? Math.min(board.top - 16, height * 0.132) : board.top - 16;
	const roomY = inHeader ? bottom - top : height * 0.245;
	const scale = Math.min(1, roomX / (art.width * plate.scaleX), roomY / (art.height * plate.scaleY));
	return {
		x: (center - plate.x) / plate.scaleX - art.centerX * scale,
		y: top / plate.scaleY - art.top * scale,
		scale,
	};
};
