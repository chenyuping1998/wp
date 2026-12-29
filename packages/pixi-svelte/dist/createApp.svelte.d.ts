import * as PIXI from 'pixi.js';
import type { LoadedAssets, Assets } from './types';
export declare function createApp({ assets }: {
    assets: Assets;
}): {
    stateApp: {
        reset: () => void;
        assets: Assets;
        loaded: boolean;
        loadingProgress: number;
        /** how many assets there are, and how many have arrived (or were given up): 0 until AssetsLoader starts */
        assetsTotal: number;
        assetsDone: number;
        loadedAssets: LoadedAssets;
        pixiApplication: PIXI.Application | undefined;
    };
};
export type App = ReturnType<typeof createApp>;
