import type { BookEventOfType } from './typesBookEvent';

export type ShotStyle = 'steady' | 'lean' | 'hop';

export function firstShotStyle(shot: BookEventOfType<'laserShots'>, reveal?: BookEventOfType<'reveal'>): ShotStyle {
	// Use only the book so a replay picks the same pose as the original spin.
	const cells = reveal?.board.flat().map((symbol) => symbol.name).join('') ?? '';
	const key = `first-shot:${cells}:${shot.index}:${shot.shots.map(({ reel, row, multiplier }) => `${reel},${row},${multiplier}`).join(';')}`;
	let hash = 0x811c9dc5;
	for (let i = 0; i < key.length; i++) hash = Math.imul(hash ^ key.charCodeAt(i), 0x01000193);
	const bucket = (hash ^ (hash >>> 16)) & 3;
	return bucket === 0 ? 'hop' : bucket === 1 ? 'lean' : 'steady';
}
