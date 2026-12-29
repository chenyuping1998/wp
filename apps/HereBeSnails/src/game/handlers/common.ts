import { stateBet } from 'state-shared';

import { placeBeasts } from '../beastShow.svelte';
import { eventEmitter } from '../eventEmitter';
import { placeFeature } from '../featureShow.svelte';
import type { Scene } from '../marginLayout';
import type { RoundView } from '../roundView';
import { giltDrive, type BgmName, type SfxName } from '../sounds';
import { cast, stateGame } from '../stateGame.svelte';
import { noteShown } from '../tableCheck';
import { winLevelMap, withMaxWin, type WinLevel } from '../winLevelMap';

/** What all three parts of the show use (handlers/board, beasts, features). */

export const sound = (name: SfxName, how: { rate?: number; delay?: number } = {}) => eventEmitter.broadcast({ type: 'soundOnce', name, ...how });
export const music = (name: BgmName, delay?: number) => eventEmitter.broadcast({ type: 'soundMusic', name, delay });
export const duck = (db: number, hold: number, back = 0.5) => eventEmitter.broadcast({ type: 'soundDuck', db, hold, back });
/** a knock on the page */
export const shake = (strength: number) => eventEmitter.broadcast({ type: 'boardFrameImpact', strength });

/** which feature runs is read from the events (`view.feature`), never from the bet mode */
export const sceneOf = (view: RoundView): Scene => (view.feature === 'season' ? 'headcount' : view.feature === 'gold' ? 'gilt' : 'mg');
export const musicOf = (view: RoundView): BgmName => (view.feature === 'season' ? 'bgm_season' : view.feature === 'gold' ? 'bgm_gold' : 'bgm_base');
/** how often GILT TRIP has turned the multiplier since it opened */
export const turnsOf = (view: RoundView) => Math.round(Math.log2(view.mult / view.start));

/** WIN on the bar. `kind` names the amount for the check against the book */
export const showWin = (amount: number) => {
	stateBet.winBookEventAmount = amount;
	noteShown('win', amount);
};

/** `seen`: the spin on the table has had its banner. `best`: the highest level the running feature has shown */
export const banner = { seen: false, best: 0 };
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
	await eventEmitter.broadcastAsync({ type: 'winUpdate', amount, winLevelData, again });
	noteShown('banner', amount);
	eventEmitter.broadcast({ type: 'uiShow' });
	eventEmitter.broadcast({ type: 'winHide' });
	return true;
};

/** nothing of the last spin's show stays on the board */
export const clearMarks = () => {
	stateGame.winningCells = [];
	stateGame.groups = [];
};

/**
 * The page, both margins, the board's light and the music: everything that belongs to a feature, set at once and without a
 * show. `quiet`: its music is brought in by whoever opens the page.
 */
export const setPage = (view: RoundView, { quiet = false }: { quiet?: boolean } = {}) => {
	stateGame.gameType = view.gameType;
	stateGame.scene = sceneOf(view);
	placeBeasts(view);
	placeFeature(view);
	eventEmitter.broadcast({ type: view.feature === 'none' ? 'boardFrameGlowHide' : 'boardFrameGlowShow' });
	eventEmitter.broadcast({ type: 'soundGiltDrive', level: view.feature === 'gold' ? giltDrive(turnsOf(view)) : 0 });
	if (!quiet) music(musicOf(view));
};
