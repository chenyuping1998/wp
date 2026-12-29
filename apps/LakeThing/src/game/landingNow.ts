/**
 * The landings under way, by cell. What takes over a cell before its symbol has come to rest (its win in a quick round,
 * components/SymbolWinAnim.svelte; its bag that bursts, components/JamSpray.svelte) goes on from where it stood instead of
 * jumping to its place. Nothing follows this: it is looked at once, by whoever takes over.
 */
import { getSymbolLandMotion, LAND_MS } from './symbolLandMotion';
import type { Position } from './types';

type Landing = { name: string; started: number; pace: number; weight: number };
const landings = new Map<string, Landing>();
const idOf = (cell: Position) => `${cell.reel},${cell.row}`;
export const landingBegins = (cell: Position, landing: Landing) => landings.set(idOf(cell), landing);

/** what is left of it goes out in this time, while the landing itself goes on */
const GOES_OUT_MS = 130;

export type Remains = { x: number; y: number; rotation: number; scale: { x: number; y: number } };
const NOTHING: Remains = { x: 0, y: 0, rotation: 0, scale: { x: 1, y: 1 } };
/** the pose of a symbol whose landing was cut at `at` (ms on the page's clock), `since` ms later; fractions of the cell */
export const remainsOf = (cell: Position | undefined, name: string, at: number): ((since: number) => Remains) => {
	const landing = cell && landings.get(idOf(cell));
	if (!landing || landing.name !== name) return () => NOTHING;
	const { started, pace, weight } = landing;
	const cut = (at - started) * pace;
	if (cut < 0 || cut >= LAND_MS) return () => NOTHING;
	const motion = getSymbolLandMotion(name);
	return (since) => {
		if (since >= GOES_OUT_MS) return NOTHING;
		const gone = Math.max(0, since) / GOES_OUT_MS;
		const k = weight * (1 - gone * gone * (3 - 2 * gone));
		const f = motion.frame(Math.min(LAND_MS, cut + Math.max(0, since) * pace));
		return { x: f.dx * k, y: f.dy * k, rotation: f.rotation * k, scale: { x: 1 + (f.scaleX - 1) * k, y: 1 + (f.scaleY - 1) * k } };
	};
};
