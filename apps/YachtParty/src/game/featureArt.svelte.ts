import * as PIXI from 'pixi.js';

import { stateApp, FEATURE_ART } from './stateApp';

/**
 * The FREE GAME / BONUS-only parts of art batch C (assets.ts `later: 'feature'`: ladder dots and their spark, the
 * RESPINS plates, the booth frame, the reel-in's line and hook). The loading screen does not decode them: the phone's
 * memory margin at an idle base game is small (B16), and none of them shows there. They load the first time a feature
 * is triggered (stateGame.feature set, or a round resumed inside one) and then stay: dropping them again
 * (PIXI.Assets.unload) let pixi's texture GC trip over a bind group still holding one (12-08 QA, an exception).
 * Whatever draws them as a pixi-svelte Sprite waits for `featureArt.ready` (a missing key logs an error and draws
 * nothing); a PaintedPlate draws nothing until its texture is in.
 *
 * They go into loadedAssets key by key, never as a new object: replacing the object re-ran every reader of it, and
 * the cast (CastFigure's texture lookup) remounted mid-throw at the trigger.
 */
export const featureArt = $state({ ready: false });

const KEYS = Object.keys(FEATURE_ART);
const SRCS = Object.values(FEATURE_ART);
let started = false;

/**
 * 12-09 (Stone: retry): a failed load is tried again 2, 5 and 10 s later, so the parts can still come in during the
 * feature that wanted them (they appear late, exactly as on a slow link); after that a later feature tries again.
 * Parts that did load stay in pixi's cache, so a retry only fetches the ones that failed.
 */
const RETRY_S = [2, 5, 10];
let tries = 0;

const load = () => {
	void PIXI.Assets.load<PIXI.Texture>(SRCS)
		.then((loaded) => {
			const assets = stateApp.loadedAssets as Record<string, unknown>;
			KEYS.forEach((k, i) => (assets[k] = loaded[SRCS[i]]));
			featureArt.ready = true;
		})
		.catch((error) => {
			// the feature still plays: these parts just stay off (nothing awaits them) until a retry brings them in
			if (tries === 0) console.warn('feature art did not load (will retry)', error);
			if (tries < RETRY_S.length) setTimeout(load, 1000 * RETRY_S[tries++]);
			else {
				tries = 0;
				started = false;
			}
		});
};

/** a feature is (about to be) on screen: load the parts once */
export const wantFeatureArt = (on: boolean) => {
	if (!on || started) return;
	started = true;
	load();
};

/**
 * 12-13: the FREE GAME / BONUS panels are feature parts too (their own painted cards): a panel about to open waits
 * for them, at most `maxS` seconds (a slow link then gets the stand-in frame rather than a stalled game).
 */
export const featureArtWithin = (maxS: number) =>
	new Promise<void>((resolve) => {
		wantFeatureArt(true);
		const until = performance.now() + maxS * 1000;
		const poll = () => (featureArt.ready || performance.now() >= until ? resolve() : setTimeout(poll, 50));
		poll();
	});
