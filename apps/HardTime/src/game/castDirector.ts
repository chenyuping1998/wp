import { AnimationState, AnimationStateData, Physics, type Skeleton } from '@esotericsoftware/spine-core';
import type { CastSpineJson } from './spineCastData';
import type { CastReactionKind } from './castMotion';

/** Book-driven reactions plus the searchlight landing ('wild'), a light that
 *  paid nothing ('nearMiss') and the pick screen's entrance ('enter'). A rig
 *  without a clip for one of them simply does not answer it. */
export type CastKind = CastReactionKind | 'wild' | 'nearMiss' | 'enter';

/** the longest a throw waits for the reaction before it to end, seconds */
const THROW_SPARE = 0.12;

/**
 * Animation playback for the Spine cast, kept free of Pixi so the QA simulator
 * (design/cast_v6/sim.mjs) drives the exact same state machine the game does.
 *
 * Two layouts:
 * - `replace` (v5): a reaction replaces the idle on track 0, then the idle is
 *   queued again from its first frame.
 * - `overlay` (v6, Iron Jaw style): the idle runs on track 0 for the whole
 *   session on one clock and is never restarted; reactions and the occasional
 *   idle variation play on track 1 over it and cross-fade back into the idle's
 *   CURRENT phase.
 */
export class CastDirector {
  readonly state: AnimationState;
  private readonly meta: CastSpineJson['cast'];
  private readonly random: () => number;
  private loopsUntilVariant = 0;
  private lastIdleLoop = 0;
  private busyUntil = 0;
  private releaseAt = 0;
  private queued: { name: string; rate: number } | null = null;
  /** no idle variation starts while a round runs: the throw could not cut in */
  holdVariants = false;
  private cue: { at: number; fire: () => void } | null = null;
  private waiting: { at: number; go: () => void } | null = null;
  private clock = 0;
  private variantIndex = 0;
  private readonly skeleton: Skeleton;

  constructor(skeleton: Skeleton, meta: CastSpineJson['cast'], random: () => number = Math.random) {
    this.skeleton = skeleton;
    this.meta = meta;
    this.random = random;
    const stateData = new AnimationStateData(skeleton.data);
    stateData.defaultMix = meta.reactions ? 0.18 : 0.12;
    this.state = new AnimationState(stateData);
    skeleton.setupPose();
    skeleton.updateWorldTransform(Physics.none);
    const idle = meta.idle ?? 'idle';
    this.state.setAnimation(0, idle, true).timeScale = meta.speed?.[idle] ?? 1;
    this.scheduleVariant();
  }

  private get overlay() {
    return this.meta.layering === 'overlay';
  }

  private scheduleVariant() {
    const [lo, hi] = this.meta.variantEvery ?? [3, 5];
    this.loopsUntilVariant = lo + Math.floor(this.random() * (hi - lo + 1));
  }

  /** Plays `name` on the overlay track with the rig's own mix times (also used by QA). */
  overlayPlay(name: string, timeScale: number) {
    const mix = this.meta.mix ?? { in: 0.12, out: 0.22 };
    const track = this.state.getTrack(1);
    // A fresh overlay starting from nothing mixes in from the running idle.
    if (!track) this.state.setEmptyAnimation(1, 0);
    const entry = this.state.setAnimation(1, name, false);
    entry.timeScale = timeScale;
    entry.mixDuration = mix.in;
    // Spine starts this mix-out `mix.out` before the clip's end (track time).
    this.state.addEmptyAnimation(1, mix.out, 0);
    this.busyUntil = this.clock + entry.animation!.duration / timeScale;
    this.releaseAt = this.clock + Math.max(0, entry.animation!.duration - mix.out) / timeScale;
  }

