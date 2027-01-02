// The game's own Spine 4.2 runtime for the design tools: posing, drawing frames to a PNG, and finding broken triangles.
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import zlib from 'zlib';
import { fileURLToPath, pathToFileURL } from 'url';

export const HERE = path.dirname(fileURLToPath(import.meta.url));
export const APP = path.resolve(HERE, '../..');
const fromPixiSvelte = createRequire(path.join(APP, '../../packages/pixi-svelte/package.json'));
const spinePixi = fs.realpathSync(path.dirname(fromPixiSvelte.resolve('@esotericsoftware/spine-pixi-v8')));
export const core = await import(pathToFileURL(createRequire(path.join(spinePixi, 'x.js')).resolve('@esotericsoftware/spine-core')).href);

export const dirOf = (cast) => path.join(APP, 'design/source/saucer/cast_v2', cast);

export function parse(json, atlasText) {
	const size = atlasText.match(/size:(\d+),(\d+)/).slice(1).map(Number);
	const atlas = new core.TextureAtlas(atlasText);
	for (const p of atlas.pages) p.setTexture({ setFilters() {}, setWraps() {}, dispose() {}, getImage: () => ({ width: size[0], height: size[1] }) });
	return new core.SkeletonJson(new core.AtlasAttachmentLoader(atlas)).readSkeletonData(json);
}

/** what is drawn, in order: triangles in skeleton space */
export function draws(sk) {
	const out = [];
	for (const slot of sk.drawOrder) {
		const att = slot.getAttachment();
		if (!att || slot.color.a <= 0.003) continue;
		if (att instanceof core.RegionAttachment) {
			const v = new Float32Array(8);
			att.computeWorldVertices(slot, v, 0, 2);
			out.push({ slot: slot.data.name, att: att.name, a: slot.color.a, xy: v, uv: att.uvs, tri: [0, 1, 2, 2, 3, 0] });
		} else if (att instanceof core.MeshAttachment) {
			const v = new Float32Array(att.worldVerticesLength);
			att.computeWorldVertices(slot, 0, att.worldVerticesLength, v, 0, 2);
			out.push({ slot: slot.data.name, att: att.name, a: slot.color.a, xy: v, uv: att.uvs, tri: att.triangles });
		}
	}
	return out;
}

/** plays clips the way the game does: clip on track 0, `flutter` on track 1, physics on, 60 fps */
export class Player {
	constructor(data) {
		this.data = data;
		this.sk = new core.Skeleton(data);
		this.st = new core.AnimationState(new core.AnimationStateData(data));
		this.sk.setToSetupPose();
		if (data.findAnimation('flutter')) this.st.setAnimation(1, 'flutter', true);
	}
	play(name, loop = false, mix = 0) {
		const e = this.st.setAnimation(0, name, loop);
		e.mixDuration = mix;
		return e;
	}
	step(dt) {
		this.st.update(dt);
		this.sk.update(dt);
		this.st.apply(this.sk);
		this.sk.updateWorldTransform(core.Physics.update);
	}
}

// ── png ──────────────────────────────────────────────────────────────────────
export function readPng(file) {
	const b = fs.readFileSync(file);
	let p = 8, w = 0, h = 0, type = 6;
	const idat = [];
	while (p < b.length) {
		const n = b.readUInt32BE(p), t = b.toString('latin1', p + 4, p + 8);
		if (t === 'IHDR') { w = b.readUInt32BE(p + 8); h = b.readUInt32BE(p + 12); type = b[p + 17]; }
		if (t === 'IDAT') idat.push(b.subarray(p + 8, p + 8 + n));
		p += 12 + n;
	}
	if (type !== 6) throw new Error('rgba png expected');
	const raw = zlib.inflateSync(Buffer.concat(idat)), S = w * 4, out = new Uint8Array(S * h);
	for (let y = 0; y < h; y++) {
		const f = raw[y * (S + 1)];
		for (let x = 0; x < S; x++) {
			const v = raw[y * (S + 1) + 1 + x], A = x >= 4 ? out[y * S + x - 4] : 0, B = y ? out[(y - 1) * S + x] : 0, C = x >= 4 && y ? out[(y - 1) * S + x - 4] : 0;
			let q = 0;
			if (f === 1) q = A; else if (f === 2) q = B; else if (f === 3) q = (A + B) >> 1;
			else if (f === 4) { const e = A + B - C, a = Math.abs(e - A), bb = Math.abs(e - B), c = Math.abs(e - C); q = a <= bb && a <= c ? A : bb <= c ? B : C; }
			out[y * S + x] = v + q;
		}
	}
	return { w, h, px: out };
}
const crcT = new Int32Array(256).map((_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n; });
export function writePng(file, w, h, rgb) {
	const raw = Buffer.alloc((w * 3 + 1) * h);
	for (let y = 0; y < h; y++) Buffer.from(rgb.buffer, rgb.byteOffset + y * w * 3, w * 3).copy(raw, y * (w * 3 + 1) + 1);
	const chunk = (t, d) => { const o = Buffer.alloc(12 + d.length); o.writeUInt32BE(d.length, 0); o.write(t, 4, 'latin1'); d.copy(o, 8); let c = -1; for (let i = 4; i < 8 + d.length; i++) c = crcT[(c ^ o[i]) & 255] ^ (c >>> 8); o.writeUInt32BE((c ^ -1) >>> 0, 8 + d.length); return o; };
	const ih = Buffer.alloc(13); ih.writeUInt32BE(w, 0); ih.writeUInt32BE(h, 4); ih[8] = 8; ih[9] = 2;
	fs.writeFileSync(file, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ih), chunk('IDAT', zlib.deflateSync(raw, { level: 4 })), chunk('IEND', Buffer.alloc(0))]));
}

