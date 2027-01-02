// The drivers' faces must move from one expression to the next, never swap. Plays the exported rigs at 60 fps with the
// game's own controller (src/game/castFaces.ts) and reports, for every change the animations ask for: the furthest a
// point of the visible face travels in one frame, how much a new picture gains in one frame, and folded triangles.
import fs from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { FaceMotion } from '../src/game/castFaces.ts';
const core = await import(pathToFileURL('E:/stake/wp/node_modules/.pnpm/@esotericsoftware+spine-core@4.2.74/node_modules/@esotericsoftware/spine-core/dist/index.js').href);
const dir = fileURLToPath(new URL('../static/assets/spines/hostess', import.meta.url));
const MAX_STEP = 4, MAX_SHOW = 0.45; // skeleton px / share of the picture, per 60th of a second (lids are the quickest)
let bad = 0;
core.Skeleton.yDown = true; // match the Pixi runtime, including its flipped root
for (const [who, origin] of [['roxy', 520], ['jade', 500]]) {
	const name = `${who}Hostess`, atlas = new core.TextureAtlas(fs.readFileSync(`${dir}/${name}/${name}.atlas`, 'utf8'));
	for (const p of atlas.pages) p.setTexture({ setFilters() {}, setWraps() {}, getImage: () => ({ width: p.width, height: p.height }) });
	const data = new core.SkeletonJson(new core.AtlasAttachmentLoader(atlas)).readSkeletonData(fs.readFileSync(`${dir}/${name}/${name}.json`, 'utf8'));
	const sk = new core.Skeleton(data), st = new core.AnimationState(new core.AnimationStateData(data)), face = new FaceMotion(sk, who, origin, 0.75);
	const rows = {}, area = (p, a, b, c) => (p[b] - p[a]) * (p[c + 1] - p[a + 1]) - (p[b + 1] - p[a + 1]) * (p[c] - p[a]);
	let prev = {}, swaps = 0, last = 'base';
	const shapes = () => [sk.findSlot('face'), sk.findSlot('faceTop')].filter((s) => s.attachment).map((s) => {
		// in the head's own space, so only the face's own motion counts
		const w = new Float32Array(s.attachment.worldVerticesLength); s.attachment.computeWorldVertices(s, 0, w.length, w, 0, 2);
		const h = sk.findBone('head'), det = h.a * h.d - h.b * h.c;
		for (let i = 0; i < w.length; i += 2) { const x = w[i] - h.worldX, y = w[i + 1] - h.worldY; w[i] = (x * h.d - y * h.b) / det; w[i + 1] = (y * h.a - x * h.c) / det; }
		return { id: s.attachment.name, alpha: s.color.a, w, tri: s.attachment.triangles };
	});
	for (const [n, secs] of [['idle', 9], ['idle2', 8], ['win', 2.2], ['idle', .9], ['cast', 1.25], ['win', .35], ['cast', .3], ['bigIn', .7], ['bigwin', 5], ['bigOut', .8], ['idle', 3]]) {
		st.setAnimation(0, n, n === 'idle' || n === 'bigwin').mixDuration = .2;
		for (let f = 0; f < secs * 60; f++) {
			st.update(1 / 60); st.apply(sk); face.update(1 / 60, n === 'cast' && f < 33 ? 1 : .36*Math.max(0,Math.cos(f/56))**6); sk.updateWorldTransform(core.Physics.update);
			const key = `${face.from}>${face.to}`, r = (rows[key] ??= { step: 0, show: 0, folds: 0 }), now = shapes(), top = now[1]?.alpha ?? (face.p < 1 ? 0 : 1);
			if (face.p >= 1 && prev.p >= 1 && face.to !== last) swaps++;
			for (const s of now) {
				const o = prev.shapes?.find((q) => q.id === s.id);
				if (o) for (let i = 0; i < s.w.length; i += 2) r.step = Math.max(r.step, Math.hypot(s.w[i] - o.w[i], s.w[i + 1] - o.w[i + 1]));
				if (s === now[1] ? s.alpha > .1 : top < .9) {
					let k = 0; for (let i = 0; i < s.tri.length; i += 3) if (area(s.w, s.tri[i] * 2, s.tri[i + 1] * 2, s.tri[i + 2] * 2) >= 0) k++;
					r.folds = Math.max(r.folds, k);
				}
			}
			// how much of each picture is on screen, by picture: turning back half way swaps the slots, not the look
			const part = face.p < 1 ? { [face.from]: 1 - top, [face.to]: top } : { [face.to]: 1 };
			if (prev.part) for (const id of new Set([...Object.keys(part), ...Object.keys(prev.part)])) r.show = Math.max(r.show, Math.abs((part[id] ?? 0) - (prev.part[id] ?? 0)));
			prev = { part, shapes: now, key, p: face.p }; last = face.to;
		}
	}
	const wrong = Object.entries(rows).filter(([pair, r]) => {
		const blink = pair.split('>').every(id => ['base', 'half', 'closed'].includes(id));
		const maxShow = !blink ? .12 : MAX_SHOW;
		return r.step > MAX_STEP || r.show > maxShow || r.folds;
	});
	if (!rows['base>half'] || !rows['half>closed'] || rows['base>closed']) {
		console.error(who, 'must blink through the half-lid pose');
		bad++;
	}
	// A wrong Y axis puts every landmark outside the face. A static mesh
	// would pass an upper bound on movement, even with a visible cut.
	if (!rows['base>focus'] || rows['base>focus'].step < .25 || rows['half>closed']?.step < .25) {
		console.error(who, 'face displacement missing in Pixi coordinates');
		bad++;
	}
	bad += wrong.length + swaps;
	console.log(who, `swaps ${swaps} |`, Object.entries(rows).map(([k, r]) => `${k} ${r.step.toFixed(1)}px ${Math.round(r.show * 100)}%${r.folds ? ` FOLDS ${r.folds}` : ''}`).join('  '));
}
console.log(bad ? 'cast faces: FAIL' : 'cast faces: every change is a movement'); process.exit(bad ? 1 : 0);
