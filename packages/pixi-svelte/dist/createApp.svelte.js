import * as PIXI from 'pixi.js';
import './bindGroupGuard';
export function createApp({ assets }) {
    const reset = () => {
        stateApp.loaded = false;
        stateApp.loadingProgress = 0;
        stateApp.assetsTotal = 0;
        stateApp.assetsDone = 0;
        stateApp.loadedAssets = {};
        stateApp.pixiApplication = undefined;
    };
    const stateApp = $state({
        reset,
        assets,
        loaded: false,
        loadingProgress: 0,
        /** how many assets there are, and how many have arrived (or were given up): 0 until AssetsLoader starts */
        assetsTotal: 0,
        assetsDone: 0,
        loadedAssets: {},
        pixiApplication: undefined,
    });
    return {
        stateApp,
    };
}
