import { createBeat, easeIn } from './animate';
import { FEATURE } from './showTiming';
import { millis } from './showClock';

/**
 * The hall's double doors, one pair for the whole game: the loading screen leaves behind them, a feature begins and ends
 * behind them. `shut` 0 = open, out of sight; 1 = closed, everything behind them can be changed.
 */
export const doors = $state({ shut: 0 });
let beat = createBeat();

const move = async (to: number, ms: number, ease: (u: number) => number) => {
	beat.skip();
	beat = createBeat();
	const from = doors.shut;
	await beat.animate(ms, (u) => (doors.shut = from + (to - from) * u), ease);
};
/** they fall shut */
export const shutDoors = () => move(1, millis(FEATURE.doorsShut), easeIn);
export const openDoors = () => move(0, millis(FEATURE.doorsOpen), (u) => (u < 0.5 ? 4 * u ** 3 : 1 - (-2 * u + 2) ** 3 / 2));
