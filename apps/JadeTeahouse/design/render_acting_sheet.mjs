// Contact sheet of acting-library moves (2026-11-23): each row one move, columns evenly through it, so a move's
// poses can be looked at offline before it ships. Not part of the build.
//
//   node design/render_acting_sheet.mjs <out.png> <cast: sushiMaster|sushiApprentice> <move> [move ...]
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';

process.env.CAST_MOTION_LIB = '1';
const { loadCast, renderSkeleton, core } = await import('./check_cast_motion.mjs');

const [out, cast, ...moves] = process.argv.slice(2);
const { PNG } = createRequire(path.join('E:/stake/tools/gen', 'noop.js'))('pngjs');
const { data, page } = loadCast(cast);
const COLS = 6, W = 420, H = 520, ox = 230, oy = 500, SCALE = 0.5;
const sheet = new PNG({ width: W * COLS, height: H * moves.length });
for (const [r, move] of moves.entries()) {
	const anim = data.findAnimation(move);
	if (!anim) { console.log('no move', move); continue; }
	for (let c = 0; c < COLS; c++) {
		const t = (anim.duration * c) / (COLS - 1);
		const skeleton = new core.Skeleton(data);
		skeleton.scaleX = skeleton.scaleY = SCALE;
		const state = new core.AnimationState(new core.AnimationStateData(data));
		state.setAnimation(0, move, false);
		skeleton.setToSetupPose();
		skeleton.updateWorldTransform(core.Physics.reset);
		const dt = 1 / 60;
		for (let s = 0; s <= Math.round(t * 60); s++) {
			state.update(s === 0 ? 0 : dt);
			state.apply(skeleton);
			skeleton.update(dt);
			skeleton.updateWorldTransform(core.Physics.update);
		}
		const cv = renderSkeleton(skeleton, page, W, H, ox, oy);
		for (let yy = 0; yy < H; yy++) for (let xx = 0; xx < W; xx++) {
			const a = cv.rgba[(yy * W + xx) * 4 + 3], bg = 0.32;
			const o = ((r * H + yy) * W * COLS + c * W + xx) * 4;
			for (let k = 0; k < 3; k++) sheet.data[o + k] = Math.round(Math.min(1, cv.rgba[(yy * W + xx) * 4 + k] + bg * (1 - a)) * 255);
			sheet.data[o + 3] = 255;
		}
	}
}
fs.writeFileSync(out, PNG.sync.write(sheet));
console.log('wrote', out);
