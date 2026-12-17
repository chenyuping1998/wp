// Plate coordinates are shared by the background painting and its animated tracks.
export const PLATE_WIDTH = 1920;
const PLATE_HEIGHT = 1080;
export const SCENE_FLOOR = 985;

export const scenePlateLayout = (width: number, height: number) => {
	// Keep the entire train-to-pavement composition vertically. Portrait crops
	// the sides at the same scale, while wider stages expand the scene horizontally.
	const scaleY = height / PLATE_HEIGHT;
	const scaleX = Math.max(scaleY, width / PLATE_WIDTH * 1.02);
	const slack = PLATE_WIDTH * scaleX - width;
	return { scaleX, scaleY, x: -slack / 2, drift: Math.min(slack * 0.3, width * 0.007) };
};
