import * as PIXI from 'pixi.js';

import { stateApp, AFTER_ART } from './stateApp';

/**
 * The after-intro art (stateApp.ts AFTER_KEYS: the FREE GAME / BONUS plates and pieces, the transition's sparks
 * and coins, the big-win plates; about 9.4 MB). It is not on the way to the intro page: it loads once the intro
 * page is up, in AFTER_KEYS order (a few at a time, so the feature plates arrive first).
 *
 * Until a part arrives its key holds a transparent stand-in texture, so a Sprite drawing it shows nothing instead of
 * logging a missing key, and takes the real drawing (at its set width / height) the moment it lands: on a slow link
 * a part used early just appears late. Keys go into loadedAssets one by one, never as a new object (featureArt.svelte.ts:
 * replacing the object re-ran every reader and remounted the cast).
 *
 * 12-09 (Stone: retry): a part that fails to load (a dropped connection, a server hiccup) is fetched again, 2, 5, 10,
 * 20, 40 s later and then every 60 s until it is in, and at once when the browser reports it is back online. Before,
 * it kept its stand-in for the whole session (a big-win plate could stay blank). pixi forgets a failed url
 * (Loader.load deletes its promiseCache entry), so a plain second Assets.load fetches it again. `done` counts the parts
 * that arrived, `ready` means all of them are in. The retry bookkeeping is plain variables, not $state: loadAfterArt
 * runs inside Game.svelte's $effect.
 */
export const afterArt = $state({ done: 0, total: AFTER_ART.length, ready: false });

let held = false;
let started = false;
const BATCH = 4;
const RETRY_S = [2, 5, 10, 20, 40, 60]; // then 60 s apart until every part is in
let missing: [string, string][] = [];
const warned = new Set<string>();
let retryTimer: ReturnType<typeof setTimeout> | undefined;
let retrying = false;
let tries = 0;

/** the loading screen is up (the boot art is in): stand-ins for every after-intro key */
export const holdAfterArt = () => {
	if (held) return;
	held = true;
	const assets = stateApp.loadedAssets as Record<string, unknown>;
	for (const [key] of AFTER_ART) {
		if (!assets[key]) assets[key] = new PIXI.Texture({ source: PIXI.Texture.EMPTY.source, label: `${key} (pending)` });
	}
};

/** fetch `parts` in order, BATCH at a time; returns the ones that did not load (their stand-ins stay) */
const fetchParts = async (parts: [string, string][]) => {
	const failed: [string, string][] = [];
	for (let i = 0; i < parts.length; i += BATCH) {
		await Promise.all(
			parts.slice(i, i + BATCH).map(async (part) => {
				const [key, src] = part;
				try {
					const tex = await PIXI.Assets.load<PIXI.Texture>(src);
					(stateApp.loadedAssets as Record<string, unknown>)[key] = tex;
					afterArt.done++;
				} catch (error) {
					failed.push(part);
					if (!warned.has(key)) {
						warned.add(key);
						console.warn('after-intro art did not load (will retry)', key, error);
					}
				}
			}),
		);
	}
	return failed;
};

const retryNow = () => {
	if (!retryTimer) return; // a retry is under way (it schedules the next one) or nothing is missing
	clearTimeout(retryTimer);
	retryTimer = undefined;
	void retryMissing();
};

const scheduleRetry = () => {
	if (!missing.length) {
		afterArt.ready = true;
		window.removeEventListener('online', retryNow);
		return;
	}
	if (retryTimer || retrying) return;
	if (tries === 0) window.addEventListener('online', retryNow);
	retryTimer = setTimeout(() => {
		retryTimer = undefined;
		void retryMissing();
	}, 1000 * RETRY_S[Math.min(tries++, RETRY_S.length - 1)]);
};

const retryMissing = async () => {
	if (retrying || !missing.length) return;
	retrying = true;
	const parts = AFTER_ART.filter(([key]) => missing.some(([k]) => k === key)); // first-needed first again
	missing = await fetchParts(parts);
	retrying = false;
	scheduleRetry();
};

/** the start set is in: fetch the after-intro art, first-needed first */
export const loadAfterArt = async () => {
	if (started) return;
	started = true;
	holdAfterArt();
	missing = await fetchParts(AFTER_ART);
	scheduleRetry();
};
