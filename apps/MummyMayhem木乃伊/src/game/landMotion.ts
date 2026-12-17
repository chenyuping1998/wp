/** Short landing accent, synchronized with the reel's impact and stop sound. */
export type LandFrame = {
	sx: number; sy: number; rot: number; dx: number; dy: number;
	bloom: number; bloomTint: number; dust: number; dustTint: number;
};
export const LAND_MS = 300;
export const REST: LandFrame = {
	sx: 1, sy: 1, rot: 0, dx: 0, dy: 0,
	bloom: 0, bloomTint: 0xffedbd, dust: 0, dustTint: 0xd9b77a,
};
export const LAND_SYMBOLS = ['H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4', 'L5', 'W', 'P'];

const curve = (t: number, keys: readonly (readonly [number, number])[]) => {
	for (let i = 1; i < keys.length; i++) {
		if (t <= keys[i][0]) {
			const [at, value] = keys[i - 1];
			const f = Math.max(0, (t - at) / (keys[i][0] - at));
			return value + (keys[i][1] - value) * f * f * (3 - 2 * f);
		}
	}
	return keys[keys.length - 1][1];
};

export function landFrame(name: string, t: number): LandFrame {
	if (t < 0 || t >= LAND_MS || name === 'X') return { ...REST };
	const special = name === 'S' || name === 'W' || name === 'P';
	// Illuminate the artwork itself: a quick ivory-gold catch and a soft tail.
	const bloom = curve(t, [[0, 0.08], [32, 0.48], [95, 0.24], [210, 0], [LAND_MS, 0]])
		* (special ? 1.15 : name.startsWith('L') ? 0.8 : 1);
	const weight = name.startsWith('L') ? 0.6 : 1;
	// A small, uniform pop makes each revealed tile come forward, then settle.
	// Its centre stays fixed so it does not add another jump to the reel bounce.
	const pop = curve(t, [[0, 0], [80, 0.07], [160, 0.025], [235, -0.004], [LAND_MS, 0]]) * weight;
	const squash = name === 'S' ? 0
		: curve(t, [[0, -0.045], [65, 0.014], [150, 0], [LAND_MS, 0]]) * weight;
	return {
		...REST, sx: 1 + pop - squash * 0.4, sy: 1 + pop + squash,
		bloom, bloomTint: name === 'S' ? 0xffd982 : REST.bloomTint,
	};
}
