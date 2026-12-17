// Measure the cast rigs (static/assets/castSpine43/<who>/cast.json, packed by
// design/build_game_cast.py) with the game's own Spine 4.3 runtime and write the
// numbers the stage solver places them by: src/game/castMeasure.ts.
//
//   node design/measure_cast.mjs           write castMeasure.ts
//   node design/measure_cast.mjs --check   fail when castMeasure.ts is stale (build gate)
//
// Why offline: stageLayout sizes the board from the cast synchronously, before
// any rig is fetched. Measuring after the fetch would move the board on load.
// Every frame of every clip at 60 fps, every visible quad (crops are alpha-tight
// with a 2 px pad), skeleton units: x right, y UP, the skeleton origin between
// the feet. A re-rig that is not re-measured fails the build here.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const spine = await import(pathToFileURL(path.join(root, 'src/vendor/spine-core-4.3.13/index.js')).href);
const { AnimationState, AnimationStateData, Physics, RegionAttachment, Skeleton, SkeletonJson, TextureRegion } = spine;

// 2026-12-05 (使用者)：主遊戲和 BONUS 用同一隻矮胖狐狸阿稻。骨架（teller）只負責片段時間、事件和佇列，
// 八個片段全是手繪（design/fox_frames/export_fox.py），版位只量畫格（castDrawnExtents.json full）。
export const CAST_FILES = { basegame: 'teller', freegame: 'teller' };
export const CLIPS = ['idle', 'idle_fidget', 'gaze', 'react_small', 'gaze_dud', 'win_big', 'win_big_loop', 'win_big_end'];
const OUT = path.join(root, 'src/game/castMeasure.ts');

const loader = {
	newRegionAttachment: (_skin, _placeholder, name, _path, sequence) => {
		const region = new TextureRegion();
		region.u2 = region.v2 = 1;
		region.width = region.height = region.originalWidth = region.originalHeight = 1;
		sequence.regions.fill(region);
		return new RegionAttachment(name, sequence);
	},
	newMeshAttachment: () => { throw new Error('cast rigs have no meshes'); },
	newBoundingBoxAttachment: () => { throw new Error('cast rigs have no bounding boxes'); },
	newPathAttachment: () => { throw new Error('cast rigs have no paths'); },
	newPointAttachment: () => { throw new Error('cast rigs have no points'); },
	newClippingAttachment: () => { throw new Error('cast rigs have no clipping'); },
};

const round = (v) => Math.round(v * 10) / 10;
/** the hand-drawn moves' reach per figure and clip (export_game.py writes it next to this file), rig units */
const DRAWN_FILE = path.join(path.dirname(fileURLToPath(import.meta.url)), 'castDrawnExtents.json');
const DRAWN = fs.existsSync(DRAWN_FILE) ? JSON.parse(fs.readFileSync(DRAWN_FILE, 'utf8')) : {};

