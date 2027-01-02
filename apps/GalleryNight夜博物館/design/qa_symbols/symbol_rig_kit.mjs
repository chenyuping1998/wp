// The small rig kit behind build_gallery_symbols.mjs (2026-12-25): bones and meshes given in the card's own pixels
// (512 x 512, y down), and clips given as plain functions of time.
//
//   Rig.bone      a bone at a point of the card, any world angle
//   Rig.mesh      one mesh made of islands: grids, strips along an axis and polygons, each island with its own bones;
//                 so a part that has to move alone (a dab of paint, a door leaf) is an island over the same picture,
//                 not another texture
//   Rig.clip      {bone: {rot, dx, dy, sx, sy, len, wid}} in screen terms (degrees clockwise, px, y down); sampled at
//                 60 fps and kept as the fewest bezier keys that stay on the curve
//
// Motion helpers: K (a curve through points that only stops where the movement turns), chase (a weight on a spring
// behind it: drag, overshoot, settling), trail (how far that weight hangs behind), hop, kick, pulse.
import { pathToFileURL } from 'node:url';
import { flowCurve, follow, keysOf } from '../qa_cast/flow_cast_v10.mjs';

const KIT = 'E:/stake/spine-generator/src/rig';
export const D = await import(pathToFileURL(`${KIT}/doc.ts`).href);

export const clamp01 = (x) => Math.max(0, Math.min(1, x));
export const smooth = (x) => { const u = clamp01(x); return u * u * (3 - 2 * u); };
/** 0 below a, 1 above b (either order) */
export const ramp = (x, a, b) => smooth((x - a) / (b - a));
const r2 = (v) => Math.round(v * 100) / 100;
const r5 = (v) => Math.round(v * 1e5) / 1e5;
const RAD = Math.PI / 180;
/** card px (y down) → skeleton units (y up, the card's centre at 0) */
const W = (x, y) => [x - 256, 256 - y];

// ── motion ───────────────────────────────────────────────────────────────────
/** a curve through [t, v] points */
export const K = (...pts) => flowCurve(pts);
/** f carried by a spring: `lag` seconds behind, `zeta` damping (under 1 swings past). On f exactly at T. */
export const chase = (f, T, lag, zeta) => { if (lag < 0.011) throw new Error(`chase: ${lag} s is too stiff for its 240 Hz steps, use late()`); return follow(f, T, lag, zeta, false, 0); };
/** f played `lag` s late, still arriving at T (a stiff thing twisted, not a loose one: chase cannot do under ~0.02 s) */
export const late = (f, T, lag) => (t) => f(Math.max(0, ((t - lag) * T) / (T - lag)));
/** k × (how far the follower hangs behind f): what a loose end does behind the thing it is tied to */
export const trail = (f, T, lag, zeta, k = 1) => { const g = chase(f, T, lag, zeta); return (t) => k * (g(t) - f(t)); };
/** a jump of height h between t0 and t1 (0 outside): a parabola, so it leaves and lands with speed */
export const hop = (t, t0, t1, h) => { if (t <= t0 || t >= t1) return 0; const u = (t - t0) / (t1 - t0); return 4 * h * u * (1 - u); };
/** a struck spring: starts at t0 with full speed, rings and dies; `fade` ends it at T */
export const kick = (t, t0, amp, hz, decay, T) => { if (t <= t0) return 0; const s = t - t0; return amp * Math.sin(2 * Math.PI * hz * s) * Math.exp(-decay * s) * (T ? smooth((T - t) / 0.12) : 1); };
/** up to 1 over `a` s from t0, down over `b` s ending at t1 */
export const pulse = (t, t0, t1, a = 0.05, b = a) => smooth((t - t0) / a) * smooth((t1 - t) / b);
/** a landing's squash: 1 at t0, gone after d */
export const dent = (t, t0, d) => (t < t0 - 0.02 || t > t0 + d ? 0 : t < t0 ? smooth((t - t0 + 0.02) / 0.02) : 1 - smooth((t - t0) / d));
export const sum = (...fs) => (t) => fs.reduce((s, f) => s + f(t), 0);
export const times = (k, f) => (t) => k * f(t);

