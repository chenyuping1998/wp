import { musicClock } from './musicClock';

/**
 * A number that counts up to a beat ticks its way there (12-25): one tick on every sixteenth, climbing the music's
 * scale, so the ear knows when it will land before the eye does.
 *
 *     const tick = countBeat({ landAt, from: performance.now(), play });
 *     // every frame: tick(now)
 *
 * `play` gets the moment of the tick and how many are left after it. Ticks go out one by one: a count the player skips
 * leaves the rest unplayed.
 */
export const countBeat = ({ landAt, from, play }: { landAt: number; from: number; play: (at: number, left: number) => void }) => {
	const step = musicClock.beatMs() / 4;
	/** handed to the audio clock this long before its moment */
	const ahead = 34;
	let left = Math.max(0, Math.floor((landAt - from - ahead) / step));
	return (now: number) => {
		while (left > 0 && now >= landAt - left * step - ahead) {
			const at = landAt - left * step;
			left -= 1;
			// a frame that comes late (a tab in the background) does not empty the whole count into one moment
			if (now < at + 60) play(at, left);
		}
	};
};

/** the pitch of a tick with `left` more to come, as a step of the music's scale: a step every two ticks, ending on the fifth */
export const countStep = (left: number) => Math.max(0, 7 - Math.ceil(left / 2));
