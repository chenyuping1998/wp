// Secondary motion in rig pixels. Filter the body's vertical velocity, carrying momentum across
// drawing swaps. Bound the drive on teleports (the flight off screen and the return from above).
export class CastFollow {
	private last?: number;
	private offset = 0;
	private speed = 0;

	step(y: number, dt: number) {
		const travel = y - (this.last ?? y);
		this.last = y;
		if (dt > 0) {
			const drive = Math.max(-24, Math.min(24, (-travel * 0.14) / dt));
			const steps = Math.ceil(dt * 120);
			const h = dt / steps;
			for (let i = 0; i < steps; i++) {
				this.speed += (400 * (drive - this.offset) - 19 * this.speed) * h;
				this.offset += this.speed * h;
			}
		}
		return 19 * Math.tanh(this.offset / 19);
	}
}

// Smooth support around the swimsuit, leaving the shoulders and waist anchored.
export function weight(x: number, y: number) {
	const t = Math.max(0, Math.min(1, (1 - x * x - y * y) * 1.45));
	return t * t * (3 - 2 * t);
}

// Centres on a 100 x 200 reference grid. The ball, hands and forearms cross the chest in
// a few drawings, so give those a narrower support or leave them rigid.
export const centres: Record<string, number[]> = {
	tld_ace_spike_f10: [60, 55, 24, 10],
	tld_ace_spike_f11: [61, 54],
	tld_ace_spike_f2: [64, 60, 28, 14],
	tld_ace_spike_f3: [54, 70],
	tld_ace_spike_f4: [50, 70],
	tld_ace_spike_f5: [80, 72, 23],
	tld_ace_spike_f6: [80, 81, 23],
	tld_ace_spike_f7: [52, 61, 20],
	tld_ace_spike_f8: [46, 90, 20],
	tld_ace_spike_f9: [56, 82, 21],
	tld_ace_spike_m_f10_f11: [59, 55],
	tld_ace_spike_m_f11_f12: [61, 54],
	tld_ace_spike_m_f1_f2: [59, 58],
	tld_ace_spike_m_f2_f3: [48, 51, 24, 12],
	tld_ace_spike_m_f3_f4: [53, 70],
	tld_ace_spike_m_f4_f5: [79, 63, 23],
	tld_ace_spike_m_f5_f6: [80, 74, 23],
	tld_ace_spike_m_f6_f7: [55, 68, 20],
	tld_ace_spike_m_f7_f8: [43, 69, 21],
	tld_ace_spike_m_f9_f10: [66, 68, 24, 10],
	tld_ace_win01_f2: [60, 56],
	tld_ace_win01_f3: [60, 56],
	tld_ace_win01_f4: [60, 56],
	tld_ace_win01_f5: [60, 56],
	tld_ace_win01_f6: [54, 55, 24, 13],
	tld_ace_win01_f7: [60, 56],
	tld_ace_win01_m_f1_f2: [60, 56],
	tld_ace_win01_m_f2_f3: [60, 56],
	tld_ace_win01_m_f3_f4: [60, 56],
	tld_ace_win01_m_f4_f5: [60, 56],
	tld_ace_win01_m_f5_f6: [54, 55, 24, 13],
	tld_ace_win01_m_f6_f7: [60, 56],
	tld_ace_win01_m_f7_f8: [60, 56],
	tld_ace_win02_f2: [60, 56],
	tld_ace_win02_f3: [60, 56],
	tld_ace_win02_f4: [60, 56],
	tld_ace_win02_f5: [54, 55, 24, 13],
	tld_ace_win02_f6: [60, 56],
	tld_ace_win02_f7: [60, 56],
	tld_ace_win02_m_f1_f2: [60, 56],
	tld_ace_win02_m_f2_f3: [60, 56],
	tld_ace_win02_m_f3_f4: [60, 56],
	tld_ace_win02_m_f4_f5: [60, 56],
	tld_ace_win02_m_f5_f6: [60, 56],
	tld_ace_win02_m_f6_f7: [60, 56],
	tld_ace_win02_m_f7_f8: [60, 56],
	tld_ace_win03_f2: [60, 56],
	tld_ace_win03_f3: [54, 61],
	tld_ace_win03_f4: [52, 66],
	tld_ace_win03_f5: [52, 66],
	tld_ace_win03_f6: [54, 61],
	tld_ace_win03_f7: [60, 56],
	tld_ace_win03_m_f1_f2: [60, 56],
	tld_ace_win03_m_f2_f3: [60, 56],
	tld_ace_win03_m_f3_f4: [54, 61],
	tld_ace_win03_m_f4_f5: [52, 66],
	tld_ace_win03_m_f5_f6: [54, 61],
	tld_ace_win03_m_f6_f7: [60, 56],
	tld_ace_win03_m_f7_f8: [60, 56],
	tld_ace_rest: [60, 56],
	tld_captain_serve_f10: [50, 58],
	tld_captain_serve_f11: [50, 58],
	tld_captain_serve_f2: [55, 60],
	tld_captain_serve_f3: [50, 69],
	tld_captain_serve_f4: [51, 67],
	tld_captain_serve_f5: [24, 72, 23],
	tld_captain_serve_f6: [25, 78, 23],
	tld_captain_serve_f7: [46, 64],
	tld_captain_serve_f8: [42, 91, 22],
	tld_captain_serve_f9: [55, 79, 21],
	tld_captain_serve_m_f10_f11: [50, 58],
	tld_captain_serve_m_f11_f12: [50, 58],
	tld_captain_serve_m_f1_f2: [55, 60],
	tld_captain_serve_m_f2_f3: [53, 57],
	tld_captain_serve_m_f3_f4: [51, 70],
	tld_captain_serve_m_f4_f5: [45, 69, 21],
	tld_captain_serve_m_f5_f6: [25, 76, 23],
	tld_captain_serve_m_f6_f7: [52, 73, 21],
	tld_captain_serve_m_f7_f8: [45, 65, 21],
	tld_captain_serve_m_f9_f10: [54, 64],
	tld_captain_win01_f2: [51, 60],
	tld_captain_win01_f3: [62, 58, 20],
	tld_captain_win01_f4: [62, 58, 20],
	tld_captain_win01_f5: [51, 60],
	tld_captain_win01_f6: [51, 60],
	tld_captain_win01_f7: [51, 60],
	tld_captain_win01_m_f1_f2: [51, 60],
	tld_captain_win01_m_f2_f3: [62, 58, 20],
	tld_captain_win01_m_f3_f4: [62, 58, 20],
	tld_captain_win01_m_f4_f5: [51, 60],
	tld_captain_win01_m_f5_f6: [51, 60],
	tld_captain_win01_m_f6_f7: [51, 60],
	tld_captain_win01_m_f7_f8: [51, 60],
	tld_captain_win025_f2: [51, 60],
	tld_captain_win025_f3: [51, 60],
	tld_captain_win025_f4: [51, 60],
	tld_captain_win025_f5: [51, 60],
	tld_captain_win025_f6: [51, 60],
	tld_captain_win025_f7: [51, 60],
	tld_captain_win025_m_f1_f2: [51, 60],
	tld_captain_win025_m_f2_f3: [51, 60],
	tld_captain_win025_m_f3_f4: [51, 60],
	tld_captain_win025_m_f4_f5: [51, 60],
	tld_captain_win025_m_f5_f6: [51, 60],
	tld_captain_win025_m_f6_f7: [51, 60],
	tld_captain_win025_m_f7_f8: [51, 60],
	tld_captain_win03_f2: [51, 60],
	tld_captain_win03_f3: [51, 60],
	tld_captain_win03_f4: [51, 73],
	tld_captain_win03_f5: [51, 73],
	tld_captain_win03_f6: [51, 60],
	tld_captain_win03_f7: [51, 60],
	tld_captain_win03_m_f1_f2: [51, 60],
	tld_captain_win03_m_f2_f3: [51, 60],
	tld_captain_win03_m_f3_f4: [51, 60],
	tld_captain_win03_m_f4_f5: [51, 73],
	tld_captain_win03_m_f5_f6: [51, 60],
	tld_captain_win03_m_f6_f7: [51, 60],
	tld_captain_win03_m_f7_f8: [51, 60],
	tld_captain_rest: [51, 60],
};

