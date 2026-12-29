import { beastPlace, placeOn } from './beastBox';
import { zoneOf } from './marginLayout';
import { stateGameDerived } from './stateGame.svelte';
import { stateLayoutDerived } from './stateLayout';

export type { BeastPlace } from './beastBox';
/** what stands where in one beast's place now */
export const placeOf = (slot: number) => {
	const page = stateGameDerived.page();
	const { margin } = page;
	if (page.bodies[slot]) return placeOn(page, slot);
	// GILT TRIP has nobody: what is still on its way there ends in the middle of their place
	return beastPlace(margin, { x: margin.x + margin.width / 2, foot: margin.y + margin.height / 2, k: margin.width / 2400 }, slot);
};
/** its own piece of its row (marginLayout.ts) */
export const zoneAt = (slot: number) => zoneOf(stateGameDerived.page(), slot, stateLayoutDerived.canvasSizes().width);
