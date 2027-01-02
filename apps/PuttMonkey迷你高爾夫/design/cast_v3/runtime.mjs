// The game's own Spine runtime (spine-core 4.2, the one spine-pixi-v8 uses), loaded in node.
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url';

export const HERE = path.dirname(fileURLToPath(import.meta.url));
export const APP = path.resolve(HERE, '../..');
const fromPixiSvelte = createRequire(path.join(APP, '../../packages/pixi-svelte/package.json'));
const spinePixi = fs.realpathSync(path.dirname(fromPixiSvelte.resolve('@esotericsoftware/spine-pixi-v8')));
export const core = await import(pathToFileURL(createRequire(path.join(spinePixi, 'x.js')).resolve('@esotericsoftware/spine-core')).href);

export function parse(json, atlasText) {
	const size = atlasText.match(/size:\s*(\d+),\s*(\d+)/).slice(1).map(Number);
	const atlas = new core.TextureAtlas(atlasText);
	for (const p of atlas.pages) p.setTexture({ setFilters() {}, setWraps() {}, dispose() {}, getImage: () => ({ width: size[0], height: size[1] }) });
	return new core.SkeletonJson(new core.AtlasAttachmentLoader(atlas)).readSkeletonData(typeof json === 'string' ? JSON.parse(json) : structuredClone(json));
}

/** what is on screen: every visible mesh, back to front */
export function draws(sk) {
	const out = [];
	for (const slot of sk.drawOrder) {
		const att = slot.getAttachment();
		if (!att || !slot.bone.active || slot.color.a <= 0.002) continue;
		if (!(att instanceof core.MeshAttachment)) continue;
		const v = new Float32Array(att.worldVerticesLength);
		att.computeWorldVertices(slot, 0, att.worldVerticesLength, v, 0, 2);
		out.push({ name: att.name, a: slot.color.a, v });
	}
	return out;
}

/** write frames for render.py: [{label, draws}] */
export function writeFrames(file, frames, atlasPng, data, meta = {}) {
	const skin = data.defaultSkin;
	const meshes = {}, index = [];
	const chunks = [];
	let at = 0;
	for (const f of frames) {
		const row = [];
		for (const d of f.draws) {
			if (!meshes[d.name]) {
				let att = null;
				for (const m of skin.attachments) if (m) for (const k in m) if (k === d.name) att = m[k];
				meshes[d.name] = { uvs: Array.from(att.uvs), triangles: Array.from(att.triangles) };
			}
			row.push([d.name, d.a, at, d.v.length]);
			chunks.push(Buffer.from(d.v.buffer, d.v.byteOffset, d.v.byteLength));
			at += d.v.length;
		}
		index.push({ label: f.label ?? '', draws: row, ...(f.marks ? { marks: f.marks } : {}) });
	}
	fs.writeFileSync(file + '.bin', Buffer.concat(chunks));
	fs.writeFileSync(file + '.json', JSON.stringify({ atlas: atlasPng, meshes, frames: index, ...meta }));
}
