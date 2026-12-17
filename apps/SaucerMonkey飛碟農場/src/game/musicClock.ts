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