// ── weights ──────────────────────────────────────────────────────────────────
/**
 * Extra bones over a base weighting: each region takes its share of a point first. A region is
 * { mask: (x, y) => 0..1, bones: [b] } or a chain { mask, along: (x, y) => 0..1, bones: [b1, b2] }.
 */
export const withRegions = (base, regions) => (x, y) => {
	const out = [];
	let left = 1;
	for (const r of regions) {
		const m = clamp01(r.mask(x, y)) * left;
		if (m <= 0.004) continue;
		if (!r.along) { out.push([r.bones[0], m]); left -= m; continue; }
		const n = r.bones.length, s = clamp01(r.along(x, y)) * n, i = Math.min(n - 1, Math.floor(s)), u = s - i;
		out.push([r.bones[i], m * u]);
		if (i > 0) { out.push([r.bones[i - 1], m * (1 - u)]); left -= m; } else left -= m * u; // the first link grows out of what carries it
	}
	if (left > 0.004) for (const [b, w] of base(x, y)) out.push([b, w * left]);
	return out;
};
/** an ellipse, 1 inside `core` of its radius, 0 outside it */
export const blob = (cx, cy, rx, ry, core = 0.5) => (x, y) => 1 - ramp(Math.hypot((x - cx) / rx, (y - cy) / ry), core, 1);

// ── the rig ──────────────────────────────────────────────────────────────────
export class Rig {
	constructor(name) {
		this.j = D.newSkeleton(name);
		this.j.skeleton = { ...this.j.skeleton, x: -256, y: -256, width: 512, height: 512, images: '../artBriefSymbols/' };
		this.rotOf = new Map([['root', 0]]);
		this.parentOf = new Map();
		this.sizes = {};
	}

	/** a bone at card point (x, y); `angle` is its world direction in degrees, y up (90 = pointing up the card) */
	bone(name, parent, x, y, angle = 0, length = 0, color) {
		const m = D.worldMatrices(this.j).get(parent);
		const [lx, ly] = D.apply(D.invert(m), ...W(x, y));
		D.addBone(this.j, { name, parent, x: r2(lx), y: r2(ly), rotation: r2(angle - this.rotOf.get(parent)), length: r2(length), ...(color ? { color } : {}) });
		this.rotOf.set(name, angle);
		this.parentOf.set(name, parent);
		return name;
	}

	slot(name, bone, { alpha = 1, rgb = 'ffffff', add = false } = {}) {
		const a = Math.round(alpha * 255).toString(16).padStart(2, '0');
		D.addSlot(this.j, { name, bone, ...(add ? { blend: 'additive' } : {}), ...(rgb + a !== 'ffffffff' ? { color: rgb + a } : {}) });
	}

	/** the whole 512 picture, still */
	picture(slot, bone, path, opt) {
		this.slot(slot, bone, opt);
		const m = D.worldMatrices(this.j).get(bone);
		const [x, y] = D.apply(D.invert(m), 0, 0);
		D.addRegion(this.j, { slot, name: path, path, x: r2(x), y: r2(y), rotation: r2(-this.rotOf.get(bone)), width: 512, height: 512 });
	}

	/** a small picture with its own size, centred on its bone */
	sprite(slot, bone, path, w, h, opt) {
		this.slot(slot, bone, opt);
		D.addRegion(this.j, { slot, name: slot, path, x: 0, y: 0, rotation: 0, width: w, height: h });
	}

