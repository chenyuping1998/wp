import { clamp01, type Pose } from './motion';
import type { SymbolName } from './types';

export const symbolActing = {
	H1: { land: 1.73, win: 2.00, hit: 1.15, at: .34, span: .24, x: 5, y: -12, squash: -.045, twist: -.12 },
	H2: { land: 1.67, win: 1.81, hit: 1.12, at: .47, span: .36, x: 8, y: -5, squash: .012, twist: .39 },
	H3: { land: 1.78, win: 2.06, hit: 1.11, at: .49, span: .27, x: 3, y: -18, squash: .094, twist: .17 },
	L1: { land: 1.64, win: 1.84, hit: 1.10, at: .51, span: .40, x: 9, y: -11, squash: -.067, twist: -.28 },
	L2: { land: 1.73, win: 2.04, hit: 1.14, at: .40, span: .32, x: 12, y: -9, squash: -.051, twist: .30 },
	E: { land: 1.76, win: 1.92, hit: 1.11, at: .44, span: .38, x: -3, y: -15, squash: .081, twist: -.16 },
	S: { land: 1.69, win: 1.91, hit: 1.13, at: .48, span: .32, x: -5, y: -8, squash: .039, twist: .24 },
	W: { land: 1.63, win: 2.02, hit: 1.12, at: .46, span: .29, x: 3, y: -14, squash: .064, twist: -.15 },
} as const;

// A short follow-through rides on top of each authored clip. It resolves to
// zero inside that clip, so the handoff to the next animation stays continuous.
export function accentSymbol(name: SymbolName, pose: Pose, phase: number, weight: number, direction: number) {
	const { at, span, x, y, squash, twist } = symbolActing[name];
	const pop = Math.sin(Math.PI * clamp01((phase - at) / span)) ** 2 * weight;
	const swing = Math.sin(Math.PI * 2 * clamp01((phase - at) / (span + .10))) * pop;
	pose.x += (x * pop + 2.8 * swing) * direction;
	pose.y += y * pop;
	pose.sx *= 1 + squash * pop;
	pose.sy *= 1 - squash * pop;
	pose.rotation += twist * swing * (direction < 0 ? -1 : 1);
}
