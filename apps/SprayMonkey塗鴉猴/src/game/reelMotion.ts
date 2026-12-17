import { REEL_FX_V1 } from './reelFxV1.ts';

type Motion = 'fake' | 'spinning' | 'bouncing' | 'stopped';

// Measure strip velocity, rebasing when the engine exchanges padding strips.
export function createReelBlur(symbolSize: number) {
	let previous: { now: number; offset: number; key: unknown } | undefined;
	let amount = 0;
	return {
		sample({ now, offset, key, motion, fullSpeed = 0 }: { now: number; offset: number; key: unknown; motion: Motion; fullSpeed?: number }) {
			const last = previous;
			previous = { now, offset, key };
			if (motion === 'stopped') return (amount = 0);
			if (!last || last.key !== key) return amount;
			const dt = now - last.now;
			const travel = offset - last.offset;
			if (dt <= 0 || dt > 180 || Math.abs(travel) > Math.max(symbolSize * 1.5, fullSpeed * dt * 1.32)) return amount;
			const cellsPerMs = Math.abs(travel) / dt / symbolSize;
			let target: number;
			if (motion === 'fake') {
				const onset = REEL_FX_V1.blurAtSpeedRatio;
				const speedRatio = fullSpeed > 0 ? travel / dt / fullSpeed : 0;
				const u = Math.max(0, Math.min(1, (speedRatio - onset) / (1 - onset)));
				target = symbolSize * 0.075 * u * u * (3 - 2 * u);
			} else if (motion === 'bouncing') {
				target = Math.min(symbolSize * 0.018, symbolSize * cellsPerMs * 2.1);
			} else {
				target = symbolSize * Math.min(0.14, cellsPerMs * 5.04);
			}
			// The filter falls away before the strike and stays off on the stopped reel.
			const response = motion === 'bouncing' ? 12 : target < amount ? 24 : motion === 'fake' ? 28 : 45;
			amount += (target - amount) * (1 - Math.exp(-dt / response));
			return amount;
		},
	};
}
