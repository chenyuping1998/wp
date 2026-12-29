import type { SkeletonData } from '../vendor/spine-core-4.3.13/index.js';
import { CAST_RIGS } from './castRigs';
import { readRig, type RigJson } from './castSpine43';

/** The rigs' own files, each fetched and parsed once. Their pictures are atlases among the game's assets (assets.ts). */
const rigs = new Map<string, Promise<SkeletonData>>();
/** the waits before a file is asked for again, as for the pictures (AssetsLoader) */
const RETRY_MS = [500, 1500, 4000];
const fetchRig = async (url: string) => {
	for (let attempt = 0; ; attempt++) {
		try {
			const response = await fetch(url);
			if (!response.ok) throw new Error(`cast rig: ${response.status}`);
			return (await response.json()) as RigJson;
		} catch (error) {
			if (attempt >= RETRY_MS.length) throw error;
			await new Promise((resolve) => setTimeout(resolve, RETRY_MS[attempt]));
		}
	}
};
export const loadRig = (url: string) => {
	let pending = rigs.get(url);
	if (!pending) {
		pending = fetchRig(url).then(readRig);
		pending.catch(() => rigs.delete(url));
		rigs.set(url, pending);
	}
	return pending;
};

/** `settled`: all the figures are here (or were given up), so none arrives after the page is shown */
export const castRigs = $state({ settled: false });
export const preloadCastRigs = async () => {
	await Promise.allSettled(Object.values(CAST_RIGS).map(({ rig }) => loadRig(rig)));
	castRigs.settled = true;
};