// Subdivide the Spine torso quad once. The original UV corners determine orientation.
export function torsoGrid(unit: Float32Array, atlas: Float32Array, captain: boolean) {
	const n = 20;
	const count = (n + 1) ** 2;
	const positions = new Float32Array(count * 2);
	const uvs = new Float32Array(count * 2);
	const weights = new Float32Array(count);
	const indices = new Uint32Array(n * n * 6);
	const corner = (x: number, y: number) => unit.findIndex((u, i) => !(i % 2) && u === x && unit[i + 1] === y);
	const a = corner(0, 0),
		b = corner(1, 0),
		c = corner(0, 1);
	let k = 0;
	for (let j = 0; j <= n; j++) {
		for (let i = 0; i <= n; i++) {
			const p = j * (n + 1) + i;
			const u = i / n,
				v = j / n;
			uvs[p * 2] = atlas[a] + u * (atlas[b] - atlas[a]);
			uvs[p * 2 + 1] = atlas[a + 1] + v * (atlas[c + 1] - atlas[a + 1]);
			weights[p] = weight((u - (captain ? 0.61 : 0.63)) / 0.55, (v - 0.43) / 0.28);
			if (i < n && j < n) {
				indices.set([p, p + 1, p + n + 1, p + 1, p + n + 2, p + n + 1], k);
				k += 6;
			}
		}
	}
	const follow = new CastFollow();
	function update(q: Float32Array, dt: number) {
		// Idle moves only a few pixels. Sample at the swimsuit centre, away from the rotating shoulder.
		const chestY = q[a + 1] + 0.62 * (q[b + 1] - q[a + 1]) + 0.43 * (q[c + 1] - q[a + 1]);
		const dy = follow.step(chestY * 2.8, dt);
		for (let p = 0; p < count; p++) {
			const u = (p % (n + 1)) / n,
				v = Math.floor(p / (n + 1)) / n;
			positions[p * 2] = q[a] + u * (q[b] - q[a]) + v * (q[c] - q[a]);
			positions[p * 2 + 1] = q[a + 1] + u * (q[b + 1] - q[a + 1]) + v * (q[c + 1] - q[a + 1]) + weights[p] * dy;
		}
		return dy;
	}
	return { positions, uvs, indices, update };
}
