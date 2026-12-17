type Feature = readonly [x: number, y: number, width: number, height: number];
type Face = {
	brows: readonly Feature[];
	eyes: readonly Feature[];
	mouth: Feature;
	period: number;
	offset: number;
	strength: number;
	mood: number;
	neck?: boolean;
};

const left: Face = {
	brows: [[535, 271, 35, 28], [594, 258, 23, 27]],
	eyes: [[539, 302, 35, 26], [592, 290, 23, 24]], mouth: [568, 357, 42, 31],
	period: 6.8, offset: 0, strength: 1, mood: 1,
};
const right: Face = {
	brows: [[451, 275, 26, 22], [510, 281, 35, 27]],
	eyes: [[454, 296, 24, 24], [507, 306, 32, 25]], mouth: [476, 365, 52, 32],
	period: 8.7, offset: 3.5, strength: 1, mood: -1,
};
const faces: Record<string, Face | undefined> = {
	portrait_l_subject: left,
	portrait_l_eyes: left,
	portrait_r_subject: right,
	portrait_r_eyes: right,
	small_bust_head: {
		brows: [[752, 129, 59, 31], [830, 126, 30, 28]], eyes: [[762, 151, 63, 33], [829, 146, 27, 25]],
		mouth: [805, 194, 51, 34], period: 8.1, offset: 3.8, strength: 0.75, mood: -1, neck: true,
	},
	statue_l_head: {
		brows: [[526, 82, 21, 17], [546, 83, 12, 11]], eyes: [[526, 94, 21, 16]],
		mouth: [533, 127, 27, 21], period: 7.6, offset: 0.7, strength: 0.65, mood: 1,
	},
	statue_r_head: {
		brows: [[505, 78, 21, 14]], eyes: [[503, 88, 19, 15], [479, 87, 15, 12]],
		mouth: [496, 123, 23, 18], period: 9.1, offset: 4.9, strength: 0.63, mood: -1,
	},
};

const smooth = (k: number) => {
	const u = Math.max(0, Math.min(1, k));
	return u * u * (3 - 2 * u);
};
const bump = (time: number, start: number, width: number) => {
	const u = (time - start) / width;
	return smooth(u / 0.28) * smooth((1 - u) / 0.34);
};

function axis(features: readonly Feature[], i: 0 | 1, neck: boolean) {
	const set = new Set<number>([0, 1024]);
	for (const f of features) {
		const center = f[i], radius = f[i + 2];
		for (let j = -4; j <= 4; j++) set.add(Math.round(center + j * radius / 4));
	}
	if (neck && i === 1) for (const row of [224, 244, 260, 274]) set.add(row);
	return [...set].sort((a, b) => a - b);
}

const weight = (dx: number, dy: number, f: Feature) =>
	smooth(1 - Math.abs(dx) / f[2]) * smooth(1 - Math.abs(dy) / f[3]);

const quadPoint = (q: Float32Array, u: number, v: number, a: number) =>
	(q[a] * (1 - u) + q[a + 2] * u) * (1 - v) + (q[a + 4] * (1 - u) + q[a + 6] * u) * v;

/** A face mesh follows the current art quad. Only brow, eye and lip pixels move in its UV plane. */
export function createGalleryFace(name: string) {
	const face = faces[name];
	if (!face) return null;
	const features = [...face.brows, ...face.eyes, face.mouth];
	const xAxis = axis(features, 0, !!face.neck), yAxis = axis(features, 1, !!face.neck);
	const vertices = yAxis.flatMap(y => xAxis.map(x => {
		const brow = face.brows.reduce((sum, f, i) => sum + weight(x - f[0], y - f[1], f) * (i === 0 ? 1 : 0.55), 0);
		const squint = face.eyes.reduce((sum, f) => sum + weight(x - f[0], y - f[1], f) * (f[1] - y), 0);
		const f = face.mouth;
		const dx = (x - f[0]) / f[2];
		const mouth = weight(x - f[0], y - f[1], f);
		return {
			x, y, brow, squint,
			smile: mouth * (4 + 31 * dx * dx),
			corner: mouth * dx * 12,
			neck: face.neck ? smooth((274 - y) / 50) : 1,
		};
	}));
	const stride = xAxis.length;
	const indices = yAxis.slice(1).flatMap((_, row) => xAxis.slice(1).flatMap((_, col) => {
		const a = row * stride + col, b = a + stride;
		return [a, a + 1, b, a + 1, b + 1, b];
	}));
	const uvs = new Float32Array(vertices.flatMap(v => [v.x / 1024, v.y / 1024]));

	const update = (t: number, quad: Float32Array, out: Float32Array, collar?: Float32Array) => {
		const time = (t + face.offset) % face.period;
		const brow = bump(time, 0.85, 1.55) * face.strength;
		const mouth = bump(time, 1.26, 2.05) * face.strength * face.mood;
		const eyes = bump(time, 1.42, 1.16) * face.strength;
		for (let i = 0; i < vertices.length; i++) {
			const v = vertices[i];
			const u = (v.x + v.corner * mouth) / 1024;
			const y = (v.y - 14 * v.brow * brow + 0.64 * v.squint * eyes - v.smile * mouth) / 1024;
			for (let axis = 0; axis < 2; axis++) {
				const moving = quadPoint(quad, u, y, axis);
				const fixed = collar && v.neck < 1 ? quadPoint(collar, v.x / 1024, v.y / 1024, axis) : moving;
				out[2 * i + axis] = fixed + (moving - fixed) * v.neck;
			}
		}
	};
	return { uvs, indices, update };
}
