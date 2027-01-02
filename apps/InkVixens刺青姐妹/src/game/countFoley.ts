/**
 * The hits of the Count's moves (2026-12-12, user: keep improving his acting and sounds). Times are the authored
 * contacts in tools/mascot-rig/lib/acting.ts (CLAPS, the knock and slap arrays, the foot contacts of footTap/stomp,
 * the steeple taps, the goblet at the top of toastMoon, NB_RUB…). Mascot.svelte schedules each one with the move's
 * own beat shift, so a clap run lands where the hands meet and the whole run sits on the BGM grid with the move.
 * `n` is the hit's index: Sound.svelte alternates takes and lifts the steeple's second tap a minor third.
 */
export type CountFoleyCue = 'clap' | 'knock' | 'slap' | 'step' | 'stomp' | 'tap' | 'clink' | 'rub' | 'cape' | 'hiss' | 'tremble';

const run = (cue: CountFoleyCue, times: number[]): [number, CountFoleyCue][] => times.map((t) => [t, cue]);

export const COUNT_FOLEY: Record<string, [number, CountFoleyCue][]> = {
	clap: run('clap', [0.37, 0.57, 0.77, 0.97, 1.17]),
	knock: run('knock', [0.42, 0.62, 0.82]),
	kneeSlap: run('slap', [0.42, 0.72, 1.02]),
	// the tapping foot touches down 0.1 s after each lift
	footTap: run('step', [0.63, 0.93, 1.23, 1.53]),
	stomp: run('stomp', [0.37, 0.77, 1.17, 1.57]),
	steeple: run('tap', [0.5, 0.74]),
	toastMoon: run('clink', [0.36]),
	nailBuff: run('rub', [1.05, 1.25, 1.45]),
	rubHands: run('rub', [0.4, 0.64, 0.88, 1.12]),
	sniffAir: run('tremble', [1.0]),
	// the cape falls forward at the bottom of the bow, a heel click as he rises
	draculaBow: [[0.5, 'cape'], [1.72, 'step']],
};
