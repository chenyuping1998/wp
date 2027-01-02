// One painted face per gunslinger, and every expression is that face moving (src/game/castFaces.ts). Plays the exported rigs
// at 60 fps with the game's own controller and fails on: another picture in the face slot, a point of the face or a lid that
// jumps, a fold in the skin, lids or lips that appear out of step with their own movement, a blink that does not shut the
// eye, or an expression the animations ask for that moves nothing.
import fs from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { FaceMotion } from '../src/game/castFaces.ts';
const core = await import(pathToFileURL('E:/stake/wp/node_modules/.pnpm/@esotericsoftware+spine-core@4.2.74/node_modules/@esotericsoftware/spine-core/dist/index.js').href);
const dir = fileURLToPath(new URL('../static/assets/spines/hostess', import.meta.url));
const MAX_STEP = { face: 3.8, lid_near: 4.5, lid_far: 4.5, lips: 4.5 }, MAX_FADE = { face: 0, lid_near: .9, lid_far: .9, lips: .68 }; // skeleton px / alpha, per 60th of a second
let bad = 0;
core.Skeleton.yDown = true; // match the Pixi runtime, including its flipped root
for (const who of ['scarlett', 'delilah']) {
	const name = `${who}Hostess`, atlas = new core.TextureAtlas(fs.readFileSync(`${dir}/${name}/${name}.atlas`, 'utf8'));
	for (const p of atlas.pages) p.setTexture({ setFilters() {}, setWraps() {}, getImage: () => ({ width: p.width, height: p.height }) });
	const data = new core.SkeletonJson(new core.AtlasAttachmentLoader(atlas)).readSkeletonData(fs.readFileSync(`${dir}/${name}/${name}.json`, 'utf8'));
	const sk = new core.Skeleton(data), st = new core.AnimationState(new core.AnimationStateData(data)), face = new FaceMotion(sk, who);
	const area = (p, a, b, c) => (p[b] - p[a]) * (p[c + 1] - p[a + 1]) - (p[b + 1] - p[a + 1]) * (p[c] - p[a]);
	const PARTS = ['face', 'lid_near', 'lid_far', 'lips'], PICTURE = { face: 'f_base' };
	const rows = Object.fromEntries(PARTS.map((n) => [n, { step: 0, fade: 0, folds: 0 }])), reach = {}, notes = new Set();
	let prev = null, rest = null, blinks = 0, wasShut = false;
	const shapes = () => PARTS.map((n) => {
		const s = sk.findSlot(n);
		if (s.attachment?.name !== (PICTURE[n] ?? n)) notes.add(`${n} shows ${s.attachment?.name}`);
		// in the head's own space, so only the face's own motion counts
		const w = new Float32Array(s.attachment.worldVerticesLength); s.attachment.computeWorldVertices(s, 0, w.length, w, 0, 2);
		const h = sk.findBone('head'), det = h.a * h.d - h.b * h.c;
		for (let i = 0; i < w.length; i += 2) { const x = w[i] - h.worldX, y = w[i + 1] - h.worldY; w[i] = (x * h.d - y * h.b) / det; w[i + 1] = (y * h.a - x * h.c) / det; }
		return { n, alpha: s.color.a, w, tri: s.attachment.triangles };
	});
	for (const [n, secs] of [['idle', 9], ['flirt', 2.8], ['glance', 2.8], ['toss', 2.7], ['win', 3], ['idle', .7], ['draw', .46], ['aim', .6], ['holster', .76], ['win', .35], ['draw', .4], ['ease', 1.9], ['raise', .8], ['bigwin', 4], ['lower', 1.2], ['cheer', 1.8], ['blow', 2], ['idle', 9]]) {
		st.setAnimation(0, n, ['idle', 'bigwin', 'aim'].includes(n)).mixDuration = .2;
		for (let f = 0; f < secs * 60; f++) {
			st.update(1 / 60); st.apply(sk); face.update(1 / 60, { open: n === 'cheer' || n === 'glance' ? Math.max(0, Math.sin(f / 5)) * .8 * Math.min(1, (secs * 60 - f) / 12) : 0, wide: f % 60 < 20 ? .6 : .1 }); sk.updateWorldTransform(core.Physics.update);
			const now = shapes(), mood = face.state.mood;
			if (!rest) rest = now[0].w;
			now.forEach((s, k) => {
				const r = rows[s.n], o = prev?.[k];
				if (o) {
					r.fade = Math.max(r.fade, Math.abs(s.alpha - o.alpha));
					if (s.alpha > .1 && o.alpha > .1) for (let i = 0; i < s.w.length; i += 2) r.step = Math.max(r.step, Math.hypot(s.w[i] - o.w[i], s.w[i + 1] - o.w[i + 1]));
				}
				// the lips close to nothing and a raised lid is rolled up: only the skin itself may not fold, and then only where
				// it is seen: an open mouth or a shut lid covers what it has pushed aside
				if (s.n === 'face') {
					const covers = now.slice(1).filter((q) => q.alpha > .9).map((q) => {
						const xs = q.w.filter((_, i) => i % 2 === 0), ys = q.w.filter((_, i) => i % 2);
						return [Math.min(...xs) - 3, Math.max(...xs) + 3, Math.min(...ys) - 3, Math.max(...ys) + 3];
					});
					const under = (i) => covers.some((b) => s.w[i] > b[0] && s.w[i] < b[1] && s.w[i + 1] > b[2] && s.w[i + 1] < b[3]);
					let c = 0; for (let i = 0; i < s.tri.length; i += 3) if (!under(s.tri[i] * 2) && area(s.w, s.tri[i] * 2, s.tri[i + 1] * 2, s.tri[i + 2] * 2) >= 0) c++;
					r.folds = Math.max(r.folds, c);
				}
			});
			let far = 0; for (let i = 0; i < rest.length; i += 2) far = Math.max(far, Math.hypot(now[0].w[i] - rest[i], now[0].w[i + 1] - rest[i + 1]));
			reach[mood] = Math.max(reach[mood] ?? 0, far);
			const closed = face.state.lid[1] >= 1 && now[1].alpha > .99 && now[2].alpha > .99;
			if (closed && !wasShut) blinks++;
			wasShut = closed; prev = now;
		}
	}
	for (const [n, r] of Object.entries(rows)) if (r.step > MAX_STEP[n] || r.fade > MAX_FADE[n] || r.folds) notes.add(`${n} step ${r.step.toFixed(1)} fade ${r.fade.toFixed(2)} folds ${r.folds}`);
	if (blinks < 3) notes.add(`only ${blinks} full blinks`);
	// a wrong Y axis puts every mark outside the face: nothing would move, and every limit above would pass
	for (const m of ['focus', 'joy', 'smile']) if (!(reach[m] > 1.2)) notes.add(`${m} moves ${reach[m]?.toFixed(2)}`);
	bad += notes.size;
	for (const note of notes) console.error(who, note);
	console.log(who, `blinks ${blinks} |`, Object.entries(rows).map(([k, r]) => `${k} ${r.step.toFixed(1)}px ${Math.round(r.fade * 100)}%`).join('  '), '|', Object.entries(reach).map(([k, v]) => `${k} ${v.toFixed(1)}`).join(' '));
}
console.log(bad ? 'cast faces: FAIL' : 'cast faces: one face, every change is a movement'); process.exit(bad ? 1 : 0);
