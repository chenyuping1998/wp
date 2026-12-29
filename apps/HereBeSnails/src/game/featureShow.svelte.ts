import { stateUi } from 'state-shared';

import type { RoundView } from './roundView';
import type { Position } from './types';

/**
 * What the plates show in a feature: the multiplier, the spin count, the sum of a gilded page on its way to being
 * multiplied. The components only draw this; game/handlers writes it, and the times are game/timing/features.ts.
 */
export type GildPhase = 'raw' | 'grow' | 'fly' | 'slam' | 'merge' | 'read';
export type MultChange =
	/** HEAD COUNT: "+add" is printed on the plate */
	| 'stamp'
	/** GILT TRIP: the next page's plate turns over */
	| 'double'
	/** ... and the page that has won nothing: the plate lights up and stays what it is */
	| 'kept';

export const featureShow = $state({
	mult: 1,
	/** what the feature began with: the lowest rung of GILT TRIP's ladder */
	start: 1,
	/** the plate's last move: a new `seq` starts it */
	change: { seq: 0, kind: 'stamp' as MultChange, from: 1, add: 0 },
	/** counts the wins it has just multiplied */
	nods: 0,
	spin: 0,
	spins: 0,
	/** so many spins have just been written on the plate */
	added: 0,
	/** GILT TRIP: a page's raw sum over the board, the multiplier that flies to it, what it makes (0: more than the cap) */
	sum: null as { raw: number; mult: number; amount: number; phase: GildPhase } | null,
	/** the cells that have just turned into leaf */
	popped: { seq: 0, cells: [] as Position[] },
});

/** tells the plate how its number changes; the number itself is `mult` */
export const moveMult = (kind: MultChange, from: number, add = 0) => {
	featureShow.change = { seq: featureShow.change.seq + 1, kind, from, add };
};
/** a win has just been multiplied by it */
export const nodMult = () => {
	featureShow.nods += 1;
};
export const popCells = (cells: Position[]) => {
	featureShow.popped = { seq: featureShow.popped.seq + 1, cells };
};
export const setSpins = (spin: number, spins: number) => {
	featureShow.spin = spin;
	featureShow.spins = spins;
	// the bar's own readout, for whoever asks the shared package
	stateUi.freeSpinCounterCurrent = spin;
	stateUi.freeSpinCounterTotal = spins;
};
/** the plates as the book has them, at once and without a show */
export const placeFeature = (view: RoundView) => {
	Object.assign(featureShow, { mult: view.mult, start: view.start, sum: null, added: 0 });
	setSpins(view.spin, view.spins);
	// the bar's switch between playing and watching
	stateUi.freeSpinCounterShow = view.feature !== 'none';
};