  /**
   * The throw that starts the win lines. The thing leaves the hand within
   * `within` seconds: a reaction in its last THROW_SPARE seconds (the glance at
   * the searchlight that made this win) is let finish and the wind-up is sped
   * up by as much; after the release the clip runs at its own pace again.
   * Busier than that, nothing plays and the lines run without him — a win never
   * waits for a fidget to end. `onRelease` fires in the step that poses the
   * hand at the release.
   */
  throwNow(speed: number, within: number, onRelease: () => void): boolean {
    const clip = this.meta.throw;
    const late = Math.max(0, this.releaseAt - this.clock);
    if (!clip || !this.overlay || this.queued || this.waiting || late > THROW_SPARE) return false;
    const pace = speed * (this.meta.speed?.[clip.clip] ?? 1);
    const rate = Math.max(pace, clip.at / (within - late));
    const go = () => {
      this.overlayPlay(clip.clip, rate);
      this.cue = { at: this.clock + clip.at / rate, fire: () => {
        this.setPace(clip.clip, pace);
        onRelease();
      } };
    };
    if (late === 0) go();
    else this.waiting = { at: this.releaseAt, go };
    return true;
  }

  /** Changes how fast the overlay clip `name` plays from here on. */
  private setPace(name: string, timeScale: number) {
    const entry = this.state.getTrack(1);
    if (entry?.animation?.name !== name) return;
    entry.timeScale = timeScale;
    const left = entry.animation.duration - entry.trackTime;
    this.busyUntil = this.clock + Math.max(0, left) / timeScale;
    this.releaseAt = this.clock + Math.max(0, left - (this.meta.mix?.out ?? 0.22)) / timeScale;
  }

  react(kind: CastKind, speed = 1) {
    const timeScale = Number.isFinite(speed) && speed > 0 ? speed : 1;
    const name = this.meta.reactions?.[kind];
    if (!name) return;
    const rate = timeScale * (this.meta.speed?.[name] ?? 1);
    if (this.overlay) {
      // A reaction is never cut off mid-strike: while one is playing, the
      // next waits (only the latest is kept) and starts as the current one
      // eases out. Cutting in cross-faded a half-raised arm into a new
      // wind-up, poses no clip contains (Turf War 11-09).
      if (this.clock < this.releaseAt) {
        // one glance covers lights that land while he is still looking: queued,
        // the second would play on into the win it announced
        if (kind === 'wild') return;
        // v7: when the clip asked for is also an idle variation and is playing
        // already, it is the answer; queuing it would play it twice in a row.
        if (this.meta.variants?.includes(name) && this.state.getTrack(1)?.animation?.name === name) return;
        this.queued = { name, rate };
        return;
      }
      this.overlayPlay(name, rate);
      return;
    }
    const idle = this.meta.idle ?? 'idle';
    const entry = this.state.setAnimation(0, name, false);
    entry.timeScale = rate;
    entry.mixDuration = 0.15;
    const back = this.state.addAnimation(0, idle, true, 0);
    back.mixDuration = 0.35;
    back.timeScale = this.meta.speed?.[idle] ?? 1;
  }

  /** Advances by `delta` seconds and poses the skeleton (physics included). */
  step(delta: number) {
    this.clock += delta;
    if (this.waiting && this.clock >= this.waiting.at) {
      const { go } = this.waiting;
      this.waiting = null;
      go();
    }
    if (this.queued && this.clock >= this.releaseAt) {
      const { name, rate } = this.queued;
      this.queued = null;
      this.overlayPlay(name, rate);
    }
    this.state.update(delta);
    if (this.overlay && this.meta.variants?.length) {
      const idleTrack = this.state.getTrack(0);
      const loop = idleTrack ? Math.floor(idleTrack.trackTime / Math.max(1e-6, idleTrack.animationEnd)) : 0;
      if (loop !== this.lastIdleLoop) {
        this.lastIdleLoop = loop;
        if (--this.loopsUntilVariant <= 0 && !this.holdVariants && this.clock >= this.busyUntil) {
          const variants = this.meta.variants;
          const name = variants[this.variantIndex++ % variants.length];
          this.overlayPlay(name, this.meta.speed?.[name] ?? 1);
          this.scheduleVariant();
        }
      }
    }
    this.state.apply(this.skeleton);
    this.skeleton.update(delta);
    this.skeleton.updateWorldTransform(Physics.update);
    if (this.cue && this.clock >= this.cue.at) {
      const { fire } = this.cue;
      this.cue = null;
      fire();
    }
  }
}
