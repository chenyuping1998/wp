/**
 * Occasional acts on the Blender backdrop's parts (2026-11-22).
 *
 * The baked loop (SceneLife.svelte) repeats every 8 s; these play on top of it,
 * each at its own random interval: a pigeon pecks or flaps, a statue turns its
 * head, a herb bundle swings. Data comes from design/qa_scene/build_scene_events.py
 * (sceneEvents.json: parts, pivot as uv on the part's quad, interval, length,
 * channels). Every channel is 0 at both ends of an act, so the baked pose is
 * untouched between acts.
 */
import data from './sceneEvents.json';

type Channel = { kind: 'swing' | 'hold' | 'pulse' | 'beats' | 'flicker'; amp: number; cycles?: number };
type Act = {
	parts: string[];
	pivot: { part: string; uv: [number, number] };
	every: [number, number];
	dur: number;
	delay?: number;
	channels: Partial<Record<'rot' | 'dx' | 'dy' | 'sx' | 'sy' | 'alpha' | 'reveal', Channel>>;
	/** acts sharing a group start together (a bird's flap and its hop) */
	group?: string;
};
export type SceneItem = { name: string; vertices: Float32Array; alpha: number };

// Round 25 (11-27): the room answers the big moments. sceneCue() starts every act that is not already
// playing, at once — the pigeons flap, the statues turn their heads, the bundles swing — with the
// room's light (boardKick.flashScene). The random schedule is untouched, so replays stay the same.
let cueSeq = 0;
export const sceneCue = () => {
	cueSeq += 1;
};

const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
const ease = (x: number) => {
	const u = clamp01(x);
	return u * u * u * (u * (u * 6 - 15) + 10);
};
const curve = (c: Channel, u: number): number => {
	if (u <= 0 || u >= 1) return 0;
	const n = c.cycles ?? 2;
	switch (c.kind) {
		case 'swing':
			// a push that rings out
			return c.amp * Math.sin(2 * Math.PI * n * u) * (1 - u) ** 1.6 * Math.min(1, u * 10);
		case 'hold': {
			const v = u < 0.25 ? ease(u / 0.25) : u < 0.7 ? 1 : 1 - ease((u - 0.7) / 0.3);
			return c.amp * v;
		}
		case 'pulse':
			return c.amp * Math.sin(Math.PI * u) ** 2;
		case 'beats':
			return c.amp * Math.max(0, Math.sin(Math.PI * n * u)) ** 2;
		case 'flicker':
			return c.amp * (Math.sin(Math.PI * n * 2 * u) > 0.2 ? 1 : 0) * (u < 0.92 ? 1 : 0);
	}
};

// small deterministic PRNG so the board looks the same in a replay recording
const rng = (seed: number) => () => {
	seed = (seed * 16807) % 2147483647;
	return seed / 2147483647;
};

export function createSceneEvents(scene: 'mg' | 'fg') {
	// JSON infers literal string kinds and tuple-less arrays; the generator owns the shape
	const acts = ((data.scenes as unknown as Record<string, Act[]>)[scene] ?? []) as Act[];
	const random = rng(scene === 'mg' ? 9187 : 4421);
	// one schedule per group (an ungrouped act is its own group)
	const keyOf = acts.map((a, i) => a.group ?? `#${i}`);
	const keys = [...new Set(keyOf)];
	const span = new Map(keys.map((k) => [k, acts.filter((_, i) => keyOf[i] === k)]));
	const next = new Map(keys.map((k) => [k, 2 + random() * span.get(k)![0].every[1]]));
	const start = new Map(keys.map((k) => [k, -1]));
	let seenCue = cueSeq;
	return (t: number, items: Map<string, SceneItem>) => {
		if (seenCue !== cueSeq) {
			seenCue = cueSeq;
			for (const k of keys) if (start.get(k)! < 0) start.set(k, t);
		}
		for (const k of keys) {
			const group = span.get(k)!;
			const dur = Math.max(...group.map((a) => (a.delay ?? 0) + a.dur));
			if (start.get(k)! < 0 && t >= next.get(k)!) start.set(k, t);
			if (start.get(k)! >= 0 && t - start.get(k)! >= dur) {
				start.set(k, -1);
				const e = group[0].every;
				next.set(k, t + e[0] + random() * (e[1] - e[0]));
			}
		}
		for (let i = 0; i < acts.length; i++) {
			const a = acts[i];
			const s0 = start.get(keyOf[i])!;
			if (s0 < 0) continue;
			const u = (t - s0 - (a.delay ?? 0)) / a.dur;
			if (u <= 0 || u >= 1) continue;
			const lead = items.get(a.pivot.part);
			if (!lead) continue;
			const v = lead.vertices;
			// pivot: bilinear on the quad (vertex order TL, TR, BL, BR)
			const [pu, pv] = a.pivot.uv;
			const px = v[0] * (1 - pu) * (1 - pv) + v[2] * pu * (1 - pv) + v[4] * (1 - pu) * pv + v[6] * pu * pv;
			const py = v[1] * (1 - pu) * (1 - pv) + v[3] * pu * (1 - pv) + v[5] * (1 - pu) * pv + v[7] * pu * pv;
			const ch = a.channels;
			const rot = ch.rot ? curve(ch.rot, u) : 0;
			const dx = ch.dx ? curve(ch.dx, u) : 0;
			const dy = ch.dy ? curve(ch.dy, u) : 0;
			const sx = 1 + (ch.sx ? curve(ch.sx, u) : 0);
			const sy = 1 + (ch.sy ? curve(ch.sy, u) : 0);
			const al = 1 + (ch.alpha ? curve(ch.alpha, u) : 0);
			// Closed eyelids can be completely transparent between their baked blinks.
			const reveal = ch.reveal ? curve(ch.reveal, u) : 0;
			const cos = Math.cos(rot);
			const sin = Math.sin(rot);
			for (const name of a.parts) {
				const item = items.get(name);
				if (!item) continue;
				const q = item.vertices;
				for (let j = 0; j < q.length; j += 2) {
					const x = (q[j] - px) * sx;
					const y = (q[j + 1] - py) * sy;
					q[j] = px + x * cos - y * sin + dx;
					q[j + 1] = py + x * sin + y * cos + dy;
				}
				item.alpha = clamp01(Math.max(item.alpha * al, reveal));
			}
		}
	};
}
