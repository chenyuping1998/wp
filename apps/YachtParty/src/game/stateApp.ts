import { createApp } from 'pixi-svelte';

import assets from './assets';

type Entry = (typeof assets)[keyof typeof assets];
const laterOf = (a: Entry) => ('later' in a ? (a.later as string) : null);
const srcOf = (key: string) => (assets[key as keyof typeof assets] as { src: string }).src;

/**
 * 12-08 (package QA: the first ~40 s of a slow load were a bare navy page). Every entry used to be `preload: true`,
 * and pixi-svelte's AssetsLoader draws nothing (the loading screen included) until every preload entry is in, so the
 * loading screen only appeared with the intro cards. Now only the loading screen's own art is `preload`: its plate,
 * the logo and the bar (about 0.9 MB). The rest loads behind the bar, which reads the real count
 * (stateApp.loadingProgress). Until then the page shows its own HTML splash (app.html).
 */
export const BOOT_KEYS = ['ypBgBase', 'ypBgBasePortrait', 'ypLogo', 'ypUiTrough', 'ypUiTroughFill'] as const;

/**
 * Art first drawn only in a FREE GAME / BONUS, its transitions or a big win: loaded right after the intro page is
 * up (afterArt.svelte.ts), not on the way to it, in the order it can first be needed: the feature plates, the
 * transition and FREE GAME pieces, the BONUS board, the big-win plates last. About 9.4 MB of the 45.9 MB start.
 */
export const AFTER_KEYS = [
	'ypBgFg', 'ypBgFgPortrait', 'ypBgBonus', 'ypBgBonusPortrait',
	'ypRocket', 'ypFirework', 'ypCoinFace', 'ypCoinEdge', 'ypConfetti',
	'ypBalloon1', 'ypBalloon2', 'ypBalloon3', 'ypBalloon4', 'ypBalloon5', 'ypBalloon6', 'ypBalloonPop',
	'ypSEAT', 'ypBOOTH', 'ypBOOTHClosed',
	'ypTowerF2', 'ypTowerF3', 'ypTowerF4', 'ypTowerF5', 'ypTowerF6', 'ypTowerF7', 'ypTowerF8',
	'ypSpillF2', 'ypSpillF3', 'ypSpillF4', 'ypSpillF5', 'ypSpillF6', 'ypSpillF7', 'ypSpillF8',
	'ypLitBonusL1', 'ypLitBonusL2', 'ypLitBonusL3', 'ypLitBonusD1', 'ypLitBonusD2', 'ypLitBonusD3',
	'ypLitBonusPL1', 'ypLitBonusPL2', 'ypLitBonusPL3', 'ypLitBonusPD1', 'ypLitBonusPD2', 'ypLitBonusPD3',
	'ypWinTier2', 'ypWinTier3', 'ypWinTier4', 'ypWinTier5',
] as const;
const after = new Set<string>(AFTER_KEYS);
const boot = new Set<string>(BOOT_KEYS);

/** what the loading screen loads: everything but the `later` parts (assets.ts) and the after-intro art */
const atStart = Object.fromEntries(
	Object.entries(assets)
		.filter(([key, a]) => laterOf(a) === null && !after.has(key))
		.map(([key, a]) => [key, { ...a, preload: boot.has(key) }]),
) as unknown as typeof assets;
/** the after-intro art, key -> url, in AFTER_KEYS order */
export const AFTER_ART: [string, string][] = AFTER_KEYS.map((key) => [key, srcOf(key)]);
/** the FREE GAME / BONUS-only parts, decoded as a feature opens (featureArt.svelte.ts) */
export const FEATURE_ART: Record<string, string> = Object.fromEntries(
	Object.entries(assets)
		.filter(([, a]) => laterOf(a) === 'feature')
		.map(([key, a]) => [key, (a as { src: string }).src]),
);

export const { stateApp } = createApp({ assets: atStart });
