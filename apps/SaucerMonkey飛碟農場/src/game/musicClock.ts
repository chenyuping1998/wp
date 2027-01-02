let music: { context: AudioContext; start: number; bpm: number } | null = null;

export const setMusicClock = (next: typeof music) => { music = next; };
export const gridMs = (subdivision: number, feature: boolean) =>
	60000 / (music?.bpm ?? (feature ? 140 : 112)) / subdivision;

export function msToMusicGrid(subdivision: number) {
	if (music?.context.state !== 'running') return 0;
	const step = 60 / music.bpm / subdivision;
	const elapsed = music.context.currentTime - music.start;
	const nextBeat = Math.max(0, Math.ceil(elapsed / step) * step);
	return Math.max(0, nextBeat - elapsed) * 1000;
}

/** ms from now to the next beat (of the track that plays, or of a silent clock at its tempo) */
export function msToBeat(feature: boolean) {
	const beat = gridMs(1, feature);
	const left = music?.context.state === 'running' ? msToMusicGrid(1) : beat - (performance.now() % beat);
	return { beat, left };
}
/** the wait that puts something `leadMs` from its start onto the 1/`subdivision` grid */
export function msForAccent(leadMs: number, subdivision: number, feature: boolean) {
	const { beat, left } = msToBeat(feature);
	const step = beat / subdivision;
	return (((left - leadMs) % step) + step) % step;
}
