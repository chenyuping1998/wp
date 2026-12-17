import type { MeshWinSpec } from './meshRig';

const PRIMARY: Record<string, number> = { H1: 650, H2: 460, H3: 410, H4: 350, W: 510, S: 450 };
export const WIN_ACT_MS = 1720;
export const WIN_PRIMARY_MS = 660;

/** Re-time the painting itself: prepare → characteristic action → weighted
 * landing → recovery. The mesh, loose parts, roller and ink all share one clock. */
export function choreographWin(spec: MeshWinSpec): MeshWinSpec {
	const source = [0, spec.roller ? 80 : 120, PRIMARY[spec.symbol] ?? 680, spec.landMs, spec.durationMs];
	const target = [0, 180, WIN_PRIMARY_MS, 1180, WIN_ACT_MS];
	const slopes = source.slice(1).map((v, i) => (v - source[i]) / (target[i + 1] - target[i]));
	const tangents = source.map((_, i) => !i || i === source.length - 1 ? 0 : 2 * slopes[i - 1] * slopes[i] / (slopes[i - 1] + slopes[i]));
	const sourceAt = (time: number) => {
		if (time <= 0) return 0;
		if (time >= WIN_ACT_MS) return spec.durationMs;
		const i = target.findIndex(v => v > time) - 1;
		const h = target[i + 1] - target[i], u = (time - target[i]) / h;
		return (2*u**3-3*u**2+1)*source[i] + (u**3-2*u**2+u)*h*tangents[i]
			+ (-2*u**3+3*u**2)*source[i+1] + (u**3-u**2)*h*tangents[i+1];
	};
	const timeOf = (sourceTime: number) => {
		let a = 0, b = WIN_ACT_MS;
		for (let i = 0; i < 35; i++) { const mid = (a + b) / 2; if (sourceAt(mid) < sourceTime) a = mid; else b = mid; }
		return (a + b) / 2;
	};
	return {
		...spec, durationMs: WIN_ACT_MS, hitMs: WIN_PRIMARY_MS, landMs: timeOf(spec.landMs),
		events: (spec.events ?? []).map(timeOf), effectTime: sourceAt,
		pose: (rig, t) => spec.pose(rig, sourceAt(t)),
		spinner: spec.spinner ? { ...spec.spinner, turn: t => spec.spinner!.turn(sourceAt(t)) } : undefined,
		roller: spec.roller ? { ...spec.roller, at: t => spec.roller!.at(sourceAt(t)) } : undefined,
	};
}
