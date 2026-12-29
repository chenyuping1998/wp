import { breathScale, sprayCameraScale } from './sprayReelFx';

type Impact = { reel: number; span: number; strength: number; at: number };
const spin = $state({ start: -Infinity, now: 0, turbo: false, impacts: [] as Impact[] });
let frame = 0;
const IMPACT_MS = 330;

function clock() {
	if (frame) return;
	const tick = (now: number) => {
		spin.now = now;
		if (spin.impacts[0] && now - spin.impacts[0].at >= IMPACT_MS) {
			spin.impacts = spin.impacts.filter((impact) => now - impact.at < IMPACT_MS);
		}
		frame = spraySpinElapsed() < 760 || spin.impacts.length ? requestAnimationFrame(tick) : 0;
	};
	frame = requestAnimationFrame(tick);
}

export function startSpraySpinPush(turbo: boolean) {
	spin.start = spin.now = performance.now();
	spin.turbo = turbo;
	clock();
}

export function strikeSprayReel(reel: number, span: number, strength: number) {
	spin.now = performance.now();
	spin.impacts = [...spin.impacts, { reel, span, strength, at: spin.now }];
	clock();
}

export const sprayReelImpacts = () =>
	spin.impacts.map(({ reel, span, strength, at }) => ({ reel, span, strength, age: (spin.now - at) / IMPACT_MS }));
export const spraySpinElapsed = () => Math.max(0, spin.now - spin.start);
export const sprayPushScale = () => sprayCameraScale(spraySpinElapsed(), spin.turbo);
export const sprayBoardScale = () => sprayPushScale() * breathScale(spraySpinElapsed());
