// Cast rig v10 (2026-12-25): joints that bend like a sleeve. Used by act_cast_v10.mjs.
//
//   arm_l_upper   the piece holds the shoulder, the sleeve and the bend down to mid forearm, but it was rigid on
//                 the upper arm: with the fist off the hip its shoulder flap swung out under the cape and the
//                 painted forearm stub stayed behind. Now one mesh over chest -> upper arm -> forearm.
//   arm_l_lower,  the same weights as the sleeve under them (their elbow ends fade in, fix_joints_v10.py), so the
//   arm_r_lower   two layers move as one
//   torso         the cape / armhole over each shoulder takes a share of that arm's turn: the shoulder rises with
//                 the arm instead of the arm sliding out from under a board
// The rim_* twins (Blender form light) share the new meshes.
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
export const core = await import(pathToFileURL(path.join(here, '../../src/vendor/spine-core-4.3.13/index.js')).href);
const unit = (s) => { const r = new core.TextureRegion(); r.u2 = r.v2 = 1; r.width = r.height = r.originalWidth = r.originalHeight = 1; s.regions.fill(r); };
export const loader = {
	newRegionAttachment: (_s, _p, name, _path, s) => { unit(s); return new core.RegionAttachment(name, s); },
	newMeshAttachment: (_s, _p, name, _path, s) => { unit(s); return new core.MeshAttachment(name, s); },
};
export const parse = (json) => new core.SkeletonJson(loader).readSkeletonData(json);

const clamp01 = (x) => Math.max(0, Math.min(1, x));
const smooth = (x) => { const u = clamp01(x); return u * u * (3 - 2 * u); };
const sub = (a, b) => [a[0] - b[0], a[1] - b[1]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1];
const len = (a) => Math.hypot(a[0], a[1]);
const norm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l]; };
const round = (v, k = 1e4) => Math.round(v * k) / k;

/** least squares: world (setup pose) -> uv, from any attachment's own vertices */
function worldToUv(w, uv) {
	const N = uv.length / 2, A = [[0, 0, 0], [0, 0, 0], [0, 0, 0]], bu = [0, 0, 0], bv = [0, 0, 0];
	for (let i = 0; i < N; i++) { const r = [w[2 * i], w[2 * i + 1], 1]; for (let a = 0; a < 3; a++) { for (let b = 0; b < 3; b++) A[a][b] += r[a] * r[b]; bu[a] += r[a] * uv[2 * i]; bv[a] += r[a] * uv[2 * i + 1]; } }
	const solve = (y) => { const m = A.map((r, i) => [...r, y[i]]); for (let i = 0; i < 3; i++) { let p = i; for (let k = i; k < 3; k++) if (Math.abs(m[k][i]) > Math.abs(m[p][i])) p = k; [m[i], m[p]] = [m[p], m[i]]; for (let k = 0; k < 3; k++) if (k !== i) { const f = m[k][i] / m[i][i]; for (let c = i; c < 4; c++) m[k][c] -= f * m[i][c]; } } return m.map((r, i) => r[3] / r[i]); };
	return [solve(bu), solve(bv)];
}

