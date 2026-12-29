import { CAST_RIGS, type CastId } from './castRigs';
import assets from './assets';
import type { Scene } from './pageLayout';
import { wallKeys } from './tallWall';

/**
 * A picture goes to the graphics card the first time it is drawn, and in the middle of a move that is a frame that hangs. So everything
 * a scene will need is drawn once before it, too small and too faint to be seen (components/WarmUp.svelte): the main game's pictures
 * behind the opening card, a feature's from the moment its scatters have landed. Only what that scene does use: a phone has to hold it all.
 */
const KEYS = Object.keys(assets);
const startingWith = (...starts: string[]) => KEYS.filter((key) => starts.some((start) => key.startsWith(start)));
/** a picture of the cast's atlas; without a rig its still picture */
const figure = (who: CastId) => {
	const rig = CAST_RIGS[who];
	return rig ? `${rig.prefix}torso` : `lkCast_${who}`;
};
export const mainKeys = (tall: boolean) => [
	// what goes up on the wall, and what it is made of
	...startingWith('lkLake_', 'lkJam_', 'lkWinFrame', 'lkWinBurst', 'lkDust', 'lkHalo'),
	...['H1', 'H2', 'H3', 'H4', 'H5', 'B', 'J', 'S'].map((name) => `lk${name}`),
	// their drawn acts, and what moves in the room
	...startingWith('lkAct_', 'lkScene_day_'),
	figure('host'),
	...(tall ? ['lkLow_mg'] : []),
	...startingWith('lkFold_', 'lkWin_', 'lkFly_'),
];
export const featureKeys = (scene: Exclude<Scene, 'mg'>, tall: boolean) => [
	...wallKeys(scene, tall),
	...(tall ? [`lkLow_${scene}`] : []),
	figure('neighbour'),
	...startingWith(scene === 'big' ? 'lkScene_dawn_' : 'lkScene_night_'),
	...startingWith('lkFs', `lkLogo_${scene}`, `lkIntro${scene === 'big' ? 'Big' : 'Hold'}`, `lkRule_${scene}_`, 'lkPanel', 'lkOutro'),
];
