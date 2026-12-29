import {
  MeshAttachment, RegionAttachment, Skeleton, SkeletonJson, TextureRegion, type AttachmentLoader,
} from '@esotericsoftware/spine-core';

/** Cast textures are already separate Pixi textures, so an atlas is unnecessary.
 * Spine still owns the weighted meshes and all animation evaluation. */
export const castAttachmentLoader: AttachmentLoader = {
  newMeshAttachment: (_skin, _placeholder, name, _path, sequence) => {
    const region = new TextureRegion();
    region.u2 = region.v2 = 1;
    sequence.regions.fill(region);
    return new MeshAttachment(name, sequence);
  },
  // One cropped image per region. A unit region makes
  // Spine size the quad from the attachment's own width/height.
  newRegionAttachment: (_skin, _placeholder, name, _path, sequence) => {
    const region = new TextureRegion();
    region.u2 = region.v2 = 1;
    region.width = region.height = region.originalWidth = region.originalHeight = 1;
    sequence.regions.fill(region);
    return new RegionAttachment(name, sequence);
  },
  newBoundingBoxAttachment: () => { throw new Error('Cast has no bounding box attachments'); },
  newPathAttachment: () => { throw new Error('Cast has no path attachments'); },
  newPointAttachment: () => { throw new Error('Cast has no point attachments'); },
  newClippingAttachment: () => { throw new Error('Cast has no clipping attachments'); },
};

export type CastSpineJson = {
  skeleton: { spine: string };
  cast: {
    figureBox: [number, number, number, number];
    /** canvas position of skeleton (0,0); absent = canvas-space bones (v3) */
    origin?: [number, number];
    /** reaction -> animation name for full-body rigs (absent = additive v3 names) */
    reactions?: Record<string, string>;
    idle?: string;
    /** playback rate per animation (absent = 1) */
    speed?: Record<string, number>;
    envelope: [number, number];
    /** v7: highest point of any clip (figureBox measures him at rest) */
    top?: number;
    /** v7: left edge of the reach without his strike, and the strike's highest
     *  point beyond it (a punch leaves the space he otherwise needs) */
    stance?: number;
    strikeTop?: number;
    generator: string;
    /** 'overlay' (v6): idle never restarts; reactions play on track 1 over it */
    layering?: 'replace' | 'overlay';
    /** overlay cross-fade seconds into and out of a reaction */
    mix?: { in: number; out: number };
    /** idle variations played over the idle every few loops (overlay only) */
    variants?: string[];
    /** [min, max] idle loops between two variations */
    variantEvery?: [number, number];
    /** slot drawn only during a blink (eyelids over the open eyes) */
    blink?: string;
    /** v7: attachment drawn in place of `slot`'s setup one during a blink */
    blinkSwap?: { slot: string; closed: string };
    /** v7: drawn facing right; the figure is flipped so it faces the board */
    mirror?: boolean;
    /** the throw that starts the win lines (SPEC #15/#19): the clip, the second
     *  the thing leaves the hand, and where the hand is then (drawing px) */
    throw?: { clip: string; at: number; point: [number, number] };
  };
};

export function readCastSkeleton(json: CastSpineJson) {
  if (!json.skeleton.spine.startsWith('4.3.')) throw new Error('The cast rig requires Spine 4.3');
  const data = new SkeletonJson(castAttachmentLoader).readSkeletonData(json);
  return new Skeleton(data);
}
