// A, K, Q, J, 10. Keep the silhouette, rim shadows and highlights from the
// original chrome. Use the same finish at both ends of every Spine clip.
const finishes: Record<string, number> = {
	L1: 0xffc17a, L2: 0xff8492, L3: 0xc99fff, L4: 0x69ead2, L5: 0x95ccff,
};
export const finish = (name: string) => finishes[name] ?? 0xffffff;

type Slot = { data: { name: string }; color: { r: number; g: number; b: number; a: number } };
const flash = (p: number, peak: number, radius: number) =>
	Math.max(0, 1 - Math.abs(p - peak) / radius) ** 2;

// The moving face overlays (mf) are parented to the actual metal parts.
// The four rim segments (n) stay on the backing plate as the parts separate.
export function burnish(slots: readonly Slot[], name: string, p: number, land: boolean) {
	const rgb = finishes[name];
	if (!rgb) return;
	const strength = land ? .5 : 1;
	for (const { data, color } of slots) {
		const id = data.name;
		const part = Number(id.at(-1)) || 0;
		const edge = id.startsWith('n');
		const face = id.startsWith('mf');
		const peak = name === 'L1' ? .19 : name === 'L2' ? (part ? .22 : .12) :
			name === 'L3' ? (part ? .53 : .32) : name === 'L4' ? .23 : (part ? .45 : .17);
		const trail = peak + .058;
		const shine = .82*flash(p, peak, .145) + .42*flash(p, trail, .047)
			+ .68*flash(p, (name === 'L4' ? .51 : .66) - part*.035, .12);
		const lift = edge ? .82 : face ? .52 : id === 'base' ? 0 : .52 * shine * strength;
		color.r = lift + (1 - lift) * (rgb >> 16) / 255;
		color.g = lift + (1 - lift) * ((rgb >> 8) & 255) / 255;
		color.b = lift + (1 - lift) * (rgb & 255) / 255;
		if (face) color.a = strength * shine * .67;
		if (edge) {
			const band = name === 'L2' || name === 'L4' ? 3 - part : part;
			color.a = strength * (flash(p, .09 + .105 * band, .16) + .75 * flash(p, .78 - .065 * band, .1));
		}
	}
}
