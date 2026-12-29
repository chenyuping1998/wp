import { stateBet } from 'state-shared';
import { waitForTimeout } from 'utils-shared/wait';

import type { Beat } from './showTiming';

/** 0 normal, 1 turbo, 2 super turbo: the column of game/showTiming.ts in force right now */
export const showTier = () => (stateBet.isTurbo ? stateBet.turboLevel : 0);
export const seconds = (beat: Beat) => beat[showTier()];
export const millis = (beat: Beat) => beat[showTier()] * 1000;
export const wait = (beat: Beat) => waitForTimeout(millis(beat));

/** how much faster than its own pace a fixed-length act runs (the symbol wins, the landing squash) */
const PACE = [1, 1.2, 1.5] as const;
export const showPace = () => PACE[showTier()];
export const isTurbo = () => stateBet.isTurbo;
