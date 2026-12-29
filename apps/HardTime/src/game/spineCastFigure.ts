import { MeshAttachment, Physics, RegionAttachment } from '@esotericsoftware/spine-core';
import { Container, Graphics, Mesh, MeshGeometry, type Texture } from 'pixi.js';
import { readCastSkeleton, type CastSpineJson } from './spineCastData';
import { CastDirector, type CastKind } from './castDirector';

type Part = {
  attachment: MeshAttachment | RegionAttachment; slotIndex: number; positions: Float32Array; mesh: Mesh;
  /** drawn instead of the slot's own picture while the eyes are shut (cast.blinkSwap) */
  closedEyes: boolean;
};

/**
 * Spine 4.3 cast renderer, isolated from the game's existing 4.2 symbol runtime
 * (Turf War's v6 renderer, 2026-11-12). Adds the blink: the eyelid slot is
 * drawn for 0.12 s every 3-6 s, outside Spine so it never disturbs the idle
 * clock or a reaction.
 *
 * v7 (2026-12-22, the two new inmates): a slot may hold several drawings and
 * swap between them mid-clip, or start empty. Every drawing gets its own mesh,
 * shown while its slot holds it — swapping the texture on one mesh would keep
 * the previous picture's atlas coordinates (Pixi 8.8 BatchableMesh compares
 * only the texture matrix' update id, equal for two frames of one atlas).
 * Textures are looked up by drawing name, then by slot name (v6: one drawing
 * per slot, named after it).
 */
export class SpineCastFigure {
  readonly view: Container;
  readonly figureBox: [number, number, number, number];
  readonly envelope: [number, number];
  readonly reach: Pick<CastSpineJson['cast'], 'top' | 'stance' | 'strikeTop'>;
  readonly skeleton: ReturnType<typeof readCastSkeleton>;
  readonly director: CastDirector;
  private lastMs: number | null = null;
  private readonly parts: Part[] = [];
  private readonly origin: [number, number];
  private readonly throwPoint: [number, number];
  private readonly flip: 1 | -1;
  private readonly blinkMesh: Mesh | null = null;
  private readonly blinkSlot: number = -1;
  private nextBlinkMs = 0;
  private blinkUntilMs = 0;
  private cutter: Graphics | null = null;
  private cutY: number | null = null;

  constructor(json: CastSpineJson, textures: Record<string, Texture>, label: string) {
    this.view = new Container({ label });
    this.figureBox = json.cast.figureBox;
    this.envelope = json.cast.envelope;
    this.reach = { top: json.cast.top, stance: json.cast.stance, strikeTop: json.cast.strikeTop };
    this.origin = json.cast.origin ?? [0, 0];
    this.canThrow = json.cast.throw !== undefined;
    this.throwPoint = json.cast.throw?.point ?? [0, 0];
    this.flip = json.cast.mirror ? -1 : 1;
    this.skeleton = readCastSkeleton(json);
    this.skeleton.setupPose();
    this.skeleton.updateWorldTransform(Physics.none);
    const drawings = this.skeleton.data.defaultSkin?.getAttachments() ?? [];
    const swap = json.cast.blinkSwap;
    for (const slot of this.skeleton.slots) {
      const slotIndex = slot.data.index;
      if (slot.data.name === swap?.slot) this.blinkSlot = slotIndex;
      const own = drawings.filter((d) => d.slotIndex === slotIndex);
      if (!own.length) throw new Error(`Missing cast attachment: ${slot.data.name}`);
      for (const { attachment } of own) {
        const texture = textures[attachment.name] ?? textures[slot.data.name];
        if (!texture) throw new Error(`Missing cast texture: ${slot.data.name}/${attachment.name}`);
        let geometry: MeshGeometry;
        let positions: Float32Array;
        if (attachment instanceof MeshAttachment) {
          positions = new Float32Array(attachment.worldVerticesLength);
          geometry = new MeshGeometry({ positions,
            uvs: new Float32Array(attachment.regionUVs), indices: new Uint32Array(attachment.triangles) });
        } else if (attachment instanceof RegionAttachment) {
          attachment.updateSequence();
          positions = new Float32Array(8);
          geometry = new MeshGeometry({ positions, uvs: new Float32Array(attachment.sequence.getUVs(0)),
            indices: new Uint32Array([0, 1, 2, 2, 3, 0]) });
        } else throw new Error(`Unsupported cast attachment: ${slot.data.name}/${attachment.name}`);
        const mesh = new Mesh({ geometry, texture });
        mesh.label = own.length > 1 ? `${label}-${slot.data.name}-${attachment.name}` : `${label}-${slot.data.name}`;
        this.view.addChild(mesh);
        this.parts.push({ attachment, slotIndex, positions, mesh,
          closedEyes: slot.data.name === swap?.slot && attachment.name === swap.closed });
        if (slot.data.name === json.cast.blink) {
          mesh.visible = false;
          this.blinkMesh = mesh;
        }
      }
    }
    this.director = new CastDirector(this.skeleton, json.cast);
    this.update(0);
    this.lastMs = null;
  }

