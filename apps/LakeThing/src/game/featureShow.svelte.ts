import { stateUi } from 'state-shared';

import type { RoundView } from './roundView';

/** What the plates show in a feature: the spin count. The components only draw this; game/handlers writes it. */
export const featureShow = $state({ spin: 0, spins: 0 });

export const setSpins = (spin: number, spins: number) => {
	featureShow.spin = spin;
	featureShow.spins = spins;
	// the bar's own readout, for whoever asks the shared package
	stateUi.freeSpinCounterCurrent = spin;
	stateUi.freeSpinCounterTotal = spins;
};
/** the plates as the book has them, at once and without a show */
export const placeFeature = (view: RoundView) => {
	setSpins(view.spin, view.spins);
	// the bar's switch between playing and watching
	stateUi.freeSpinCounterShow = view.feature !== 'none';
};
