import * as PIXI from 'pixi.js';
type Options = {
    releaseUploadedImages: boolean;
    maxResolution: number;
};
export declare const setTextureMemory: (next: Partial<Options>) => Options;
export declare const textureMemoryOptions: () => Readonly<Options>;
export declare const isReleased: (source: PIXI.TextureSource) => boolean;
export declare const releasedStats: () => {
    count: number;
    megabytes: number;
};
/** Decode a released image again from its URL. upload: also send it to the GPU (needed after a context loss). */
export declare function rehydrate(source: PIXI.TextureSource, { upload, holdFrames }?: {
    upload?: boolean;
    holdFrames?: number;
}): Promise<boolean>;
export declare function startTextureMemory(app: PIXI.Application): void;
export {};