  /** Draws nothing below this y of the drawing (portrait: the housing hides the
   *  middle of him, not the feet that stick out past its side); null = all of him. */
  cutBelow(y: number | null) {
    if (y === this.cutY) return;
    this.cutY = y;
    if (y === null) {
      this.view.mask = null;
      this.cutter?.destroy();
      this.cutter = null;
      return;
    }
    if (!this.cutter) {
      this.cutter = new Graphics();
      this.view.addChild(this.cutter);
      this.view.mask = this.cutter;
    }
    this.cutter.clear().rect(-4000, -4000, 9000, y + 4000).fill(0xffffff);
  }

  react(kind: CastKind, _atMs = performance.now(), speed = 1) {
    this.director.react(kind, speed);
  }

  readonly canThrow: boolean;

  /** Throws; resolves with the hand's canvas position the moment it lets go, or
   *  null when he is busy and the lines must go without him. */
  throwNow(speed: number, within: number): Promise<{ x: number; y: number } | null> {
    return new Promise((resolve) => {
      const [x, y] = this.throwPoint;
      if (!this.director.throwNow(speed, within, () => resolve(this.view.toGlobal({ x, y })))) resolve(null);
    });
  }

  update(timeMs: number) {
    const delta = this.lastMs === null ? 0 : Math.max(0, Math.min(0.1, (timeMs - this.lastMs) / 1000));
    this.lastMs = timeMs;
    this.director.step(delta);
    if (this.blinkMesh || this.blinkSlot >= 0) {
      if (timeMs >= this.nextBlinkMs) {
        if (this.nextBlinkMs > 0) this.blinkUntilMs = timeMs + 120;
        this.nextBlinkMs = timeMs + 3000 + Math.random() * 3000;
      }
      if (this.blinkMesh) this.blinkMesh.visible = timeMs < this.blinkUntilMs;
    }
    const [ox, oy] = this.origin;
    for (const { attachment, slotIndex, positions, mesh, closedEyes } of this.parts) {
      const slot = this.skeleton.slots[slotIndex];
      if (mesh !== this.blinkMesh) {
        const shut = slotIndex === this.blinkSlot && timeMs < this.blinkUntilMs;
        mesh.visible = closedEyes ? shut : !shut && slot.getAppliedPose().attachment === attachment;
        if (!mesh.visible) continue;
      }
      if (attachment instanceof RegionAttachment)
        attachment.computeWorldVertices(slot, attachment.getOffsets(slot.getAppliedPose()), positions, 0, 2);
      else attachment.computeWorldVertices(this.skeleton, slot, 0, positions.length, positions, 0, 2);
      // Spine y-up -> the drawing's canvas y-down coordinate space.
      for (let i = 0; i < positions.length; i += 2) {
        positions[i] = ox + this.flip * positions[i];
        positions[i + 1] = oy - positions[i + 1];
      }
      mesh.geometry.getBuffer('aPosition').update();
    }
  }

  destroy() {
    this.director.state.clearTracks();
    this.view.mask = null;
    for (const { mesh } of this.parts) mesh.geometry.destroy();
    this.view.removeFromParent();
    // Asset loader owns the shared textures; only release this instance's meshes.
    this.view.destroy({ children: true });
  }
}
