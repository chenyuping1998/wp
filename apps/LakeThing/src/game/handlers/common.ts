import { stateBet } from 'state-shared';

import { eventEmitter } from '../eventEmitter';
import { placeFeature } from '../featureShow.svelte';
import { jamShow } from '../jamShow.svelte';
import { clearLakeMarks, placeLake } from '../lakeShow.svelte';
import type { Scene } from '../pageLayout';
import type { RoundView } from '../roundView';
import type { BgmName, LoopName, SfxName } from '../sounds';
import { cast, stateGame } from '../stateGame.svelte';
import { noteShown } from '../tableCheck.svelte';
import { winLevelMap, withMaxWin, type WinLevel } from '../winLevelMap';

/** What all three parts of the show use (handlers/board, lake, features). */

/** `hitIn`: the stroke in the file falls that many seconds from now, however long its run-up is */
export const sound = (name: SfxName, how: { rate?: number; delay?: number; hitIn?: number } = {}) => eventEmitter.broadcast({ type: 'soundOnce', name, ...how });
export const loop = (name: LoopName, fade?: number) => eventEmitter.broadcast({ type: 'soundLoop', name, fade });
export const endLoop = (name: LoopName, fade?: number) => eventEmitter.broadcast({ type: 'soundLoopEnd', name, fade });
export const music = (name: BgmName, delay?: number) => eventEmitter.broadcast({ type: 'soundMusic', name, delay });
export const duck = (db: number, hold: number, back = 0.5) => eventEmitter.broadcast({ type: 'soundDuck', db, hold, back });
/** a knock on the page */
export const shake = (strength: number) => eventEmitter.broadcast({ type: 'boardFrameImpact', strength });

/** which feature runs is read from the events (`view.feature`), never from the bet mode */
export const sceneOf = (view: RoundView): Scene => (view.feature === 'none' ? 'mg' : view.feature);
export const musicOf = (view: RoundView): BgmName => (view.feature === 'none' ? 'bgm_base' : `bgm_${view.feature}`);

/** WIN on the bar. `kind` names the amount for the check against the book */
export const showWin = (amount: number) => {
	stateBet.winBookEventAmount = amount;
	noteShown('win', amount);
};

/** `seen`: the spin on the table has had its banner. `best`: the highest level the running feature has shown. `counted`: the amount has
 *  been counted out on the wall already, TALLER THAN THE DOOR at its end. `stools`: nothing but stools has paid in this spin */
export const banner = { seen: false, best: 0, counted: false, stools: false };
/** BIG WIN and up; a smaller amount shows nothing */
export const showBanner = async (amount: number, winLevel: number) => {
	const winLevelData = withMaxWin(winLevelMap[winLevel as WinLevel], amount);
	if (winLevelData.type !== 'big') return false;
	// in a feature the player has seen this title already: a win that is no better goes by in the fastest column
	const again = stateGame.view.feature !== 'none' && winLevel <= banner.best && winLevelData.alias !== 'max';
	banner.best = Math.max(banner.best, winLevel);
	stateGame.winningCells = [];
	cast('winBig');
	eventEmitter.broadcast({ type: 'winShow' });
	eventEmitter.broadcast({ type: 'soundLoop', name: 'count_loop' });
	if (winLevelData.alias === 'max') eventEmitter.broadcast({ type: 'uiHide' });
	await eventEmitter.broadcastAsync({ type: 'winUpdate', amount, winLevelData, again, counted: banner.counted });
	noteShown('banner', amount);
	eventEmitter.broadcast({ type: 'uiShow' });
	eventEmitter.broadcast({ type: 'winHide' });
	return true;
};

/** nothing of the last spin's show stays on the page */
export const clearMarks = () => {
	stateGame.winningCells = [];
	stateGame.groups = [];
	jamShow.jars = [];
	jamShow.phase = 'off';
	clearLakeMarks();
	endLoop('lake_hold_loop');
	endLoop('tease_loop');
};

/**
 * The page, the lake, the board's light and the music: everything that belongs to a feature, set at once and without a
 * show. `quiet`: its music is brought in by whoever opens the page.
 */
export const setPage = (view: RoundView, { quiet = false }: { quiet?: boolean } = {}) => {
	stateGame.gameType = view.gameType;
	stateGame.scene = sceneOf(view);
	placeLake(view);
	placeFeature(view);
	eventEmitter.broadcast({ type: view.feature === 'none' ? 'boardFrameGlowHide' : 'boardFrameGlowShow' });
	if (!quiet) music(musicOf(view));
};