/** one rig: per-clip boxes, durations and event times */
export function measureRig(file) {
	const rig = JSON.parse(fs.readFileSync(file, 'utf8'));
	const data = new SkeletonJson(loader).readSkeletonData(rig);
	const corners = new Float32Array(8);
	const clips = {};
	let head = null;
	// the big win's raised hand (the near hand, slot hand_r): its column over every frame of the win_big clips
	const raise = { left: -Infinity, right: -Infinity };
	for (const clip of CLIPS) {
		const animation = data.findAnimation(clip);
		if (!animation) throw new Error(`${file}: no ${clip}`);
		const skeleton = new Skeleton(data);
		const state = new AnimationState(new AnimationStateData(data));
		state.setAnimation(0, clip, false);
		const events = [];
		state.addListener({ event: (entry, event) => events.push({ name: event.data.name, at: round(event.time * 1000) / 1000 }) });
		const box = { minX: Infinity, maxX: -Infinity, minY: Infinity, maxY: -Infinity };
		skeleton.setupPose();
		const step = 1 / 60;
		for (let t = 0; ; t += step) {
			state.update(t === 0 ? 0 : step);
			state.apply(skeleton);
			skeleton.updateWorldTransform(Physics.none);
			for (const slot of skeleton.slots) {
				const pose = slot.getAppliedPose();
				const attachment = pose.attachment;
				if (!(attachment instanceof RegionAttachment) || pose.color.a <= 0) continue;
				attachment.computeWorldVertices(slot, attachment.getOffsets(pose), corners, 0, 2);
				if (clip.startsWith('win_big') && slot.data.name === 'hand_r') {
					const xs = [corners[0], corners[2], corners[4], corners[6]];
					raise.left = Math.max(raise.left, -Math.min(...xs));
					raise.right = Math.max(raise.right, Math.max(...xs));
				}
				// the head's column at rest (the logo test): idle, first frame
				if (clip === 'idle' && t === 0 && slot.data.name === 'head') {
					const xs = [corners[0], corners[2], corners[4], corners[6]];
					head = { left: round(-Math.min(...xs)), right: round(Math.max(...xs)) };
				}
				for (let k = 0; k < 8; k += 2) {
					box.minX = Math.min(box.minX, corners[k]);
					box.maxX = Math.max(box.maxX, corners[k]);
					box.minY = Math.min(box.minY, corners[k + 1]);
					box.maxY = Math.max(box.maxY, corners[k + 1]);
				}
			}
			if (t >= animation.duration) break;
		}
		// a hand-drawn clip (castDrawn.ts, 2026-12-02) shows the drawings instead of these parts: its reach counts too
		const set = DRAWN[rig.tunnelTeller?.prefix?.replace(/^tt43|_$/g, '')];
		const drawn = set?.[clip];
		if (drawn && set.full) {
			// every clip hand-drawn (帳房狐阿稻 2026-12-05): the rig never shows, so only the drawings count
			box.minX = drawn.minX;
			box.maxX = drawn.maxX;
			box.minY = drawn.minY;
			box.maxY = drawn.maxY;
			if (clip.startsWith('win_big') && drawn.raiseLeft !== null) {
				raise.left = drawn.raiseLeft;
				raise.right = drawn.raiseRight;
			}
		} else if (drawn) {
			box.minX = Math.min(box.minX, drawn.minX);
			box.maxX = Math.max(box.maxX, drawn.maxX);
			box.maxY = Math.max(box.maxY, drawn.maxY);
			if (clip.startsWith('win_big') && drawn.raiseLeft !== null) {
				raise.left = Math.max(raise.left, drawn.raiseLeft);
				raise.right = Math.max(raise.right, drawn.raiseRight);
			}
		}
		clips[clip] = { duration: animation.duration, events, minX: round(box.minX), maxX: round(box.maxX), minY: round(box.minY), maxY: round(box.maxY) };
	}
	const set = DRAWN[rig.tunnelTeller?.prefix?.replace(/^tt43|_$/g, '')];
	if (set?.full && set.head) head = set.head;
	if (!head) throw new Error(`${file}: no head slot at rest`);
	return { rig, clips, head, raise: { left: round(raise.left), right: round(raise.right) } };
}

/** what the stage solver needs, skeleton units */
export function summary(clips, head, raise) {
	const all = Object.values(clips);
	const body = CLIPS.filter((c) => c !== 'gaze').map((c) => clips[c]);
	const idle = clips.idle;
	return {
		/** the soles at rest (a little below the skeleton origin) */
		sole: idle.minY,
		/** soles to crown at rest */
		height: round(idle.maxY - idle.minY),
		/** the highest point of any clip above the soles (the big win's raised hand) */
		jump: round(Math.max(...all.map((b) => b.maxY)) - idle.minY),
		/** the body's own reach toward the board (left) and away from it, over every clip but the point */
		bodyLeft: round(Math.max(...body.map((b) => -b.minX))),
		bodyRight: round(Math.max(...body.map((b) => b.maxX))),
		/** the point (gaze) toward the board, and the furthest reach away from it of any clip */
		reachLeft: round(Math.max(...all.map((b) => -b.minX))),
		reachRight: round(Math.max(...all.map((b) => b.maxX))),
		/** the point's own reach away from the board (he may step back for it) */
		pointRight: clips.gaze.maxX,
		/** the lowest point of any clip (a deep knee) */
		low: round(Math.min(...all.map((b) => b.minY))),
		/** his head's column at rest, about the skeleton origin */
		headLeft: head.left,
		headRight: head.right,
		/** the big win's raised hand's column (it must not rise into the logo) */
		raiseLeft: raise.left,
		raiseRight: raise.right,
	};
}

export function measureAll() {
	const out = {};
	for (const [who, name] of Object.entries(CAST_FILES)) {
		const { rig, clips, head, raise } = measureRig(path.join(root, 'static/assets/castSpine43', name, 'cast.json'));
		out[who] = { name, ...summary(clips, head, raise), fuse: rig.tunnelTeller.fuse ?? null, clips };
	}
	return out;
}

export function render(measures) {
	return `// GENERATED by design/measure_cast.mjs from static/assets/castSpine43/<who>/cast.json - do not edit.
// The cast rigs' reach in skeleton units (x right, y UP, origin between the feet),
// every frame of every clip at 60 fps. The build fails when it is stale (check_cast_spine.mjs).
export const CAST_MEASURE = ${JSON.stringify(measures, null, '\t')} as const;
`;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
	const text = render(measureAll());
	if (process.argv.includes('--check')) {
		const now = fs.existsSync(OUT) ? fs.readFileSync(OUT, 'utf8') : '';
		if (now !== text) {
			console.log('!! src/game/castMeasure.ts is stale against the shipped rigs - run node design/measure_cast.mjs');
			process.exit(1);
		}
		console.log('OK: castMeasure.ts matches the shipped rigs');
	} else {
		fs.writeFileSync(OUT, text);
		console.log(`wrote ${path.relative(root, OUT)}`);
	}
}
