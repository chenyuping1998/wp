export type LaserSound = {
	prepare(): void;
	unlock(): Promise<void>;
	play(name: string, variant?: unknown): void;
	music(next: 'main' | 'free' | null, fade?: number): void;
	counting(active: boolean): void;
	duck(amount: number, seconds?: number, afterMusicStart?: boolean): void;
	setLevels(effects: number, music: number): void;
	close(): void;
};
export function createSound(audioRoot: string): LaserSound;