export function rerig(json) {
	const data = parse(json);
	const sk = new core.Skeleton(data);
	sk.setupPose();
	sk.updateWorldTransform(core.Physics.none);
	const W = (name) => { const p = sk.findBone(name).appliedPose; return [p.worldX, p.worldY]; };
	const local = (name, p) => { const b = sk.findBone(name).appliedPose, dx = p[0] - b.worldX, dy = p[1] - b.worldY, det = b.a * b.d - b.b * b.c; return [(dx * b.d - dy * b.b) / det, (dy * b.a - dx * b.c) / det]; };
	const boneIndex = Object.fromEntries(json.bones.map((b, i) => [b.name, i]));
	const skin = json.skins.find((s) => s.name === 'default') ?? json.skins[0];

	/** slot's current drawing: uv -> world, plus its v9 weights sampled at a uv (regular grid meshes) */
	const drawing = (slotName, attName) => {
		const slot = sk.slots.find((s) => s.data.name === slotName);
		const att = sk.getAttachment(slot.data.index, attName);
		const w = new Float32Array(att.worldVerticesLength);
		att.computeWorldVertices(sk, slot, 0, w.length, w, 0, 2);
		const uv = Array.from(att.regionUVs);
		const [cu, cv] = worldToUv(w, uv);
		const det = cu[0] * cv[1] - cu[1] * cv[0];
		const toWorld = (u, v) => { const a = u - cu[2], b = v - cv[2]; return [(a * cv[1] - b * cu[1]) / det, (b * cu[0] - a * cv[0]) / det]; };
		return { toWorld, uv };
	};
	/** v9 weights of a mesh at any uv, bilinear over its regular grid */
	const oldWeights = (slotName, attName) => {
		const m = skin.attachments[slotName][attName];
		const n = m.uvs.length / 2;
		const verts = [];
		let k = 0;
		for (let i = 0; i < n; i++) { const c = m.vertices[k++]; const o = {}; for (let j = 0; j < c; j++) { const [bi, , , wt] = m.vertices.slice(k, k + 4); k += 4; o[json.bones[bi].name] = (o[json.bones[bi].name] ?? 0) + wt; } verts.push({ u: m.uvs[2 * i], v: m.uvs[2 * i + 1], o }); }
		return (u, v) => {
			// inverse-distance over the four nearest: the grid is regular, this is close to bilinear and cannot miss
			const near = verts.map((q) => ({ q, d: Math.hypot(q.u - u, q.v - v) })).sort((a, b) => a.d - b.d).slice(0, 4);
			const out = {}; let sum = 0;
			for (const { q, d } of near) { const g = 1 / (d * d + 1e-6); sum += g; for (const [b, wt] of Object.entries(q.o)) out[b] = (out[b] ?? 0) + wt * g; }
			for (const b of Object.keys(out)) out[b] /= sum;
			return out;
		};
	};

	const remesh = (slotName, cols, rows, weightsAt) => {
		for (const [attName, old] of Object.entries(skin.attachments[slotName] ?? {})) {
			const { toWorld } = drawing(slotName, attName);
			const uvs = [], vertices = [], triangles = [];
			for (let r = 0; r <= rows; r++) for (let c = 0; c <= cols; c++) {
				const u = c / cols, v = r / rows, p = toWorld(u, v);
				const w = Object.entries(weightsAt(p, u, v)).filter(([, x]) => x > 0.004).sort((a, b) => b[1] - a[1]).slice(0, 4);
				const total = w.reduce((s, [, x]) => s + x, 0);
				uvs.push(round(u, 1e5), round(v, 1e5));
				vertices.push(w.length);
				for (const [b, x] of w) { const l = local(b, p); vertices.push(boneIndex[b], round(l[0]), round(l[1]), round(x / total, 1e5)); }
			}
			const id = (c, r) => r * (cols + 1) + c;
			for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) triangles.push(id(c, r), id(c + 1, r), id(c, r + 1), id(c + 1, r), id(c + 1, r + 1), id(c, r + 1));
			const mesh = { type: 'mesh', uvs, triangles, vertices, hull: 2 * (cols + rows), width: old.width, height: old.height };
			if (old.path) mesh.path = old.path;
			skin.attachments[slotName][attName] = mesh;
			const twin = skin.attachments[`rim_${slotName}`]?.[`rim_${attName}`];
			if (twin) skin.attachments[`rim_${slotName}`][`rim_${attName}`] = { ...mesh, path: twin.path, width: twin.width, height: twin.height };
		}
	};

	// ── the arms: one weight field per arm, shared by its two pieces ─────────────
	const arm = (side) => {
		const S = W(`upperArm${side}`), E = W(`foreArm${side}`), H = W(`hand${side}`);
		const up = norm(sub(E, S)), n = norm(sub(norm(sub(H, E)), norm(sub(S, E))));
		const fore = norm(sub(H, E)), foreLen = len(sub(H, E));
		return (p, { chest = true, soft = 24 } = {}) => {
			const along = dot(sub(p, S), up);
			const fromElbow = sub(p, E);
			const b = dot(fromElbow, n), spread = soft + 0.18 * len(fromElbow);
			const wf = smooth((b + spread) / (2 * spread));
			const wc = chest ? smooth((34 - along) / 74) * (1 - wf) : 0;
			const s = dot(fromElbow, fore);
			const wh = 0.45 * smooth((s - (foreLen - 26)) / 40) * wf;
			return { chest: wc, [`upperArm${side}`]: Math.max(0, 1 - wf - wc), [`foreArm${side}`]: wf - wh, [`hand${side}`]: wh };
		};
	};
	const back = arm('B'), front = arm('F');
	remesh('arm_l_upper', 9, 9, (p) => { const w = back(p); w.foreArmB += w.handB; w.handB = 0; return w; });
	remesh('arm_l_lower', 6, 7, (p) => back(p, { chest: false }));
	remesh('arm_r_lower', 4, 8, (p) => front(p, { chest: false, soft: 18 }));

	// ── the shoulders of the torso ───────────────────────────────────────────────
	const who = json.skeleton.hash;
	// where the cloth over the shoulder is, relative to the arm's pivot (world units), its radius and its share
	const CAPE = who === 'alchemist'
		? { B: { at: [-52, 2], r: 128, k: 0.3 }, F: { at: [44, 6], r: 104, k: 0.26 } }
		: { B: { at: [-6, -4], r: 74, k: 0.2 }, F: { at: [10, 2], r: 70, k: 0.1 } };
	const was = oldWeights('torso', 'torso');
	remesh('torso', 10, 9, (p, u, v) => {
		const w = { ...was(u, v) };
		for (const side of ['B', 'F']) {
			const c = CAPE[side], S = W(`upperArm${side}`);
			const d = len(sub(p, [S[0] + c.at[0], S[1] + c.at[1]]));
			const share = c.k * smooth(1.15 * (1 - d / c.r));
			if (share <= 0) continue;
			for (const b of Object.keys(w)) w[b] *= 1 - share;
			w[`upperArm${side}`] = (w[`upperArm${side}`] ?? 0) + share;
		}
		return w;
	});
	return json;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
	const fs = await import('node:fs');
	const [src, dst] = process.argv.slice(2);
	const j = rerig(JSON.parse(fs.readFileSync(src, 'utf8')));
	fs.writeFileSync(dst, JSON.stringify(j));
	parse(j);
	console.log(dst, 'ok');
}