	/**
	 * islands → one mesh attachment. An island is
	 *   { xs, ys, skip? }                     a grid of card px
	 *   { axis: {x, y, angle}, ss, ts }       a strip: s along the axis, t across it
	 *   { poly: [[x, y] ...], tri? }          a polygon (a fan from its first point unless told)
	 * with weights(x, y) or bone, and uv(x, y) → card px of the picture (default: itself), `size` of the picture.
	 */
	attach(islands, path, size = [512, 512]) {
		const names = D.bones(this.j).map((b) => b.name);
		const inv = new Map([...D.worldMatrices(this.j)].map(([n, m]) => [n, D.invert(m)]));
		const uvs = [], vertices = [], triangles = [];
		let base = 0, hullN = 0;
		islands.forEach((is, k) => {
			let pts = [], tris = [], hull = [];
			if (is.poly) {
				pts = is.poly;
				hull = pts.map((_, i) => i);
				if (is.tri) tris = is.tri;
				else for (let i = 1; i < pts.length - 1; i++) tris.push([0, i, i + 1]);
			} else {
				const A = is.axis, xs = is.xs ?? is.ss, ys = is.ys ?? is.ts;
				const put = A ? (s, t) => { const c = Math.cos(A.angle * RAD), q = Math.sin(A.angle * RAD); return [A.x + s * c - t * q, A.y + s * q + t * c]; } : (x, y) => [x, y];
				const nx = xs.length, ny = ys.length, at = (c, r) => r * nx + c;
				for (let r = 0; r < ny; r++) for (let c = 0; c < nx; c++) pts.push(put(xs[c], ys[r]));
				for (let r = 0; r < ny - 1; r++) for (let c = 0; c < nx - 1; c++) {
					if (is.skip?.((xs[c] + xs[c + 1]) / 2, (ys[r] + ys[r + 1]) / 2)) continue;
					tris.push([at(c, r), at(c, r + 1), at(c + 1, r)], [at(c + 1, r), at(c, r + 1), at(c + 1, r + 1)]);
				}
				for (let c = 0; c < nx; c++) hull.push(at(c, 0));
				for (let r = 1; r < ny; r++) hull.push(at(nx - 1, r));
				for (let c = nx - 2; c >= 0; c--) hull.push(at(c, ny - 1));
				for (let r = ny - 2; r >= 1; r--) hull.push(at(0, r));
			}
			// a point no triangle uses (inside a hole) is left out; the outline goes first
			const used = new Set(tris.flat());
			const order = [...hull.filter((i) => used.has(i)), ...pts.map((_, i) => i).filter((i) => used.has(i) && !hull.includes(i))];
			const to = new Map(order.map((g, i) => [g, base + i]));
			if (!k) hullN = hull.filter((i) => used.has(i)).length;
			for (const g of order) {
				const [x, y] = pts[g];
				const [u, v] = is.uv ? is.uv(x, y) : [x, y];
				uvs.push(r5(u / size[0]), r5(v / size[1]));
				let ws = is.bone ? [[is.bone, 1]] : is.weights(x, y);
				const by = new Map();
				for (const [b, w] of ws) by.set(b, (by.get(b) ?? 0) + w);
				ws = [...by].filter(([, w]) => w > 0.01);
				const total = ws.reduce((s, [, w]) => s + w, 0);
				if (!(total > 0)) throw new Error(`no weight at ${x},${y} of ${path}`);
				vertices.push(ws.length);
				for (const [b, w] of ws) {
					if (!inv.has(b)) throw new Error(`no bone ${b}`);
					const [lx, ly] = D.apply(inv.get(b), ...W(x, y));
					vertices.push(names.indexOf(b), r2(lx), r2(ly), Math.round((w / total) * 1e4) / 1e4);
				}
			}
			for (const t of tris) triangles.push(...t.map((i) => to.get(i)));
			base += order.length;
		});
		return { type: 'mesh', path, uvs, triangles, vertices, hull: hullN, width: size[0], height: size[1] };
	}

	mesh(slot, bone, path, islands, opt = {}) {
		this.slot(slot, bone, opt);
		const name = opt.name ?? path;
		this.j.skins[0].attachments[slot] = { [name]: this.attach(islands, path, opt.size) };
		this.j.slots.find((s) => s.name === slot).attachment = name;
	}

	/** the Blender form light over a mesh: additive twins of it */
	rims(slot, path) {
		const src = Object.values(this.j.skins[0].attachments[slot])[0];
		for (const [rim, color] of [['rimL', 'ffe2b84d'], ['rimR', 'c8dcff00']]) {
			D.addSlot(this.j, { name: rim, bone: this.j.slots.find((s) => s.name === slot).bone, blend: 'additive', color });
			// its own arrays: a bone added later renumbers every mesh's weights in place, once each
			this.j.skins[0].attachments[rim] = { [`${path}_${rim}`]: { ...structuredClone(src), path: `${path}_${rim}` } };
			this.j.slots.find((s) => s.name === rim).attachment = `${path}_${rim}`;
		}
	}