/** frames -> one contact sheet. view: [x0, y0, x1, y1] in skeleton units; scale: px per unit (drawn at 2x and halved) */
export function sheet(file, frames, page, { view = [-420, -40, 420, 1010], scale = 0.42, cols = 8, ss = 2 } = {}) {
	const W = Math.round((view[2] - view[0]) * scale), H = Math.round((view[3] - view[1]) * scale), k = scale * ss, w = W * ss, h = H * ss;
	const rows = Math.ceil(frames.length / cols), SW = W * cols, out = new Uint8Array(SW * H * rows * 3);
	frames.forEach((f, n) => {
		const buf = new Float32Array(w * h * 3);
		for (let i = 0; i < w * h; i++) { buf[i * 3] = 78; buf[i * 3 + 1] = 132; buf[i * 3 + 2] = 170; }
		const gy = Math.round((view[3] - 0) * k);
		for (let x = 0; x < w; x++) for (let y = gy; y < Math.min(h, gy + 2); y++) buf[(y * w + x) * 3] = 30;
		for (const d of f.draws) for (let t = 0; t < d.tri.length; t += 3) {
			const X = [], Y = [], U = [], V = [];
			for (let j = 0; j < 3; j++) { const i = d.tri[t + j]; X.push((d.xy[i * 2] - view[0]) * k); Y.push((view[3] - d.xy[i * 2 + 1]) * k); U.push(d.uv[i * 2] * page.w - 0.5); V.push(d.uv[i * 2 + 1] * page.h - 0.5); }
			const det = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2]);
			if (Math.abs(det) < 1e-9) continue;
			const x0 = Math.max(0, Math.floor(Math.min(...X) - 0.5)), x1 = Math.min(w - 1, Math.ceil(Math.max(...X) - 0.5)), y0 = Math.max(0, Math.floor(Math.min(...Y) - 0.5)), y1 = Math.min(h - 1, Math.ceil(Math.max(...Y) - 0.5));
			for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
				const px = x + 0.5, py = y + 0.5;
				const a = ((Y[1] - Y[2]) * (px - X[2]) + (X[2] - X[1]) * (py - Y[2])) / det, b = ((Y[2] - Y[0]) * (px - X[2]) + (X[0] - X[2]) * (py - Y[2])) / det, c = 1 - a - b;
				// the top-left rule, near enough: a shared edge is drawn once
				if (a < 0 || b < 0 || c < 0 || (a === 0 && det > 0)) continue;
				const u = a * U[0] + b * U[1] + c * U[2], v = a * V[0] + b * V[1] + c * V[2];
				const ui = Math.max(0, Math.min(page.w - 2, Math.floor(u))), vi = Math.max(0, Math.min(page.h - 2, Math.floor(v))), fu = u - ui, fv = v - vi;
				const o = (vi * page.w + ui) * 4, r = page.w * 4, w0 = (1 - fu) * (1 - fv), w1 = fu * (1 - fv), w2 = (1 - fu) * fv, w3 = fu * fv, P = page.px;
				const al = ((P[o + 3] * w0 + P[o + 7] * w1 + P[o + r + 3] * w2 + P[o + r + 7] * w3) / 255) * d.a;
				if (al < 0.004) continue;
				const q = (y * w + x) * 3;
				for (let ch = 0; ch < 3; ch++) { const s = P[o + ch] * w0 + P[o + 4 + ch] * w1 + P[o + r + ch] * w2 + P[o + r + 4 + ch] * w3; buf[q + ch] += (s - buf[q + ch]) * al; }
			}
		}
		const cx = (n % cols) * W, cy = Math.floor(n / cols) * H;
		for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) for (let ch = 0; ch < 3; ch++) {
			let s = 0;
			for (let j = 0; j < ss; j++) for (let i = 0; i < ss; i++) s += buf[((y * ss + j) * w + x * ss + i) * 3 + ch];
			out[((cy + y) * SW + cx + x) * 3 + ch] = x === 0 || y === 0 ? 20 : s / (ss * ss);
		}
	});
	writePng(file, SW, H * rows, out);
	return [SW, H * rows];
}
