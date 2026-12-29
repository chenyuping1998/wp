/**
 * Which drawing an arm shows, and how long a change of clip is blended (Ahoy Sweetheart's Spine cast, 2026-12-29).
 *
 * An arm is several paintings, each made for one bend. Inside a clip the paintings change at the bend half-way between two of them; a clip that is
 * cut into another one blends the BONES from the old pose to the new, so the painting has to follow the bones there too, not the new clip's clock
 * (its first painting would sit on the old clip's bend). `dress` picks, every frame, the painting made for the bend nearest to the one on show: the
 * rule the clips themselves were built with, so no interruption can show an arm further from its painting than a clip does.
 * Used by the game (castSpine43.ts) and by the offline player the rig is checked with (art/2026-12-28-spine-cast/<who>/tools/eval_rig.mjs).
 */
/** or: drawings a clip may show in a slot in place of this pose's own (the captain's saluting hand on the arm that also holds the cap) */
export interface LimbPose { th: number; fold: number; early: number; on: (string | null)[]; or?: string[] }
/** side 1: the arm on the screen's right as painted; th = upper arm from straight down, outward +; fold = how far the elbow is closed (degrees) */
export interface Limb { side: 1 | -1; upper: string; fore: string; slots: string[]; poses: LimbPose[] }
/** clips: [th, fold] of every limb, flattened, per 1/60 s */
export interface CastPoses { fps: number; limit: [number, number]; hold?: number; limbs: Limb[]; clips: Record<string, number[][]> }

interface PoseLike { attachment: unknown; getWorldRotationX?: () => number }
interface SkeletonLike { scaleX: number; findBone(name: string): { getAppliedPose(): { getWorldRotationX(): number } } | null; findSlot(name: string): { getAppliedPose(): PoseLike } | null; getAttachment(slot: string, name: string): unknown }

const mod = (v: number) => ((v % 360) + 360) % 360;
const wrap = (v: number) => mod(v + 180) - 180;

/** as painted: a mirrored figure (the captain faces the board with scaleX -1) turns every angle the other way, and would be given the wrong paintings */
export const armAngles = (skeleton: SkeletonLike, poses: CastPoses) =>
	poses.limbs.flatMap((limb) => {
		const at = (bone: string) => skeleton.findBone(bone)!.getAppliedPose().getWorldRotationX() + 90;
		const side = skeleton.scaleX < 0 ? -limb.side : limb.side;
		const th = wrap(side * at(limb.upper));
		return [th, mod(th - side * at(limb.fore))];
	});

/**
 * How much nearer another painting has to be before it takes over (1 = the furthest a painting may stand from its bend). Without it an arm called back
 * just as it reached the half-way bend showed the next painting for 2 frames (a spin pressed 0.25 s into the idle's little act).
 * A rig may ask for more (limbs.json `hold`: the captain's stiff sleeves stand further from their bend than a mesh does).
 */
const HOLD = 0.12;

/** `shown`: the pose every limb had in the frame before, kept by the caller; updated here */
export const dress = (skeleton: SkeletonLike, poses: CastPoses, shown: (LimbPose | undefined)[] = [], angles = armAngles(skeleton, poses)) => {
	poses.limbs.forEach((limb, l) => {
		const cost = (p: LimbPose) => Math.max(Math.abs(wrap(angles[2 * l] - p.th)) / poses.limit[0], Math.abs(wrap(angles[2 * l + 1] - p.fold)) / poses.limit[1]) * p.early;
		const nearest = limb.poses.reduce((m, p) => (cost(p) < cost(m) - 1e-9 ? p : m));
		const last = shown[l];
		const best = last && cost(last) < Math.min(poses.hold ? 1.05 : 0.95, cost(nearest) + (poses.hold ?? HOLD)) ? last : nearest;
		shown[l] = best;
		limb.slots.forEach((slot, i) => {
			const name = best.on[i];
			const pose = skeleton.findSlot(slot)!.getAppliedPose();
			if (best.or?.includes((pose.attachment as { name?: string } | null)?.name ?? '')) return;
			pose.attachment = name ? skeleton.getAttachment(slot, name) : null;
		});
	});
	return angles;
};

const angleGap = (a: number[], b: number[]) => a.reduce((m, v, i) => Math.max(m, Math.abs(wrap(v - b[i]))), 0);
const frameOf = (poses: CastPoses, clip: string, at: number) => {
	const c = poses.clips[clip];
	return c[Math.min(c.length - 1, Math.max(0, Math.round(at * poses.fps)))];
};
/** seconds to blend from the arms' present angles into `clip` at `from`: 0.16 for a small change, longer the further an arm has to travel */
export const blendTime = (poses: CastPoses, angles: number[], clip: string, from = 0) => Math.min(0.34, Math.max(0.16, angleGap(angles, frameOf(poses, clip, from + 0.1)) / 400));
/** the moment of `clip` (between `a` and `b` s) at which the arms stand nearest to `angles`: a clip taken over part-way, a raise turned round */
export const nearestTime = (poses: CastPoses, angles: number[], clip: string, a = 0, b = Infinity) => {
	const c = poses.clips[clip];
	let best = Math.round(a * poses.fps);
	for (let i = best; i < c.length && i <= b * poses.fps; i++) if (angleGap(angles, c[i]) < angleGap(angles, c[best])) best = i;
	return best / poses.fps;
};