	/** bones: {bone: {rot, dx, dy, sx, sy, len, wid}}, slots: {slot: alpha(t) | {steps: [[t, alpha] ...]}} */
	clip(name, T, bones, slots = {}, FPS = 60) {
		const N = Math.round(T * FPS), ts = Array.from({ length: N + 1 }, (_, i) => (i / N) * T);
		const anim = { bones: {}, slots: {} };
		const add = (bone, ch, f, rest, tol, limit) => {
			const v = ts.map(f);
			if (v.some((x) => !Number.isFinite(x))) throw new Error(`${name} ${bone}.${ch} is not a number`);
			if (v.every((x) => Math.abs(x - rest) < tol)) return;
			// at rest at both ends, exactly: the still card takes over there
			const turns = limit ? Math.round((v[N] - rest) / limit) * limit : 0;
			if (Math.abs(v[0] - rest) > tol * 3) throw new Error(`${name} ${bone}.${ch} does not start at rest (${v[0]})`);
			if (Math.abs(v[N] - rest - turns) > tol * 3) throw new Error(`${name} ${bone}.${ch} does not end at rest (${v[N]})`);
			v[0] = rest; v[N] = rest + turns;
			(anim.bones[bone] ??= {})[ch] = keysOf(ts, v, tol, false);
		};
		for (const [bone, ch] of Object.entries(bones)) {
			if (!this.rotOf.has(bone)) throw new Error(`${name}: no bone ${bone}`);
			const p = this.rotOf.get(this.parentOf.get(bone)) * RAD, own = this.rotOf.get(bone);
			if (ch.rot) add(bone, 'rotate', (t) => -ch.rot(t), 0, 0.05, ch.turn ?? 360);
			if (ch.dx || ch.dy) {
				const dx = ch.dx ?? (() => 0), dy = ch.dy ?? (() => 0);
				add(bone, 'translatex', (t) => dx(t) * Math.cos(p) - dy(t) * Math.sin(p), 0, 0.1);
				add(bone, 'translatey', (t) => -dx(t) * Math.sin(p) - dy(t) * Math.cos(p), 0, 0.1);
			}
			const quarter = Math.abs(Math.sin(own * RAD)) > 0.7;
			if ((ch.sx || ch.sy) && Math.abs(Math.sin(2 * own * RAD)) > 0.05) throw new Error(`${name} ${bone}: sx/sy need a bone along the card; use len/wid`);
			const sx = ch.len ?? (quarter ? ch.sy : ch.sx), sy = ch.wid ?? (quarter ? ch.sx : ch.sy);
			if (sx) add(bone, 'scalex', sx, 1, 0.0012);
			if (sy) add(bone, 'scaley', sy, 1, 0.0012);
		}
		for (const [slot, f] of Object.entries(slots)) {
			const s = this.j.slots.find((q) => q.name === slot);
			if (!s) throw new Error(`${name}: no slot ${slot}`);
			const rest = s.color ? parseInt(s.color.slice(6, 8), 16) / 255 : 1;
			if (f.steps) { anim.slots[slot] = { alpha: f.steps.map(([t, a]) => ({ ...(t ? { time: r5(t) } : {}), value: a, curve: 'stepped' })) }; continue; }
			const v = ts.map((t) => clamp01(f(t)));
			if (v.every((x) => Math.abs(x - rest) < 0.004)) continue;
			if (Math.abs(v[0] - rest) > 0.02 || Math.abs(v[N] - rest) > 0.02) throw new Error(`${name} ${slot} alpha ${v[0]}…${v[N]}, rest ${rest}`);
			v[0] = v[N] = rest;
			anim.slots[slot] = { alpha: keysOf(ts, v, 0.006, false) };
		}
		// a clip is as long as its last key
		if (!Object.values(anim.bones).some((b) => Object.values(b).some((k) => Math.abs((k[k.length - 1].time ?? 0) - T) < 1e-3))) throw new Error(`${name}: nothing lasts to ${T}`);
		if (!Object.keys(anim.slots).length) delete anim.slots;
		this.j.animations[name] = anim;
	}
}
